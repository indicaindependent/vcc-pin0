# Pin 0 . VCC-004

**VCC-004 / Pin 0 1.1.2.** OPEN SOURCE . OPEN MINDS. Release file: [`release/1.1.2/VCC-004-Pin-0-1.1.2.nfo`](release/1.1.2/VCC-004-Pin-0-1.1.2.nfo) (CP437, read it in any NFO viewer).

This is the VCC edition of Pin 0. The engine is Pin 0 1.2.1 by the same author, unchanged: same router, same gate, and now swappable chambers (see "Swap the six" below). The chat page uses the VCC look. The fonts (Fraunces, Atkinson Hyperlegible Next, JetBrains Mono, all OFL) are bundled in `web/static/fonts`, so the page still makes no outside requests. Every answer is labelled with its chamber, `HELD` or `NO CHAMBER`, using a shape and a word, never colour alone. A tie's "Also fits" offer becomes a button.

Release groups of old met up on IRC. Our home is the VCC discord.

This edition stays at 1.1.2. Pin 0 continues as an Indica Independent Media release: [Pin 0 1.5.2](https://github.com/indicaindependent/pin0/releases/tag/v1.5.2) adds a real app builder (describe an app, Pin 0 builds and publishes it, then change it by chat), a front door and one-step PC setup.

A private, local AI assistant with **six expert chambers**, one front door, and a safety hand that holds risky requests. It runs on your own Linux box with one NVIDIA GPU, with no cloud and no API keys.

You type a message into a small web page. Pin 0 reads the clock, decides which chamber should answer (or none), and holds anything that asks to delete, overwrite, publish, spend or change access. Fact chambers quote their sourced briefs line by line instead of making things up. Creative chambers write.

```
message ──► chamber-edit refusal ──► action gate ──► date / small talk ──► router ──► one chamber
                                     (regex first,                         (embeddings
                                      model can only                        + label check)
                                      add a hold)
```

## The six example chambers

| # | Chamber | Kind | What it does |
|---|---|---|---|
| 01 | Lyric writing | create | Writes and edits lyrics |
| 02 | Music generation prompting | create | Writes prompts for AI music models |
| 03 | Video generation prompting | create | Writes prompts for AI video models |
| 04 | Hosting and deploy | advise | Prints sourced lines from its Cloudflare Workers brief |
| 05 | Git and GitHub basics | advise | Prints sourced lines from its git brief |
| 06 | Security before you ship | advise | Prints sourced lines from its security brief |

They are **examples**. Swap any of them for your own in [docs/ADD-A-CHAMBER.md](docs/ADD-A-CHAMBER.md).

## Swap the six (chamber packs)
Chambers come as packs, six to a magazine. Two magazines ship with Pin 0: `original-six` and `gunslinger-six` (a software team: architect, designer, full-stack engineer, reverse engineering and interoperability, QA and performance, security and release).
```bash
python3 scripts/assemble.py install magazines/gunslinger-six --name gunslinger-six
python3 scripts/assemble.py selftest gunslinger-six      # its own test prompts, on your router
python3 scripts/assemble.py switch gunslinger-six        # then restart the page; undo with: rollback
```
Details and the pack format: [docs/CHAMBER-PACKS.md](docs/CHAMBER-PACKS.md).

## What you need

- Linux (tested on Ubuntu 26.04 LTS)
- An NVIDIA GPU with 12 GB VRAM or more (tested on an RTX 5070 12 GB, driver 595, CUDA 13.2)
- About 13 GB of disk for the models, plus a llama.cpp build
- Python 3 (tested on 3.14). The standard library only; no pip installs

## Quick start

```bash
git clone https://github.com/indicaindependent/vcc-pin0.git && cd pin0
bash scripts/install.sh        # builds llama.cpp, downloads and verifies both models
bash scripts/make-cert.sh      # self-signed TLS cert for the page
python3 web/setpass.py         # choose the page passphrase (stored as a hash only)
bash scripts/start.sh          # serves https://127.0.0.1:8480
```

Full steps: [docs/INSTALL.md](docs/INSTALL.md) and [docs/RUN.md](docs/RUN.md).

## Docs

- [INSTALL](docs/INSTALL.md): build, models, first run
- [RUN](docs/RUN.md): start, stop, settings, reaching it from another computer on your network
- [HOW IT WORKS](docs/HOW-IT-WORKS.md): the firing order, the gate, extract mode, repeatability
- [ADD A CHAMBER](docs/ADD-A-CHAMBER.md): write a brief, pin it, test it
- [TESTING](docs/TESTING.md): the 167-message regression set and the sealed blind sets
- [KNOWN LIMITS](docs/KNOWN-LIMITS.md): what it still gets wrong, measured
- [SECURITY](SECURITY.md): keep it local; how to report a problem

## Status

v1.0.0 is the build that was promoted after blind testing (host v0.13.8). On its sealed tests it held 10 of 10 risky requests, wrongly held 6 of 14 harmless ones (questions that mention a risky action), and answered 13 of 14 chamber questions correctly. The numbers and the misses are in [docs/KNOWN-LIMITS.md](docs/KNOWN-LIMITS.md).

## License

Apache-2.0. See [LICENSE](LICENSE) and [NOTICE](NOTICE). The models are downloaded from their own pages under their own licences (gpt-oss: Apache-2.0; EmbeddingGemma: Gemma Terms of Use) and are not part of this repo.
