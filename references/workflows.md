# Workflows

## Contents

- 15 second spot
- 20 second spot
- 30 second spot
- 6 second bumper
- Cut-downs
- Translation and localisation
- Writing to an existing cut

## 15 second spot

| Seconds | Job | Words |
|---|---|---|
| 0 to 3 | The moment or problem, in picture first | 0 to 7 |
| 3 to 7 | The turn: product enters | 6 to 9 |
| 7 to 11.5 | One proof, with its qualifier | 8 to 10 |
| 11.5 to 15 | End card: brand, CTA | 3 to 6 |

Decision points: if the proof needs a qualifier of more than about six words under BCAP rules, the 4 s proof beat is too short; simplify the claim or drop the headline over it. If the placement is skippable, move brand and proposition into the first 5 s (placement detail: `social-media-advertising`).

## 20 second spot

The 15 second shape with a longer proof beat: moment (0 to 4), product (4 to 8), proof and qualifier (8 to 14), end card with any offer terms (14 to 20). About 40 spoken words. Spend the extra 5 s on holding the qualifier or stating the price terms aloud, not on a second benefit. An offer such as "free for thirty days, then twelve hundred dollars" costs nine spoken words before the brand is named, so write the end card first and give the rest what is left.

## 30 second spot

Problem (0 to 8), product (8 to 14), proof (14 to 19), payoff (19 to 24), end card (24 to 30). Leave at least one stretch of 1 s or more without speech after the turn. Structure choices belong to `premium-product-commercials` and `visual-storytelling`.

## 6 second bumper

One picture, one line, one brand. Nothing that needs a footnote. Cut the VO if the super says it.

## Cut-downs

Do not speed up the long read. Choose which single claim survives, keep its qualifier with it, rewrite the line for the new window, and re-run all three checks: a super that passed at 30 s often fails at 15 s. BCAP asks for care that short versions still conform.

## Translation and localisation

1. Transcreate the proposition; do not translate word for word.
2. Retime from a take or calibration in that language. Syllable rates and the information carried per syllable differ (for read speech, about 5.2 syllables/s in Mandarin, 6.2 in English, 7.8 in Spanish and Japanese in Pellegrino et al.), so English timings do not transfer.
3. `vo_timing.py` expands numbers and counts syllables for English only. For other languages, use `calibrate` or `takes` on real audio and ignore the word estimate.
4. Recheck supers for line length and hold, and redo the claims review for the market.

## Writing to an existing cut

1. List the shot boundaries in seconds; windows start a few frames after a cut and end before the next idea arrives.
2. Mark moments the picture needs silent (a sound effect, a reveal, a music hit).
3. Write to the windows, run `check`, then adjust words, not pictures, first.
