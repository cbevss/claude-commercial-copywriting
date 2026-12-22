"""Shared logic for the copywriting tools: the spot file, spoken-form expansion,
syllable counting, voice-over timing and on-screen word counting.

Standard library only. `cmudict` is used for syllables only when a caller asks for it.
"""
from __future__ import annotations

import json
import re
from fractions import Fraction
from pathlib import Path

# --- pace -----------------------------------------------------------------------
# Words per minute a director would brief. 160, 180 and 200 are the three rates tested
# for audio commercials by Rodero (Journal of Advertising Research); 130 is a house
# preset for a deliberately slow premium read. See references/sources.md.
PACES = {"deliberate": 130, "measured": 160, "standard": 180, "brisk": 200}
# Assumed syllables per spoken word in English ad copy, used to turn a word rate into a
# syllable rate. An assumption, not a measurement; calibrate from a take to replace it.
SYLLABLES_PER_WORD = 1.5
SENTENCE_PAUSE = 0.3  # seconds between sentences inside one line

ONES = ("zero one two three four five six seven eight nine ten eleven twelve thirteen "
        "fourteen fifteen sixteen seventeen eighteen nineteen").split()
TENS = "zero ten twenty thirty forty fifty sixty seventy eighty ninety".split()
CURRENCY = {"£": ("pound", "pounds", "pence"), "$": ("dollar", "dollars", "cents"), "€": ("euro", "euros", "cents")}
UNITS = {"GB": "gigabytes", "MB": "megabytes", "TB": "terabytes", "kg": "kilograms", "km": "kilometres",
         "cm": "centimetres", "mm": "millimetres", "g": "grams", "L": "litres", "lb": "pounds", "oz": "ounces", "ml": "millilitres", "mph": "miles per hour", "hrs": "hours"}
FRACTIONS = {"1/2": "half", "½": "half", "1/3": "a third", "1/4": "a quarter", "¼": "a quarter",
             "3/4": "three quarters", "¾": "three quarters"}
ORDINALS = {"one": "first", "two": "second", "three": "third", "five": "fifth", "eight": "eighth",
            "nine": "ninth", "twelve": "twelfth"}
ABBREVIATIONS = r"\b(Dr|Mr|Mrs|Ms|St|No|vs|approx)\."  # their full stop is not a pause
SCALES = {"k": "thousand", "m": "million", "bn": "billion"}
SHORT_WORDS = {"ALL", "AND", "ANY", "APP", "BUY", "FOR", "GET", "NEW", "NOW", "OFF", "ONE", "OUR",
               "SEE", "THE", "TRY", "YOU", "NO", "SO", "GO", "UP", "IT", "IS", "ON", "IN", "TO", "MY", "WE"}


def number_words(n: int) -> str:
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else "-" + ONES[n % 10])
    if n < 1000:
        rest = n % 100
        return ONES[n // 100] + " hundred" + (" and " + number_words(rest) if rest else "")
    for size, name in ((10 ** 9, "billion"), (10 ** 6, "million"), (1000, "thousand")):
        if n >= size:
            head, rest = divmod(n, size)
            joined = number_words(head) + " " + name
            if rest:
                joined += (" and " if rest < 100 else " ") + number_words(rest)
            return joined
    raise ValueError(n)


def ordinal_words(n: int) -> str:
    head, last = re.match(r"(.*?)([a-z]+)$", number_words(n)).groups()
    if last not in ORDINALS:
        last = last[:-1] + "ieth" if last.endswith("y") else last + "th"
        return head + last
    return head + ORDINALS[last]


def year_words(year: int) -> str:
    if 2000 <= year <= 2009:
        return number_words(year)
    high, low = divmod(year, 100)
    tail = "hundred" if low == 0 else ("oh " + ONES[low] if low < 10 else number_words(low))
    return number_words(high) + " " + tail


def _decimal(text: str) -> str:
    whole, _, fraction = text.replace(",", "").partition(".")
    out = number_words(int(whole or 0))
    if fraction:
        out += " point " + " ".join(ONES[int(d)] for d in fraction)
    return out


def _money(match: re.Match) -> str:
    symbol, amount, scale = match.group(1), match.group(2).replace(",", ""), match.group(3)
    single, plural, small = CURRENCY[symbol]
    if scale:
        return f"{_decimal(amount)} {SCALES[scale.lower()]} {plural}"
    whole, _, fraction = amount.partition(".")
    value = int(whole)
    parts = []
    if value or not fraction:
        parts.append(f"{number_words(value)} {single if value == 1 else plural}")
    if fraction and int(fraction):
        cents = int(fraction.ljust(2, "0")[:2])
        parts.append(number_words(cents) + ("" if parts else " " + small))
    return " ".join(parts) or f"zero {plural}"


def spoken_form(text: str) -> str:
    """Expand figures, symbols and addresses into the words a voice artist says."""
    text = re.sub(r"\[\s*\d+(?:\.\d+)?\s*s?\s*\]", " ", text)  # pause tags
    text = re.sub(r"\bwww\.", "double-u double-u double-u dot ", text, flags=re.I)
    text = re.sub(r"(?<=\w)@(?=\w)", " at ", text)
    text = re.sub(r"(?<=[A-Za-z0-9])\.(?=(?:com|co|uk|org|net|io|app|de|fr|shop)\b)", " dot ", text)
    text = re.sub(r"\bNo\.\s?(?=\d)", "number ", text)
    text = re.sub(r"(?<![\d/])(?:[13]/[234](?![\d/])|[½¼¾])", lambda m: FRACTIONS.get(m.group(0), m.group(0)), text)
    text = re.sub(r"\s?°\s?[CF]?\b", " degrees", text)
    text = re.sub(r"\b(\d+)(?:st|nd|rd|th)\b", lambda m: ordinal_words(int(m.group(1))), text)
    text = re.sub(r"\b(\d{1,2})\s?(am|pm)\b", lambda m: m.group(1) + " " + m.group(2).upper(), text, flags=re.I)
    text = re.sub(r"(?<![\d.,£$€])(\d{1,2})p\b", r"\1 pence", text)
    text = re.sub(r"\b24/7\b", "twenty-four seven", text)
    text = re.sub(r"([£$€])\s?(\d[\d,]*(?:\.\d+)?)(bn|[kKm])?\b", _money, text)
    text = re.sub(r"(\d[\d,]*(?:\.\d+)?)\s?%", lambda m: _decimal(m.group(1)) + " percent", text)
    text = re.sub(r"\b(\d+(?:\.\d+)?)\s?[x×](?![A-Za-z0-9])", lambda m: _decimal(m.group(1)) + " times", text)
    text = re.sub(r"\b(\d[\d,]*(?:\.\d+)?)\s?(%s)\b" % "|".join(UNITS),
                  lambda m: _decimal(m.group(1)) + " " + UNITS[m.group(2)], text)
    text = re.sub(r"(?<![\w,.£$€])(19\d\d|20\d\d)(?![\w%]|[.,]\d)", lambda m: year_words(int(m.group(1))), text)
    text = re.sub(r"(?<=\d)(?=[A-Za-z])|(?<=[A-Za-z])(?=\d)", " ", text)  # 1080p, A4
    text = re.sub(r"\d[\d,]*(?:\.\d+)?", lambda m: _decimal(m.group(0).rstrip(",")) + ("," if m.group(0).endswith(",") else ""), text)
    text = text.replace("&", " and ").replace("+", " plus ")
    return re.sub(r"\s+", " ", text).strip()


def words(text: str) -> list[str]:
    """Spoken words. Hyphenated parts count separately (forty-nine is two words)."""
    return re.findall(r"[A-Za-zÀ-ÿ]+(?:['’][A-Za-zÀ-ÿ]+)*", spoken_form(text))


def is_initialism(word: str) -> bool:
    if len(word) < 2 or not word.isupper() or word in SHORT_WORDS:
        return False
    return len(word) <= 3 or not re.search(r"[AEIOUY]", word)


_EXCEPTIONS = {
    "business": 2, "every": 2, "different": 2, "evening": 2, "everyone": 3, "everything": 3, "our": 1,
    "hour": 1, "idea": 3, "area": 3, "real": 1, "really": 2, "create": 2, "created": 3, "being": 2,
    "doing": 2, "going": 2, "quiet": 2, "science": 2, "video": 3, "radio": 3, "audio": 3, "media": 3,
    "something": 2, "sometimes": 2, "somewhere": 2, "people": 2, "simple": 2, "whole": 1, "once": 1,
    "the": 1, "recipe": 3, "coffee": 2, "eye": 1, "aisle": 1, "queue": 1,
}


def syllables_heuristic(word: str) -> int:
    lower = word.lower().replace("’", "'")
    if is_initialism(word):
        return sum(3 if c == "W" else 1 for c in word)
    if lower in _EXCEPTIONS:
        return _EXCEPTIONS[lower]
    stem = re.sub(r"'(s|re|ve|ll|d|m|t)$", "", lower)
    stem = re.sub(r"[^a-zà-ÿ]", "", stem)
    if not stem:
        return 1
    count = len(re.findall(r"[aeiouyà-ÿ]+", stem))
    if re.search(r"[^aeiouy]e$", stem) and not re.search(r"[^aeiouy]le$", stem):
        count -= 1  # silent final e: make, type
    if re.search(r"[^aeiouytd]ed$", stem) and not re.search(r"[^aeiouy]led$|[^aeiouy]red$", stem):
        count -= 1  # silent -ed: saved
    if re.search(r"[^aeiouyszxcg]es$", stem) and not re.search(r"(ch|sh)es$|[^aeiouy]les$", stem):
        count -= 1  # silent -es: makes
    count += len(re.findall(r"(?<![tsc])ia(?!n\b)|(?<![tscx])io(?!u)|eo(?!u)|[aeiou]ing\b|ua(?!l?i)", stem))
    if re.search(r"[a-z]ely$|[a-z]ement(s)?$|[a-z]eful", stem) and re.search(r"[aeiouy][^aeiouy]+e(ly|ment|ful)", stem):
        count -= 1  # silent medial e: lovely, movement
    return max(1, count)


def load_cmudict() -> dict:
    try:
        import cmudict  # type: ignore
    except ImportError as problem:
        raise SystemExit("--cmudict needs the cmudict package: python -m pip install cmudict") from problem
    return cmudict.dict()


def syllables(text: str, dictionary: dict | None = None) -> int:
    total = 0
    for word in words(text):
        phones = (dictionary or {}).get(word.lower().replace("’", "'"))
        if phones and not is_initialism(word):
            total += sum(1 for p in phones[0] if p[-1].isdigit())
        else:
            total += syllables_heuristic(word)
    return total


# --- voice-over timing ----------------------------------------------------------
def resolve_pace(pace) -> tuple[float, float]:
    """Return (words per minute, syllables per second) from a preset, number or calibration."""
    if isinstance(pace, dict):
        wpm = float(pace["wpm"])
        rate = float(pace.get("syl_per_s", wpm * SYLLABLES_PER_WORD / 60))
    else:
        if isinstance(pace, str) and pace not in PACES:
            try:
                pace = float(pace)
            except ValueError:
                raise ValueError(f"unknown pace {pace!r}; use one of {', '.join(PACES)} or a words-per-minute number")
        wpm = float(PACES.get(pace, pace))
        rate = wpm * SYLLABLES_PER_WORD / 60
    if wpm <= 0 or rate <= 0:
        raise ValueError("pace must be positive")
    return wpm, rate


def sentence_breaks(text: str) -> int:
    """Sentence ends that are followed by more speech in the same line."""
    return len(re.findall(r"[.!?…]+(?=\s+\S)", re.sub(ABBREVIATIONS, r"\1", text)))


def pause_seconds(text: str, sentence_pause: float = SENTENCE_PAUSE) -> float:
    tags = sum(float(v) for v in re.findall(r"\[\s*(\d+(?:\.\d+)?)\s*s?\s*\]", text))
    bare = re.sub(r"\[[^\]]*\]", "", text)
    return tags + sentence_breaks(bare) * sentence_pause


def estimate(text: str, pace="standard", dictionary: dict | None = None, spoken: str | None = None,
             sentence_pause: float = SENTENCE_PAUSE) -> dict:
    """Duration of a line. The longer of the word-based and syllable-based figures is used."""
    said = spoken if spoken else text
    if isinstance(pace, dict):
        sentence_pause = float(pace.get("sentence_pause_s", sentence_pause))
    wpm, rate = resolve_pace(pace)
    n_words, n_syllables = len(words(said)), syllables(said, dictionary)
    pauses = pause_seconds(said, sentence_pause)
    by_words = n_words * 60 / wpm
    by_syllables = n_syllables / rate
    return {"words": n_words, "syllables": n_syllables, "pause_s": round(pauses, 3),
            "by_words_s": round(by_words + pauses, 3), "by_syllables_s": round(by_syllables + pauses, 3),
            "seconds": round(max(by_words, by_syllables) + pauses, 3), "wpm": wpm}


# --- the spot file --------------------------------------------------------------
def load_spot(path: str | Path) -> dict:
    path = Path(path)
    try:
        spot = json.loads(path.read_text(encoding="utf-8-sig"))
    except FileNotFoundError:
        raise ValueError(f"no such file: {path}")
    except json.JSONDecodeError as problem:
        raise ValueError(f"{path.name} is not valid JSON: {problem}")
    return validate_spot(spot)


def validate_spot(spot: dict) -> dict:
    if not isinstance(spot, dict):
        raise ValueError("the spot file must be a JSON object")
    duration = spot.get("duration_s")
    if not isinstance(duration, (int, float)) or duration <= 0:
        raise ValueError("duration_s must be a positive number")
    spot.setdefault("fps", 25)
    try:
        spot["fps"] = float(Fraction(str(spot["fps"])))  # accepts 25, 23.976 or "30000/1001"
    except (ValueError, ZeroDivisionError):
        raise ValueError(f"fps must be a number or a fraction such as \"30000/1001\", not {spot['fps']!r}")
    if spot["fps"] <= 0:
        raise ValueError("fps must be positive")
    spot.setdefault("vo", [])
    spot.setdefault("supers", [])
    spot.setdefault("claims", [])
    for kind, start, end in (("vo", "start", "end"), ("supers", "in", "out")):
        seen = set()
        for index, item in enumerate(spot[kind]):
            item.setdefault("id", f"{kind}{index + 1}")
            if item["id"] in seen:
                raise ValueError(f"duplicate {kind} id {item['id']!r}")
            seen.add(item["id"])
            for key in (start, end, "text"):
                if key not in item:
                    raise ValueError(f"{kind} {item['id']}: missing {key!r}")
            for key in (start, end):
                if isinstance(item[key], bool) or not isinstance(item[key], (int, float)):
                    raise ValueError(f"{kind} {item['id']}: {key} must be a number of seconds, not {item[key]!r}")
            if not item[end] > item[start]:
                raise ValueError(f"{kind} {item['id']}: {end} must be later than {start}")
    return spot
