#!/usr/bin/env python3
"""Find claim language in a spot and check each claim against its register entry.

  claims_check.py spot.json [--market uk --market eu] [--today 2026-01-31] [--json]

It finds wording that usually signals an objective claim. It cannot judge whether
evidence is adequate, and it cannot see claims implied by pictures or by wording
outside its patterns. Text in "legal" supers is treated as qualification and not scanned.
The eu market adds Directive (EU) 2024/825 rules, us adds free and testimonial rules. It is a pre-clearance aid, not legal review.
Exit status: 0 no errors, 1 unsupported or blocked claims, 2 bad input.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import copylib  # noqa: E402

_NW = (r"(?:one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|thirteen|fourteen|fifteen|sixteen|"
       r"seventeen|eighteen|nineteen|twenty|thirty|forty|fifty|sixty|seventy|eighty|ninety|hundred|thousand|"
       r"million|billion|dozen|half|quarter)")
# Voice-over is written in words, so "twenty-four hours" must be found as well as "24 hours".
NUM = rf"(?:\d[\d,.]*|{_NW}(?:[\s-]+(?:and\s+)?{_NW})*)"
UNIT = (r"(?:hours?|hrs?|days?|weeks?|months?|minutes?|mins?|seconds?|years?|miles?|km|kilometres?|metres?|acres?|"
        r"litres?|kg|kilos?|grams?|degrees|gb|gigabytes|mph|watts?|calories)")
TRIGGERS = {
    "superlative": r"\b(?:best|fastest|biggest|smallest|lightest|quietest|strongest|cheapest|longest|easiest|safest|greenest|cleanest|smartest|toughest|brightest|sharpest|thinnest|softest|freshest|most\s+\w+|lowest|highest|leading|number\s+one|no\.\s?1)\b|#1\b",
    "uniqueness": r"\b(?:only|(?<!your )(?<!my )(?<!our )first|unique|nothing else|no other|unrivalled|unmatched)\b",
    "comparative": r"\b(?:better|faster|cheaper|quieter|lighter|longer|stronger|easier|safer|greener|cleaner|smarter|tougher|brighter|sharper|thinner|softer|fresher|smaller|more|less|fewer)\b[^.!?]{0,30}?\bthan\b|\b\d+(?:\.\d+)?\s?(?:x|×|times)\s+\w+er\b|\b(?:twice|half)\s+(?:as|the)\b",
    "quantified": rf"\b{NUM}\s?(?:%|percent\b|per cent\b|x\b|×|times\b)|\b{NUM}\s+(?:out of|in)\s+{NUM}\b|"
                  rf"\b(?:thousands|millions) of\b|\b(?!one day\b){NUM}[\s-]?{UNIT}\b",
    "price": rf"[£$€]\s?\d|\b{NUM}\s+(?:pounds?|dollars?|euros?|pence|cents|quid)\b",
    "savings": r"\b(?:save|saves|saving|savings|half price|off|discount|was [£$€]\d)\b",
    "up_to": r"\b(?:up to|as much as|from only|starting at)\b",
    "free": r"\bfree\b(?!\s+(?:of|from)\b)|\bno (?:cost|charge|fees?)\b|\bat no extra\b",
    "guarantee": r"\b(?:guarantee[ds]?|guaranteed|promise[ds]?|risk[- ]free|money[- ]back|warranty|never|always|100%)",
    "proof": r"\b(?:proven|proves?|tested|clinically|scientifically|studies|research shows|experts?|doctors?|recommended|award[- ]winning|certified|approved)\b",
    "health_safety": r"\b(?:healthy|healthier|cures?|treats?|relieves?|prevents?|boosts? immunity|detox|weight loss|safe|hypoallergenic|antibacterial)\b",
    "environmental": r"\b(?:eco[- ]?friendly|eco|ecological|green(?:er|est)?|energy[- ]efficient|bio-?based|gentle on the (?:environment|planet)|sustainable|sustainably|environmentally[- ]friendly|planet[- ]friendly|climate[- ](?:friendly|neutral|positive)|carbon[- ](?:neutral|negative|positive|friendly)|net[- ]zero|biodegradable|compostable|recyclable|recycled|natural)\b",
    "testimonial": r"\b(?:i|we) (?:love|use|switched|recommend|saved|lost|tried)\b|★|\b[1-5](?:\.\d)?[- ]stars?\b|\brated\b",
    "novelty": r"\b(?:new|newest|introducing|improved)\b",
}
# Directive (EU) 2024/825, applicable from 27 September 2026.
EU_GENERIC = r"\b(?:eco[- ]?friendly|eco|ecological|green(?:er|est)?|energy[- ]efficient|bio-?based|gentle on the (?:environment|planet)|environmentally[- ]friendly|planet[- ]friendly|climate[- ]friendly|carbon[- ]friendly|sustainable|biodegradable)\b"
# Recital 9 lists examples; "sustainable" is not one of them but is treated alike here.
EU_OFFSET = r"\b(?:climate|carbon|co2)[- ]?(?:neutral|positive|negative|compensated)\b|\bnet[- ]zero\b"


def find_triggers(text: str) -> list[dict]:
    flat = " ".join(text.split())
    hits = []
    for kind, pattern in TRIGGERS.items():
        for match in re.finditer(pattern, flat, re.I):
            hits.append({"type": kind, "match": match.group(0), "span": match.span()})
    return sorted(hits, key=lambda h: (h["span"], h["type"]))


def covering(claims: list[dict], text: str, span: tuple[int, int]) -> dict | None:
    """The register entry one of whose phrases overlaps the trigger in this segment."""
    flat = " ".join(text.split()).lower()
    for claim in claims:
        for phrase in claim.get("phrases", []):
            start = flat.find(" ".join(phrase.split()).lower())
            while start >= 0:
                if start < span[1] and start + len(phrase) > span[0]:
                    return claim
                start = flat.find(" ".join(phrase.split()).lower(), start + 1)
    return None


def segments(spot: dict):
    for line in spot["vo"]:
        yield "audio", line["id"], line["text"], line["start"], line["end"]
    for item in spot["supers"]:
        if item.get("role") != "legal":
            yield "visual", item["id"], item["text"], item["in"], item["out"]


def check_claims(spot: dict, today: dt.date, markets: list[str] | None = None) -> dict:
    markets = [m.lower() for m in (markets or spot.get("markets", ["uk"]))]
    register = spot["claims"]
    supers = {s["id"]: s for s in spot["supers"]}
    errors, warnings, findings, used = [], [], [], set()

    def add(target: list, message: str) -> None:
        if message not in target:
            target.append(message)

    for channel, where, text, start, end in segments(spot):
        flat = " ".join(text.split())
        if "eu" in markets:
            for pattern, why in ((EU_OFFSET, "a neutral or positive impact claim based on offsetting is prohibited"),
                                 (EU_GENERIC, "a generic environmental claim needs recognised excellent environmental "
                                              "performance, or the specifics stated clearly in the same spot")):
                for match in re.finditer(pattern, flat, re.I):
                    claim = covering(register, text, match.span()) or {}
                    if not claim.get("eu_environmental_basis"):
                        add(errors, f"{where}: '{match.group(0)}' in an EU market: {why} "
                                    "(Directive (EU) 2024/825); record the basis in eu_environmental_basis or remove it")
        for hit in find_triggers(text):
            claim = covering(register, text, hit["span"])
            findings.append({"where": where, "channel": channel, "type": hit["type"], "match": hit["match"],
                             "claim": claim["id"] if claim else None})
            if claim is None:
                add(errors, f"{where}: '{hit['match']}' ({hit['type']}) has no entry in the claims register")
                continue
            used.add(claim["id"])
            label = f"claim {claim['id']}"
            if claim.get("type") == "puffery":
                if hit["type"] not in ("superlative", "novelty", "uniqueness"):
                    add(errors, f"{label}: '{hit['match']}' is {hit['type']} wording and cannot be filed as puffery")
                else:
                    add(warnings, f"{label}: filed as puffery; confirm no viewer could read it as fact")
                continue
            evidence = claim.get("evidence") or []
            if not evidence:
                add(errors, f"{label}: no evidence recorded")
            for proof in evidence:
                if not proof.get("ref") or not proof.get("date"):
                    add(errors, f"{label}: each evidence item needs a ref and a date")
            if not claim.get("approved_by"):
                add(warnings, f"{label}: no approved_by name")
            if claim.get("expires"):
                if dt.date.fromisoformat(claim["expires"]) < today:
                    add(errors, f"{label}: evidence expired on {claim['expires']}")
            else:
                add(warnings, f"{label}: no expiry date, so nothing forces a re-check")
            if hit["type"] in ("free", "up_to", "savings") and not claim.get("qualifier") and claim.get("conditions") != "none":
                add(errors, f"{label}: '{hit['match']}' needs a qualifier super, or conditions set to \"none\"")
            qualifier = claim.get("qualifier")
            if qualifier:
                sup = supers.get(qualifier)
                if sup is None:
                    add(errors, f"{label}: qualifier super {qualifier!r} does not exist")
                    continue
                if sup.get("role") != "legal":
                    add(errors, f"{label}: qualifier super {qualifier!r} must have role \"legal\"")
                if min(end, sup["out"]) - max(start, sup["in"]) <= 0:
                    add(errors, f"{label}: qualifier {qualifier!r} is not on screen while {where} makes the claim")
                if "us" in markets and hit["type"] == "free" and channel == "visual" and re.search(r"[*†‡]", flat):
                    add(warnings, f"{label}: a footnote marked with a symbol is not disclosure at the outset for "
                                  f"'free' in the US (16 CFR 251.1(c)); put the terms next to the offer in {where}")
                if channel == "audio" and not claim.get("qualifier_in_audio") and "us" in markets \
                        and hit["type"] in ("free", "testimonial"):
                    add(errors, f"{label}: spoken in {where} but qualified only on screen; for a US '{hit['type']}' "
                                "claim say the condition aloud too (FTC .com Disclosures; 16 CFR 251.1 and 255.0(f))")
                elif channel == "audio" and not claim.get("qualifier_in_audio"):
                    add(warnings, f"{label}: spoken in {where} but qualified only on screen; "
                                  "say the condition too, or record why the net impression is still accurate")
    for claim in register:
        if claim["id"] not in used:
            add(warnings, f"claim {claim['id']}: no trigger wording matched it (implied claim, or a stale entry)")
    return {"markets": markets, "today": today.isoformat(), "findings": findings,
            "errors": errors, "warnings": warnings, "ok": not errors}


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spot")
    parser.add_argument("--market", action="append", choices=["uk", "us", "eu"],
                        help="repeat for several; default is the spot file's markets, else uk")
    parser.add_argument("--today", help="date for expiry checks, YYYY-MM-DD (default: today)")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        today = dt.date.fromisoformat(args.today) if args.today else dt.date.today()
        report = check_claims(copylib.load_spot(args.spot), today, args.market)
    except (ValueError, KeyError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        for f in report["findings"]:
            print(f"{f['where']:<10}{f['type']:<14}{f['match']!r:<28}{f['claim'] or 'NOT REGISTERED'}")
        for message in report["errors"]:
            print("ERROR  ", message)
        for message in report["warnings"]:
            print("WARNING", message)
        print(f"{len(report['errors'])} error(s), {len(report['warnings'])} warning(s); markets {', '.join(report['markets'])}")
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
