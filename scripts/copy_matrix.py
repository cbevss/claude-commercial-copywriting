#!/usr/bin/env python3
"""Build testable copy variants from a template spot, check each, and size the test.

  copy_matrix.py matrix.json [--out out/variants] [--baseline 0.012 --lift 0.2]

matrix.json holds "spot" (a template spot file, relative to the matrix file, whose
text uses {factor} placeholders), "factors", optional "exclude" and "mode"
("ofat": change one factor at a time from the first value of each; "full": every
combination). A factor value is {"id": "...", "text": "..."} or, to fill several
placeholders together, {"id": "...", "fields": {"name": "text"}}.
Exit status: 0 every variant passes, 1 some variant fails a check, 2 bad input.
"""
from __future__ import annotations

import argparse
import copy
import csv
import datetime as dt
import itertools
import json
import math
import sys
from pathlib import Path
from statistics import NormalDist

sys.path.insert(0, str(Path(__file__).resolve().parent))
import claims_check  # noqa: E402
import copylib  # noqa: E402
import super_check  # noqa: E402
import vo_timing  # noqa: E402


def sample_size(baseline: float, lift: float, alpha: float = 0.05, power: float = 0.8,
                comparisons: int = 1) -> int:
    """Viewers per arm for a two-sided two-proportion z-test, pooled-variance normal
    approximation. `lift` is relative (0.2 means baseline x 1.2). `comparisons` applies
    a Bonferroni correction to alpha."""
    other = baseline * (1 + lift)
    if not (0 < baseline < 1 and 0 < other < 1) or lift == 0:
        raise ValueError("baseline and baseline*(1+lift) must be between 0 and 1, and lift non-zero")
    z = NormalDist().inv_cdf
    z_alpha = z(1 - alpha / max(1, comparisons) / 2)
    pooled = (baseline + other) / 2
    return math.ceil(2 * pooled * (1 - pooled) * (z_alpha + z(power)) ** 2 / (other - baseline) ** 2)


def combinations(factors: dict, mode: str, exclude: list[dict]) -> list[dict]:
    names = list(factors)
    for name in names:
        ids = [v["id"] for v in factors[name]]
        if not ids or len(ids) != len(set(ids)):
            raise ValueError(f"factor {name!r} needs values with unique ids")
    control = {n: factors[n][0]["id"] for n in names}
    if mode == "full":
        picks = [dict(zip(names, values)) for values in
                 itertools.product(*[[v["id"] for v in factors[n]] for n in names])]
    elif mode == "ofat":
        picks = [control] + [{**control, n: v["id"]} for n in names for v in factors[n][1:]]
    else:
        raise ValueError('mode must be "ofat" or "full"')
    return [p for p in picks if not any(all(p.get(k) == v for k, v in rule.items()) for rule in exclude)]


def fill(template: dict, fields: dict) -> dict:
    """Replace {name} placeholders in every VO, super and claim string."""
    def walk(value):
        if isinstance(value, str):
            for key, text in fields.items():
                value = value.replace("{" + key + "}", text)
            return value
        if isinstance(value, list):
            return [walk(v) for v in value]
        if isinstance(value, dict):
            return {k: walk(v) for k, v in value.items()}
        return value

    return walk(copy.deepcopy(template))


def build(matrix: dict, template: dict, today: dt.date) -> list[dict]:
    factors = matrix["factors"]
    variants = []
    for number, pick in enumerate(combinations(factors, matrix.get("mode", "ofat"), matrix.get("exclude", [])), 1):
        fields = {}
        for name, chosen in pick.items():
            value = next(v for v in factors[name] if v["id"] == chosen)
            fields.update(value.get("fields") or {name: value["text"]})
        spot = fill(template, fields)
        leftovers = [i["text"] for i in spot["vo"] + spot["supers"] if "{" in i["text"]]
        if leftovers:
            raise ValueError(f"unfilled placeholder in {leftovers[0]!r}")
        vo = vo_timing.check_spot(spot)
        sup = super_check.check_supers(spot)
        claims = claims_check.check_claims(spot, today)
        vid = f"v{number:02d}_" + "_".join(pick[n] for n in factors)
        variants.append({"id": vid, "control": number == 1, "factors": pick, "spot": spot,
                         "vo_ok": vo["ok"], "supers_ok": sup["ok"], "claims_ok": claims["ok"],
                         "vo_words": vo["total_words"],
                         "problems": vo["problems"] + sup["errors"] + claims["errors"]})
    return variants


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("matrix")
    parser.add_argument("--out", help="write variants.csv and one spot file per variant here")
    parser.add_argument("--today", help="date for claim expiry, YYYY-MM-DD")
    parser.add_argument("--baseline", type=float, help="current rate, e.g. 0.012 for 1.2 percent")
    parser.add_argument("--lift", type=float, default=0.2, help="smallest relative lift worth detecting")
    parser.add_argument("--alpha", type=float, default=0.05)
    parser.add_argument("--power", type=float, default=0.8)
    args = parser.parse_args(argv)
    try:
        path = Path(args.matrix)
        matrix = json.loads(path.read_text(encoding="utf-8-sig"))
        template = copylib.load_spot(path.parent / matrix["spot"])
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        variants = build(matrix, template, today)
        per_arm = None
        if args.baseline is not None:
            per_arm = sample_size(args.baseline, args.lift, args.alpha, args.power, len(variants) - 1)
    except (ValueError, KeyError, OSError, StopIteration) as problem:
        print(f"error: {problem!r}", file=sys.stderr)
        return 2
    names = list(matrix["factors"])
    print(f"{'variant':<34}{'words':>6}  vo  supers claims")
    for v in variants:
        flags = "  ".join("ok  " if v[k] else "FAIL" for k in ("vo_ok", "supers_ok", "claims_ok"))
        print(f"{v['id']:<34}{v['vo_words']:>6}  {flags}")
    for v in variants:
        for problem in v["problems"]:
            print(f"PROBLEM {v['id']}: {problem}")
    if per_arm:
        print(f"{per_arm} viewers per variant, {per_arm * len(variants)} in total, to detect a "
              f"{args.lift:.0%} relative lift on {args.baseline:.2%} (alpha {args.alpha} split over "
              f"{len(variants) - 1} comparison(s), power {args.power})")
    if args.out:
        out = Path(args.out)
        out.mkdir(parents=True, exist_ok=True)
        with (out / "variants.csv").open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle, lineterminator="\n")
            writer.writerow(["variant", "control", *names, "vo_words", "passes"])
            for v in variants:
                writer.writerow([v["id"], int(v["control"]), *[v["factors"][n] for n in names], v["vo_words"],
                                 int(v["vo_ok"] and v["supers_ok"] and v["claims_ok"])])
        for v in variants:
            (out / f"{v['id']}.json").write_text(json.dumps(v["spot"], indent=2, ensure_ascii=False) + "\n",
                                                 encoding="utf-8")
    return 0 if all(not v["problems"] for v in variants) else 1


if __name__ == "__main__":
    sys.exit(main())
