#!/usr/bin/env python3
"""Check on-screen text: hold time, reading speed, line length, text height and collisions.

  super_check.py check spot.json [--profile bcap] [--json]
  super_check.py check captions.srt --profile netflix --duration 30
  super_check.py hold "Terms apply. 18+ only." --profile bcap
  super_check.py size --font SomeFont.ttf --lines 30 --frame-height 1080

Profiles (which rule is applied to supers with role "legal"):
  bcap     BCAP guidance on superimposed text in UK television advertising
  netflix  Netflix English timed text limits (a subtitle convention)
  bbc      BBC subtitle guideline of about 0.3 s per word (a subtitle convention)
  house    this skill's own rule for short advert cards (not a standard)
Headline and CTA supers use the house rule unless --apply-to-all is given.
Exit status: 0 pass, 1 errors found, 2 bad input.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import copylib  # noqa: E402

PROFILES = ("bcap", "netflix", "bbc", "house")
LINE_CHARS = {"netflix": 42, "bbc": 37, "house": 32}
EPS = 1e-6


def screen_word_count(text: str) -> int:
    """Words as BCAP 8.5 to 8.7 count them: numbers as normally spoken without hundred,
    thousand or and; an address is one word; currency and percent signs are not words."""
    total = 0
    for token in text.split():
        core = token.strip(".,;:!?()[]\"'*†‡")
        if not core or not re.search(r"[A-Za-z0-9]", core):
            continue
        if re.search(r"@|^(https?://|www\.)|\w\.(com|co|uk|org|net|io|app|de|fr|shop)\b", core, re.I):
            total += 1
            continue
        if re.search(r"\d", core):
            bare = re.sub(r"[£$€%+]", "", core)
            spoken = [w for w in copylib.words(bare) if w not in ("hundred", "thousand", "and", "point")]
            total += max(1, len(spoken))
            continue
        total += len([p for p in core.split("-") if p]) or 1
    return total


def required_hold(n_words: int, profile: str, *, chars: int = 0, lines: int = 1,
                  significant: bool = False, children: bool = False) -> float:
    """Minimum seconds at full opacity."""
    if profile == "bcap":
        rate = 0.25 if lines > 2 else 0.2
        recognition = 2.0 if n_words <= 9 else 3.0
        return n_words * rate + recognition + (2.0 if significant else 0.0)
    if profile == "netflix":
        return max(5 / 6, chars / (17 if children else 20))
    if profile == "bbc":
        return n_words * 0.3
    if profile == "house":
        return max(1.0, 0.5 + 0.3 * n_words)
    raise ValueError(f"unknown profile {profile!r}")


def parse_srt(path: Path, duration: float | None) -> dict:
    def seconds(stamp: str) -> float:
        h, m, s = stamp.replace(",", ".").split(":")
        return int(h) * 3600 + int(m) * 60 + float(s)

    supers = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").strip()):
        rows = block.split("\n")
        for index, row in enumerate(rows):
            if "-->" in row:
                start, end = (seconds(x.split()[0]) for x in row.split("-->"))
                text = re.sub(r"<[^>]+>", "", "\n".join(rows[index + 1:]))
                supers.append({"in": start, "out": end, "text": text, "role": "legal"})
                break
    if not supers:
        raise ValueError(f"no cues found in {path.name}")
    return copylib.validate_spot({"duration_s": duration or max(s["out"] for s in supers), "supers": supers})


def measure_x_height(font_path: str, size: int) -> int:
    """Height in pixels of a flat lower-case x, the letter BCAP 5.3 says to measure."""
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore
    except ImportError:
        raise ValueError("measuring a font needs Pillow: python -m pip install pillow")
    try:
        font = ImageFont.truetype(font_path, size)
    except OSError as problem:
        raise ValueError(f"cannot open font {font_path}: {problem}")
    image = Image.new("L", (size * 2, size * 2), 0)
    ImageDraw.Draw(image).text((size // 2, size // 2), "x", font=font, fill=255)
    rows = [y for y in range(image.height) if any(image.getpixel((x, y)) >= 128 for x in range(image.width))]
    return rows[-1] - rows[0] + 1 if rows else 0


def font_size_for(font_path: str, lines: float, frame_height: int) -> tuple[int, int]:
    """Smallest font size whose x-height reaches `lines` lines of a 1080-line picture."""
    target = lines * frame_height / 1080
    low, high = 4, 2000
    while low < high:
        middle = (low + high) // 2
        if measure_x_height(font_path, middle) >= target - EPS:
            high = middle
        else:
            low = middle + 1
    return low, measure_x_height(font_path, low)


def check_supers(spot: dict, profile: str | None = None, apply_to_all: bool = False) -> dict:
    profile = profile or spot.get("super_profile", "house")
    if profile not in PROFILES:
        raise ValueError(f"unknown profile {profile!r}; choose from {', '.join(PROFILES)}")
    fps = float(spot["fps"])
    # BCAP states heights for a landscape picture. For a portrait or square frame, measure
    # against the shorter side (a house reading; BCAP does not cover those formats).
    frame_height = min(spot.get("frame_height", 1080), spot.get("frame_width", math.inf))
    supers = sorted(spot["supers"], key=lambda s: (s["in"], s["id"]))
    rows, errors, warnings = [], [], []
    for item in supers:
        role = item.get("role", "headline")
        name = item["id"]
        lines = item["text"].split("\n")
        n_words = screen_word_count(item["text"])
        chars = len(item["text"].replace("\n", " "))
        visible = item["out"] - item["in"] - item.get("fade_in", 0) - item.get("fade_out", 0)
        rule = profile if role == "legal" or apply_to_all else "house"
        others = [s for s in supers if s is not item and s.get("role") != "brand"
                  and min(s["out"], item["out"]) - max(s["in"], item["in"]) > 0.1]
        extra = sum(screen_word_count(s["text"]) for s in others)
        # BCAP 8.4: all text on screen at the same time counts towards the hold.
        counted = n_words + (extra if rule == "bcap" else 0)
        need = 0.0 if role == "brand" else required_hold(
            counted, rule, chars=chars, lines=len(lines), significant=item.get("significant", False),
            children=spot.get("audience") == "children")
        if role == "cta":
            need = max(need, 2.0)
        limit = LINE_CHARS.get(rule)
        row = {"id": name, "role": role, "rule": rule, "in": item["in"], "out": item["out"], "words": n_words,
               "counted_words": counted, "lines": len(lines), "longest_line": max(map(len, lines)),
               "visible_s": round(visible, 3), "required_s": round(need, 3),
               "cps": round(chars / visible, 1) if visible > 0 else None, "text": item["text"]}
        rows.append(row)
        if visible + EPS < need:
            errors.append(f"{name}: needs {need:.2f} s at full opacity, has {max(visible, 0):.2f} s "
                          f"({rule}, {counted} words counted)")
        if limit and row["longest_line"] > limit:
            (errors if rule == "netflix" else warnings).append(
                f"{name}: line of {row['longest_line']} characters exceeds {limit} ({rule})")
        if len(lines) > 2:
            (warnings if rule == "bcap" else errors).append(
                f"{name}: {len(lines)} lines" + ("; BCAP then asks for larger text and 4 words per second" if rule == "bcap" else "; keep to 2"))
        if item["in"] < -EPS or item["out"] > spot["duration_s"] + 1 / fps + EPS:
            errors.append(f"{name}: on screen outside the {spot['duration_s']} s spot")
        for edge in ("in", "out"):
            frame = item[edge] * fps
            if abs(frame - round(frame)) > 1e-3:
                warnings.append(f"{name}: {edge} {item[edge]} s falls between frames at {fps:g} fps "
                                f"(nearest {round(frame) / fps:.3f} s)")
        x_height = item.get("x_height_px")
        if x_height is None and item.get("font") and item.get("font_size_px"):
            x_height = measure_x_height(item["font"], int(item["font_size_px"]))
        if rule == "bcap" and role == "legal":
            minimum = 26 if item.get("on_block") else 30
            if x_height is None:
                warnings.append(f"{name}: text height not declared; BCAP prefers at least {minimum} lines of 1080")
            else:
                row["height_lines"] = round(x_height * 1080 / frame_height, 1)
                if row["height_lines"] + EPS < minimum:
                    errors.append(f"{name}: x-height is {row['height_lines']} lines of 1080, minimum {minimum}")
    if profile == "netflix":
        legal = [s for s in supers if s.get("role") == "legal"]
        for first, second in zip(legal, legal[1:]):
            gap = round((second["in"] - first["out"]) * fps)
            if gap < 2:
                errors.append(f"{first['id']} to {second['id']}: gap of {gap} frame(s), minimum 2")
    warnings.extend(competing_text(spot))
    return {"profile": profile, "supers": rows, "errors": errors, "warnings": warnings, "ok": not errors}


def competing_text(spot: dict) -> list[str]:
    """Headline text that asks the viewer to read one thing while hearing another."""
    found = []
    for item in spot["supers"]:
        if item.get("role", "headline") != "headline":
            continue
        seen = {w.lower() for w in copylib.words(item["text"])}
        for line in spot["vo"]:
            overlap = min(line["end"], item["out"]) - max(line["start"], item["in"])
            heard = {w.lower() for w in copylib.words(line.get("spoken") or line["text"])}
            if overlap > 0.5 and len(seen) >= 4 and len(seen & heard) / len(seen) < 0.5:
                found.append(f"{item['id']}: viewer reads different words from those heard in {line['id']}")
                break
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", help="check a spot file or an SRT file")
    check.add_argument("file")
    check.add_argument("--profile", choices=PROFILES)
    check.add_argument("--apply-to-all", action="store_true", help="apply the profile to headlines and CTAs too")
    check.add_argument("--duration", type=float, help="spot length in seconds, for SRT input")
    check.add_argument("--json", action="store_true")
    hold = sub.add_parser("hold", help="minimum hold for one piece of text")
    hold.add_argument("text", help=r"use \n for line breaks")
    hold.add_argument("--profile", choices=PROFILES, default="house")
    hold.add_argument("--significant", action="store_true", help="BCAP: particularly significant qualification")
    size = sub.add_parser("size", help="font size needed for a given x-height")
    size.add_argument("--font", required=True, help="path to a .ttf or .otf file")
    size.add_argument("--lines", type=float, default=30, help="x-height in lines of a 1080-line picture")
    size.add_argument("--frame-height", type=int, default=1080)
    args = parser.parse_args(argv)
    try:
        if args.command == "hold":
            text = args.text.replace("\\n", "\n")
            count = screen_word_count(text)
            need = required_hold(count, args.profile, chars=len(text.replace("\n", " ")),
                                 lines=len(text.split("\n")), significant=args.significant)
            print(f"{count} words, hold at least {need:.2f} s ({args.profile})")
            return 0
        if args.command == "size":
            font_size, x_height = font_size_for(args.font, args.lines, args.frame_height)
            print(f"font size {font_size} px gives an x-height of {x_height} px "
                  f"in a {args.frame_height}-line frame")
            return 0
        path = Path(args.file)
        spot = parse_srt(path, args.duration) if path.suffix.lower() == ".srt" else copylib.load_spot(path)
        report = check_supers(spot, args.profile, args.apply_to_all)
    except (ValueError, OSError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"profile {report['profile']}")
        print(f"{'id':<10}{'role':<9}{'rule':<8}{'on screen':>13}{'words':>6}{'visible':>8}{'needs':>7}{'cps':>6}")
        for r in report["supers"]:
            print(f"{r['id']:<10}{r['role']:<9}{r['rule']:<8}{r['in']:>6.2f}-{r['out']:<6.2f}"
                  f"{r['counted_words']:>6}{r['visible_s']:>8.2f}{r['required_s']:>7.2f}{(r['cps'] or 0):>6.1f}")
        for kind in ("errors", "warnings"):
            for message in report[kind]:
                print(kind[:-1].upper(), message)
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
