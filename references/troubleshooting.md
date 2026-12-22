# Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Estimate far shorter than the take | Slow voice, long pauses, list read with full stops | `calibrate` from a longer sample; add `[0.4]` tags; punctuate |
| Word count differs from the editor's | Figures and addresses are expanded to spoken words | Check `estimate "..."`, field `spoken_form` |
| A product code or unit is read wrongly | Expansion rules are English and limited | Set the line's `spoken` field |
| `cannot read take.wav` | Float or compressed WAV | `ffmpeg -i take.wav -c:a pcm_s16le fixed.wav` |
| Pauses show 0 on a take with gaps | Noise floor above the threshold | `--threshold-db -25` |
| BCAP hold much longer than expected | Concurrent headline words counted | Remove or shorten the other text, or lengthen both |
| `text height not declared` | No `x_height_px` or `font` and `font_size_px` | Add them |
| Idiom flagged as a figure ("half the time", "in two minutes") | Written-out numbers are matched on purpose | Decide whether it can be checked; register it or rephrase |
| Claim reported as not registered although it is | The phrase does not overlap the flagged word, or differs ("24 hrs") | Add each wording to `phrases` |
| False positive ("first" as an ordinal) | Pattern matching | Rephrase, or register it with an explanation |
| `?` boxes for currency signs in the PNG | No font with the glyph installed | Pass `--font path/to/font.ttf` |
| `scratch_vo.ps1` cannot select a voice | Name differs per machine | Omit `-Voice`, or list voices with `GetInstalledVoices()` |
| `--cmudict` fails | Package missing | `python -m pip install cmudict` |
| `scratch_vo.ps1` reports access denied on a WAV | Another program (player, editor, scanner) holds the file | Close it and run again, or write to a new folder |
