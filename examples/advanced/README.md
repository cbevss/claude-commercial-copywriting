# Advanced: a 30 second app commercial with takes and variants

Demonstrates a claims register with a survey figure and a free trial, a synthetic scratch read measured against the windows, a rewrite that comes from that measurement, and a variant matrix. Tallybird is a fictional bookkeeping app; the survey and terms are invented.

## Script (`spot.json`)

| Window | Voice |
|---|---|
| 0.5 to 4.0 | It's Sunday night, and there's the shoebox. |
| 4.5 to 8.0 | Receipts, invoices, that one from March. |
| 8.8 to 13.4 | Tallybird reads a photo of each receipt and files it. |
| 13.8 to 18.6 | In our survey, sole traders got back two hours a week. |
| 19.2 to 23.4 | So Sunday night can be Sunday night again. |
| 24.0 to 29.2 | Tallybird: try it free for thirty days, then nine pounds a month. |

Supers, roles and register are in the file.

## Commands

```bash
python scripts/vo_timing.py check examples/advanced/spot.json
python scripts/super_check.py check examples/advanced/spot.json
python scripts/claims_check.py examples/advanced/spot.json --today 2026-12-22
python scripts/timing_sheet.py examples/advanced/spot.json --out out/sheet.png
powershell -NoProfile -ExecutionPolicy Bypass -File scripts/scratch_vo.ps1 -Spot examples/advanced/spot.json -Out out/vo -Voice "Microsoft Hazel Desktop"
python scripts/vo_timing.py takes examples/advanced/spot.json out/vo
python scripts/copy_matrix.py examples/advanced/matrix.json --today 2026-12-22 --baseline 0.012 --lift 0.2 --out out/variants
```

## Expected result

Timing: 54 words, about 20 s of speech in 30 s, no failures. Supers: no errors, one warning (`h3` shows different words from those heard in `vo5`, because the legal hold keeps it on screen into the next line; the editor decides whether to cut the hold elsewhere or accept it). Claims: no errors.

Takes, measured on the synthetic voice:

```text
vo1     window  3.50  speech  2.70  pauses  0.22  OK
vo2     window  3.50  speech  3.30  pauses  0.60  OK
vo3     window  4.60  speech  3.41  pauses  0.00  OK
vo4     window  4.80  speech  3.76  pauses  0.23  OK
vo5     window  4.20  speech  2.77  pauses  0.00  OK
vo6     window  5.20  speech  4.66  pauses  0.58  OK
```

The first version of the script did not pass this step. "Receipts. Invoices. That one from March." ran 4.71 s with 1.91 s of pauses, and "Tallybird. Try it free..." ran 5.37 s. The estimator had passed both, because it allows only 0.3 s per sentence break. Changing the punctuation, not the words, brought them to 3.30 s and 4.66 s. Another voice will pause differently.

Matrix: three variants pass; `v03_product_trial` exits 1 because its long hook needs about 206 words per minute. It is left in to show the failure. The command prints 47,351 viewers per variant (189,404 in total) for a 20% relative lift on a 1.2% baseline with three comparisons.

![30 second timing sheet](../../assets/previews/tallybird-30s-timing.png)

Status: Tested (Python 3.13, Pillow, Windows PowerShell 5.1, Windows 11). No human voice was recorded.
