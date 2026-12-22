#!/usr/bin/env python3
"""Time voice-over against a spot: estimate lines, check windows, calibrate from a take.

  vo_timing.py check spot.json [--pace standard] [--json]
  vo_timing.py estimate "Line of copy." [--pace 160]
  vo_timing.py takes spot.json folder_of_wavs
  vo_timing.py calibrate take.wav --text "Exactly what was read." [--json]

Exit status: 0 all lines fit, 1 a line does not fit or windows collide, 2 bad input.
"""
from __future__ import annotations

import argparse
import array
import json
import math
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import copylib  # noqa: E402

TIGHT = 0.95   # above this share of its window a line has no room for a slower take
LOOSE = 0.55   # below this the window is mostly silence; check that is intended
MAX_SHARE = 0.75  # house limit on speech as a share of the spot
MAX_WPM = 200  # fastest rate tested for commercials; above it, cut words


def check_spot(spot: dict, pace=None, dictionary=None) -> dict:
    default = pace or spot.get("pace", "standard")
    rows, problems = [], []
    previous = None
    for line in sorted(spot["vo"], key=lambda x: x["start"]):
        used = line.get("pace", default) if pace is None else pace
        est = copylib.estimate(line["text"], used, dictionary, line.get("spoken"))
        window = line["end"] - line["start"]
        fill = est["seconds"] / window
        speakable = window - est["pause_s"]
        needed = est["words"] * 60 / speakable if speakable > 0 else math.inf
        status = "OVER" if fill > 1 else "TIGHT" if fill > TIGHT else "LOOSE" if fill < LOOSE else "OK"
        rows.append({"id": line["id"], "start": line["start"], "end": line["end"], "window_s": round(window, 3),
                     **est, "fill": round(fill, 3), "needed_wpm": round(needed, 1) if needed < 1e6 else None,
                     "status": status, "text": line["text"]})
        if status == "OVER":
            cut = max(1, math.ceil(est["words"] * (1 - 1 / fill)))
            advice = f"cut about {cut} word(s) or widen the window by {est['seconds'] - window:.2f} s"
            if needed > MAX_WPM:
                advice += f"; reading it in time needs {needed:.0f} wpm, above the {MAX_WPM} wpm ceiling"
            problems.append(f"{line['id']}: over by {est['seconds'] - window:.2f} s; {advice}")
        if line["start"] < 0 or line["end"] > spot["duration_s"] + 1 / spot.get("fps", 25):
            problems.append(f"{line['id']}: window leaves the {spot['duration_s']} s spot")
        if previous and line["start"] < previous["end"]:
            problems.append(f"{line['id']}: starts before {previous['id']} ends")
        previous = line
    total_words = sum(r["words"] for r in rows)
    speech = sum(r["seconds"] for r in rows)
    return {"duration_s": spot["duration_s"], "lines": rows, "total_words": total_words,
            "speech_s": round(speech, 2), "speech_share": round(speech / spot["duration_s"], 3),
            "problems": problems, "ok": not problems}


def read_wav(path: Path) -> tuple[list[float], int]:
    """Mono mix of an integer PCM WAV as floats in -1..1."""
    try:
        with wave.open(str(path), "rb") as handle:
            channels, width, rate, count = handle.getparams()[:4]
            raw = handle.readframes(count)
    except (wave.Error, FileNotFoundError, EOFError) as problem:
        raise ValueError(f"cannot read {path.name} ({problem}); convert it with: "
                         "ffmpeg -i take.ext -c:a pcm_s16le take.wav")
    if width == 1:
        values = [(b - 128) / 128 for b in raw]
    elif width == 3:
        values = [int.from_bytes(raw[i:i + 3], "little", signed=True) / 8388608 for i in range(0, len(raw), 3)]
    elif width in (2, 4):
        data = array.array("h" if width == 2 else "i")
        data.frombytes(raw)
        if sys.byteorder == "big":
            data.byteswap()
        scale = float(1 << (8 * width - 1))
        values = [v / scale for v in data]
    else:
        raise ValueError(f"unsupported sample width {width}")
    if channels > 1:
        values = [sum(values[i:i + channels]) / channels for i in range(0, len(values), channels)]
    return values, rate


def speech_span(samples: list[float], rate: int, threshold_db: float = -35.0, gap_s: float = 0.15) -> dict:
    """First to last speech, and silent gaps inside it, from 10 ms RMS blocks.

    The threshold is relative to the loudest block, so it suits a clean booth take,
    not a take over music."""
    block = max(1, rate // 100)
    levels = [math.sqrt(sum(s * s for s in samples[i:i + block]) / len(samples[i:i + block]))
              for i in range(0, len(samples), block)]
    peak = max(levels, default=0.0)
    if peak <= 0:
        raise ValueError("the recording is silent")
    floor = peak * 10 ** (threshold_db / 20)
    voiced = [i for i, level in enumerate(levels) if level >= floor]
    step = block / rate
    gaps = [(b - a - 1) * step for a, b in zip(voiced, voiced[1:]) if (b - a - 1) * step > gap_s]
    return {"file_s": len(samples) / rate, "start_s": voiced[0] * step, "end_s": (voiced[-1] + 1) * step,
            "span_s": (voiced[-1] + 1 - voiced[0]) * step, "pause_s": sum(gaps), "pauses": len(gaps)}


def calibrate(path: Path, text: str, dictionary=None, threshold_db: float = -35.0) -> dict:
    span = speech_span(*read_wav(path), threshold_db=threshold_db)
    n_words, n_syllables = len(copylib.words(text)), copylib.syllables(text, dictionary)
    if not n_words:
        raise ValueError("--text contains no words")
    # Rates are measured over voiced time; the pauses are reported separately.
    speaking = span["span_s"] - span["pause_s"]
    pace = {"wpm": round(n_words * 60 / speaking, 1), "syl_per_s": round(n_syllables / speaking, 2)}
    breaks = copylib.sentence_breaks(text)
    if breaks and span["pause_s"]:
        pace["sentence_pause_s"] = round(span["pause_s"] / max(breaks, span["pauses"]), 2)
    return {"pace": pace, "words": n_words, "syllables": n_syllables,
            **{k: round(v, 3) for k, v in span.items()}}


def check_takes(spot: dict, folder: Path, threshold_db: float = -35.0) -> dict:
    """Measure recorded takes named <line id>.wav against their windows."""
    rows = []
    for line in spot["vo"]:
        path = folder / f"{line['id']}.wav"
        if not path.is_file():
            rows.append({"id": line["id"], "status": "MISSING", "window_s": round(line["end"] - line["start"], 3)})
            continue
        span = speech_span(*read_wav(path), threshold_db=threshold_db)
        window = line["end"] - line["start"]
        rows.append({"id": line["id"], "window_s": round(window, 3), "speech_s": round(span["span_s"], 3),
                     "pause_s": round(span["pause_s"], 3), "fill": round(span["span_s"] / window, 3),
                     "status": "OVER" if span["span_s"] > window + 1e-6 else "OK"})
    return {"lines": rows, "ok": all(r["status"] == "OK" for r in rows)}


def print_report(report: dict) -> None:
    print(f"{'id':<8}{'window':>13}{'words':>6}{'syl':>5}{'need s':>8}{'fill':>6}{'wpm to fit':>11}  status")
    for r in report["lines"]:
        print(f"{r['id']:<8}{r['start']:>6.2f}-{r['end']:<6.2f}{r['words']:>6}{r['syllables']:>5}"
              f"{r['seconds']:>8.2f}{r['fill']:>6.0%}{(r['needed_wpm'] or 0):>11.0f}  {r['status']}")
    print(f"{report['total_words']} words, {report['speech_s']} s of speech in {report['duration_s']} s "
          f"({report['speech_share']:.0%})"
          + (f"; above the {MAX_SHARE:.0%} planning limit, so check the picture has room"
             if report["speech_share"] > MAX_SHARE else ""))
    for problem in report["problems"]:
        print("PROBLEM", problem)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--cmudict", action="store_true", help="count syllables with the cmudict package")
    common.add_argument("--json", action="store_true", help="print JSON")
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check", parents=[common], help="check every VO line in a spot file")
    check.add_argument("spot")
    check.add_argument("--pace", help="override the file: preset name or words per minute")
    one = sub.add_parser("estimate", parents=[common], help="time a single line")
    one.add_argument("text")
    one.add_argument("--pace", default="standard", help="deliberate, measured, standard, brisk or wpm")
    takes = sub.add_parser("takes", parents=[common], help="measure recorded takes against the windows")
    takes.add_argument("spot")
    takes.add_argument("folder", help="folder holding <line id>.wav files")
    takes.add_argument("--threshold-db", type=float, default=-35.0)
    cal = sub.add_parser("calibrate", parents=[common], help="measure a voice's rate from a recorded take")
    cal.add_argument("wav")
    cal.add_argument("--text", required=True, help="the words read in the take")
    cal.add_argument("--threshold-db", type=float, default=-35.0, help="silence floor below the loudest block")
    args = parser.parse_args(argv)
    try:
        dictionary = copylib.load_cmudict() if args.cmudict else None
        if args.command == "check":
            report = check_spot(copylib.load_spot(args.spot), args.pace, dictionary)
            print(json.dumps(report, indent=2)) if args.json else print_report(report)
            return 0 if report["ok"] else 1
        if args.command == "takes":
            report = check_takes(copylib.load_spot(args.spot), Path(args.folder), args.threshold_db)
            if args.json:
                print(json.dumps(report, indent=2))
            else:
                for r in report["lines"]:
                    print(f"{r['id']:<8}window {r['window_s']:>5.2f}  speech {r.get('speech_s', 0):>5.2f}  "
                          f"pauses {r.get('pause_s', 0):>5.2f}  {r['status']}")
            return 0 if report["ok"] else 1
        if args.command == "estimate":
            result = copylib.estimate(args.text, args.pace, dictionary)
            result["spoken_form"] = copylib.spoken_form(args.text)
        else:
            result = calibrate(Path(args.wav), args.text, dictionary, args.threshold_db)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            for key, value in result.items():
                print(f"{key}: {value}")
        return 0
    except ValueError as problem:
        print(f"error: {problem}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
