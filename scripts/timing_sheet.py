#!/usr/bin/env python3
"""Draw a spot's voice-over and supers on a timeline, or one frame of its supers.

  timing_sheet.py spot.json --out sheet.png
  timing_sheet.py spot.json --frame-at 12.5 --out frame.png [--font SomeFont.ttf]

VO bars show the window (outline) and the estimated speech (fill). Super bars show
time on screen (fill) and the minimum hold required (black tick). Red means a failure.
The frame view is a layout proof on a flat background, not a composite. Needs Pillow
(10.1 or newer). Without --font it uses DejaVu Sans, Arial or Liberation Sans if
installed; Pillow's built-in face is the last resort and lacks some currency signs.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import copylib  # noqa: E402
import super_check  # noqa: E402
import vo_timing  # noqa: E402

WIDTH, LEFT, RIGHT, ROW = 960, 70, 16, 40


def pillow():
    try:
        from PIL import Image, ImageDraw, ImageFont  # type: ignore
    except ImportError:
        raise SystemExit("this tool needs Pillow: python -m pip install pillow")
    return Image, ImageDraw, ImageFont


def load_face(ImageFont, size: int, path: str | None = None):
    """A font with full Latin coverage. Pillow's built-in face has no pound or euro glyph."""
    if path:
        return ImageFont.truetype(path, size)
    for name in ("DejaVuSans.ttf", "arial.ttf", "LiberationSans-Regular.ttf", "Arial.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def clip(draw, text: str, font, width: float) -> str:
    text = " ".join(text.split())
    if draw.textlength(text, font=font) <= width:
        return text
    while text and draw.textlength(text + "...", font=font) > width:
        text = text[:-1]
    return text + "..."


def sheet(spot: dict, out: Path, profile: str | None = None) -> None:
    Image, ImageDraw, ImageFont = pillow()
    vo = vo_timing.check_spot(spot)
    sup = super_check.check_supers(spot, profile)
    height = 90 + ROW * (len(vo["lines"]) + len(sup["supers"])) + 40
    image = Image.new("RGB", (WIDTH, height), (250, 249, 246))
    draw = ImageDraw.Draw(image)
    title, small = load_face(ImageFont, 18), load_face(ImageFont, 12)
    scale = (WIDTH - LEFT - RIGHT) / spot["duration_s"]
    x = lambda seconds: LEFT + seconds * scale  # noqa: E731
    draw.text((12, 10), f"{spot.get('title', 'Spot')}: {spot['duration_s']:g} s, {spot['fps']:g} fps, "
                        f"super profile {sup['profile']}", font=title, fill=(20, 20, 20))
    step = 1 if spot["duration_s"] <= 20 else 2
    second = 0
    while second <= spot["duration_s"]:
        draw.line([(x(second), 52), (x(second), height - 30)], fill=(222, 220, 214))
        draw.text((x(second) - 4, 38), f"{second:g}", font=small, fill=(100, 100, 100))
        second += step
    y = 60
    for line in vo["lines"]:
        colour = (190, 50, 40) if line["status"] == "OVER" else (44, 110, 150)
        draw.text((12, y + 4), line["id"], font=small, fill=(20, 20, 20))
        draw.rectangle([x(line["start"]), y, x(line["end"]), y + 16], outline=colour, width=1)
        draw.rectangle([x(line["start"]), y + 2, x(line["start"] + line["seconds"]), y + 14], fill=colour)
        label = f"{line['seconds']:.2f} of {line['window_s']:.2f} s  {line['text']}"
        draw.text((x(line["start"]), y + 20), clip(draw, label, small, WIDTH - x(line["start"]) - RIGHT),
                  font=small, fill=(40, 40, 40))
        y += ROW
    draw.line([(12, y), (WIDTH - RIGHT, y)], fill=(160, 160, 160))
    y += 10
    fills = {"legal": (120, 120, 120), "headline": (222, 150, 40), "cta": (60, 140, 80), "brand": (90, 70, 130)}
    for row in sup["supers"]:
        bad = row["visible_s"] + 1e-6 < row["required_s"]
        draw.text((12, y + 4), row["id"][:9], font=small, fill=(20, 20, 20))
        draw.rectangle([x(row["in"]), y, x(row["out"]), y + 16],
                       fill=(190, 50, 40) if bad else fills.get(row["role"], (100, 100, 100)))
        if row["required_s"]:
            tick = x(min(spot["duration_s"], row["in"] + row["required_s"]))
            draw.line([(tick, y - 3), (tick, y + 19)], fill=(0, 0, 0), width=2)
        label = f"{row['visible_s']:.2f} s (needs {row['required_s']:.2f})  {' '.join(row['text'].split())}"
        start = min(x(row["in"]), WIDTH - RIGHT - min(draw.textlength(label, font=small), WIDTH - LEFT - RIGHT))
        draw.text((start, y + 20), clip(draw, label, small, WIDTH - start - RIGHT), font=small, fill=(40, 40, 40))
        y += ROW
    draw.text((12, height - 22), "VO: outline = window, fill = estimated read.  Supers: bar = on screen, "
                                 "black tick = minimum hold, red = fails.", font=small, fill=(90, 90, 90))
    image.save(out, optimize=True)


def frame(spot: dict, at: float, out: Path, font_path: str | None = None) -> None:
    Image, ImageDraw, ImageFont = pillow()
    w, h = spot.get("frame_width", 1920), spot.get("frame_height", 1080)
    image = Image.new("RGB", (w, h), (28, 34, 44))
    draw = ImageDraw.Draw(image)

    def font(size):
        return load_face(ImageFont, size, font_path)

    def size_for(x_height):
        probe = 100
        box = font(probe).getbbox("x")
        return max(8, round(probe * x_height / (box[3] - box[1])))

    live = [s for s in spot["supers"] if s["in"] <= at < s["out"]]
    bottom = round(h * 0.93)
    for item in sorted(live, key=lambda s: s.get("role") != "legal"):
        role = item.get("role", "headline")
        x_height = item.get("x_height_px") or {"legal": 32, "cta": 44, "brand": 60, "headline": 70}[role] * min(w, h) / 1080
        face = font(size_for(x_height))
        box = draw.multiline_textbbox((0, 0), item["text"], font=face, align="center", spacing=round(x_height * 0.6))
        width, tall = box[2] - box[0], box[3] - box[1]
        if width > w * 0.9:
            print(f"warning: {item['id']} is {width / w:.0%} of the frame width at this size; "
                  "break the line or shorten it", file=sys.stderr)
        if role == "legal":
            top = bottom - tall
            bottom = top - round(x_height)
        else:
            top = {"headline": h * 0.3, "cta": h * 0.56, "brand": h * 0.1}[role] - tall / 2
        draw.multiline_text(((w - width) / 2 - box[0], top - box[1]), item["text"], font=face,
                            fill=(245, 245, 240), align="center", spacing=round(x_height * 0.6))
    draw.text((30, 24), f"layout proof at {at:g} s", font=font(size_for(14 * min(w, h) / 1080)), fill=(150, 160, 175))
    if w > 960:
        image = image.resize((960, round(h * 960 / w)))
    image.save(out, optimize=True)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("spot")
    parser.add_argument("--out", required=True, help="PNG to write")
    parser.add_argument("--profile", choices=super_check.PROFILES)
    parser.add_argument("--frame-at", type=float, help="draw the supers visible at this second")
    parser.add_argument("--font", help="font file for --frame-at")
    args = parser.parse_args(argv)
    try:
        spot = copylib.load_spot(args.spot)
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        if args.frame_at is None:
            sheet(spot, out, args.profile)
        else:
            frame(spot, args.frame_at, out, args.font)
    except (ValueError, OSError) as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2
    print(f"wrote {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
