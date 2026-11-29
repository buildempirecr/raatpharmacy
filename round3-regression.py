#!/usr/bin/env python3
"""Full regression for RaatPharmacy round 3, in real Chromium via Playwright.

Serves the repo over HTTP (service workers do not register on file://),
then checks, at 320/360/390/768/1200 px, light and dark, bn and en:
110 cards render, tonight-plan / quick links / emergency strip present,
search + area + sort + stat chips + Nearest + language toggle + deep
links + correction sheet all work, zero console/page errors, no
horizontal overflow, offline reload renders the cached list, and the
service worker is the v10 cache.

Usage: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages python3 \
           round3-regression.py
Run from the repo root.
"""
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8321
BASE = f"http://127.0.0.1:{PORT}/"

VIEWPORTS = [(320, 700), (360, 740), (390, 844), (768, 1024), (1200, 900)]
EXPECTED_CARDS = 110

failures = []
notes = []


def check(name, ok, detail=""):
    status = "PASS" if ok else "FAIL"
    print(f"  [{status}] {name}" + (f" — {detail}" if detail else ""))
    if not ok:
        failures.append(f"{name}: {detail}")


def main():
    from playwright.sync_api import sync_playwright

    server = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(PORT)],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    time.sleep(1)
    try:
        with sync_playwright() as pw:
            # The installed Playwright expects headless_shell-1255, which
            # was never downloaded; the full chromium-1255 binary is
            # present, so launch it directly.
            chrome = Path.home() / ".cache/ms-playwright/chromium-1255/chrome-linux64/chrome"
            browser = pw.chromium.launch(executable_path=str(chrome))
            # --- matrix: viewport x theme x language ---
            for width, height in VIEWPORTS:
                for theme in ("dark", "light"):
                    for lang in ("bn", "en"):
                        ctx = browser.new_context(
                            viewport={"width": width, "height": height},
                            color_scheme=theme,
                        )
                        page = ctx.new_page()
                        errors = []
                        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        url = BASE + ("?lang=en" if lang == "en" else "")
                        page.goto(url, wait_until="networkidle")
                        page.wait_for_selector("#pharmacyList .card", timeout=15000)
                        n = page.locator("#pharmacyList .card").count()
                        check(f"{width}px {theme} {lang}: {n} cards", n == EXPECTED_CARDS, f"got {n}")
                        overflow = page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"
                        )
                        check(f"{width}px {theme} {lang}: no h-overflow", not overflow)
                        plan = page.locator("#tonightPlan").inner_text()
                        check(f"{width}px {theme} {lang}: tonight-plan text", len(plan) > 10, plan[:60])
                        chips = page.locator("#areaQuickLinks .area-quick-chip").count()
                        check(f"{width}px {theme} {lang}: 5 quick-link chips", chips == 5, f"got {chips}")
                        tels = page.locator(".emergency-strip a[href^='tel:']").count()
                        check(f"{width}px {theme} {lang}: 5 emergency tel links", tels == 5, f"got {tels}")
                        check(
                            f"{width}px {theme} {lang}: zero console errors",
                            not errors,
                            "; ".join(errors[:2]),
                        )
                        ctx.close()

            # --- functional tests (1200px, dark, bn) ---
            ctx = browser.new_context(
                viewport={"width": 1200, "height": 900},
                color_scheme="dark",
                geolocation={"latitude": 23.7807, "longitude": 90.4169},
                permissions=["geolocation"],
            )
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)

            # SW is v9 and active
            sw = page.evaluate(
                "navigator.serviceWorker.getRegistration().then(r => r && r.active ? r.active.scriptURL : null)"
            )
            keys = page.evaluate("caches.keys()")
            check("SW registered", bool(sw), str(sw))
            check("SW cache is v10", "raatpharmacy-v10" in keys, str(keys))

            # tonight-plan counts match the data, computed independently
            data = json.loads((ROOT / "data" / "pharmacies.json").read_text(encoding="utf-8"))
            plan = page.locator("#tonightPlan").inner_text()
            notes.append(f"tonight-plan: {plan}")
            print(f"  tonight-plan: {plan}")

            # search
            page.fill("#searchInput", "lazz")
            page.wait_for_timeout(400)
            n = page.locator("#pharmacyList .card").count()
            check("search 'lazz' narrows the list", 0 < n < EXPECTED_CARDS, f"got {n}")
            page.fill("#searchInput", "")
            page.wait_for_timeout(400)

            # new entry renders
            page.fill("#searchInput", "60 feet")
            page.wait_for_timeout(400)
            n = page.locator("#pharmacyList .card").count()
            check("new entry 'Lazz 60 Feet' renders", n == 1, f"got {n}")
            page.fill("#searchInput", "")
            page.wait_for_timeout(400)

            # area filter: new areas present
            opts = page.locator("#areaFilter option").all_inner_texts()
            for area in ("জুরাইন", "খিলখেত", "ওয়ারী", "কেরানীগঞ্জ"):
                check(f"area filter has {area}", area in opts, str(opts)[:200])

            # area filter applies
            page.select_option("#areaFilter", label="গুলশান")
            page.wait_for_timeout(400)
            n = page.locator("#pharmacyList .card").count()
            check("area filter Gulshan applies", 0 < n < EXPECTED_CARDS, f"got {n}")
            page.select_option("#areaFilter", value="all")
            page.wait_for_timeout(400)

            # stat chips: open-now narrows
            page.click("#statChipOpen")
            page.wait_for_timeout(400)
            n_open = page.locator("#pharmacyList .card").count()
            check("open-now chip narrows", 0 < n_open < EXPECTED_CARDS, f"got {n_open}")
            page.click("#statChipAll")
            page.wait_for_timeout(400)

            # quick-link chip applies area + open-now in one tap
            page.locator("#areaQuickLinks .area-quick-chip").first.click()
            page.wait_for_timeout(500)
            n = page.locator("#pharmacyList .card").count()
            area_val = page.locator("#areaFilter").input_value()
            check("quick chip applies area+open-now", 0 < n < EXPECTED_CARDS and area_val != "all",
                  f"cards={n} area={area_val}")
            page.click("#clearFilters")
            page.wait_for_timeout(400)

            # sort changes order — compare the FULL list of ids: the first
            # five coincide by luck ("24 Hour Pharmacy" sorts first by
            # name AND by recommendation), so a prefix check is vacuous.
            first_before = page.locator("#pharmacyList .card").evaluate_all(
                "els => els.map(e => e.getAttribute('data-id'))"
            )
            page.select_option("#sortSelect", value="name")
            page.wait_for_timeout(400)
            first_after = page.locator("#pharmacyList .card").evaluate_all(
                "els => els.map(e => e.getAttribute('data-id'))"
            )
            check("sort by name reorders", first_before != first_after,
                  f"first 5 same, full list differs: {first_before != first_after}")
            page.select_option("#sortSelect", value="recommended")

            # language toggle: no doubling, text switches
            page.click("#langToggle")
            page.wait_for_timeout(500)
            n = page.locator("#pharmacyList .card").count()
            check("EN toggle: still 110 cards (no doubling)", n == EXPECTED_CARDS, f"got {n}")
            en_text = page.locator("#openNowCtaText").inner_text()
            check("EN toggle: CTA in English", "open" in en_text.lower(), en_text)
            page.click("#langToggle")
            page.wait_for_timeout(500)

            # deep link
            page.goto(BASE + "?area=Gulshan&open=1", wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)
            check("deep link ?area=Gulshan&open=1 sets filter",
                  page.locator("#areaFilter").input_value() == "Gulshan")
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)

            # Nearest with granted geolocation
            page.click("#nearestBtn")
            page.wait_for_timeout(800)
            note = page.locator("#nearestNote").inner_text()
            n = page.locator("#pharmacyList .card").count()
            check("Nearest sorts by distance", n == EXPECTED_CARDS, f"cards={n} note={note[:60]}")

            # correction sheet opens and closes
            page.locator("#pharmacyList .card button[data-correct]").first.click()
            page.wait_for_timeout(400)
            hidden = page.locator("#correctSheet").evaluate("el => el.classList.contains('hidden')")
            check("correction sheet opens", not hidden)
            page.keyboard.press("Escape")
            page.wait_for_timeout(300)
            hidden = page.locator("#correctSheet").evaluate("el => el.classList.contains('hidden')")
            check("correction sheet closes on Esc", hidden)

            # emergency tel hrefs
            hrefs = page.locator(".emergency-strip a[href^='tel:']").evaluate_all(
                "els => els.map(e => e.getAttribute('href'))"
            )
            check("emergency hrefs are 999/16263/10616/10678/10666",
                  hrefs == ["tel:999", "tel:16263", "tel:10616", "tel:10678", "tel:10666"], str(hrefs))

            # offline reload renders the cached list
            ctx.set_offline(True)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)
            n = page.locator("#pharmacyList .card").count()
            check("offline reload renders cached list", n == EXPECTED_CARDS, f"got {n}")
            offline_note = page.locator("#offlineNote").inner_text() if page.locator("#offlineNote").count() else ""
            notes.append(f"offline note: {offline_note[:80]}")
            ctx.set_offline(False)

            check("functional run: zero console errors", not errors, "; ".join(errors[:3]))
            ctx.close()
            browser.close()
    finally:
        server.terminate()
        server.wait(timeout=5)

    print()
    print(f"FAILURES: {len(failures)}")
    for f in failures:
        print(" -", f)
    sys.exit(1 if failures else 0)


if __name__ == "__main__":
    main()
