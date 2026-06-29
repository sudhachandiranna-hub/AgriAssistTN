from __future__ import annotations

import base64
import json
import re
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://www.tn.gov.in"
LIST_URL = f"{BASE_URL}/scheme_list.php?dep_id=Mg=="
DETAIL_URL_TMPL = f"{BASE_URL}/scheme_details.php?id={{encoded_id}}"

OUTPUT_PATH = Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "tn_agri_schemes.json"
UNFILTERED_OUTPUT_PATH = (
    Path(__file__).resolve().parent.parent.parent / "data" / "raw" / "tn_agri_schemes_all54_unfiltered.json"
)


KEEP_BENEFICIARIES = {"Farmers"}


EXCLUDE_SCHEME_IDS = {"168"}

# Be polite to a government server: identify ourselves, throttle requests.
HEADERS = {
    "User-Agent": "AgriAssist-TN-Buildathon-Bot/1.0 (educational project; "
    "contact via project repo)"
}
REQUEST_DELAY_SECONDS = 0.5
REQUEST_TIMEOUT_SECONDS = 20


ELIGIBILITY_SUBFIELDS = {"Income", "Age From", "Age To", "Community"}


def fetch_scheme_links() -> list[tuple[str, str]]:
    """Return [(encoded_id, scheme_name), ...] for every scheme on the list page."""
    resp = requests.get(LIST_URL, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")

    links: list[tuple[str, str]] = []
    seen_ids: set[str] = set()
    for a in soup.find_all("a", href=True):
        m = re.search(r"scheme_details\.php\?id=([A-Za-z0-9+/=]+)", a["href"])
        if not m:
            continue
        encoded_id = m.group(1)
        if encoded_id in seen_ids:
            continue
        seen_ids.add(encoded_id)
        name = a.get_text(strip=True)
        links.append((encoded_id, name))
    return links


def parse_detail_page(html: str, scheme_id: str, list_name: str) -> dict | None:
    """Replicates the browser-side parser logic 1:1 (same field names)."""
    soup = BeautifulSoup(html, "lxml")

    title_td = None
    for td in soup.find_all("td"):
        if re.search(r"Scheme Title/Name\s*:", td.get_text()):
            title_td = td
            break
    if title_td is None:
        return None

    table = title_td.find_parent("table")
    if table is None:
        return None

    record: dict[str, str] = {"scheme_id": scheme_id, "list_name": list_name}
    in_elig = False

    for tr in table.find_all("tr"):
        cells = tr.find_all("td")
        if len(cells) == 1:
            text = re.sub(r"\s+", " ", cells[0].get_text()).strip()
            if re.match(r"^Eligibility criteria\s*:?$", text, re.IGNORECASE):
                in_elig = True
            continue
        if len(cells) >= 2:
            label = re.sub(r"\s+", " ", cells[0].get_text()).strip().rstrip(": ")
            value = re.sub(r"\s+", " ", cells[1].get_text()).strip()
            if in_elig and label in ELIGIBILITY_SUBFIELDS:
                record[f"eligibility_{label}"] = value
            else:
                in_elig = False
                record[label] = value

    return record


def scrape_all() -> list[dict]:
    links = fetch_scheme_links()
    print(f"Found {len(links)} schemes on the list page.")

    results: list[dict] = []
    errors: list[tuple[str, str]] = []

    for i, (encoded_id, name) in enumerate(links, start=1):
        detail_url = DETAIL_URL_TMPL.format(encoded_id=encoded_id)
        try:
            decoded_id = base64.b64decode(encoded_id).decode("utf-8")
        except Exception:
            decoded_id = encoded_id

        try:
            resp = requests.get(detail_url, headers=HEADERS, timeout=REQUEST_TIMEOUT_SECONDS)
            resp.raise_for_status()
            record = parse_detail_page(resp.text, decoded_id, name)
            if record is None:
                errors.append((decoded_id, "could not find Scheme Title/Name table"))
                continue
            record["source_url"] = detail_url
            results.append(record)
            print(f"  [{i}/{len(links)}] OK  scheme_id={decoded_id}  {name}")
        except requests.RequestException as exc:
            errors.append((decoded_id, str(exc)))
            print(f"  [{i}/{len(links)}] FAIL scheme_id={decoded_id}  {exc}")

        time.sleep(REQUEST_DELAY_SECONDS)

    if errors:
        print(f"\n{len(errors)} scheme(s) failed to scrape:")
        for sid, msg in errors:
            print(f"  - {sid}: {msg}")

    return results


def main() -> None:
    results = scrape_all()
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)

    UNFILTERED_OUTPUT_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\nWrote {len(results)} scheme records (unfiltered) to {UNFILTERED_OUTPUT_PATH}")

    filtered = [
        r
        for r in results
        if r.get("Beneficiaries") in KEEP_BENEFICIARIES and r.get("scheme_id") not in EXCLUDE_SCHEME_IDS
    ]
    dropped = len(results) - len(filtered)
    OUTPUT_PATH.write_text(json.dumps(filtered, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Wrote {len(filtered)} farmer-beneficiary scheme records to {OUTPUT_PATH} ({dropped} MSME/non-farmer/mislabeled records filtered out)")


if __name__ == "__main__":
    main()
