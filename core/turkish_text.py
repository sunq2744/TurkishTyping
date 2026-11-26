"""Turkish-aware text processing, casing, Unicode normalization, and Q-row metrics."""

from __future__ import annotations

import unicodedata
from typing import Dict, Any

# Explicit Turkish case conversion tables (never rely on ASCII i/I defaults)
_TR_LOWER_MAP = str.maketrans({
    "İ": "i",
    "I": "ı",
    "Ç": "ç",
    "Ğ": "ğ",
    "Ö": "ö",
    "Ş": "ş",
    "Ü": "ü",
})

_TR_UPPER_MAP = str.maketrans({
    "i": "İ",
    "ı": "I",
    "ç": "Ç",
    "ğ": "Ğ",
    "ö": "Ö",
    "ş": "Ş",
    "ü": "Ü",
})

TOP_ROW_CHARS = frozenset("qwertyuıopğü")
HOME_ROW_CHARS = frozenset("asdfghjklşi")
BOTTOM_ROW_CHARS = frozenset("zxcvbnmöç")
ALL_TR_Q_LETTERS = TOP_ROW_CHARS | HOME_ROW_CHARS | BOTTOM_ROW_CHARS
TURKISH_UNIQUE_CHARS = frozenset("çğıiöşüÇĞIİÖŞÜ")
RARE_LOAN_CHARS = frozenset("qwxQWX")

LEFT_HAND_CHARS = frozenset("qwertasdfgzxcvb\"12345!'^+%<>|")
RIGHT_HAND_CHARS = frozenset("yuıopğühjklşibnmöç.,:;67890*-&/()=?_[]{}")

CHAR_FINGER_MAP: Dict[str, str] = {
    "q": "L_PINKY", "a": "L_PINKY", "z": "L_PINKY", "<": "L_PINKY", ">": "L_PINKY", "|": "L_PINKY", "1": "L_PINKY", "\"": "L_PINKY",
    "w": "L_RING", "s": "L_RING", "x": "L_RING", "2": "L_RING",
    "e": "L_MIDDLE", "d": "L_MIDDLE", "c": "L_MIDDLE", "3": "L_MIDDLE",
    "r": "L_INDEX", "t": "L_INDEX", "f": "L_INDEX", "g": "L_INDEX", "v": "L_INDEX", "b": "L_INDEX", "4": "L_INDEX", "5": "L_INDEX",
    "y": "R_INDEX", "u": "R_INDEX", "h": "R_INDEX", "j": "R_INDEX", "n": "R_INDEX", "m": "R_INDEX", "6": "R_INDEX", "7": "R_INDEX",
    "ı": "R_MIDDLE", "k": "R_MIDDLE", "ö": "R_MIDDLE", "8": "R_MIDDLE",
    "o": "R_RING", "l": "R_RING", "ç": "R_RING", "9": "R_RING",
    "p": "R_PINKY", "ğ": "R_PINKY", "ü": "R_PINKY", "ş": "R_PINKY", "i": "R_PINKY",
    ",": "R_PINKY", ";": "R_PINKY", ".": "R_PINKY", ":": "R_PINKY", "0": "R_PINKY", "*": "R_PINKY", "-": "R_PINKY",
    " ": "THUMB",
}


def normalize_tr(text: str) -> str:
    """Normalize text to Unicode NFC while preserving dotted/dotless Turkish I."""
    if not text:
        return ""
    # Handle decomposed 'i' + combining dot above -> 'i' or 'I' + combining dot above -> 'İ'
    norm = unicodedata.normalize("NFC", text)
    # Guard against 'i\u0307' sequence produced by non-Turkish upper/lower routines
    norm = norm.replace("i\u0307", "i").replace("I\u0307", "İ")
    return norm


def tr_lower(text: str) -> str:
    """Convert text to lowercase using exact Turkish rules (İ->i, I->ı)."""
    norm = normalize_tr(text)
    return norm.translate(_TR_LOWER_MAP).lower().replace("i\u0307", "i")


def tr_upper(text: str) -> str:
    """Convert text to uppercase using exact Turkish rules (i->İ, ı->I)."""
    norm = normalize_tr(text)
    return norm.translate(_TR_UPPER_MAP).upper()


def tr_capitalize(text: str) -> str:
    """Capitalize the first character using Turkish rules."""
    norm = normalize_tr(text)
    if not norm:
        return ""
    return tr_upper(norm[0]) + tr_lower(norm[1:])


def is_turkish_upper(ch: str) -> bool:
    """Check if single character is uppercase in Turkish."""
    if not ch:
        return False
    if ch in ("İ", "I", "Ç", "Ğ", "Ö", "Ş", "Ü"):
        return True
    if ch in ("i", "ı", "ç", "ğ", "ö", "ş", "ü"):
        return False
    return ch.isupper()


def analyze_word_metrics(word: str) -> Dict[str, Any]:
    """Compute physical Turkish Q row counts, ratios, hand balance, and finger mapping."""
    norm = normalize_tr(word)
    lowered = tr_lower(norm)
    length = len(norm)
    if length == 0:
        raise ValueError("Word cannot be empty")

    if norm == lowered:
        case_type = "lower"
    elif norm == tr_capitalize(norm):
        case_type = "capitalized"
    elif norm == tr_upper(norm):
        case_type = "upper"
    else:
        case_type = "mixed"

    char_counts: Dict[str, int] = {}
    fingers: Dict[str, int] = {}
    home_count = 0
    top_count = 0
    bottom_count = 0
    left_count = 0
    right_count = 0

    for ch in lowered:
        char_counts[ch] = char_counts.get(ch, 0) + 1
        if ch in HOME_ROW_CHARS:
            home_count += 1
        elif ch in TOP_ROW_CHARS:
            top_count += 1
        elif ch in BOTTOM_ROW_CHARS:
            bottom_count += 1

        if ch in LEFT_HAND_CHARS:
            left_count += 1
        elif ch in RIGHT_HAND_CHARS:
            right_count += 1

        fg = CHAR_FINGER_MAP.get(ch, "OTHER")
        fingers[fg] = fingers.get(fg, 0) + 1

    letter_total = home_count + top_count + bottom_count
    only_letters = letter_total == length

    if only_letters and home_count == length:
        row_class = "home_only"
    elif only_letters and top_count == length:
        row_class = "top_only"
    elif only_letters and bottom_count == length:
        row_class = "bottom_only"
    elif only_letters and bottom_count == 0 and (home_count + top_count) == length:
        row_class = "home_top"
    else:
        row_class = "full"

    hand_total = max(1, left_count + right_count)
    return {
        "word": norm,
        "normalized": norm,
        "length": length,
        "case_type": case_type,
        "unique_chars": "".join(sorted(char_counts.keys())),
        "char_counts": char_counts,
        "home_count": home_count,
        "top_count": top_count,
        "bottom_count": bottom_count,
        "home_ratio": round(home_count / length, 4),
        "top_ratio": round(top_count / length, 4),
        "bottom_ratio": round(bottom_count / length, 4),
        "left_ratio": round(left_count / hand_total, 4),
        "right_ratio": round(right_count / hand_total, 4),
        "fingers": fingers,
        "row_class": row_class,
        "has_loan_chars": any(c in RARE_LOAN_CHARS for c in norm),
        "has_turkish_special": any(c in TURKISH_UNIQUE_CHARS for c in norm),
    }
