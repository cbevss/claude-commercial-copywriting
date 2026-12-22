"""Known-answer, behaviour and command-line tests for the copy tools."""
import datetime as dt
import json
import math
import shutil
import struct
import subprocess
import sys
import wave
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import claims_check  # noqa: E402
import copy_matrix  # noqa: E402
import copylib  # noqa: E402
import super_check  # noqa: E402
import vo_timing  # noqa: E402

TODAY = dt.date(2026, 12, 22)
EXAMPLES = ROOT / "examples"


def spot(**extra):
    base = {"duration_s": 10, "fps": 25, "vo": [], "supers": [], "claims": []}
    base.update(extra)
    return copylib.validate_spot(base)


@pytest.mark.parametrize("written, said", [
    ("£49.99", "forty-nine pounds ninety-nine"),
    ("£1", "one pound"),
    ("$0.50", "fifty cents"),
    ("£2m", "two million pounds"),
    ("3x faster", "three times faster"),
    ("50% off", "fifty percent off"),
    ("in 2026", "in twenty twenty-six"),
    ("1,255 users", "one thousand two hundred and fifty-five users"),
    ("5GB", "five gigabytes"),
    ("example.com", "example dot com"),
    ("35 °C", "thirty-five degrees"),
    ("1/2 price", "half price"),
    ("No. 1", "number one"),
    ("the 21st", "the twenty-first"),
    ("30th", "thirtieth"),
    ("99p", "ninety-nine pence"),
    ("7am", "seven AM"),
    ("1.5L", "one point five litres"),
])
def test_spoken_form(written, said):
    assert copylib.spoken_form(written) == said


@pytest.mark.parametrize("word, count", [
    ("cold", 1), ("water", 2), ("make", 1), ("table", 2), ("saved", 1), ("wanted", 2), ("makes", 1),
    ("boxes", 2), ("receipt", 2), ("radio", 3), ("lovely", 2), ("NHS", 3), ("WWF", 7),
])
def test_syllables(word, count):
    assert copylib.syllables_heuristic(word) == count


def test_estimate_uses_the_slower_of_words_and_syllables():
    short = copylib.estimate("one two three four", pace=120)
    assert short["by_words_s"] == 2.0 and short["seconds"] == 2.0
    long = copylib.estimate("extraordinary organisational communication", pace=120)
    assert long["seconds"] == long["by_syllables_s"] > long["by_words_s"]


def test_pauses_and_calibrated_pace():
    assert copylib.pause_seconds("Stop. Go. [0.5] Now") == pytest.approx(1.1)
    assert copylib.pause_seconds("Dr. Smith is No. 1") == 0
    pace = {"wpm": 120, "syl_per_s": 10, "sentence_pause_s": 1.0}
    assert copylib.estimate("Go. Now.", pace)["seconds"] == pytest.approx(2.0)


def test_bad_pace_is_rejected():
    with pytest.raises(ValueError):
        copylib.resolve_pace("quickly")


@pytest.mark.parametrize("words, seconds", [(1, 2.2), (9, 3.8), (10, 5.0), (30, 9.0)])
def test_bcap_table(words, seconds):
    """Values from appendix 1 of the BCAP guidance."""
    assert super_check.required_hold(words, "bcap") == pytest.approx(seconds)


def test_other_hold_rules():
    assert super_check.required_hold(9, "bcap", significant=True) == pytest.approx(5.8)
    assert super_check.required_hold(12, "bcap", lines=3) == pytest.approx(6.0)
    assert super_check.required_hold(4, "netflix", chars=40) == pytest.approx(2.0)
    assert super_check.required_hold(4, "bbc") == pytest.approx(1.2)


@pytest.mark.parametrize("text, count", [
    ("£9 a month", 3),
    ("see www.example.co.uk today", 3),
    ("18+ only", 2),
    # BCAP accepts "twelve fifty-five" for 1,255; this counter takes the longer reading.
    ("1,255 users", 5),
])
def test_bcap_word_count(text, count):
    assert super_check.screen_word_count(text) == count


def test_concurrent_text_and_fades_count():
    supers = [
        {"id": "h", "in": 0, "out": 4, "text": "Five words are on screen"},
        {"id": "l", "in": 0, "out": 4, "role": "legal", "text": "Terms and conditions apply", "x_height_px": 32,
         "fade_in": 0.5},
    ]
    row = {r["id"]: r for r in super_check.check_supers(spot(supers=supers), "bcap")["supers"]}["l"]
    assert row["counted_words"] == 9 and row["required_s"] == pytest.approx(3.8)
    assert row["visible_s"] == pytest.approx(3.5)


def test_small_text_and_off_frame_times_are_reported():
    supers = [{"id": "l", "in": 0.01, "out": 5, "role": "legal", "text": "Terms apply", "x_height_px": 20}]
    report = super_check.check_supers(spot(supers=supers), "bcap")
    assert any("minimum 30" in e for e in report["errors"])
    assert any("between frames" in w for w in report["warnings"])


def test_srt_netflix(tmp_path):
    path = tmp_path / "a.srt"
    path.write_text("1\n00:00:00,000 --> 00:00:01,000\nThis line is far too long to be read in one second\n",
                    encoding="utf-8")
    report = super_check.check_supers(super_check.parse_srt(path, None), "netflix")
    assert len(report["errors"]) == 2  # reading speed and line length


def write_tone(path, pattern, rate=8000):
    """pattern is a list of (seconds, amplitude)."""
    frames = b""
    for seconds, amplitude in pattern:
        frames += b"".join(struct.pack("<h", int(amplitude * 32767 * math.sin(2 * math.pi * 200 * i / rate)))
                           for i in range(int(seconds * rate)))
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(1)
        handle.setsampwidth(2)
        handle.setframerate(rate)
        handle.writeframes(frames)


def test_calibrate_measures_span_and_pause(tmp_path):
    path = tmp_path / "take.wav"
    write_tone(path, [(0.2, 0), (1.0, 0.5), (0.4, 0), (1.0, 0.5), (0.3, 0)])
    result = vo_timing.calibrate(path, "One two three. Four five six.")
    assert result["span_s"] == pytest.approx(2.4, abs=0.02)
    assert result["pause_s"] == pytest.approx(0.4, abs=0.02)
    assert result["pace"]["wpm"] == pytest.approx(180, abs=2)
    assert result["pace"]["sentence_pause_s"] == pytest.approx(0.4, abs=0.02)


def test_takes_against_windows(tmp_path):
    write_tone(tmp_path / "vo1.wav", [(2.0, 0.5)])
    data = spot(vo=[{"id": "vo1", "start": 0, "end": 1.5, "text": "Hello"},
                    {"id": "vo2", "start": 2, "end": 4, "text": "Again"}])
    rows = vo_timing.check_takes(data, tmp_path)["lines"]
    assert [r["status"] for r in rows] == ["OVER", "MISSING"]


def test_overrun_and_overlap_are_found():
    data = spot(vo=[{"id": "a", "start": 0, "end": 1, "text": "far too many words for one second of speech"},
                    {"id": "b", "start": 0.5, "end": 3, "text": "hello"}])
    problems = " ".join(vo_timing.check_spot(data)["problems"])
    assert "over by" in problems and "starts before" in problems


def claim_spot(**claim):
    entry = {"id": "C1", "type": "quantified", "phrases": ["24 hours"], "approved_by": "x",
             "evidence": [{"ref": "r", "date": "2026-01-01"}], "expires": "2027-01-01"}
    entry.update(claim)
    return spot(vo=[{"start": 0, "end": 3, "text": "Cold for 24 hours."}], claims=[entry])


def test_registered_claim_passes_and_expired_fails():
    assert claims_check.check_claims(claim_spot(), TODAY)["ok"]
    assert not claims_check.check_claims(claim_spot(expires="2026-01-02"), TODAY)["ok"]
    assert not claims_check.check_claims(claim_spot(evidence=[]), TODAY)["ok"]


def test_unregistered_superlative_and_missing_qualifier():
    data = spot(vo=[{"start": 0, "end": 3, "text": "The quietest, best kettle."}])
    assert not claims_check.check_claims(data, TODAY)["ok"]
    report = claims_check.check_claims(claim_spot(qualifier="nope"), TODAY)
    assert any("does not exist" in e for e in report["errors"])


@pytest.mark.parametrize("text, kind", [
    ("cold for twenty-four hours", "quantified"),
    ("a quarter acre on one charge", "quantified"),
    ("one in three owners", "quantified"),
    ("then twelve hundred dollars", "price"),
    ("greener than petrol", "comparative"),
])
def test_claims_written_in_words_are_found(text, kind):
    assert kind in {h["type"] for h in claims_check.find_triggers(text)}


def test_idiom_and_plain_copy_are_not_flagged():
    assert claims_check.find_triggers("One day you'll laugh about the shoebox.") == []


def test_us_free_claim_needs_a_spoken_condition():
    data = spot(vo=[{"start": 0, "end": 3, "text": "Try it free."}],
                supers=[{"id": "l", "in": 0, "out": 5, "role": "legal", "text": "Then $9 a month."}],
                claims=[{"id": "F", "type": "free", "phrases": ["try it free"], "qualifier": "l",
                         "evidence": [{"ref": "r", "date": "2026-01-01"}]}])
    assert claims_check.check_claims(data, TODAY, ["uk"])["ok"]
    assert not claims_check.check_claims(data, TODAY, ["us"])["ok"]


def test_fractional_fps_portrait_height_and_types():
    supers = [{"id": "l", "in": 0, "out": 10.01, "role": "legal", "text": "Terms apply", "x_height_px": 32}]
    report = super_check.check_supers(spot(fps="30000/1001", supers=supers, frame_width=1080, frame_height=1920), "bcap")
    assert report["ok"] and report["supers"][0]["height_lines"] == 32
    with pytest.raises(ValueError, match="fps"):
        spot(fps="fast")
    with pytest.raises(ValueError, match="number of seconds"):
        spot(vo=[{"start": "0", "end": "3", "text": "x"}])


def test_eu_environmental_rules():
    data = spot(vo=[{"start": 0, "end": 3, "text": "Our carbon neutral, eco-friendly bottle."}],
                claims=[{"id": "E", "type": "environmental", "phrases": ["carbon neutral", "eco-friendly"],
                         "evidence": [{"ref": "r", "date": "2026-01-01"}]}])
    assert claims_check.check_claims(data, TODAY, ["uk"])["ok"]
    assert len(claims_check.check_claims(data, TODAY, ["eu"])["errors"]) >= 2


def test_sample_size_known_answers():
    assert copy_matrix.sample_size(0.012, 0.2) == 35500
    assert copy_matrix.sample_size(0.012, 0.2, comparisons=3) == 47351
    with pytest.raises(ValueError):
        copy_matrix.sample_size(0.9, 0.5)


def test_matrix_modes():
    factors = {"a": [{"id": "1"}, {"id": "2"}], "b": [{"id": "x"}, {"id": "y"}, {"id": "z"}]}
    assert len(copy_matrix.combinations(factors, "full", [])) == 6
    assert len(copy_matrix.combinations(factors, "ofat", [])) == 4
    assert len(copy_matrix.combinations(factors, "full", [{"a": "2", "b": "z"}])) == 5


def test_examples_behave_as_documented():
    for name in ("basic/spot", "intermediate/spot", "advanced/spot"):
        data = copylib.load_spot(EXAMPLES / f"{name}.json")
        assert vo_timing.check_spot(data)["ok"], name
        assert super_check.check_supers(data)["ok"], name
        assert claims_check.check_claims(data, TODAY)["ok"], name
    draft = super_check.check_supers(copylib.load_spot(EXAMPLES / "intermediate/draft.json"))
    assert draft["errors"] == ["legal1: needs 5.60 s at full opacity, has 4.00 s (bcap, 13 words counted)"]
    matrix = json.loads((EXAMPLES / "advanced/matrix.json").read_text(encoding="utf-8"))
    variants = copy_matrix.build(matrix, copylib.load_spot(EXAMPLES / "advanced/matrix_template.json"), TODAY)
    assert [v["id"] for v in variants if v["problems"]] == ["v03_product_trial"]


def test_templates_load():
    copylib.load_spot(ROOT / "templates/spot.template.json")
    matrix = json.loads((ROOT / "templates/matrix.template.json").read_text(encoding="utf-8"))
    assert len(copy_matrix.combinations(matrix["factors"], matrix["mode"], matrix["exclude"])) == 3


def test_invalid_spot_message(tmp_path):
    path = tmp_path / "bad.json"
    path.write_text('{"duration_s": 5, "vo": [{"start": 2, "end": 1, "text": "x"}]}', encoding="utf-8")
    with pytest.raises(ValueError, match="later than"):
        copylib.load_spot(path)


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, encoding="utf-8")


@pytest.mark.parametrize("script", ["vo_timing", "super_check", "claims_check", "copy_matrix", "timing_sheet"])
def test_help(script):
    assert run(ROOT / "scripts" / f"{script}.py", "--help").returncode == 0


def test_cli_exit_codes(tmp_path):
    scripts = ROOT / "scripts"
    assert run(scripts / "super_check.py", "check", EXAMPLES / "intermediate/draft.json").returncode == 1
    assert run(scripts / "vo_timing.py", "check", tmp_path / "none.json").returncode == 2
    result = run(scripts / "copy_matrix.py", EXAMPLES / "advanced/matrix.json", "--out", tmp_path,
                 "--today", "2026-12-22")
    assert result.returncode == 1 and (tmp_path / "variants.csv").is_file()
    assert len(list(tmp_path.glob("v*.json"))) == 4


def test_images(tmp_path):
    pytest.importorskip("PIL")
    from PIL import Image

    for extra in ([], ["--frame-at", "25"]):
        out = tmp_path / f"{len(extra)}.png"
        assert run(ROOT / "scripts/timing_sheet.py", EXAMPLES / "advanced/spot.json", "--out", out, *extra).returncode == 0
        with Image.open(out) as image:
            assert image.width == 960


@pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None, reason="Windows PowerShell only")
def test_scratch_vo(tmp_path):
    result = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                             str(ROOT / "scripts/scratch_vo.ps1"), "-Spot", str(EXAMPLES / "basic/spot.json"),
                             "-Out", str(tmp_path)], capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    assert vo_timing.speech_span(*vo_timing.read_wav(tmp_path / "vo1.wav"))["span_s"] > 1
