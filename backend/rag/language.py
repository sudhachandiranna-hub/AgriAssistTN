
from __future__ import annotations

from enum import Enum

_TAMIL_RANGE_START = 0x0B80
_TAMIL_RANGE_END = 0x0BFF


class Language(str, Enum):
    """str subclass so Language.TAMIL == "tamil" works directly --
    handy for logging, JSON, and equality checks without .value everywhere."""

    ENGLISH = "english"
    TAMIL = "tamil"
    MIXED = "mixed"  # both scripts present, e.g. "எனக்கு 2 acres இருக்கு"


def detect_language(text: str) -> Language:
    """Classify text as Tamil, English, or Mixed by checking which
    Unicode block each letter belongs to. Digits, spaces, and
    punctuation are script-neutral and don't count toward either side
    -- "2026" or "?" shouldn't tip a Tamil sentence into "mixed"."""
    has_tamil = False
    has_latin = False

    for ch in text:
        code_point = ord(ch)
        if _TAMIL_RANGE_START <= code_point <= _TAMIL_RANGE_END:
            has_tamil = True
        elif ch.isalpha():  # any letter outside the Tamil block: covers
            has_latin = True  # English A-Z/a-z (and would catch other
            # Latin-script text too, but this project only ever sees
            # Tamil or English from real farmer queries).

    if has_tamil and has_latin:
        return Language.MIXED
    if has_tamil:
        return Language.TAMIL
    return Language.ENGLISH
