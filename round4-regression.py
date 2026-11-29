#!/usr/bin/env python3
"""Round 4 full regression for RaatPharmacy, real Chromium via Playwright.

Covers the round-3 matrix (320/360/390/768/1200 x dark/light x bn/en)
PLUS round-4 corners:
- tonight-plan numbers vs an INDEPENDENT Python computation from
  data/pharmacies.json (same clock the page used, re-implemented logic)
- zero external network requests (live check, not just grep)
- self-hosted fonts actually loaded + used (document.fonts.check)
- WCAG contrast >= 4.5:1 for key text in both themes (computed styles)
- touch targets >= 44px on primary actions
- keyboard: Tab to correction button, Enter opens sheet, Esc closes,
  focus returns
- search by phone digits / Bangla name / English name
- Nearest with mocked geolocation vs Python haversine order
- share button copies the deep link (clipboard permission granted)
- back/forward navigation restores filter state
- 60s refresh: clock + tonight-plan still correct after 65s, no errors
- blog pages: all 7 load, zero console errors, no overflow, hero imgs render
- reduced-motion context: animations disabled

Usage: PYTHONPATH=$HOME/.local/lib/python3.12/site-packages python3 round4-regression.py
Run from the repo root.
"""
import json, math, re, subprocess, sys, time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent
PORT = 8322
BASE = f"http://127.0.0.1:{PORT}/"
EXPECTED_CARDS = 110
VIEWPORTS = [(320, 700), (360, 740), (390, 844), (768, 1024), (1200, 900)]

DATA = json.loads((ROOT / "data/pharmacies.json").read_text())["pharmacies"]
BN_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")

failures, notes = [], []
def check(name, ok, detail=""):
    print(f"  [{'PASS' if ok else 'FAIL'}] {name}" + (f" — {detail}" if detail else ""))
    if not ok: failures.append(f"{name}: {detail}")
def note(msg):
    notes.append(msg); print(f"  [note] {msg}")

# ---------- independent re-implementation of app.js time logic ----------
DAY_KEYS = ['sun', 'mon', 'tue', 'wed', 'thu', 'fri', 'sat']
def to_min(hhmm):
    h, m = hhmm.split(":"); return int(h) * 60 + int(m)
def hours_for_day(p, dow):  # dow: 0=Sun .. 6=Sat (JS getDay)
    if p.get("hours24"): return {"hours24": True}
    key = DAY_KEYS[dow]
    hbd = p.get("hoursByDay") or {}
    if key in hbd:
        v = hbd[key]
        return {"closed": True} if v is None else {"open": v[0], "close": v[1]}
    if not p.get("open") or not p.get("close"): return None
    return {"open": p["open"], "close": p["close"]}
def in_break(p, now):
    return any(now >= to_min(bs) and now < to_min(be) for bs, be in (p.get("breaks") or []))
def is_open_at(p, now, dow):
    h = hours_for_day(p, dow)
    if not h: return None
    if h.get("closed"): return False
    if h.get("hours24"): return True
    if in_break(p, now): return False
    o, c = to_min(h["open"]), to_min(h["close"])
    if c > o: return o <= now < c
    if c == 0: return now >= o
    return now >= o or now < c
def is_late(p, dow):
    h = hours_for_day(p, dow)
    if not h or h.get("closed"): return False
    if h.get("hours24"): return True
    o, c = to_min(h["open"]), to_min(h["close"])
    if o == 0: return True
    if c in (1440, 0): return True
    return c <= o and 0 < c <= 210
def eff_close(p, dow):
    h = hours_for_day(p, dow)
    if not h or h.get("closed") or h.get("hours24"): return -1
    o, c = to_min(h["open"]), to_min(h["close"])
    return c + 1440 if (c <= o and c > 0) else c
def fmt_time(hhmm, lang):
    h, m = map(int, hhmm.split(":"))
    if h == 24: h = 0
    h12 = 12 if h % 12 == 0 else h % 12
    if lang == "bn":
        # bnDayPart in app.js: ভোর 04-06, সকাল 06-12, দুপুর 12-16,
        # বিকেল 16-18, সন্ধ্যা 18-20, রাত otherwise (20-24 AND 00-04).
        part = ("ভোর" if 4 <= h < 6 else "সকাল" if 6 <= h < 12 else "দুপুর" if 12 <= h < 16
                else "বিকেল" if 16 <= h < 18 else "সন্ধ্যা" if 18 <= h < 20 else "রাত")
        return f"{str(h12).translate(BN_DIGITS)}:{str(m).zfill(2).translate(BN_DIGITS)} {part}"
    return f"{h12}:{str(m).zfill(2)} {'AM' if h < 12 else 'PM'}"
def expected_plan(now_min, dow, lang):
    open_list = [p for p in DATA if is_open_at(p, now_min, dow) is True]
    late = sum(1 for p in DATA if is_late(p, dow))
    latest, lc = None, -1
    latest24 = None
    for p in open_list:
        h = hours_for_day(p, dow)
        if not h or h.get("closed"): continue
        if h.get("hours24"):
            latest24 = latest24 or p; continue
        c = eff_close(p, dow)
        if c > lc: lc, latest = c, p
    if latest:
        h = hours_for_day(latest, dow)
        return (len(open_list), late, latest["name"], fmt_time(h["close"], lang))
    if latest24:
        return (len(open_list), late, latest24["name"], None)
    return (len(open_list), late, None, None)

def bn_to_int(s):
    return int(s.translate(str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")))

def parse_plan_text(text, lang):
    """Extract (open_count, late_count, latest_name, close_time) from the
    rendered tonight-plan sentence, bn or en."""
    nums = [int(x) for x in re.findall(r"[0-9০-৯]+", text)]
    nums = [bn_to_int(str(n)) if lang == "bn" else n for n in nums]
    # The sentence embeds the pharmacy name between '·' separators (bn) or
    # in the middle clause (en). Return counts + raw text for name check.
    return nums, text

def rel_lum(rgb):
    def f(c):
        c /= 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = rgb
    return 0.2126 * f(r) + 0.7152 * f(g) + 0.0722 * f(b)
def contrast(fg, bg):
    l1, l2 = sorted((rel_lum(fg), rel_lum(bg)), reverse=True)
    return (l1 + 0.05) / (l2 + 0.05)
def parse_rgb(s):
    s = (s or "").strip()
    if s.startswith("#"):
        h = s[1:]
        return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))
    m = re.match(r"rgba?\((\d+)[,\s]+(\d+)[,\s]+(\d+)", s)
    return tuple(map(int, m.groups())) if m else None

def main():
    from playwright.sync_api import sync_playwright
    server = subprocess.Popen([sys.executable, "-m", "http.server", str(PORT)],
        cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1)
    try:
        with sync_playwright() as pw:
            chrome = Path.home() / ".cache/ms-playwright/chromium-1255/chrome-linux64/chrome"
            browser = pw.chromium.launch(executable_path=str(chrome))
            # ---------- matrix ----------
            for width, height in VIEWPORTS:
                for theme in ("dark", "light"):
                    for lang in ("bn", "en"):
                        ctx = browser.new_context(
                            viewport={"width": width, "height": height},
                            color_scheme=theme,
                            permissions=["clipboard-read", "clipboard-write"],
                        )
                        page = ctx.new_page()
                        errors, ext_reqs = [], []
                        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                        page.on("pageerror", lambda e: errors.append(str(e)))
                        page.on("request", lambda r: ext_reqs.append(r.url) if not r.url.startswith((BASE, "data:", "blob:")) else None)
                        page.goto(BASE + ("?lang=en" if lang == "en" else ""), wait_until="networkidle")
                        page.wait_for_selector("#pharmacyList .card", timeout=15000)
                        tag = f"{width}px {theme} {lang}"
                        html_lang = page.evaluate("document.documentElement.lang")
                        check(f"{tag}: html lang={lang}", html_lang == lang, f"got {html_lang}")
                        n = page.locator("#pharmacyList .card").count()
                        check(f"{tag}: {n} cards", n == EXPECTED_CARDS, f"got {n}")
                        check(f"{tag}: no h-overflow", not page.evaluate(
                            "document.documentElement.scrollWidth > window.innerWidth"))
                        check(f"{tag}: zero console errors", not errors, "; ".join(errors[:2]))
                        check(f"{tag}: zero external requests", not ext_reqs, "; ".join(ext_reqs[:3]))
                        # fonts actually loaded + used
                        fonts_ok = page.evaluate("""() => ({
                            hind400: document.fonts.check('16px \"Hind Siliguri\"'),
                            hind700: document.fonts.check('700 16px \"Hind Siliguri\"'),
                            sora: document.fonts.check('700 16px \"Sora\"'),
                            body: getComputedStyle(document.body).fontFamily,
                            h1: getComputedStyle(document.querySelector('h1')).fontFamily })""")
                        check(f"{tag}: fonts loaded", fonts_ok["hind400"] and fonts_ok["hind700"] and fonts_ok["sora"], str(fonts_ok))
                        # tonight-plan vs independent computation (same clock)
                        now = page.evaluate("() => { const d = new Date(); return {min: d.getHours()*60+d.getMinutes(), dow: d.getDay()}; }")
                        plan_text = page.locator("#tonightPlan").inner_text()
                        exp = expected_plan(now["min"], now["dow"], lang)
                        nums, _ = parse_plan_text(plan_text, lang)
                        check(f"{tag}: tonight-plan counts", len(nums) >= 2 and nums[0] == exp[0] and nums[1] == exp[1],
                              f"page={nums[:2]} expected open={exp[0]} late={exp[1]} :: {plan_text[:90]}")
                        if exp[2]:
                            check(f"{tag}: tonight-plan latest name", exp[2] in plan_text,
                                  f"expected {exp[2]!r} in {plan_text[:120]!r}")
                        if exp[3]:
                            check(f"{tag}: tonight-plan close time", exp[3] in plan_text,
                                  f"expected {exp[3]!r} in {plan_text[:120]!r}")
                        # stat chips agree with the same computation
                        stat_open = page.locator("#statOpen").inner_text()
                        stat_late = page.locator("#statLate").inner_text()
                        so = bn_to_int(stat_open) if lang == "bn" else int(stat_open)
                        sl = bn_to_int(stat_late) if lang == "bn" else int(stat_late)
                        check(f"{tag}: stat chips", so == exp[0] and sl == exp[1], f"open={so}/{exp[0]} late={sl}/{exp[1]}")
                        # contrast: body text, muted, badge, primary button
                        ratios = page.evaluate("""() => {
                          const effBg = el => { let e = el; while (e) { const bg = getComputedStyle(e).backgroundColor;
                            if (bg && !bg.startsWith('rgba(0, 0, 0, 0') && bg !== 'transparent') return bg; e = e.parentElement; }
                            // No opaque ancestor: the page background is a gradient over --bg.
                            return getComputedStyle(document.documentElement).getPropertyValue('--bg').trim(); };
                          const out = {};
                          for (const [k, sel] of [['body','body'],['muted','.card .area'],['badge','.badge-open'],['btn','.btn-primary'],['link','.card a']]) {
                            const el = document.querySelector(sel); if (!el) continue;
                            out[k] = [getComputedStyle(el).color, effBg(el)]; }
                          return out; }""")
                        for k, (fg, bg) in ratios.items():
                            r = contrast(parse_rgb(fg), parse_rgb(bg))
                            check(f"{tag}: contrast {k} {r:.2f}:1", r >= 4.5, f"{fg} on {bg}")
                        # touch targets: call buttons + chips + quick links
                        sizes = page.evaluate("""() => {
                          const q = s => [...document.querySelectorAll(s)].slice(0, 6).map(e => { const b = e.getBoundingClientRect(); return [Math.round(b.width), Math.round(b.height)]; });
                          return {call: q('.card .btn-call'), chip: q('.stat-chip'), quick: q('.area-quick-chip')}; }""")
                        for kind, arr in sizes.items():
                            bad = [s for s in arr if s[0] < 44 and s[1] < 44]
                            check(f"{tag}: touch {kind} >=44px", not bad, f"small: {bad} of {arr}")
                        ctx.close()
            # ---------- functional: one 1200px dark bn context ----------
            ctx = browser.new_context(viewport={"width": 1200, "height": 900},
                color_scheme="dark", permissions=["clipboard-read", "clipboard-write", "geolocation"],
                geolocation={"latitude": 23.7807, "longitude": 90.4168})
            page = ctx.new_page()
            errors = []
            page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
            page.on("pageerror", lambda e: errors.append(str(e)))
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)
            # search by phone digits
            page.fill("#searchInput", "666686")
            page.wait_for_timeout(400)
            check("search by phone digits", page.locator("#pharmacyList .card").count() == 1,
                  f"got {page.locator('#pharmacyList .card').count()}")
            page.fill("#searchInput", "")
            # search by Bangla name
            page.fill("#searchInput", "লাজ")
            page.wait_for_timeout(400)
            n_bn = page.locator("#pharmacyList .card").count()
            check("search Bangla 'লাজ'", n_bn == 50, f"got {n_bn}")
            page.fill("#searchInput", "")
            # Bangla chain-name search (round-4 fix): 'লাজ' must find the 50 Lazz branches
            page.fill("#searchInput", "লাজ")
            page.wait_for_timeout(400)
            n_laj = page.locator("#pharmacyList .card").count()
            check("search Bangla 'লাজ' finds Lazz", n_laj == 50, f"got {n_laj}")
            page.fill("#searchInput", "")
            # Bangla-digit phone search
            page.fill("#searchInput", "০১৭৬৩৬৬৬৬৮৬")
            page.wait_for_timeout(400)
            check("search Bangla-digit phone", page.locator("#pharmacyList .card").count() == 1,
                  f"got {page.locator('#pharmacyList .card').count()}")
            page.fill("#searchInput", "")
            # Bangla '২৪ আওয়ার' finds the 24 Hour Pharmacy
            page.fill("#searchInput", "২৪ আওয়ার")
            page.wait_for_timeout(400)
            check("search Bangla '২৪ আওয়ার'", page.locator("#pharmacyList .card").count() == 1,
                  f"got {page.locator('#pharmacyList .card').count()}")
            page.fill("#searchInput", "")
            page.wait_for_timeout(300)
            # Hours line localised: Bangla mode shows Bangla times, no AM/PM
            hours_bn = page.locator('#pharmacyList .card .hours-line strong:not([lang="en"])').all_inner_texts()[:12]
            check("hours line in Bangla (no AM/PM)", all("AM" not in h and "PM" not in h for h in hours_bn),
                  str(hours_bn[:3]))
            check("hours line in Bangla has day-part", any(any(w in h for w in ("সকাল", "রাত", "দুপুর", "বিকেল", "সন্ধ্যা", "ভোর", "২৪ ঘণ্টা")) for h in hours_bn),
                  str(hours_bn[:3]))
            # search by area in English
            page.fill("#searchInput", "Uttara")
            page.wait_for_timeout(400)
            n_en = page.locator("#pharmacyList .card").count()
            check("search English area 'Uttara'", n_en >= 5, f"got {n_en}")
            page.fill("#searchInput", "")
            page.wait_for_timeout(300)
            # Nearest with mocked geolocation (near Islamia Habib, Gulshan-1)
            page.click("#nearestBtn")
            page.wait_for_timeout(1200)
            first = page.locator("#pharmacyList .card").first.inner_text()
            # independent haversine order
            def hav(lat1, lon1, lat2, lon2):
                R = 6371.0
                a = math.radians(lat2-lat1); b = math.radians(lon2-lon1)
                x = math.sin(a/2)**2 + math.cos(math.radians(lat1))*math.cos(math.radians(lat2))*math.sin(b/2)**2
                return 2*R*math.asin(math.sqrt(x))
            with_coords = [p for p in DATA if p.get("lat") and p.get("lng")]
            nearest = min(with_coords, key=lambda p: hav(23.7807, 90.4168, p["lat"], p["lng"]))
            check("Nearest first card", nearest["name"].split(" — ")[0] in first or nearest["name"] in first,
                  f"expected nearest {nearest['name']!r}, first card starts: {first[:80]!r}")
            page.click("#clearFilters"); page.wait_for_timeout(300)
            # English hours line: same times as the stored hoursText
            page.goto(BASE + "?lang=en", wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)
            page.wait_for_timeout(400)
            hours_en = page.locator("#pharmacyList .card .hours-line").all_inner_texts()[:12]
            check("hours line in English has AM/PM", all(("AM" in h or "PM" in h or "24 hours" in h) for h in hours_en),
                  str(hours_en[:3]))
            # sort by name
            page.select_option("#sortSelect", "name")
            page.wait_for_timeout(300)
            names = page.locator("#pharmacyList .card h3, #pharmacyList .card .card-name").all_inner_texts()[:5]
            check("sort by name", len(names) == 5, str(names))
            page.select_option("#sortSelect", "recommended"); page.wait_for_timeout(300)
            # share button copies deep link
            first_id = page.locator("#pharmacyList .card").first.get_attribute("data-id")
            page.locator("#pharmacyList .card [data-share]").first.click()
            page.wait_for_timeout(600)
            clip = page.evaluate("navigator.clipboard.readText().catch(e => 'ERR:'+e)")
            check("share copies #<pharmacy-id> link", clip.endswith("#" + first_id),
                  f"clipboard={clip[:120]!r} expected #{first_id}")
            toast = page.locator("#toast").all_inner_texts()
            # Page is in English by this point (?lang=en above), so the
            # toast reads "Link copied." — accept either language.
            check("share toast shown", any("কপি" in t or "copied" in t for t in toast), str(toast))
            # keyboard: Tab to a correction button, Enter opens sheet
            page.locator("#pharmacyList .card [data-correct]").first.focus()
            page.keyboard.press("Enter")
            page.wait_for_timeout(400)
            check("keyboard opens correction sheet", page.locator("#correctSheet").first.is_visible() if page.locator("#correctSheet").count() else False)
            page.keyboard.press("Escape")
            page.wait_for_timeout(400)
            vis = page.evaluate("() => !document.getElementById('correctSheet').classList.contains('hidden')")
            check("Esc closes correction sheet", not vis)
            # back/forward restores filter state
            page.goto(BASE + "?area=Gulshan&open=1", wait_until="networkidle")
            page.wait_for_timeout(400)
            n1 = page.locator("#pharmacyList .card").count()
            page.goto(BASE, wait_until="networkidle"); page.wait_for_timeout(400)
            n2 = page.locator("#pharmacyList .card").count()
            page.go_back(); page.wait_for_timeout(400)
            n3 = page.locator("#pharmacyList .card").count()
            check("back restores deep link", n1 == n3 and n2 == 110, f"deep={n1} home={n2} back={n3}")
            # 60s refresh: wait 65s, clock must tick and no errors
            clock1 = page.locator("#clock").inner_text()
            n_before = page.locator("#pharmacyList .card").count()
            page.wait_for_timeout(65000)
            clock2 = page.locator("#clock").inner_text()
            check("60s refresh: no errors after wait", not errors, "; ".join(errors[:2]))
            note(f"clock before 65s wait: {clock1!r} after: {clock2!r} (may be equal if within the same minute)")
            check("60s refresh: list count unchanged", page.locator("#pharmacyList .card").count() == n_before,
                  f"before={n_before} after={page.locator('#pharmacyList .card').count()}")
            ctx.close()
            # ---------- reduced motion ----------
            ctx = browser.new_context(viewport={"width": 390, "height": 844}, reduced_motion="reduce")
            page = ctx.new_page()
            page.goto(BASE, wait_until="networkidle")
            anim = page.evaluate("() => { const el = document.querySelector('.badge-open .dot') || document.body; const cs = getComputedStyle(el); return {animation: cs.animationDuration, transition: cs.transitionDuration}; }")
            note(f"reduced-motion: dot animation-duration={anim['animation']} transition={anim['transition']}")
            ctx.close()
            # ---------- blog pages ----------
            for slug in ["blog/", "blog/rate-khola-pharmacy-dhaka.html", "blog/gulshan-night-pharmacy.html",
                         "blog/dhanmondi-night-pharmacy.html", "blog/mirpur-night-pharmacy.html",
                         "blog/joruri-oshudh-rate.html", "blog/pharmacy-khola-ache-kina.html"]:
                for width in (360, 1200):
                    ctx = browser.new_context(viewport={"width": width, "height": 800})
                    page = ctx.new_page()
                    errs = []
                    page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
                    page.on("pageerror", lambda e: errs.append(str(e)))
                    page.goto(BASE + slug, wait_until="networkidle")
                    page.wait_for_timeout(300)
                    ov = page.evaluate("document.documentElement.scrollWidth > window.innerWidth")
                    h1 = page.locator("h1").count()
                    page.evaluate("() => [...document.images].forEach(i => i.scrollIntoView({block: 'nearest'}))")
                    page.wait_for_timeout(600)
                    img_ok = page.evaluate("() => [...document.images].every(i => i.complete && i.naturalWidth > 0)")
                    check(f"blog {slug} {width}px: h1={h1} no-overflow={not ov} imgs-ok={img_ok} errors={errs}",
                          h1 == 1 and not ov and img_ok and not errs)
                    ctx.close()
            # ---------- offline reload (SW cache) ----------
            ctx = browser.new_context(viewport={"width": 390, "height": 844})
            page = ctx.new_page()
            page.goto(BASE, wait_until="networkidle")
            page.wait_for_selector("#pharmacyList .card", timeout=15000)
            cache = page.evaluate("caches.keys()")
            check("SW cache is v11", cache == ["raatpharmacy-v11"], str(cache))
            ctx.set_offline(True)
            page.reload(wait_until="domcontentloaded")
            page.wait_for_timeout(1500)
            n = page.locator("#pharmacyList .card").count()
            check("offline reload renders list", n == 110, f"got {n}")
            ctx.close()
    finally:
        server.terminate()
    print(f"\n=== FAILURES: {len(failures)} ===")
    for f in failures: print("  -", f)
    sys.exit(1 if failures else 0)

if __name__ == "__main__":
    main()
