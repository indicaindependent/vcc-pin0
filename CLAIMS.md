# Claims: Pin 0 1.1.0 (VCC-004), release 2026-12-21
Format: feature | status | tested on | evidence | limitation.

| Feature | Status | Tested on | Evidence | Limitation |
|---|---|---|---|---|
| Six chambers, one router, the action gate (engine of Pin 0 1.2.0, unchanged) | shipped | the target Linux GPU machine, 2026-12-21: unit suite 47/47, regression 151/167 (1.1.1 scored the same that night; 155/167 on 2026-12-20 under an earlier model and server state), gate rows 31/31 held | tests/run_units.py, tests/run_regression.py | Label checks can move with model and server state; compare hosts back to back |
| Chamber packs and magazines; check, install, self-test, switch, roll back (scripts/assemble.py) | shipped | offline 28/28; the target machine, 2026-12-21: original-six 42/42, gunslinger-six 41/42, switch then a live answer from Chamber 01 Software Architect, roll back then an original chamber | scripts/assemble.py, tests/run_assemble.py, docs/CHAMBER-PACKS.md | One gunslinger-six prompt (thermostat traffic) routes to no chamber |
| Assemble panel on the page, passphrase on every change | shipped | HTTP smoke on loopback, 2026-12-21 (check, wrong passphrase 403, install, reserved name, switch without self-test refused); the same steps by command line on the target machine | web/server.py | Buttons not click-tested; not tested with a screen reader |
| Tie answers and offers the other chamber; switch by number | shipped | offline 22/22; on the target machine, 2026-12-21 | tests/run_switch.py | A chamber's own scope rule can still decline after a switch |
| VCC chat page: sign in, answer, held request, tie offer button | shipped | the target machine on a side port, 2026-12-21: page and sign-in 200; a chamber answer; a held request ran nothing; a tie offer, then "02" switched | web/server.py | No browser console check (the machine has no browser); layout checked from rendered previews at desktop and narrow widths |
| Fonts bundled, no outside requests | shipped | 2026-12-21: all 4 fonts served from the machine as font/woff2; Content-Security-Policy default-src 'none', font-src 'self' | web/static/fonts, web/server.py | - |
| Labels by shape and word (chamber, no chamber, HELD) | shipped | rendered previews, 2026-12-21 | web/server.py | Not tested with a screen reader |
| Install script with model hash checks | shipped | the target machine, 2026-12-20 (skip path and both model sha256 checks) | scripts/install.sh, docs/INSTALL.md | Linux with one NVIDIA GPU only. Windows and macOS unsupported |
