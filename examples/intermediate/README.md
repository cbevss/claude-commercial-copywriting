# Intermediate: a 15 second product spot

Demonstrates a claim with a qualifier under the BCAP hold rule, including a first draft that fails. Quillet is a fictional insulated flask and its test report is invented for the example.

## Script (final, `spot.json`)

| Time | Voice | On screen |
|---|---|---|
| 0.4 to 3.2 | Ice at breakfast. | 07:00 |
| 3.6 to 7.0 | Still cold on the last train home. | 23:00 |
| 7.2 to 11.4 | Lid on, Quillet keeps drinks cold for 24 hours. | Cold 24 hours* / *Lab test, 22 °C. |
| 11.6 to 15.0 | Quillet. Fill it once. | Quillet / Choose your size |

## Commands

```bash
python scripts/super_check.py check examples/intermediate/draft.json
python scripts/vo_timing.py check examples/intermediate/spot.json
python scripts/super_check.py check examples/intermediate/spot.json
python scripts/claims_check.py examples/intermediate/spot.json --today 2026-12-22
```

## Expected result

The draft exits 1:

```text
ERROR legal1: needs 5.60 s at full opacity, has 4.00 s (bcap, 13 words counted)
```

The draft's legal line is 8 words, but the 5-word headline on screen with it counts too. The fix shortens both ("Cold 24 hours*", "*Lab test, 22 °C.", 9 words counted, 3.80 s needed, 4.00 s available) and moves the lid condition into the voice. The final file passes timing and supers, and the claims check passes with one warning, on purpose: the lid condition is spoken but the test temperature is only on screen, so a person has to decide whether that is enough.

![First draft timing sheet with the legal super in red](../../assets/previews/quillet-15s-draft-fails.png)

Status: Tested (Python 3.13, Pillow, Windows 11). The BCAP reading has not been checked with a clearance body.
