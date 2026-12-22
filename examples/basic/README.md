# Basic: a 6 second bumper

Demonstrates the smallest complete spot file: one voice line, one super, one brand card, no claims. Fernwick is a fictional water filter jug.

Run from the repository root:

```bash
python scripts/vo_timing.py check examples/basic/spot.json
python scripts/super_check.py check examples/basic/spot.json
python scripts/claims_check.py examples/basic/spot.json
```

Expected result: all three exit 0. The voice line is 7 words, estimated at 2.92 s in a 3.20 s window (91%), so it passes with little spare. The super reads "Cold water, ready." and the voice starts with the brand name: they share their words, so the viewer is not asked to read one thing and hear another.

Status: Tested (Python 3.13, Windows 11).
