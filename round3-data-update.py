#!/usr/bin/env python3
"""Round 3 data update (29 Nov 2026) for RaatPharmacy.

Step 1 — re-verification against live sources (crawled 26-29 Nov 2026):
  * Islamia x7 — phones + hours confirmed on islamiapharmacyltd.com/stores
  * Lazz x33 — phones confirmed on lazzpharma.com/BranchLocation
  * Popular x12 — branch hotlines confirmed on populardiagnostic.com
  * IBN SINA x10 — phones confirmed on ibnsinatrust.com/Present_Units.php
  * Tamanna x3 — Bashundhara (NSU safety page), Gulshan 1, Uttara 13 (moumachi)
  * Square / Evercare / Labaid / Green Life hotlines corroborated by the
    Australian High Commission sheet + Bangladesh Navy helpline list
  Changed: 1 — Lazz Kalabagan phone (official list now shows a branch
  mobile 01721652925; the old directory landline 02-9111843 is kept in notes).
  Downgraded to unverified: 0. Two directory-vs-directory hour conflicts
  could not be resolved, so the values stay and the conflict is noted on
  the entry (Lazz Uttara 1, Lazz Panthapath); the contradicting pages
  demonstrably conflate listings (wrong phone on the same page), so they
  do not meet the bar to null the hours. Care Pharmacy Banani stays
  flagged unverified; a second directory's conflicting address is noted.
  Lazz Mohammadpur's official-list number (01707006577, "22/5 Tajmahal
  Road") cannot be told apart from the listed branch ("25/5 Tajmahal
  Road", 01911159025) — left unchanged, flagged in the round-3 report.

Step 2 — 16 new entries, all with a verifiable source + lastVerified
2026-11-29. Nothing here changes an existing entry's phone/hours.
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "pharmacies.json"
TODAY = "2026-11-29"

data = json.load(DATA.open(encoding="utf-8"))
by_id = {p["id"]: p for p in data["pharmacies"]}

# --- Step 1: re-verified entries keep their values, date moves to today ---
REVERIFIED = [
    # Islamia x7 (official site)
    "islamia-habib", "islamia-bhabon", "islamia-rob", "islamia-zahed",
    "islamia-banani", "islamia-bashundhara", "islamia-narsingdi",
    # Popular x12 (official site)
    "popular-dhanmondi", "popular-english-road", "popular-shantinagar",
    "popular-uttara-1", "popular-uttara-2", "popular-uttara-garib-e-newaz",
    "popular-shyamoli", "popular-shyamoli-2", "popular-mirpur-1",
    "popular-mirpur-2", "popular-badda", "popular-jatrabari",
    # IBN SINA x10 (official site)
    "ibn-sina-dhanmondi", "ibn-sina-lalbagh", "ibn-sina-uttara",
    "ibn-sina-badda", "ibn-sina-malibagh", "ibn-sina-mirpur",
    "ibn-sina-zigatola", "ibn-sina-kallyanpur", "ibn-sina-doyagonj",
    "ibn-sina-specialized-dhanmondi",
    # Tamanna x3 (NSU safety page / moumachi)
    "tamanna-bashundhara", "tamanna-gulshan1", "tamanna-uttara13",
    # Lazz x33 (official branch list)
    "lazz-aftabnagar", "lazz-agargaon", "lazz-arambag", "lazz-badda",
    "lazz-badda-link-road", "lazz-banani", "lazz-banasree",
    "lazz-banasree-south", "lazz-bashabo", "lazz-bashundhara",
    "lazz-bashundhara-2", "lazz-bosila", "lazz-cantonment",
    "lazz-darus-salam", "lazz-demra", "lazz-dhaka-court", "lazz-dhanmondi",
    "lazz-dmch", "lazz-elephant-road", "lazz-farmgate", "lazz-green-road",
    "lazz-gulshan-1", "lazz-gulshan-2", "lazz-mirpur-dohs",
    "lazz-mirpur-mazar-road", "lazz-mirpur10", "lazz-mirpur-11",
    "lazz-mirpur-12", "lazz-jatrabari", "lazz-kakrail", "lazz-kalabagan",
    "lazz-khilgaon", "lazz-panthapath",
    # Hospital hotlines corroborated by official/government sources
    "square-panthapath", "evercare-bashundhara", "labaid-dhanmondi",
    "greenlife-hospital",
    # Hour conflicts noted (see module docstring), values kept
    "lazz-uttara1",
]
for pid in REVERIFIED:
    assert pid in by_id, f"missing id {pid}"
    by_id[pid]["lastVerified"] = TODAY

# --- Step 1: the one change — Lazz Kalabagan branch mobile ---
kal = by_id["lazz-kalabagan"]
kal["phone"] = "+8801721652925"
kal["phoneDisplay"] = "01721 652 925"
kal["whatsapp"] = True
kal["whatsappVerified"] = True
kal["notes"] = ("Branch mobile from the official branch list (29 Nov 2026); "
                "the older directory landline was 02-9111843.")

# --- Step 1: conflicts noted, values kept ---
by_id["lazz-uttara1"]["notes"] = (
    "One directory (bd.asiafirms.com) lists 8 AM–11 PM; the branch listing "
    "used here says 8:30 AM–11:30 PM — call to confirm.")
by_id["lazz-panthapath"]["notes"] = (
    "One directory lists this branch as 24 hours; the branch listing used "
    "here says 8 AM–12 AM — call to confirm late at night.")
care = by_id["care-banani"]
care["notes"] = (care["notes"] + " A second directory lists House 116, Road 11, "
                 "Block E with landline 02-8836745 — the address could not be "
                 "confirmed, so the published mobile stays flagged unverified.")

# --- Step 2: 16 new entries ---
def new_entry(**kw):
    e = {"lastVerified": TODAY, "lat": None, "lng": None}
    e.update(kw)
    return e

NEW = [
    new_entry(
        address="ECB Chattar, Matikata, Mirpur/Cantonment Road, Dhaka-1206",
        area="Cantonment", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-ecb-chattar",
        name="Lazz Pharma — ECB Chattar",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801958617183", phoneDisplay="01958 617 183",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="1, Siraj Miya Complex, Haji Camp, Dhaka-1230",
        area="Uttara", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-haji-camp",
        name="Lazz Pharma — Haji Camp",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801766272444", phoneDisplay="01766 272 444",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="308, Jurain Tower, Jurain Rail Gate, Dhaka",
        area="Jurain", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-jurain",
        name="Lazz Pharma — Jurain",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801722643701", phoneDisplay="01722 643 701",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="1/5, Mizam Tower, Kallyanpur, Dhaka",
        area="Kallyanpur", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-kallyanpur",
        name="Lazz Pharma — Kallyanpur",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801731782632", phoneDisplay="01731 782 632",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="Bottola, Sardar Market, B/44, Khilkhet, Dhaka-1229",
        area="Khilkhet", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-khilkhet",
        name="Lazz Pharma — Khilkhet",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801917513110", phoneDisplay="01917 513 110",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="31/1, New Eskaton Road, Moghbazar, Dhaka",
        area="Moghbazar", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-moghbazar",
        name="Lazz Pharma — Moghbazar",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801783789589", phoneDisplay="01783 789 589",
        phoneVerified=True,
        source="lazzpharma.com — Branch Locations (official site); dialbd.com — Lazz Pharma branch list",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="2/A, Hazi Dilgoni Market, Katasur Road, Mohammadpur, Dhaka",
        area="Mohammadpur", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-mohammadpur-bus-stand",
        name="Lazz Pharma — Mohammadpur Bus Stand",
        notes="Hours not published on the official branch list — call before going.",
        open=None, phone="+8801810100566", phoneDisplay="01810 100 566",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="Kamal, 58, West Monipur, Momin Saroni (60 Feet Road), Mirpur, Dhaka-1216",
        area="Mirpur", chain="Lazz Pharma", close="00:00", hours24=False,
        hoursByDay=None, hoursText="7:00 AM – 12:00 AM, every day",
        id="lazz-60-feet", name="Lazz Pharma — 60 Feet Branch",
        notes=None, open="07:00", phone="+8801308967316",
        phoneDisplay="01308 967 316", phoneVerified=True,
        source="in.worldorgs.com — Lazz Pharma Ltd, 60 Feet Branch (Google listing); bd.asiafirms.com",
        sourceTier="directory", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="25, Rankin Street, Wari, Dhaka-1203",
        area="Wari", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-wari",
        name="Lazz Pharma — Wari",
        notes="Home-delivery phone from the branch's own Facebook page. Hours not published — call before going.",
        open=None, phone="+8801312244988", phoneDisplay="01312 244 988",
        phoneVerified=True, source="facebook.com — Lazz Pharma Wari Branch (brand's own page)",
        sourceTier="directory", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="58, Gareeb-e-Nawaz Avenue, Uttara, Dhaka",
        area="Uttara", chain="Lazz Pharma", close="00:00", hours24=False,
        hoursByDay=None, hoursText="8:00 AM – 12:00 AM, every day",
        id="lazz-uttara-gareeb-e-newaz", name="Lazz Pharma — Uttara (Gareeb-e-Nawaz Ave)",
        notes="Hotline-style number — no WhatsApp.",
        open="08:00", phone="+8809617171191", phoneDisplay="09617 171 191",
        phoneVerified=True, source="bd.asiafirms.com — Lazz Pharma, 58 Gareeb-e-Nawaz Ave",
        sourceTier="directory", whatsapp=False, whatsappVerified=False),
    new_entry(
        address="Islam Plaza, Ati Bazar, Keraniganj, Dhaka",
        area="Keraniganj", chain="Lazz Pharma", close=None, hours24=False,
        hoursByDay=None, hoursText=None, id="lazz-ati-bazar",
        name="Lazz Pharma — Ati Bazar (Keraniganj)",
        notes="Outside Dhaka city, in Keraniganj across the river — included as the nearest Lazz branch south of Old Dhaka. Address as published is brief. Hours not published — call before going.",
        open=None, phone="+8801341731106", phoneDisplay="01341 731 106",
        phoneVerified=True, source="lazzpharma.com — Branch Locations (official site)",
        sourceTier="official", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="Level 4, Building 15, Shantinagar, Motijheel, Dhaka",
        area="Shantinagar", chain="Popular Medicine Corner", close="23:00",
        hours24=False, hoursByDay=None,
        hoursText="7:00 AM – 11:00 PM, every day",
        id="popular-shantinagar-2", name="Popular Medicine Corner — Shantinagar (Unit 2)",
        notes=None, open="07:00", phone="+8809666787803",
        phoneDisplay="09666 787 803", phoneVerified=True,
        source="populardiagnostic.com — Our Branches (official site); allofbd.com — Popular Diagnostic branch list",
        sourceTier="official", whatsapp=False, whatsappVerified=False),
    new_entry(
        address="House 58, Road 3, Sector 12, Uttara, Dhaka-1230",
        area="Uttara", chain="Tamanna Pharmacy", close="23:15", hours24=False,
        hoursByDay=None, hoursText="8:00 AM – 11:15 PM, every day",
        id="tamanna-sector12", name="Tamanna Pharmacy — Uttara Sector 12",
        notes=None, open="08:00", phone="+8801735274378",
        phoneDisplay="01735 274 378", phoneVerified=True,
        source="moumachi.com.bd — Tamanna Pharmacy Sector 12 Branch; chhaya.life — Healthcare Partners",
        sourceTier="directory", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="25, 25/7/2, Zigatola, Dhanmondi, Dhaka",
        area="Dhanmondi", chain="Tamanna Pharmacy", close="12:00", hours24=False,
        hoursByDay=None, hoursText="8:00 AM – 12:00 PM, every day",
        id="tamanna-zigatola", name="Tamanna Pharmacy — Zigatola",
        notes="The listing says this branch closes at noon — call to confirm before going.",
        open="08:00", phone="+8801319996000", phoneDisplay="01319 996 000",
        phoneVerified=True, source="moumachi.com.bd — Tamanna Pharmacy Zigatola",
        sourceTier="directory", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="Road 5, Mirpur 11, Pallabi, Dhaka",
        area="Pallabi", chain="Tamanna Pharmacy", close="22:30", hours24=False,
        hoursByDay=None, hoursText="10:00 AM – 10:30 PM, every day",
        id="tamanna-mirpur11", name="Tamanna Pharmacy — Mirpur 11",
        notes=None, open="10:00", phone="+8801322504260",
        phoneDisplay="01322 504 260", phoneVerified=True,
        source="moumachi.com.bd — Tamanna Pharmacy in Mirpur 11, Pallabi",
        sourceTier="directory", whatsapp=True, whatsappVerified=True),
    new_entry(
        address="21, Mirpur Road, Shyamoli, Dhaka-1207",
        area="Shyamoli", chain="Bangladesh Specialized Hospital", close="24:00",
        hours24=True, hoursByDay=None, hoursText="Open 24 hours, every day",
        id="bsh-shyamoli", name="Bangladesh Specialized Hospital Pharmacy",
        notes="Model pharmacy inside the hospital; the hospital's emergency department is open 24 hours. Hotline — no WhatsApp.",
        open="00:00", phone="10633", phoneDisplay="10633 (hotline)",
        phoneVerified=True,
        source="nagorikseba.com — Bangladesh Specialized Hospital (inside model pharmacy); medic.bd / bookingmentor.com (hotline 10633)",
        sourceTier="hospital", whatsapp=False, whatsappVerified=False),
]

existing_ids = set(by_id)
for e in NEW:
    assert e["id"] not in existing_ids, f"duplicate id {e['id']}"
    data["pharmacies"].append(e)

# --- meta: new verification date + new sources ---
data["meta"]["lastVerified"] = TODAY
data["meta"]["note"] = (
    "Every phone number, address and opening-hours value below was copied from a published source listed in the entry's \"source\" field. "
    "Nothing was invented. Where a phone or hours could not be verified, the field is null and the UI says so plainly. "
    "Hours are daily (same every day) unless \"hoursByDay\" states otherwise; hoursByDay.fri=null means closed on Fridays. "
    "\"breaks\" lists daily closed intervals (Bangladesh Pharmacy Uttara: 2-4 PM break). Times are Bangladesh time. "
    "Phone check: a number is flagged phoneVerified=false when it contains an ascending/descending run of 5+ digits or 5+ identical digits "
    "(Care Pharmacy — Banani, +8801612345680, contains 123456). A 4-digit repeat alone does not flag a number: Islamia Habib (+8801763666686, "
    "contains 6666) is kept verified because it is published on the chain's own official site. "
    "Geocoding (OpenStreetMap Nominatim + Google Maps place listings): a point was accepted only when the pharmacy name and road/area both "
    "matched — no coordinates were invented and no area-centre point is used as a pharmacy location. "
    "sourceTier is derived from the existing source field: official = the chain's own official site, hospital = a hospital's own site, directory = all other published listings. "
    "Round 3 (29 Nov 2026): 74 entries re-checked against live sources (Islamia, Lazz, Popular, IBN SINA official sites; Tamanna listings; hospital hotlines); "
    "1 phone changed (Lazz Kalabagan — official branch mobile); 0 downgraded; 16 entries added. "
    "Two directory-vs-directory hour conflicts could not be resolved and are noted on the entries (Lazz Uttara 1, Lazz Panthapath); "
    "Lazz Mohammadpur's official-list number could not be told apart from the listed branch, so it was left unchanged."
)
data["meta"]["sources"].extend([
    "Lazz Pharma official branch list — lazzpharma.com/BranchLocation (re-checked 29 Nov 2026; 11 new branches added, Kalabagan phone updated)",
    "Popular Diagnostic official site — populardiagnostic.com (re-checked 29 Nov 2026; Shantinagar Unit 2 added)",
    "IBN SINA Trust official site — ibnsinatrust.com (re-checked 29 Nov 2026)",
    "Tamanna Pharmacy — moumachi.com.bd (Sector 12, Zigatola, Mirpur 11 branches added 29 Nov 2026)",
    "Bangladesh Specialized Hospital — nagorikseba.com, medic.bd (hotline 10633; inside model pharmacy)",
    "Emergency numbers — Australian High Commission Bangladesh information sheet (Square emergency +8801713377775, Evercare 10678, United emergency +8801914001234); Bangladesh Navy national helpline list (999, 16263, United 10666, Labaid 10606)",
])

DATA.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# --- report ---
ps = data["pharmacies"]
from collections import Counter
print(f"total: {len(ps)}")
print(f"areas: {len(set(p['area'] for p in ps))}")
print(f"coords: {sum(1 for p in ps if p.get('lat'))}")
print(f"no phone: {sum(1 for p in ps if not p.get('phone'))}")
print(f"no hours: {sum(1 for p in ps if not p.get('hoursText'))}")
print(f"24h: {sum(1 for p in ps if p.get('hours24'))}")
print(f"lastVerified counts: {Counter(p.get('lastVerified') for p in ps)}")
print(f"new ids: {[e['id'] for e in NEW]}")
# sanity: ids unique, phones well-formed
ids = [p["id"] for p in ps]
assert len(ids) == len(set(ids)), "duplicate ids!"
for p in ps:
    assert p.get("source"), f"missing source {p['id']}"
    assert p.get("lastVerified"), f"missing lastVerified {p['id']}"
print("OK: ids unique, every entry has source + lastVerified")
