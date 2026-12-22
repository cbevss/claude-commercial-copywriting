# Fundamentals

## Contents

- Two clocks
- Voice-over timing model
- On-screen text
- Frames
- The spot file

## Two clocks

A viewer hears at the voice's pace and reads at their own. The voice has a window set by the picture; the text has a minimum hold set by the reader. Plan both separately and then check where they collide.

## Voice-over timing model

```
estimate = max(words x 60 / wpm, syllables / syllables_per_second) + pauses
```

- **words**: spoken words after expansion. Figures, currency, percentages, years, units and web addresses are written out; hyphenated parts count separately.
- **syllables**: vowel-group rules with exceptions, or CMUdict with `--cmudict`. Initialisms are spelled (`W` is three syllables, other letters one).
- **syllables_per_second**: `wpm x 1.5 / 60` for a preset. The 1.5 syllables per word is an assumption chosen so that long words are not under-timed; the worked scripts here average about 1.3. A calibrated voice supplies its own figure.
- **pauses**: tags such as `[0.5]` plus 0.3 s between sentences inside a line (house values). Commas add nothing, which is optimistic for lists.

Taking the larger of the two terms is deliberate: a line of long words is limited by syllables, a line of short words by words.

### Reference rates

| Figure | Context | Note |
|---|---|---|
| 160, 180, 200 wpm | Rates tested for audio commercials (Rodero); 180 did best | The source summarises one study; treat as a starting point |
| 196 wpm | Mean for English telephone conversation (Yuan, Liberman and Cieri) | Conversation, not a read; silences included. The same paper gives 236 wpm with silences removed |
| 160 to 180 wpm | BBC recommended subtitle speed | A reading rate, not a speaking rate |
| 6.19 syllables/s | English read aloud, silences over 150 ms removed (Pellegrino et al.) | Articulation rate: far above a paced advert read including its phrasing |

Words per minute in these sources are not all measured the same way (with or without silences), so do not compare them to the second decimal.

### Fill

`fill = estimate / window`. Over 100% fails. Over 95% is `TIGHT`: a normal second take may not fit. Under 55% is `LOOSE`: fine if the silence is intended (music, a demonstration), worth a look if not.

## On-screen text

### BCAP (UK television, legal supers)

| Words counted | Hold at full opacity |
|---|---|
| 1 to 9 | 0.2 x words + 2 s |
| 10 or more | 0.2 x words + 3 s |
| More than two full lines | 0.25 s per word, plus recognition, and larger text |
| Particularly significant qualification | Recognition at least 2 s longer |

Counting: all text on screen at the same time, including headline text in the picture; brand names, logos and incidental pack text excluded; numbers counted as spoken, usually without "hundred", "thousand" or "and"; an email or web address is one word; `£`, `%` and `+` are not words. The counter reads long numbers in full ("one, two, fifty, five" for 1,255), which can ask for slightly longer than BCAP's short reading. `super_check.py` excludes supers with role `brand` and counts the other supers that overlap. It cannot see text baked into the picture: add it to the spot file. If two headlines follow one another over a single legal super, both are added, which is stricter than BCAP's "at any one point in time" wording because the viewer still has to read both.

Height: x-height (flat letters such as `x`, without ascenders or descenders) preferably at least 30 lines of a 1080 picture, or 26 on a single-colour opaque block. BCAP defines this for landscape television. For portrait and square frames the checker measures against the shorter side when `frame_width` is given, which is a house reading.

The guidance covers Ofcom-licensed TV, not online video. Using it online is a conservative choice, not a requirement.

### Subtitle conventions (not advert rules)

| Source | Rule |
|---|---|
| Netflix English | 20 characters/s adults, 17 children; 42 characters per line; 2 lines; at least 5/6 s; gaps of 2 frames minimum |
| BBC | About 0.3 s per word (160 to 180 wpm); 37 characters per line for broadcast teletext |

The `netflix` profile does not implement shot-change snapping or the 3 to 11 frame gap closing rule.

### House rule (this skill, headlines and CTAs)

`max(1.0, 0.5 + 0.3 x words)` seconds, 32 characters per line, 2 lines; a CTA at least 2 s. It is an editorial starting point for short cards, not a standard or research result.

## Frames

A super's `in` and `out` should be multiples of `1/fps`. At 25 fps that is 0.04 s; at 24 fps about 0.0417 s; at 29.97 fps write `"fps": "30000/1001"` in the spot file. Text or voice may run up to one frame past `duration_s`, because a "30 second" spot at that rate is not exactly 30 s. The checker warns about times between frames.

## The spot file

```json
{
  "title": "...", "duration_s": 15, "fps": 25, "markets": ["uk"],
  "pace": "measured", "super_profile": "bcap", "frame_width": 1920, "frame_height": 1080,
  "vo":     [{"id": "vo1", "start": 0.6, "end": 3.2, "text": "...", "spoken": "optional", "pace": "optional"}],
  "supers": [{"id": "legal1", "in": 7.4, "out": 11.4, "role": "legal", "text": "...",
              "x_height_px": 32, "on_block": false, "significant": false, "fade_in": 0, "fade_out": 0}],
  "claims": [{"id": "C1", "type": "quantified", "phrases": ["..."], "evidence": [{"ref": "...", "date": "2026-09-14"}],
              "approved_by": "...", "expires": "2027-09-14", "qualifier": "legal1", "qualifier_in_audio": false}]
}
```

- `pace`: preset name, a number of words per minute, or a calibration `{"wpm": 172, "syl_per_s": 3.9, "sentence_pause_s": 0.45}`.
- `role`: `legal` uses the chosen profile; `headline` and `cta` use the house rule; `brand` has no hold.
- Text height: `x_height_px`, or `font` (path) plus `font_size_px`.
- Line breaks in supers are `\n`.
