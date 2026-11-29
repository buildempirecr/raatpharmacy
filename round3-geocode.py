#!/usr/bin/env python3
"""Round 3 geocoding retry, v2 (29 Nov 2026).

Retries Nominatim for every pharmacy without lat/lng. A point is accepted
only on a confident name+address match — never an area-centre guess:
  * the result must lie inside the Dhaka metro bounding box
  * its display name must contain the pharmacy's chain name, AND
  * its display name must contain the area name or a distinctive address
    token (road/market/sector/building name, 4+ chars), AND
  * its display name must contain a branch token from the pharmacy's own
    name (the part after the dash), or a distinctive address token
  * branch numbers must agree: a "Gulshan 2" entry must not accept a
    "Gulshan 1" point (same for Mirpur 11 vs 10, Sector 12 vs 13, Unit 1 vs 2)

WHY three query forms: the first version sent the full name + full
address in one query and Nominatim returned nothing for all 57 tries
(the long address string defeats its parser), while a short
"Lazz Pharma Gulshan 1, Dhaka" query returns the right POI. So each
pharmacy is tried with (A) its branch name + area, (B) chain + first
distinctive address segment, (C) chain + area — stopping at the first
confident match. One request per second (Nominatim usage policy).
"""
import json
import re
import time
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "pharmacies.json"

# Dhaka metro bounding box (excludes Narsingdi on purpose: its lon is ~90.72).
LAT_MIN, LAT_MAX = 23.65, 23.95
LON_MIN, LON_MAX = 90.28, 90.55

STOPWORDS = {
    "dhaka", "road", "house", "block", "floor", "ground", "plaza", "market",
    "avenue", "street", "lane", "gate", "super", "centre", "center", "tower",
    "complex", "hospital", "pharmacy", "pharma", "medical", "college",
    "building", "shop", "sector", "north", "south", "east", "west", "main",
    "near", "beside", "opposite",
}
# Generic words in a branch label that prove nothing on their own.
# "market" matters here: every Gulshan Islamia sits in a "... Market"
# (Habib Super Market, Bhabon Market, Rob Super Market), so letting
# "market" count as a branch token let Bhabon and Zahed accept the
# Habib point. Same for "plaza" / "tower" / "super".
GENERIC_BRANCH_WORDS = {
    "unit", "branch", "hospital", "pharmacy", "corner", "medicine",
    "specialized", "diagnostic", "consultation", "center", "centre",
    "model", "medical", "college", "market", "super", "plaza", "tower",
}

CHAIN_FRAGMENTS = {
    "Lazz Pharma": ["lazz"],
    "Islamia Pharmacy": ["islamia"],
    "Popular Medicine Corner": ["popular"],
    "IBN SINA Pharmacy": ["ibn sina", "ibn-e-sina", "ibne sina"],
    "Tamanna Pharmacy": ["tamanna"],
    "Care Pharmacy": ["care pharmacy"],
    "Prescription Aid": ["prescription aid"],
    "WellLife Pharmacy": ["welllife"],
    "Green Life Hospital": ["green life"],
    "Khidmah Hospital": ["khidmah"],
    "Square Hospital": ["square"],
    "Evercare Hospital": ["evercare"],
    "United Hospital": ["united"],
    "24 Hour Pharmacy": ["24 hour"],
    "Green Life Pharmacy": ["green life"],
    "Lifeline Pharmacy": ["lifeline"],
    "Labaid Specialized Hospital": ["labaid", "lab aid"],
    "Dhaka Central International Medical College & Hospital": ["dhaka central"],
    "MH Samorita Hospital": ["samorita"],
    "Holy Family Red Crescent Medical College Hospital": ["holy family"],
    "Bangladesh Pharmacy": ["bangladesh pharmacy"],
    "Sadiya Pharmacy": ["sadiya"],
    "Dhaka Pharmacy": ["dhaka pharmacy"],
    "Bangladesh Specialized Hospital": ["bangladesh specialized"],
}


def tokens(text):
    return re.findall(r"[a-z0-9]+", (text or "").lower())


def address_tokens(address):
    # Alphabetic words only: pure-digit tokens are postcodes / house
    # numbers ("1212" is shared by every Gulshan branch, so it let
    # Bhabon and Zahed accept the Habib point). 3+ letters so short
    # proper names ("Rob") still count.
    return [t for t in tokens(address)
            if len(t) >= 3 and t not in STOPWORDS and any(c.isalpha() for c in t)]


def branch_label(name):
    """The part after the dash: 'Gulshan 1', 'Zahed Plaza', 'Unit 2' ..."""
    return name.split("—", 1)[1].strip() if "—" in name else ""


def branch_tokens(name):
    label = branch_label(name)
    return [t for t in tokens(label) if len(t) >= 3 and t not in GENERIC_BRANCH_WORDS]


def numbered_spots(text):
    """Numbers tied to an area/sector/unit word, e.g. {'gulshan': {'1'}}."""
    found = {}
    for word, num in re.findall(r"(gulshan|mirpur|uttara|sector|unit|block)\s*[- ]?(\d+)", (text or "").lower()):
        found.setdefault(word, set()).add(num)
    return found


def confident_match(pharmacy, result):
    display = result.get("display_name", "").lower()
    lat = float(result.get("lat", 0))
    lon = float(result.get("lon", 0))
    if not (LAT_MIN <= lat <= LAT_MAX and LON_MIN <= lon <= LON_MAX):
        return None
    fragments = CHAIN_FRAGMENTS.get(pharmacy.get("chain") or "", [])
    if fragments and not any(f in display for f in fragments):
        return None
    area = (pharmacy.get("area") or "").lower()
    area_hit = bool(area) and area in display
    # Address tokens must NOT include the area name itself: "gulshan"
    # as an address token made addr_hit trivially true whenever the area
    # matched, which let islamia-bhabon and islamia-zahed accept the
    # Habib (Gulshan-1) point — the branch-token check below was vacuous.
    area_words = set(tokens(pharmacy.get("area") or ""))
    addr_hit = any(
        t in display
        for t in address_tokens(pharmacy.get("address") or "")
        if t not in area_words
    )
    if not (area_hit or addr_hit):
        return None
    # Branch token or a non-area address token must confirm WHICH branch
    # this is — the area alone never does (all four Gulshan Islamias
    # share it).
    if branch_tokens(pharmacy.get("name") or ""):
        if not (any(t in display for t in branch_tokens(pharmacy["name"])) or addr_hit):
            return None
    # Branch numbers must agree (Gulshan 2 must not take Gulshan 1's point).
    label_spots = numbered_spots(branch_label(pharmacy.get("name") or ""))
    display_spots = numbered_spots(display)
    for word, nums in label_spots.items():
        if word in display_spots and not (nums & display_spots[word]):
            return None
    return (lat, lon, display)


def search(query):
    url = ("https://nominatim.openstreetmap.org/search?format=json&limit=5&"
           + urllib.parse.urlencode({"q": query}))
    req = urllib.request.Request(url, headers={"User-Agent": "RaatPharmacy/1.0 (research; contact gmking147@gmail.com)"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def first_distinctive_segment(address):
    """First comma segment that names a place, not a house/shop number."""
    for segment in (address or "").split(","):
        seg = segment.strip()
        low = seg.lower()
        if not seg or low.startswith(("house", "shop", "plot", "flat", "level", "room", "ground")):
            continue
        if re.search(r"[a-z]", low) and len(seg) >= 4:
            return seg
    return None


def geocode(pharmacy):
    name = (pharmacy["name"] or "").replace("—", " ").replace("(", " ").replace(")", " ")
    area = pharmacy.get("area") or ""
    chain = pharmacy.get("chain") or ""
    queries = [
        (f"{name}, {area}, Dhaka, Bangladesh", "name+area"),
        (f"{chain} {first_distinctive_segment(pharmacy.get('address') or '')}, Dhaka, Bangladesh"
         if first_distinctive_segment(pharmacy.get("address") or "") else None, "chain+place"),
        (f"{chain} {area}, Dhaka, Bangladesh", "chain+area"),
    ]
    for query, form in queries:
        if not query:
            continue
        try:
            results = search(query)
        except Exception:
            return None
        time.sleep(1.1)
        for result in results:
            match = confident_match(pharmacy, result)
            if match:
                return match + (form,)
    return None


def main():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    missing = [p for p in data["pharmacies"] if not p.get("lat")]
    print(f"to geocode: {len(missing)}", flush=True)
    gained = []
    for i, p in enumerate(missing):
        try:
            match = geocode(p)
        except Exception as exc:  # network error: skip, never invent
            print(f"[{i+1}/{len(missing)}] {p['id']}: ERROR {exc}", flush=True)
            match = None
        if match:
            lat, lon, display, form = match
            p["lat"] = round(lat, 7)
            p["lng"] = round(lon, 7)
            gained.append(p["id"])
            print(f"[{i+1}/{len(missing)}] {p['id']}: {lat:.5f},{lon:.5f} via {form} <- {display[:100]}", flush=True)
        else:
            print(f"[{i+1}/{len(missing)}] {p['id']}: no confident match", flush=True)
    DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"GAINED {len(gained)}: {gained}", flush=True)


if __name__ == "__main__":
    main()
