# Quality control

## Timing

- [ ] `vo_timing.py check` exits 0; no unexplained `TIGHT`.
- [ ] Every take measured with `takes` is inside its window.
- [ ] No speech in the first 0.3 s; nothing clipped at the end (house rules).

## Supers

- [ ] `super_check.py check` exits 0 with the right profile.
- [ ] Text in the picture that is on screen with a legal super is listed in the spot file.
- [ ] Legal x-height at least 30 lines of 1080 (26 on a block), measured on the rendered frame.
- [ ] Contrast checked on the actual frames; no light-on-light; fades excluded from hold.
- [ ] Times fall on frames; text inside the title-safe area of each placement.
- [ ] Watched once at full speed on a phone by someone who did not write it.

## Claims

- [ ] `claims_check.py` exits 0 for every market.
- [ ] Every evidence reference has been opened by the signer; dates valid for the whole flight.
- [ ] Implied claims from pictures and sound reviewed by a person.
- [ ] Qualifiers do not contradict, and appear with the claim.
- [ ] Testimonials are real, permitted and disclosed; dramatisations labelled where needed.

## Copy

- [ ] One proposition, one CTA.
- [ ] Passes the swap test.
- [ ] Sound-off read-through makes sense.
- [ ] Brand name pronounced as the brand says it; pronunciation note for the artist.
- [ ] Tagline and product names checked for trade mark conflicts by the responsible person.

## Handover

- [ ] Script table, supers list, register, timing sheet, version and date.
- [ ] Stated: automated checks are not legal clearance.
