# Advanced techniques

## Calibrate the voice, then write

A preset is a guess about a person. Ask for a 20 to 30 second read of neutral copy in the intended style, then:

```bash
python scripts/vo_timing.py calibrate sample.wav --text "exactly what was read"
```

Put the returned `pace` object into the spot file. The rates are measured over voiced time; `sentence_pause_s` is the average pause the reader left, so the estimator reproduces their phrasing. A one-line sample is noisy: in the synthetic test here, six short lines from one voice measured from 128 to 187 wpm. Use a paragraph.

The silence detector is relative to the loudest 10 ms (default -35 dB). Raise `--threshold-db` towards -25 for a noisy take. It cannot separate speech from music.

## Punctuate for runtime

Full stop, dash, ellipsis and line break all buy silence. When a take overruns by a little, try commas before cutting words; when a line feels rushed, try the opposite. Verify with a take: the estimator adds nothing for commas and 0.3 s per sentence break, and the synthetic voice used here paused longer than that after full stops.

## Land words on picture and music

Work backwards from the hit. If "cold" must land on a cut at 9.2 s, time the words before it (`estimate` on the fragment) and start the line at `9.2 - that`. For beat-synchronous work take the beat times from `audio-beat-analysis` if installed.

## Design tests that can answer

- **One factor at a time** (`"mode": "ofat"`) attributes a difference to a change. Full factorial multiplies the audience needed.
- **Size before launch.** Per variant, two-sided, pooled normal approximation:

```
n = 2 p(1-p) (z_alpha/2 + z_power)^2 / (p2 - p1)^2,  p = (p1 + p2) / 2
```

With a 1.2% baseline, a 20% relative lift, alpha 0.05 and power 0.8 this gives 35,500 per variant; three comparisons with a Bonferroni correction raise it to 47,351. statsmodels' `samplesize_proportions_2indep_onetail` returns 35,498 for the single comparison, using a slightly different variance.

- Fix the metric and the duration before looking. Stopping when a result looks good inflates false positives.
- Variants must each be true. A hook variant that adds a claim needs its own register entry.

## Sound-off proof

Mute the cut and read only the supers in order. If the proposition, proof and action do not survive, the supers are decoration. Test with someone who has not read the script.

## Script deliverable

Two columns (picture, sound), with time in and out per row, supers in quotation marks with frame-accurate times, the claims register attached, and the version number and date in the header.
