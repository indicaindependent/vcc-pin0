#!/usr/bin/env python3
"""Pin 0 local chat page, VCC-004 edition (VCC visual polish; engine unchanged). Stdlib only, user space. Router: host-v0.14.0.py at floor .18  Layout: web/{server.py,setpass.py,tls/,secret/,logs/}.
Bind, allowed source IPs, TLS and timers come from environment, so localhost testing and the LAN bind are the same code."""
import os,sys,json,time,ssl,threading,subprocess,hmac,hashlib,secrets,importlib.util,getpass
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
D=os.environ.get('PIN0_DIR',os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # repo root; override with PIN0_DIR
PG=os.environ.get('PIN0_WEB_DIR',D+'/web')
BIND=os.environ.get('PIN0_BIND','127.0.0.1'); PORT=int(os.environ.get('PIN0_PORT','8480'))
ALLOW=set(x for x in os.environ.get('PIN0_ALLOW','127.0.0.1').split(',') if x)
IDLE=int(os.environ.get('PIN0_IDLE_SECS','900')); WATCH=int(os.environ.get('PIN0_WATCH','20'))
MINFREE=int(os.environ.get('PIN0_MIN_FREE_MIB','11222'))   # L1/L2 stated threshold: measured 10198 MiB delta (20b + embedder, test 2026-12-18) + 1024 MiB margin
SESS_SECS=12*3600; FAILS=5; WINDOW=900   # 5 failures per 15 min, then locked until the window clears
PASSF=lambda: os.path.join(PG,'secret','pass.hash')
def pmtime():
    try: return os.stat(PASSF()).st_mtime_ns
    except Exception: return 0
LLAMA=os.environ.get('PIN0_LLAMA_SERVER',D+'/src/llama.cpp/build/bin/llama-server')
EMB=[LLAMA,'-m',D+'/models/embeddinggemma-300M-Q8_0.gguf','--host','127.0.0.1','--port','8092','--embedding','-ngl','0','-t','6','-c','2048']
LM=[LLAMA,'-m',D+'/models/gpt-oss-20b-MXFP4.gguf','--host','127.0.0.1','--port','8091','-c','8192','-ngl','99','--n-cpu-moe','4','-fa','on','--jinja','-t','6','-np','1','-b','512','-ub','512']
LOG=os.path.join(PG,'logs','pin0-web.log')
def log(ev,ip='-',extra=''):
    with open(LOG,'a') as f: f.write(f"{time.strftime('%Y-%m-%dT%H:%M:%SZ',time.gmtime())} {ip} {ev} {extra}\n")   # events only: never message text, never the passphrase
# ---- passphrase (scrypt hash only; set by the operator's own command, never through chat)
def store_pass(p):
    if len(p)<16: raise SystemExit('passphrase must be at least 16 characters')
    salt=secrets.token_bytes(16); h=hashlib.scrypt(p.encode(),salt=salt,n=2**15,r=8,p=1,dklen=32,maxmem=96*1024*1024)
    os.makedirs(os.path.join(PG,'secret'),mode=0o700,exist_ok=True); fn=PASSF()
    fd=os.open(fn,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
    with os.fdopen(fd,'w') as f: json.dump({'salt':salt.hex(),'hash':h.hex()},f)
def check_pass(p):
    try: j=json.load(open(PASSF()))
    except Exception: return False
    h=hashlib.scrypt(p.encode(),salt=bytes.fromhex(j['salt']),n=2**15,r=8,p=1,dklen=32,maxmem=96*1024*1024)
    return hmac.compare_digest(h.hex(),j['hash'])
# ---- model lifecycle: on-demand start, L1 free-VRAM check, yield to ComfyUI, idle unload
LOCK=threading.Lock(); M={'state':'off','procs':[],'last':time.time(),'host':None}
def http_ok(port):
    import urllib.request
    try: return b'ok' in urllib.request.urlopen(f'http://127.0.0.1:{port}/health',timeout=2).read()
    except Exception: return False
def free_mib():
    try: return int(subprocess.check_output(['nvidia-smi','--query-gpu=memory.free','--format=csv,noheader,nounits'],timeout=10).decode().split()[0])
    except Exception: return -1
def comfy_busy():
    import urllib.request
    try: return bool(json.load(urllib.request.urlopen('http://127.0.0.1:8188/queue',timeout=2)).get('queue_running'))
    except Exception: return False
def loader():
    try:
        for cmd,name in ((EMB,'embed'),(LM,'20b')):
            lf=open(f'{D}/logs/page-{name}.log','a'); M['procs'].append(subprocess.Popen(cmd,stdout=lf,stderr=lf,stdin=subprocess.DEVNULL,start_new_session=True))
        t=time.time()
        while time.time()-t<180 and not (http_ok(8091) and http_ok(8092)): time.sleep(1)
        if not (http_ok(8091) and http_ok(8092)): raise RuntimeError('models did not come up')
        if M['host'] is None:
            sp=importlib.util.spec_from_file_location('pin0host',D+'/harness/host-v0.14.0.py'); h=importlib.util.module_from_spec(sp); sp.loader.exec_module(h); h.CFG['floor']=0.18; M['host']=h
        M['state']='ready'; M['last']=time.time(); log('load_ready','-',f'{time.time()-t:.0f}s')
    except Exception as e:
        log('load_failed','-',type(e).__name__); unload('load_failed')
def unload(why):
    with LOCK:
        for p in M['procs']:
            try: p.terminate()
            except Exception: pass
        for p in M['procs']:
            try: p.wait(timeout=15)
            except Exception:
                try: p.kill()
                except Exception: pass
        M['procs']=[]; M['state']='off'
    log('unload','-',why)
def ensure(ip):
    """returns 'ready' | 'loading' | 'busy'"""
    with LOCK:
        if M['state']=='ready': M['last']=time.time(); return 'ready'
        if M['state']=='loading': return 'loading'
        f=free_mib()
        if f<MINFREE:   # never preempt: refuse, show 'GPU busy'
            log('busy_refused',ip,f'free={f}MiB need={MINFREE}'); return 'busy'
        M['state']='loading'; log('load_start',ip,f'free={f}MiB')
        threading.Thread(target=loader,daemon=True).start(); return 'loading'
def watcher():
    while True:
        time.sleep(WATCH)
        if M['state']=='ready':
            if comfy_busy(): unload('yield_to_comfyui')
            elif time.time()-M['last']>IDLE: unload('idle')
# ---- sessions and rate limit
SESS={}; FAIL={}
def locked(ip):
    now=time.time(); L=[t for t in FAIL.get(ip,[]) if now-t<WINDOW]; FAIL[ip]=L
    return len(L)>=FAILS
HTML=b'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="color-scheme" content="dark"><title>Pin 0 . VCC-004</title><link rel="stylesheet" href="/app.css"></head><body><div class="wrap"><header class="top"><div class="mark" aria-hidden="true">VCC</div><div class="id"><p class="cat">VCC-004 . RELEASE</p><h1>Pin 0</h1><p class="tag">Six expert chambers. One front door. Runs on your own machine.</p></div></header><main><section id="login" class="card" aria-labelledby="lh"><h2 id="lh">Sign in</h2><form id="lf"><label for="p">Passphrase</label><input id="p" type="password" autocomplete="current-password" required><button>Sign in</button></form><p id="lm" class="note" role="status"></p></section><section id="chat" class="card" hidden aria-labelledby="ch"><h2 id="ch" class="sr">Conversation</h2><div id="log" aria-live="polite"></div><form id="cf"><label for="m">Message</label><div class="row"><input id="m" autocomplete="off" required><button>Send</button></div></form><p id="st" class="note" role="status"></p><button id="out" type="button" class="ghost">Sign out</button></section></main><footer><span>VCC-004</span><span>OPEN SOURCE . OPEN MINDS</span><span>Nothing here can run an action. Risky requests are held.</span></footer></div><script src="/app.js"></script></body></html>'''
CSS=b'''@font-face{font-family:Fraunces;src:url(/static/fonts/fraunces-600.woff2) format("woff2");font-weight:600;font-display:swap}
@font-face{font-family:Atkinson;src:url(/static/fonts/atkinson-next-400.woff2) format("woff2");font-weight:400;font-display:swap}
@font-face{font-family:Atkinson;src:url(/static/fonts/atkinson-next-700.woff2) format("woff2");font-weight:700;font-display:swap}
@font-face{font-family:JBMono;src:url(/static/fonts/jetbrains-mono-400.woff2) format("woff2");font-weight:400;font-display:swap}
:root{--bg:#0B1015;--panel:#152029;--deep:#0F161D;--line:#2B3A48;--line2:#1F2B36;--text:#E9EFF5;--muted:#9AA9B7;--go:#4ADE80;--amber:#F5A524}
*{box-sizing:border-box}html{background:var(--bg)}body{margin:0;color:var(--text);font:18px/1.55 Atkinson,system-ui,sans-serif}
.wrap{max-width:48rem;margin:0 auto;padding:1.5rem 1.25rem 2rem}
.top{display:flex;gap:1rem;align-items:center;padding-bottom:1.25rem;border-bottom:1px solid var(--line)}
.mark{flex:none;font:700 1.05rem/1 JBMono,monospace;letter-spacing:.12em;color:var(--bg);background:var(--go);padding:.7rem .75rem;border-radius:6px}
.cat{margin:0;font:400 .8rem/1.2 JBMono,monospace;letter-spacing:.14em;color:var(--go)}
h1{margin:.15rem 0;font:600 2.4rem/1.05 Fraunces,Georgia,serif}.tag{margin:0;color:var(--muted)}
h2{margin:0 0 .75rem;font:600 1.35rem/1.2 Fraunces,Georgia,serif}.sr{position:absolute;width:1px;height:1px;overflow:hidden;clip:rect(0 0 0 0)}
main{margin-top:1.25rem}.card{background:var(--panel);border:1px solid var(--line2);border-radius:10px;padding:1.25rem}
label{display:block;margin:.25rem 0 .35rem;font-weight:700}
input{width:100%;font:inherit;padding:.7rem .8rem;background:var(--deep);color:var(--text);border:1px solid var(--line);border-radius:6px}
input:focus,button:focus-visible{outline:3px solid var(--amber);outline-offset:2px}
button{font:700 1rem/1 Atkinson,system-ui,sans-serif;margin-top:.75rem;padding:.8rem 1.15rem;background:var(--amber);color:var(--bg);border:0;border-radius:6px;cursor:pointer}
.row{display:flex;gap:.6rem}.row input{flex:1}.row button{margin-top:0}
.ghost{background:transparent;color:var(--muted);border:1px solid var(--line);padding:.55rem .9rem}
.note{margin:.6rem 0 0;color:var(--amber);min-height:1.2em}
#log{display:flex;flex-direction:column;gap:.75rem;margin-bottom:1rem}
.msg{padding:.75rem .9rem;border-radius:8px;background:var(--deep);border:1px solid var(--line2);border-left:4px solid var(--go)}
.msg.u{align-self:flex-end;max-width:85%;border-left:1px solid var(--line2);border-right:4px solid var(--amber)}
.who{display:flex;gap:.5rem;align-items:center;margin-bottom:.35rem;font:400 .78rem/1.2 JBMono,monospace;letter-spacing:.1em;color:var(--muted)}
.body{white-space:pre-wrap;overflow-wrap:anywhere}
.chip{display:inline-flex;align-items:center;gap:.35rem;padding:.15rem .45rem;border:1px solid var(--line);border-radius:4px;color:var(--text)}
.chip::before{content:"";width:.55rem;height:.55rem;background:var(--go)}
.chip.none::before{background:transparent;border:2px solid var(--muted);border-radius:50%}
.msg.held{border-left-color:var(--amber);background:#1A1710}.chip.held{border-color:var(--amber);color:var(--amber)}
.chip.held::before{background:var(--amber);clip-path:polygon(50% 0,100% 100%,0 100%)}
.alt{display:inline-block;margin-top:.6rem;background:transparent;color:var(--go);border:1px solid var(--go);padding:.5rem .8rem}
footer{display:flex;flex-wrap:wrap;gap:.4rem 1.2rem;margin-top:1.5rem;padding-top:1rem;border-top:1px solid var(--line);font:400 .78rem/1.4 JBMono,monospace;letter-spacing:.06em;color:var(--muted)}
@media (max-width:30rem){h1{font-size:2rem}.row{flex-direction:column}.row button{width:100%}.msg.u{max-width:100%}}'''
JS=b'''const $=i=>document.getElementById(i);
function el(t,c,x){const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
function add(c,t){const d=el('div','msg '+c),w=el('div','who');
if(c==='u'){w.textContent='YOU'}else{w.append(el('span',null,'PIN 0'));const m=t.match(/^(?:Unmounting \\d\\d\\. Mounting (\\d\\d)|Chamber (\\d\\d))/m);
if(/\\bHeld: /.test(t)){d.classList.add('held');w.append(el('span','chip held','HELD'))}
else if(m){w.append(el('span','chip','CHAMBER '+(m[1]||m[2])))}else if(/^No chamber/.test(t)){w.append(el('span','chip none','NO CHAMBER'))}}
d.append(w,el('div','body',t));const a=c==='a'&&t.match(/Also fits: (\\d\\d) ([^.\\n]+)\\. Reply "\\d\\d"/);
if(a){const b=el('button','alt','Ask chamber '+a[1]+': '+a[2]);b.type='button';b.onclick=()=>send(a[1]);d.append(b)}
$('log').appendChild(d);d.scrollIntoView({block:'end'})}
async function api(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json'},body:body?JSON.stringify(body):undefined,credentials:'same-origin'});let j={};try{j=await r.json()}catch(e){}return{s:r.status,j}}
function show(on){$('login').hidden=on;$('chat').hidden=!on;if(on)$('m').focus()}
$('lf').onsubmit=async e=>{e.preventDefault();const r=await api('/api/login',{p:$('p').value});$('p').value='';if(r.s===200){show(true);$('lm').textContent=''}else $('lm').textContent=r.s===429?'Too many tries. Wait ten minutes.':'Sign in failed.'};
$('out').onclick=async()=>{await api('/api/logout',{});location.reload()};
async function send(m){add('u',m);let tries=0;while(true){const r=await api('/api/chat',{m});if(r.s===401){location.reload();return}
if(r.j.status==='ready'){add('a',r.j.out);$('st').textContent='';return}
if(r.j.status==='busy'){$('st').textContent='GPU busy, try again soon.';return}
$('st').textContent='Loading the models, about 20 seconds...';if(++tries>40){$('st').textContent='Still loading. Try again shortly.';return}await new Promise(z=>setTimeout(z,3000))}}
$('cf').onsubmit=e=>{e.preventDefault();const m=$('m').value.trim();$('m').value='';if(m)send(m)};
api('/api/me').then(r=>{if(r.s===200)show(true)});'''
FONTS={'/static/fonts/'+n:open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'static','fonts',n),'rb').read() for n in ('fraunces-600.woff2','atkinson-next-400.woff2','atkinson-next-700.woff2','jetbrains-mono-400.woff2')}   # VCC-004: bundled, served from this machine only
class H(BaseHTTPRequestHandler):
    server_version='pin0'; sys_version=''; timeout=15
    def log_message(self,*a): pass
    def ip(self): return self.client_address[0]
    def send(self,code,body=b'',ctype='application/json',extra=()):
        self.send_response(code); self.send_header('Content-Type',ctype); self.send_header('Content-Length',str(len(body)))
        self.send_header('Cache-Control','no-store'); self.send_header('X-Content-Type-Options','nosniff')
        self.send_header('Content-Security-Policy',"default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; form-action 'self'; font-src 'self'; base-uri 'none'; frame-ancestors 'none'")
        for k,v in extra: self.send_header(k,v)
        self.end_headers(); self.wfile.write(body)
    def sid(self):
        for c in (self.headers.get('Cookie') or '').split(';'):
            k,_,v=c.strip().partition('=')
            if k=='pin0s': return v
        return None
    def sess(self):
        s=SESS.get(self.sid()); 
        if s and time.time()<s['exp'] and s.get('pm')==pmtime() and pmtime()!=0: return s   # a changed pass.hash logs everyone out
        return None
    def body(self):
        n=int(self.headers.get('Content-Length') or 0)
        if n>4096: return None
        try: return json.loads(self.rfile.read(n) or b'{}')
        except Exception: return None
    def gate_ip(self):
        if self.ip() not in ALLOW:
            log('refused_ip',self.ip()); self.send(403,b'{"error":"forbidden"}'); return False
        return True
    def do_GET(self):
        if not self.gate_ip(): return
        p=self.path.split('?')[0]
        if p=='/': return self.send(200,HTML,'text/html; charset=utf-8')
        if p=='/app.css': return self.send(200,CSS,'text/css')
        if p=='/app.js': return self.send(200,JS,'application/javascript')
        if p in FONTS: return self.send(200,FONTS[p],'font/woff2')
        if p=='/api/me': return self.send(200 if self.sess() else 401,b'{}')
        self.send(404,b'{}')
    def do_POST(self):
        if not self.gate_ip(): return
        p=self.path.split('?')[0]; ip=self.ip()
        if self.headers.get('Origin')!='https://'+str(self.headers.get('Host')): log('bad_origin',ip); return self.send(403,b'{}')
        b=self.body()
        if b is None: return self.send(400,b'{}')
        if p=='/api/login':
            if pmtime()==0: log('login_refused_not_setup',ip); return self.send(503,b'{"error":"not set up"}')
            if locked(ip): log('login_locked',ip); return self.send(429,b'{}')
            if check_pass(str(b.get('p',''))):
                t=secrets.token_urlsafe(32); SESS[t]={'exp':time.time()+SESS_SECS,'state':{},'pm':pmtime()}; FAIL.pop(ip,None); log('login_ok',ip)
                return self.send(200,b'{}',extra=[('Set-Cookie',f'pin0s={t}; HttpOnly; Secure; SameSite=Strict; Path=/; Max-Age={SESS_SECS}')])
            FAIL.setdefault(ip,[]).append(time.time()); log('login_fail',ip); time.sleep(1); return self.send(401,b'{}')
        s=self.sess()
        if not s: return self.send(401,b'{}')
        if p=='/api/logout': SESS.pop(self.sid(),None); return self.send(200,b'{}')
        if p=='/api/chat':
            m=str(b.get('m',''))[:2000]
            st=ensure(ip)
            if st!='ready': return self.send(200,json.dumps({'status':st}).encode())
            with LOCK2:
                M['last']=time.time()
                try: out=M['host'].turn(8091,m,s['state'])['out']
                except Exception as e: log('turn_error',ip,type(e).__name__); return self.send(200,json.dumps({'status':'loading'}).encode())
                M['last']=time.time()
            import re as _re; k=_re.match(r'(Chamber \d\d|No chamber|Already on|Unmounting|Out of capacity)',out); log('chat',ip,f'len={len(m)} route={k.group(1) if k else "other"}')
            return self.send(200,json.dumps({'status':'ready','out':out}).encode())
        self.send(404,b'{}')
LOCK2=threading.Lock()
if __name__=='__main__':
    if len(sys.argv)>1 and sys.argv[1]=='set-passphrase':
        a=getpass.getpass('New passphrase (16+ characters): '); b=getpass.getpass('Again: ')
        if a!=b: raise SystemExit('does not match')
        store_pass(a); print('stored (hash only) in',PASSF()+'; any open sessions are now logged out'); sys.exit()
    os.makedirs(os.path.join(PG,'logs'),exist_ok=True); threading.Thread(target=watcher,daemon=True).start()
    srv=ThreadingHTTPServer((BIND,PORT),H)
    cert,key=os.path.join(PG,'tls','cert.pem'),os.path.join(PG,'tls','key.pem')
    ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); ctx.minimum_version=ssl.TLSVersion.TLSv1_2; ctx.load_cert_chain(cert,key)
    srv.socket=ctx.wrap_socket(srv.socket,server_side=True,do_handshake_on_connect=False)  # handshake runs in the handler thread, under its timeout
    log('start',BIND,f'port={PORT} allow={",".join(sorted(ALLOW))} idle={IDLE}s minfree={MINFREE}MiB'); srv.serve_forever()
