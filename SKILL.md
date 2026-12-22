---
name: commercial-copywriting
description: "Writes advert copy for video: voice-over timed to seconds, on-screen supers held long enough to read, taglines, value propositions, CTAs, claim substantiation and test variants. Use when a script overruns, legal text flashes by, a claim needs proof or copy needs variants. Not for animating type (kinetic-typography), platform ad specs (social-media-advertising) or story structure (visual-storytelling)."
license: MIT
compatibility: "Guidance needs nothing. Scripts need Python 3.10+; Pillow 10.1+ for the timing sheet and font measurement; cmudict optional; the scratch voice-over script needs Windows PowerShell 5.1."
metadata:
  author: cbevss
  version: "1.0.0"
  collection: cinematic-production-skills
  category: marketing-and-branding
---

# Commercial Copywriting

Write the words of a video advert so that they fit the clock, can be read, and are true. The core principle: copy is a timed, evidenced object, not a paragraph. Every spoken line has a window in seconds, every super has a minimum hold, and every factual statement has a named piece of evidence. Draft for the ear and the eye, then measure; do not judge timing by feel.

## Settle first

Read what already exists (brief, brand or tone guide, cut or animatic, legal notes, previous ads), then ask only what is still unknown and changes the writing:

1. Spot length(s), frame rate, and whether it plays with sound off.
2. Where it runs and which markets (UK broadcast, UK online, US, EU). This changes the legal rules.
3. The one thing the viewer should remember, for which audience.
4. What can be proved, and where the evidence is. Never invent a number, a test, a quotation or a review to make a line work.
5. Who voices it, and whether a sample read exists to calibrate timing.

If no evidence exists for a claim, write the line without the claim and say what proof would unlock it.

## Choose the approach

| Need | Use | Avoid |
|---|---|---|
| 6 s | One idea, at most one short VO sentence, brand on screen | A feature list; legal qualifiers (there is no time to read them) |
| 15 s | One proposition, one proof, one CTA; VO about 20 to 30 words | Two audiences or two offers |
| 30 s | Problem, turn, proof, CTA; VO about 50 to 65 words | Wall-to-wall speech; aim at or under about 75% of the runtime |
| Sound off | Supers carry the argument on their own | Supers that paraphrase the VO in different words |
| Sound on | VO carries it; supers name or prove | Asking the viewer to read one sentence while hearing another |
| Objective claim | Register entry with evidence, qualifier beside it | A superlative "for tone" |
| Test variants | Change one factor at a time from a control | Full factorial with a small audience |

For other lengths, budget at most 2 spoken words per second of runtime (75% of the spot at 160 words per minute): 40 words in 20 s, 120 in 60 s. This is house guidance, not a standard. Count spoken words, so a price can cost five of them.

Pick the super profile by placement: `bcap` for UK television, and as a cautious default for a qualifier anywhere else, since the US and EU sources used here set no number; `netflix` or `bbc` only for subtitles; `house` when there is no legal text.

## Workflow

1. **Proposition.** Write one sentence: for whom, what changes for them, why this product and no other. Exit: it contains no adjective that could describe any competitor (`references/copy-craft.md`).
2. **Claims register.** List each objective statement you expect to make, its evidence, expiry and qualifier. Exit: nothing in the draft lacks an entry (`references/claims-and-substantiation.md`).
3. **Spot file.** Copy `templates/spot.template.json`. Give each VO line a `start`/`end` window tied to the picture and each super an `in`/`out` on frame boundaries and a `role` (`headline`, `legal`, `cta`, `brand`). Give `fps` exactly (`"30000/1001"` is accepted) and add `frame_width` and `frame_height` for portrait. Exit: file loads.
4. **Write three routes,** then cut. Read each aloud against a timer.
5. **Time the voice.** `vo_timing.py check`. Exit: no line `OVER`, none above 95% fill unless the voice has been calibrated. Fix by cutting words before raising the pace.
6. **Check the supers.** `super_check.py check`. Exit: no errors; every warning answered.
7. **Check the claims.** `claims_check.py --market ...`. Exit: no errors; each warning has a written reason. Then read the script once yourself for claims it cannot see: implied by picture, or worded outside its patterns.
8. **Scratch and calibrate.** Record or synthesise takes, run `vo_timing.py takes`; calibrate the booked voice and put the result in `pace`. Exit: every take fits its window.
9. **Variants,** if testing: `copy_matrix.py`. Exit: every variant passes all three checks, and the audience is large enough for the sample size printed.
10. **Hand over** the script table, the supers list with frame times, the claims register and the timing sheet. State that the checks are not legal clearance.

## Rules and reasons

- **Time the spoken form, not the written one.** "£49.99" is five words aloud; "2026" is three. The tools expand figures; put unusual readings in a line's `spoken` field.
- **Punctuation is timing.** Full stops make a voice stop. In the measured example a three-sentence list ran 4.71 s; the same words with commas ran 3.30 s (synthetic voice).
- **Paces:** 130 deliberate (house), 160 measured, 180 standard, 200 brisk words per minute. Do not plan above 200: cut words.
- **Hold for legal text in UK TV (BCAP):** 0.2 s per word plus 2 s recognition up to 9 words, plus 3 s from 10 words; count all other text on screen at the same time; add at least 2 s for a particularly significant qualification; fades do not count.
- **Size for UK TV legal text:** x-height of at least 30 lines of a 1080 picture (26 on a solid block). Measure the x-height, not the font size: in Arial that is a 57 px font.
- **A qualifier may narrow a claim, never contradict it.** If the footnote changes what the headline means, rewrite the headline.
- **Put the condition where the claim is:** same moment, and spoken if the claim is spoken.
- **One proposition per spot.** Each extra idea takes seconds from the proof and the CTA.
- **Say the action in the CTA,** show it in type, and hold it at least 2 s (house rule).
- **Do not use a synthetic read to approve timing.** It tells you where to look; the booked voice decides.

## Failure, cause, fix

| Failure | Cause | Fix |
|---|---|---|
| VO overruns in the edit | Written word count, not spoken; pauses ignored | Run `vo_timing.py`; cut; calibrate |
| Legal super unreadable | Held for the claim's length; concurrent words not counted | Shorten the qualifier, drop other text, or hold longer |
| Ad queried or rejected for a claim | Superlative or number without held evidence | Register it with proof or remove it |
| Sound-off viewers miss the point | Argument lives only in VO | Put the proposition and CTA in supers |
| Tagline could belong to anyone | Written from the category, not the product | Apply the swap test in `references/copy-craft.md` |
| Variant test says nothing | Several factors changed at once, or too few viewers | One factor at a time; size the test first |

## Acceptance criteria

- `vo_timing.py check` and `super_check.py check` exit 0; `claims_check.py` exits 0 for every target market.
- Every take (scratch or final) is inside its window.
- Head: no speech in the first 0.3 s. Tail: end card with brand and CTA on screen for at least 2 s. (House rules.)
- One proposition, one CTA, stated in the handover in one sentence each.
- Full checklist in `references/quality-control.md`.

## Scripts

All read the spot file format. `vo_timing.py`, `super_check.py`, `claims_check.py` and `copy_matrix.py` exit 0 pass, 1 findings, 2 bad input.

```bash
python "${CLAUDE_SKILL_DIR}/scripts/vo_timing.py" check spot.json
python "${CLAUDE_SKILL_DIR}/scripts/vo_timing.py" estimate "Still cold on the last train home." --pace 160
python "${CLAUDE_SKILL_DIR}/scripts/vo_timing.py" takes spot.json takes_folder
python "${CLAUDE_SKILL_DIR}/scripts/vo_timing.py" calibrate take.wav --text "The words that were read."
python "${CLAUDE_SKILL_DIR}/scripts/super_check.py" check spot.json --profile bcap
python "${CLAUDE_SKILL_DIR}/scripts/super_check.py" hold "Terms apply. Ends 31 January." --profile bcap
python "${CLAUDE_SKILL_DIR}/scripts/super_check.py" size --font font.ttf --lines 30
python "${CLAUDE_SKILL_DIR}/scripts/claims_check.py" spot.json --market uk --market eu
python "${CLAUDE_SKILL_DIR}/scripts/copy_matrix.py" matrix.json --out out/variants --baseline 0.012 --lift 0.2
python "${CLAUDE_SKILL_DIR}/scripts/timing_sheet.py" spot.json --out sheet.png
powershell -NoProfile -ExecutionPolicy Bypass -File "${CLAUDE_SKILL_DIR}/scripts/scratch_vo.ps1" -Spot spot.json -Out out/vo
```

`scripts/copylib.py` holds the shared logic (spoken forms, syllables, timing, spot loading).

## Read when

| File | Open it when |
|---|---|
| `references/fundamentals.md` | You need the timing model, hold formulas or the spot file fields |
| `references/copy-craft.md` | Writing propositions, headlines, taglines, CTAs or a tone of voice |
| `references/claims-and-substantiation.md` | Anything is claimed, compared, priced, "free", green or endorsed |
| `references/workflows.md` | Running a 6, 15 or 30 s job, a cut-down, or a translation |
| `references/advanced-techniques.md` | Calibrating voices, testing variants, fitting VO to picture and music |
| `references/quality-control.md` | Before handover |
| `references/troubleshooting.md` | A tool or a script misbehaves |
| `references/compatibility.md` | Versions, platforms, what was tested |
| `references/sources.md` | A figure or rule needs its source |
| `examples/basic/README.md` | A 6 s bumper |
| `examples/intermediate/README.md` | A worked 15 s script, with a failing first draft and its fix |
| `examples/advanced/README.md` | A worked 30 s script with register, takes and variants |
| `templates/spot.template.json` | Starting a spot file |
| `templates/matrix.template.json` | Starting a variant test |
| `templates/copy-brief.md` | The brief is thin |
| `templates/claims-checklist.md` | Clearing claims with whoever signs off |

## Related skills

- `kinetic-typography`: animating the words. `social-media-advertising`: platform policies, specs and safe zones. `visual-storytelling`: story structure.
- `premium-product-commercials`: beat sheets and shot grammar. `brand-identity-consistency`: brand tokens and tone principles across a campaign.

If a neighbour is not installed, say where this skill's scope ends, give basic help, and carry on with the copy.
