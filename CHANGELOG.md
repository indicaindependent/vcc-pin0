# Changelog

## VCC-004 1.1.2 (2026-12-22)
Release file: `release/1.1.2/` (NFO in CP437, plain-text twin, SHA256SUMS).
The VCC edition of Pin 0 1.2.2. One fix; routing, gates, registry, briefs and magazines unchanged.
- **Fix:** in 1.1.1 the Assemble panel's Self-test button got no reply: an edit to the log line had put the reply inside a code comment. The self-test itself and the box tool (`scripts/assemble.py selftest NAME --reuse`) were not affected. Smoke-tested both ways (a passing and a failing set).

## VCC-004 1.1.1 (2026-12-22)
Release file: `release/1.1.1/` (NFO in CP437, plain-text twin, SHA256SUMS).
The VCC edition of Pin 0 1.2.1. Cosmetic fixes; routing, gates, registry, briefs and magazines unchanged.
- `scripts/assemble.py` records its self-test time with a timezone-aware clock (no DeprecationWarning).
- The panel's self-test box shows the result and any misses only, not the tool's raw error output. The page log records the self-test's exit code and the size of its error output in bytes, never the text.

## VCC-004 1.1.0 (2026-12-21)
The VCC edition of Pin 0 1.2.0. Engine byte for byte (host v0.15.0, registry, briefs, scripts/assemble.py, magazines).
- **Swap the six:** chamber packs, two magazines (original-six, gunslinger-six), `scripts/assemble.py`, and the Assemble panel on the page in the VCC look (a card under the chat; risk shown as a triangle or dot plus the word; the CHECK flag is a square plus text, never colour alone).
- **Measured 2026-12-21 on the target machine (Pin 0 1.2.0):** units 47/47; regression 151/167, identical to 1.1.1 run back to back (the 155/167 from 2026-12-20 came from an earlier model and server state); gate rows 31/31; switch 22/22; assemble 28/28; magazine self-tests 42/42 and 41/42; switch and roll back checked with live chat. The panel's buttons were not click-tested.
- **Page only:** the footer now says chat runs no actions and chamber swaps need the passphrase. The panel's shape escapes are written so Python raises no SyntaxWarning (the IIM 1.2.0 page still warns; fixed there in 1.2.1).
- **Known issues (cosmetic, fixed in 1.1.1):** the panel's self-test box shows the tool's raw stderr, including a Python `datetime.utcnow()` deprecation warning; the browser's native "Choose Files" button keeps its own styling. gunslinger-six scores 41/42 on its own self-test (one thermostat-traffic prompt routes to no chamber).
- Release file: `release/1.1.0/` (NFO in CP437, plain-text twin, SHA256SUMS).


## 2026-12-21, dated additions after the v1.0.0 tag (the tag was not moved)
- CLAIMS.md, the NFO's plain-text twin (`release/1.0.0/VCC-004-Pin-0-1.0.0.utf8.txt`) and `release/1.0.0/SHA256SUMS.txt`, so this release meets The VCC Standard. The NFO and source at the tag are unchanged.

## VCC-004 1.0.0 (2026-12-21)
The VCC edition. Engine is Pin 0 1.1.1, byte for byte (host v0.14.0, registry, briefs, rules text).
- Chat page in the VCC look: dark ground, green and amber accents, bundled OFL fonts (no outside requests; the page's Content-Security-Policy adds `font-src 'self'`).
- Each answer shows a label with a shape: a square for a chamber, a ring for no chamber, a triangle for `HELD`.
- A tie's "Also fits" offer is a button that asks that chamber.
- Larger type, visible focus outlines, and a single-column layout on narrow screens.
- Release file `release/1.0.0/VCC-004-Pin-0-1.0.0.nfo` (CP437).

## v1.1.1
Docs only. Host v0.14.0, registry, briefs, rules text and code unchanged.
- **Behaviour change in v1.1.0, now documented:** after a tie answer, the chamber that answered stays mounted, so a follow-up of 8 words or fewer stays with it.
- **Repeatability, corrected:** label checks give identical results for the same runner and the same request sequence. Measured 2026-12-20 on v0.13.8 and v0.14.0: 155/167 on `tests/run_regression.py`, four fresh runs, 0 differences, gate rows 31/31. The 156/167 published for v1.0.0 came from an earlier, independent runner; 6 label-check rows differed between the two. A different runner or request history can change label-check rows.
- KNOWN-LIMITS: chamber 01 can decline a harmless creative request (present since v1.0.0).

## v1.1.0
Host v0.14.0. Registry, briefs, rules text and routing code unchanged.
- **Ties no longer stop.** When two chambers fit, Pin 0 mounts the likelier one (or the one already mounted, if it is in the pair), answers, and offers the other: `Also fits: NN <title>. Reply "NN" to hear from it.` A held tie stays held.
- **Switch chambers.** `02`, `switch to 2`, `use 2`, `mount 2`, `try 2` re-asks the previous question in that chamber, framed to its side of the question. The original question is kept, so repeated switches work.
- A bare digit switches only on the turn right after an offer for that chamber; the offer lasts one turn.
- Switching to the chamber already mounted makes no model call.
- Only a question that passed the gate is ever re-asked; held messages are never stored.
- `tests/run_switch.py`: 22 offline cases, including the negative ones (bare digit with no offer, offer for another chamber, no previous question, a slot that is not connected, a held message followed by a switch).
- docs/RUN.md: a Troubleshooting section covering the `https://` the page needs, the self-signed certificate warning, and the 403 that a computer outside `PIN0_ALLOW` gets.

## v1.0.0
First public release. Host v0.13.8, registry v11, floor 0.18, label-check server run with one slot (`-np 1 -b 512 -ub 512`).
- Action gate runs first on every path; holds use one honest text ("Nothing has run, and nothing here can run it").
- Fact chambers (04-06) print sourced brief lines verbatim; the model only picks line numbers.
- Routing and the hold decision are separate model calls; the hold call runs only on requests.
- Creative text that names a risky word (a song called "Delete My Account") is not held.
- Label checks repeat for the same runner and request sequence: prompt cache off, one server slot. (Wording corrected in v1.1.1; the earlier line said "deterministic".)

Not released: an experimental v0.13.9 (question-form exemption) cut false holds sharply on its blind set but failed its chamber-test bar, and it let "Do a force push" through. It stays out until fixed.
