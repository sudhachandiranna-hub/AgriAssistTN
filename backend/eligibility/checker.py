
from __future__ import annotations

import re
from dataclasses import dataclass
from enum import Enum


TN_DISTRICTS = [
    "Ariyalur", "Chengalpattu", "Chennai", "Coimbatore", "Cuddalore",
    "Dharmapuri", "Dindigul", "Erode", "Kallakurichi", "Kanchipuram",
    "Kanyakumari", "Karur", "Krishnagiri", "Madurai", "Mayiladuthurai",
    "Nagapattinam", "Namakkal", "Nilgiris", "Perambalur", "Pudukkottai",
    "Ramanathapuram", "Ranipet", "Salem", "Sivaganga", "Tenkasi",
    "Thanjavur", "Theni", "Thoothukudi", "Tiruchirappalli", "Tirunelveli",
    "Tirupathur", "Tiruppur", "Tiruvallur", "Tiruvannamalai", "Tiruvarur",
    "Vellore", "Viluppuram", "Virudhunagar",
]


KNOWN_CROPS = [
    "paddy", "rice", "maize", "groundnut", "pulses", "cotton",
    "sugarcane", "millet", "cumbu", "ragi", "banana", "turmeric",
    "chillies", "oilseeds", "vegetables", "coconut", "mango", "cereals",
]

# "paddy" (the crop in the field) and "rice" (the milled grain) are the
# same crop under two different names. tn.gov.in scheme text almost
# always says "paddy"; a rewritten query/profile can easily say "rice"
# instead (it's the more common everyday word) -- without this map, a
# profile.crop of "rice" would hard-block a scheme whose eligibility
# text only says "paddy", even though it's exactly the scheme being
# asked about. Canonicalize both sides to "paddy" before comparing.
_CROP_SYNONYMS = {
    "rice": "paddy",
}


def _canonical_crop(crop: str) -> str:
    crop = crop.strip().lower()
    return _CROP_SYNONYMS.get(crop, crop)


_ACRE_TO_HECTARE = 0.4047


class Verdict(str, Enum):
    ELIGIBLE = "eligible"
    NOT_ELIGIBLE = "not_eligible"
    UNCERTAIN = "uncertain"


@dataclass
class FarmerProfile:

    district: str = ""
    crop: str = ""
    gender: str = ""  # "male" | "female" | "" (unknown) -- informational only, never gates
    land_size_acres: float | None = None


@dataclass
class EligibilityResult:
    scheme_id: str
    scheme_name: str
    verdict: Verdict
    matched: list[str]
    blocked_by: list[str]
    notes: list[str]  # preference/quota info -- informational, never gates


def _find_district_list(text: str) -> list[str]:
    return [d for d in TN_DISTRICTS if re.search(rf"\b{re.escape(d)}\b", text, re.IGNORECASE)]


def _find_crop_mentions(text: str) -> list[str]:
    return [c for c in KNOWN_CROPS if re.search(rf"\b{re.escape(c)}\b", text, re.IGNORECASE)]


def _find_land_cap_hectares(text: str) -> float | None:
    pattern = r"(?:less than|up\s*to|upto|maximum of|not exceeding|within)\s+([\d.]+)\s*(hectares?|ha\b|acres?)"
    m = re.search(pattern, text, re.IGNORECASE)
    if not m:
        return None
    value = float(m.group(1))
    unit = m.group(2).lower()
    return value * _ACRE_TO_HECTARE if unit.startswith("acre") else value


_PREFERENCE_MARKERS = ("preference will be given", "priority", "preference is given")
_SOFT_CATEGORY_WORDS = ("sc/st", "sc /st", "farm women", "women farmer", "marginal", "small farmer", "small/marginal")


def _find_preference_notes(text: str) -> list[str]:
    notes = []
    for sentence in re.split(r"(?<=[.])\s+", text):
        lower = sentence.lower()
        looks_like_preference = any(marker in lower for marker in _PREFERENCE_MARKERS)
        looks_like_quota = "%" in sentence and any(word in lower for word in _SOFT_CATEGORY_WORDS)
        if looks_like_preference or looks_like_quota:
            notes.append(sentence.strip())
    return notes


class EligibilityChecker:
    def check(self, profile: FarmerProfile, scheme_id: str, scheme_name: str, eligibility_text: str) -> EligibilityResult:
        matched: list[str] = []
        blocked_by: list[str] = []

        districts_in_text = _find_district_list(eligibility_text)
        if districts_in_text:
            if profile.district and profile.district.strip().lower() in [d.lower() for d in districts_in_text]:
                matched.append(f"Available in your district ({profile.district}).")
            elif profile.district:
                shown = ", ".join(districts_in_text[:5]) + ("..." if len(districts_in_text) > 5 else "")
                blocked_by.append(
                    f"Restricted to {len(districts_in_text)} district(s) ({shown}); {profile.district} is not listed."
                )
            # if profile.district is unknown/blank, we don't gate on it

        crops_in_text = _find_crop_mentions(eligibility_text)
        if crops_in_text:
            canonical_crops_in_text = {_canonical_crop(c) for c in crops_in_text}
            if profile.crop and _canonical_crop(profile.crop) in canonical_crops_in_text:
                matched.append(f"Open to {profile.crop} growers.")
            elif profile.crop:
                blocked_by.append(
                    f"Scheme text names a different crop ({', '.join(crops_in_text)}), not {profile.crop}."
                )

        cap_hectares = _find_land_cap_hectares(eligibility_text)
        if cap_hectares is not None and profile.land_size_acres is not None:
            farmer_hectares = profile.land_size_acres * _ACRE_TO_HECTARE
            if farmer_hectares <= cap_hectares:
                matched.append(f"Your land size ({profile.land_size_acres} acres) is within the {cap_hectares:.1f} ha cap.")
            else:
                blocked_by.append(f"Capped at {cap_hectares:.1f} ha; your {profile.land_size_acres} acres exceeds it.")

        notes = _find_preference_notes(eligibility_text)

        has_any_hard_constraint = bool(districts_in_text or crops_in_text or cap_hectares is not None)

        if blocked_by:
            verdict = Verdict.NOT_ELIGIBLE
        elif matched or not has_any_hard_constraint:
            verdict = Verdict.ELIGIBLE
        else:
            verdict = Verdict.UNCERTAIN

        return EligibilityResult(
            scheme_id=scheme_id,
            scheme_name=scheme_name,
            verdict=verdict,
            matched=matched,
            blocked_by=blocked_by,
            notes=notes,
        )

    def check_all(self, profile: FarmerProfile, eligibility_chunks: list[dict]) -> list[EligibilityResult]:
        """Batch helper -- one EligibilityResult per scheme's eligibility
        chunk (pass chunks already filtered to field_type == "eligibility")."""
        return [
            self.check(profile, c["scheme_id"], c["scheme_name"], c["text"])
            for c in eligibility_chunks
        ]
