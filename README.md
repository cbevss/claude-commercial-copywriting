<p align="center">
  <img src="assets/banner.svg" alt="Commercial Copywriting: Advertising copy timed to the frame and honest about the product" width="100%">
</p>

# Commercial Copywriting

> With this skill installed, Claude writes video advert copy that is timed against the picture, held long enough to read, and tied to evidence for every claim it makes.

[![Validate](https://github.com/cbevss/claude-commercial-copywriting/actions/workflows/validate.yml/badge.svg)](https://github.com/cbevss/claude-commercial-copywriting/actions/workflows/validate.yml)
[![Release](https://img.shields.io/github/v/release/cbevss/claude-commercial-copywriting?sort=semver)](https://github.com/cbevss/claude-commercial-copywriting/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Agent Skills](https://img.shields.io/badge/Agent%20Skills-compatible-informational)](https://agentskills.io)
[![Claude Code](https://img.shields.io/badge/Claude%20Code-skill-8A63D2)](https://code.claude.com/docs/en/skills)

A script can read well and still fail: the voice runs past the cut, the legal line vanishes before anyone finishes it, or a "fastest" has no test behind it. This skill gives Claude a way of working that measures each of these, with small Python tools that read one spot file.

One spot file describes the voice-over windows, the on-screen text with its times, and the claims register. The same file is checked for timing, readability and unsupported claims, drawn as a timeline and expanded into test variants.

![Timing sheet of the 30 second example](assets/previews/tallybird-30s-timing.png)

*The 30 second worked example (fictional app), drawn by `scripts/timing_sheet.py` with Python 3.13 and Pillow 13.0.0.*

## What it does

- Writes value propositions, voice-over, supers, taglines, calls to action and tone-of-voice rules.
- Times voice-over from the spoken form of the text ("£49.99" is five words), measures recorded takes against their windows, and calibrates the estimate to a particular voice.
- Checks supers against the BCAP hold and text-height guidance for UK television, or against Netflix, BBC or a short-card house rule.
- Flags claim wording that has no register entry, expired evidence, qualifiers that are off screen at the moment of the claim, and green claims barred in the EU.
- Builds variant matrices, runs every check on each variant and states the audience needed to detect a given lift.

## Use cases

- Fitting a client's long paragraph into a 15 second spot without speeding up the voice.
- Checking a legal line before the ad goes to clearance.
- Preparing three hooks and two calls to action for a paid social test.
- Auditing an inherited script for claims nobody can prove.
- Cutting a 30 second master to 15 and 6 seconds.

## Install

Requires [Claude Code](https://code.claude.com/docs/en/setup). The commands use the [`skills` CLI](https://github.com/vercel-labs/skills), which needs Node.js 22.20 or newer.

Every project on this machine:

```bash
npx skills add cbevss/claude-commercial-copywriting --agent claude-code --global --yes
```

One project (run in the project root):

```bash
npx skills add cbevss/claude-commercial-copywriting --agent claude-code --yes
```

Without Node.js, clone the repository into your skills folder under the skill's name:

```bash
git clone https://github.com/cbevss/claude-commercial-copywriting.git ~/.claude/skills/commercial-copywriting
```

On Windows PowerShell use `git clone https://github.com/cbevss/claude-commercial-copywriting.git "$HOME\.claude\skills\commercial-copywriting"`. For a single project, clone into `.claude/skills/commercial-copywriting` inside it.

Start a new Claude Code session, or run `/reload-skills`, then type `/commercial-copywriting`.

To update: `npx skills update commercial-copywriting --global`. To remove: `npx skills remove commercial-copywriting --global --agent claude-code`.

To install the whole collection, see [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Use

Claude loads the skill when a request is about advert words, timing or claims, or you can call it with `/commercial-copywriting` followed by the task.

```text
Write a 15 second voice-over and supers for our insulated flask. The only proof we have is a 24 hour cold retention test.
This script runs 34 seconds and the slot is 30. Cut it without speeding up the read.
Is our legal super on screen long enough for UK broadcast? Here are the times and text.
Give me ten taglines that a competitor could not use, and say which you would drop.
Check this script for claims we would need to substantiate in the UK and the EU.
Build a test matrix with three hooks and two CTAs and tell me how many viewers we need.
Here is a recording of our voice artist. Retime the script to her pace.
```

## Example output

The first draft of the 15 second example, checked with `super_check.py`:

```text
profile bcap
id        role     rule        on screen words visible  needs   cps
h1        headline house     0.40-3.20       2    2.80   1.10   1.8
h2        headline house     3.60-6.80       3    3.20   1.40   1.6
claim     headline house     7.40-11.40      5    4.00   2.00   4.5
legal1    legal    bcap      7.40-11.40     13    4.00   5.60   8.5
brand     brand    house    11.60-15.00      1    3.40   0.00   2.1
cta       cta      house    11.80-15.00      3    3.20   2.00   5.0
ERROR legal1: needs 5.60 s at full opacity, has 4.00 s (bcap, 13 words counted)
```

![The failing draft drawn as a timeline](assets/previews/quillet-15s-draft-fails.png)

*Produced by `scripts/timing_sheet.py` from `examples/intermediate/draft.json` (Python 3.13, Pillow 13.0.0).*

![Layout proof of the end card](assets/previews/tallybird-frame-25s.png)

*End card of the 30 second example at 25 s: a layout proof on a flat ground, not a finished composite. Produced by `scripts/timing_sheet.py --frame-at 25`.*

The fix and the final script are in [examples/intermediate](examples/intermediate/README.md). The 30 second example, with a synthetic take that exposed two overruns the estimator had passed, is in [examples/advanced](examples/advanced/README.md).

## Compatibility

| Item | Status |
|---|---|
| Scripts on Windows 11, Python 3.13 | Tested |
| Scripts on Linux | Documented, not tested (CI runs the tests on Ubuntu) |
| Scripts on macOS | Conceptual |
| `scratch_vo.ps1`, Windows PowerShell 5.1 | Tested |
| Take measurement and calibration | Tested on synthesised audio, not on a human voice |
| Legal rules summarised in `references/` | Documented, not tested with a clearance body |

Details in [references/compatibility.md](references/compatibility.md).

## Requirements

To use the guidance: Claude Code.

To run the scripts: Python 3.10 or newer. Pillow 10.1 or newer for timing sheets, layout proofs and font measurement. `cmudict` if you want dictionary syllable counts (`--cmudict`). Windows PowerShell 5.1 and an installed voice for `scratch_vo.ps1`.

## Repository structure

```text
SKILL.md                 the manual Claude loads
references/              timing model, craft, claims, workflows, testing, QC, sources
scripts/copylib.py       spoken forms, syllables, timing, spot file
scripts/vo_timing.py     voice-over estimates, takes, calibration
scripts/super_check.py   hold, speed, height and overlap checks
scripts/claims_check.py  claim wording against the register
scripts/copy_matrix.py   variants and sample size
scripts/timing_sheet.py  timeline and layout PNGs
scripts/scratch_vo.ps1   synthetic scratch voice (Windows)
scripts/validate.py      repository structure check
examples/                6, 15 and 30 second worked spots
templates/               spot and matrix files, brief, claims sign-off
tests/                   pytest suite
assets/                  banner and previews
```

## Testing and validation

```bash
python -m pip install -r tests/requirements.txt
python scripts/validate.py
python -m pytest tests -q
```

The tests check expansion of figures, prices, dates, units and addresses, syllable cases, the BCAP duration table, word counting, take measurement on generated tones, claim rules, sample-size figures, the documented result of every example, command exit codes and image output. CI runs the validator and the tests on Ubuntu, where the PowerShell test is skipped.

Local run on Windows 11, Python 3.13.14, pytest 9.2.0: 73 passed, 0 failed, 0 skipped.

Separately, the syllable counter was compared with CMUdict 1.1.3 (90.8% of 117,493 alphabetic entries matched a listed pronunciation) and the sample-size function with statsmodels 0.15.0 (35,500 against 35,498 for the same case).

Not tested: a human voice, Linux or macOS by hand, Python versions other than 3.13, and any clearance submission.

## Troubleshooting

- The take is much longer than the estimate: full stops make the voice pause longer than the 0.3 s allowed. Calibrate, or punctuate differently.
- A BCAP hold looks too long: other text on screen at the same time is counted.
- A claim is reported as unregistered: add the exact wording used to the entry's `phrases`.
- `cannot read take.wav`: convert to 16-bit PCM with FFmpeg.

More in [references/troubleshooting.md](references/troubleshooting.md).

## FAQ

**Does a clean claims check mean the ad is legal?** No. It means each flagged word has a register entry with evidence recorded. It cannot read evidence or see implied claims.

**Is the BCAP rule required for online video?** The guidance covers Ofcom-licensed television. The CAP Code still requires online qualifications to be clear; using the BCAP figure there is a cautious choice.

**Can it time other languages?** Calibration and take measurement work on any audio. Word and syllable estimates are English only.

**Why does a preset pace differ from my voice artist?** Because it is a preset. Calibrate from a paragraph of their read.

## Known limitations

- Estimates ignore commas, emphasis and performance.
- Claim detection is English pattern matching and will miss some claims and flag some innocent words.
- Text baked into the picture is not seen unless listed in the spot file.
- The Netflix profile omits shot-change timing rules.
- The layout proof does not test contrast or safe areas.

## Related skills

- [kinetic-typography](https://github.com/cbevss/claude-kinetic-typography): animating the words.
- [social-media-advertising](https://github.com/cbevss/claude-social-media-advertising): platform policies, specifications and safe zones.
- [visual-storytelling](https://github.com/cbevss/claude-visual-storytelling): story structure and reading without words.
- [premium-product-commercials](https://github.com/cbevss/claude-premium-product-commercials): beat sheets and shot grammar.
- [brand-identity-consistency](https://github.com/cbevss/claude-brand-identity-consistency): brand tokens and campaign consistency.

The whole collection: [Cinematic Production Director](https://github.com/cbevss/claude-cinematic-production-director).

## Contributing

Corrections with a primary source are especially welcome; see [CONTRIBUTING.md](CONTRIBUTING.md).

If this skill saves you time, a star helps other people find it.

## License

[MIT](LICENSE). No third-party media or fonts are bundled. The regulatory and research sources are linked, not reproduced.
