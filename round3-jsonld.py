#!/usr/bin/env python3
"""Regenerate the JSON-LD ItemList in index.html from data/pharmacies.json.

WHY a generator instead of hand edits: the block has one Pharmacy item
per entry (110 after round 3), and hand-editing it is how the old block
drifted. Rules, replicating the existing block exactly:
  * telephone only where phoneVerified is strictly True
    (Bangladesh Pharmacy / Sadiya have phoneVerified False, so no phone)
  * openingHoursSpecification only where hours are verified
  * 24h -> opens 00:00, closes 23:59, all 7 days
  * hoursByDay.fri=null -> that day is dropped from dayOfWeek
  * "breaks" split the day into intervals (Bangladesh Pharmacy Uttara:
    09:00-14:00 and 16:00-00:00, Mon-Thu + Sat-Sun)
  * close "24:00" is written "00:00" (schema.org wants 00:00)
  * addressLocality is always "Dhaka" (as in the existing block, even
    for the Narsingdi / Keraniganj entries)
Usage: python3 round3-jsonld.py   (run from the repo root)
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data" / "pharmacies.json"
INDEX = ROOT / "index.html"

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def close_text(close):
    return "00:00" if close == "24:00" else close


def spec(days, opens, closes):
    return {
        "@type": "OpeningHoursSpecification",
        "dayOfWeek": days,
        "opens": opens,
        "closes": close_text(closes),
    }


def hours_specs(p):
    """OpeningHoursSpecification list (possibly empty) for one entry."""
    if p.get("hours24"):
        return [spec(DAYS, "00:00", "23:59")]
    if not p.get("open") or not p.get("close"):
        return []
    # Day -> (open, close), honouring hoursByDay overrides / closures.
    day_hours = {}
    for key, day in zip(DAY_KEYS, DAYS):
        if p.get("hoursByDay") and key in p["hoursByDay"]:
            v = p["hoursByDay"][key]
            if v is None:
                continue  # closed that day
            day_hours[day] = (v[0], v[1])
        else:
            day_hours[day] = (p["open"], p["close"])
    # Group days that share the same hours, preserving weekday order.
    groups = {}
    for day in DAYS:
        if day in day_hours:
            groups.setdefault(day_hours[day], []).append(day)
    specs = []
    for (opens, closes), days in groups.items():
        # A daily break splits one day into two opening intervals.
        # Compare in minutes, not strings: a "00:00" close means
        # midnight (1440), and as a string "00:00" < "14:00" — the
        # first version of this code compared strings and never split.
        def to_min(hhmm):
            h, m = hhmm.split(":")
            return int(h) * 60 + int(m)

        def to_hhmm(mins):
            # Overnight closes are stored past midnight (01:30 -> 1530):
            # wrap back into the day, so 1530 prints "01:30" and only an
            # exact midnight (1440) prints "00:00".
            mins %= 1440
            return f"{mins // 60:02d}:{mins % 60:02d}"

        open_min = to_min(opens)
        close_min = to_min(closes)
        if close_min <= open_min:
            close_min += 1440  # overnight, or closes at midnight
        intervals = [(open_min, close_min)]
        for break_start, break_end in (p.get("breaks") or []):
            bs, be = to_min(break_start), to_min(break_end)
            new_intervals = []
            for o, c in intervals:
                if o < bs and be < c:
                    new_intervals += [(o, bs), (be, c)]
                else:
                    new_intervals.append((o, c))
            intervals = new_intervals
        for o, c in intervals:
            specs.append(spec(days, to_hhmm(o), to_hhmm(c)))
    return specs


def build():
    data = json.loads(DATA.read_text(encoding="utf-8"))
    items = []
    for i, p in enumerate(data["pharmacies"], start=1):
        item = {
            "@type": "Pharmacy",
            "name": p["name"],
            "address": {
                "@type": "PostalAddress",
                "streetAddress": p["address"],
                "addressLocality": "Dhaka",
                "addressCountry": "BD",
            },
        }
        if p.get("phoneVerified") is True and p.get("phone"):
            item["telephone"] = p["phone"]
        specs = hours_specs(p)
        if specs:
            item["openingHoursSpecification"] = specs[0] if len(specs) == 1 else specs
        items.append({"@type": "ListItem", "position": i, "item": item})
    doc = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "RaatPharmacy — Dhaka night pharmacies",
        "description": "Verified pharmacies in Dhaka that are open at night — hours, phone, directions in one tap.",
        "numberOfItems": len(items),
        "itemListElement": items,
    }
    return json.dumps(doc, indent=2, ensure_ascii=False)


def main():
    block = build()
    text = INDEX.read_text(encoding="utf-8")
    pattern = re.compile(
        r'(<script type="application/ld\+json">\n).*?(\n  </script>)',
        re.DOTALL,
    )
    new_text, n = pattern.subn(lambda m: m.group(1) + block + m.group(2), text, count=1)
    assert n == 1, "JSON-LD block not found in index.html"
    # The old hand-written block is replaced by a generated one: say so.
    new_text = new_text.replace(
        "data/pharmacies.json. Generated by hand from that file — if the\n"
        "       data changes, regenerate this block too, keeping telephone only\n"
        "       where phoneVerified is true and hours only where verified. -->",
        "data/pharmacies.json. Generated by round3-jsonld.py from that file —\n"
        "       if the data changes, re-run it, keeping telephone only where\n"
        "       phoneVerified is true and hours only where verified. -->",
    )
    INDEX.write_text(new_text, encoding="utf-8")
    print(f"wrote JSON-LD for {json.loads(block)['numberOfItems']} pharmacies")


if __name__ == "__main__":
    main()
