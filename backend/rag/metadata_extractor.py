
from __future__ import annotations

import re

from backend.eligibility.checker import KNOWN_CROPS, TN_DISTRICTS, FarmerProfile

_HECTARE_TO_ACRE = 2.471

_LAND_SIZE_PATTERN = re.compile(r"([\d.]+)\s*(acres?|hectares?|ha\b)", re.IGNORECASE)
_FEMALE_WORDS = ("woman", "women", "female")


def _detect_gender(lower_text: str) -> str:
    if any(w in lower_text for w in _FEMALE_WORDS):
        return "female"
    if re.search(r"\bmale\b", lower_text) or re.search(r"\bman\b", lower_text):
        return "male"
    return ""


def extract_profile(text: str) -> FarmerProfile:
    district = next((d for d in TN_DISTRICTS if re.search(rf"\b{re.escape(d)}\b", text, re.IGNORECASE)), "")
    crop = next((c for c in KNOWN_CROPS if re.search(rf"\b{re.escape(c)}\b", text, re.IGNORECASE)), "")

    land_size_acres = None
    match = _LAND_SIZE_PATTERN.search(text)
    if match:
        value = float(match.group(1))
        unit = match.group(2).lower()
        is_hectare = unit.startswith("hectare") or unit == "ha"
        land_size_acres = value * _HECTARE_TO_ACRE if is_hectare else value

    gender = _detect_gender(text.lower())

    return FarmerProfile(district=district, crop=crop, gender=gender, land_size_acres=land_size_acres)