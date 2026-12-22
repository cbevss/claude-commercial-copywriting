# Claims and substantiation

This is production guidance, not legal advice. Have a qualified person clear regulated categories (health, finance, gambling, alcohol, children, environmental) and anything comparative.

## Contents

- The test
- Claim types and what each needs
- Qualifications
- United Kingdom
- United States
- European Union
- The register
- What the checker cannot do

## The test

Ask what an ordinary viewer takes from the whole ad: words, pictures, music, edit. The FTC looks at the net impression of the entire advertisement, and requires a reasonable basis for objective claims, express and implied, before they run; where the ad says "tests prove", it needs at least that level of support. The CAP Code requires documentary evidence for claims consumers are likely to regard as objective (rule 3.7); the BCAP Code has the equivalent (rule 3.9).

Obvious puffery ("a brighter morning") is treated differently from a measurable statement. If someone could check it, treat it as a claim. The ASA treats unqualified superlatives as comparisons with all competing products.

## Claim types and what each needs

| Type | Example | Hold before writing |
|---|---|---|
| Quantified performance | "cold for 24 hours" | A test of the product sold, its conditions and date |
| Comparative | "quieter than a kettle" | Like-for-like test; same need; a verifiable, representative feature (CAP 3.33, 3.34) |
| Superlative or unique | "the only one that..." | A market survey with a date; re-check before each flight |
| Average or typical saving | "two hours a week" | Method, sample, statistic (median, not best case) |
| "Up to" or "from" | "save up to 40%" | Evidence that a meaningful share of buyers or lines gets that figure; CAP 3.22. There is no fixed safe percentage |
| Free | "free trial" | No charge beyond unavoidable response or delivery costs; commitment stated (CAP 3.23, 3.24); "free trial" is not money-back (3.26) |
| Testimonial or rating | "I saved..." , stars | A real person's honest experience, connection disclosed |
| Environmental | "recyclable" | Specific, stated scope; life-cycle basis |
| Health | "relieves..." | Regulated evidence standard; specialist clearance |
| New | "new" | A date you track, so the word comes off |

## Qualifications

A qualification may clarify; it must not contradict the claim (CAP 3.9) and must be presented clearly (CAP 3.10, BCAP 3.11). Significant limitations may not be omitted (BCAP 3.10). Order of preference:

1. Rewrite the claim so no qualification is needed.
2. Put the condition in the same sentence.
3. Speak it.
4. Super it, beside the claim, held by the rule in `fundamentals.md`.

## United Kingdom

- Broadcast: BCAP Code section 3; TV ads are pre-cleared by Clearcast. Non-broadcast, including online video: CAP Code section 3.
- The ASA reads misleadingness in line with the unfair commercial practices provisions of the Digital Markets, Competition and Consumers Act 2024.
- Supers: see BCAP's guidance on superimposed text.

## United States

- Substantiation: the FTC Policy Statement Regarding Advertising Substantiation. Deception: a representation or omission likely to mislead a reasonable consumer, and material.
- Disclosures online: place them as close as possible to the triggering claim, make them noticeable on every device, use audio disclosures for audio claims, and keep visual ones up long enough to read (.com Disclosures).
- Endorsements (16 CFR Part 255): "clear and conspicuous" means difficult to miss and easily understandable; a claim made visually and audibly should be disclosed both ways (255.0(f)).
- "Free" (16 CFR 251.1): conditions stated clearly at the outset; an asterisked footnote is not enough.
- Fake reviews and testimonials: a rule in force since 21 October 2024 bans them, including undisclosed insider testimonials. An invented "customer" quote is not a creative device.
- With `--market us` the checker makes a spoken "free" or testimonial claim that is qualified only on screen an error, and warns when an on-screen "free" relies on a footnote symbol.

## European Union

Directive (EU) 2024/825 applies from 27 September 2026 and adds to the list of always-unfair practices, among others:

- a generic environmental claim ("eco-friendly", "green", "ecological", "climate friendly", "energy efficient", "biodegradable", "biobased" and similar) without recognised excellent environmental performance relevant to the claim; a specification stated clearly in the same spot makes it not generic;
- claiming a neutral, reduced or positive greenhouse gas impact for a product on the basis of offsetting;
- sustainability labels not based on a certification scheme or established by public authorities.

Claims about future environmental performance need a detailed, verifiable, independently checked plan. Check the national transposition in each market.

## The register

One entry per claim in the spot file: `phrases` (the exact words as used, in VO and supers), `type`, `evidence` (each with `ref` and `date`), `approved_by`, `expires`, `qualifier` (super id), `qualifier_in_audio`, `conditions: "none"` for a free or saving claim that truly has none, and `eu_environmental_basis` where an EU green claim has one. `type: "puffery"` is accepted only for superlative, uniqueness or novelty wording, and produces a warning.

## What the checker cannot do

It matches patterns, in figures and in written-out numbers ("24 hours", "twenty-four hours", "nine pounds"). Text in `legal` supers is treated as qualification and not scanned, so read those lines yourself. It does not see comparatives without "than" ("cleaner, faster"), implied claims (a stopwatch beside a competitor's shape), claims in pictures, wording outside its lists, other languages, or whether the evidence is good. A clean run means every flagged word has paperwork, nothing more.
