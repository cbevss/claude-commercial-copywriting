# Compatibility

| Item | Status | Detail |
|---|---|---|
| Python scripts on Windows 11 | Tested | Python 3.13 |
| Python scripts on Linux | Documented, not tested | Standard library and `pathlib` only; CI runs the tests on Ubuntu |
| Python scripts on macOS | Conceptual | Nothing platform-specific apart from the PowerShell script |
| Python 3.10 to 3.12 | Documented, not tested | Syntax used is available from 3.10 |
| `timing_sheet.py` with Pillow | Tested | Pillow from the build environment; `load_default(size=)` needs 10.1 or newer |
| `--cmudict` | Tested | cmudict 1.1.3 |
| Sample-size cross-check | Tested | statsmodels 0.15.0 (not a dependency) |
| `scratch_vo.ps1` | Tested | Windows PowerShell 5.1, Microsoft Hazel Desktop (en-GB) |
| `calibrate` and `takes` | Tested | On synthesised PCM WAV; not on a human voice |
| Syllable heuristic | Tested | Matched a CMUdict pronunciation for 90.8% of 117,493 alphabetic entries, and all 80 dictionary words in the example voice-overs |
| BCAP, CAP, FTC and EU rules | Documented, not tested | Read from the sources on the date in `sources.md`; not tried with a clearance body |
| Number expansion in languages other than English | Conceptual | Not implemented |
