#!/usr/bin/env python3
"""Round 4 technical SEO audit for RaatPharmacy — static checks.
Prints every finding as ERROR / WARN / OK with evidence.
Run from the repo root: python3 round4-seo-audit.py
"""
import json, re, sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlparse

ROOT = Path(__file__).resolve().parent
BASE = "https://buildempirecr.github.io/raatpharmacy/"
PAGES = ["index.html", "blog/index.html",
         "blog/rate-khola-pharmacy-dhaka.html", "blog/gulshan-night-pharmacy.html",
         "blog/dhanmondi-night-pharmacy.html", "blog/mirpur-night-pharmacy.html",
         "blog/joruri-oshudh-rate.html", "blog/pharmacy-khola-ache-kina.html"]

findings = []
def report(level, page, msg):
    findings.append((level, page, msg))
    print(f"[{level}] {page}: {msg}")

class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = None; self._in_title = False
        self.meta = {}; self.links = []
        self.headings = []; self._cur_h = None
        self.imgs = []; self.anchors = []
        self.lang = None; self.jsonld = []
        self._in_script_ld = False; self._ld_buf = ""
        self._in_head = False
        self.external_urls = set()
        self.has_viewport = False; self.has_charset = False
    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "html": self.lang = a.get("lang")
        if tag == "head": self._in_head = True
        if tag == "title": self._in_title = True
        if tag == "meta":
            if "charset" in a: self.has_charset = True
            k = a.get("name") or a.get("property")
            if k: self.meta.setdefault(k, []).append(a.get("content", ""))
            if a.get("name") == "viewport": self.has_viewport = True
        if tag == "link":
            self.links.append(a)
            # Only resource fetches count as external requests (stylesheet /
            # preconnect / icon). A plain outbound <a> link is not a request.
            if a.get("rel") in ("stylesheet", "preconnect", "dns-prefetch", "icon", "apple-touch-icon", "manifest"):
                href = a.get("href", "")
                if href.startswith(("http://", "https://")) and not href.startswith(BASE):
                    self.external_urls.add(href)
        if tag in ("h1","h2","h3","h4","h5","h6"):
            self._cur_h = (tag, "")
        if tag == "img":
            self.imgs.append(a)
            src = a.get("src", "")
            if src.startswith(("http://", "https://")) and not src.startswith(BASE):
                self.external_urls.add(src)
        if tag == "a":
            self.anchors.append(a.get("href", ""))
        if tag == "script" and a.get("type") == "application/ld+json":
            self._in_script_ld = True; self._ld_buf = ""
    def handle_endtag(self, tag):
        if tag == "head": self._in_head = False
        if tag == "title": self._in_title = False
        if tag in ("h1","h2","h3","h4","h5","h6") and self._cur_h:
            self.headings.append(self._cur_h); self._cur_h = None
        if tag == "script" and self._in_script_ld:
            self._in_script_ld = False
            self.jsonld.append(self._ld_buf)
    def handle_data(self, data):
        if self._in_title: self.title = (self.title or "") + data
        if self._cur_h: self._cur_h = (self._cur_h[0], self._cur_h[1] + data)
        if self._in_script_ld: self._ld_buf += data

data = json.loads((ROOT / "data/pharmacies.json").read_text())
data = data["pharmacies"] if isinstance(data, dict) else data
print(f"DATA: {len(data)} pharmacies")
areas = sorted({p.get("area") for p in data})
print(f"DATA: {len(areas)} areas")

parsed = {}
for p in PAGES:
    html = (ROOT / p).read_text()
    pg = Page(); pg.feed(html); parsed[p] = (pg, html)
    # --- title ---
    t = (pg.title or "").strip()
    if not t: report("ERROR", p, "missing <title>")
    elif len(t) < 30 or len(t) > 60:
        report("WARN", p, f"title length {len(t)} chars (ideal 30-60): {t!r}")
    else: report("OK", p, f"title {len(t)} chars: {t!r}")
    # --- meta description ---
    d = pg.meta.get("description", [""])[0]
    if not d: report("ERROR", p, "missing meta description")
    elif len(d) < 70 or len(d) > 160:
        report("WARN", p, f"meta description length {len(d)} (ideal 70-160): {d[:80]!r}")
    else: report("OK", p, f"meta description {len(d)} chars")
    # --- canonical ---
    can = [l for l in pg.links if l.get("rel") == "canonical"]
    if len(can) != 1: report("ERROR", p, f"{len(can)} canonical links")
    else:
        href = can[0].get("href", "")
        expected = BASE + ("" if p == "index.html" else ("blog/" if p == "blog/index.html" else p))
        if href != expected:
            report("ERROR", p, f"canonical {href!r} != expected {expected!r}")
        else: report("OK", p, f"canonical correct: {href}")
    # --- OG / twitter ---
    for k in ("og:title","og:description","og:url","og:image","og:type"):
        if k not in pg.meta: report("ERROR", p, f"missing {k}")
    ogimg = pg.meta.get("og:image", [""])[0]
    if ogimg and not ogimg.startswith(BASE):
        report("ERROR", p, f"og:image not absolute on site: {ogimg}")
    if "og:image:width" not in pg.meta or "og:image:height" not in pg.meta:
        report("WARN", p, "og:image dimensions missing")
    if "og:image:alt" not in pg.meta: report("WARN", p, "og:image:alt missing")
    if pg.meta.get("twitter:card", [""])[0] != "summary_large_image":
        report("WARN", p, f"twitter:card = {pg.meta.get('twitter:card')}")
    if "twitter:image" not in pg.meta: report("ERROR", p, "missing twitter:image")
    if "article" in (pg.meta.get("og:type", [""])[0] or ""):
        if "article:modified_time" not in pg.meta:
            report("WARN", p, "article page has no article:modified_time meta (JSON-LD dateModified exists)")
        elif pg.meta["article:modified_time"][0] != "2026-11-29":
            report("WARN", p, f"article:modified_time={pg.meta['article:modified_time'][0]} (expected 2026-11-29)")
    # --- lang / viewport / charset ---
    if not pg.lang: report("ERROR", p, "missing lang attribute")
    else: report("OK", p, f"lang={pg.lang}")
    if not pg.has_viewport: report("ERROR", p, "missing viewport meta")
    if not pg.has_charset: report("ERROR", p, "missing charset meta")
    # --- theme-color / favicon ---
    tc = pg.meta.get("theme-color", [])
    if not tc: report("WARN", p, "no theme-color meta")
    icons = [l for l in pg.links if "icon" in (l.get("rel") or "")]
    if not icons: report("WARN", p, "no favicon link")
    # --- hreflang ---
    hl = [l for l in pg.links if l.get("rel") == "alternate"]
    if hl: report("INFO", p, f"hreflang/alternate links present: {hl}")
    else: report("INFO", p, "no hreflang (see report for decision)")
    # --- headings ---
    h1s = [h for h in pg.headings if h[0] == "h1"]
    if len(h1s) != 1: report("ERROR", p, f"{len(h1s)} h1 tags: {[h[1].strip()[:60] for h in h1s]}")
    else: report("OK", p, f"one h1: {h1s[0][1].strip()[:70]!r}")
    order = [int(h[0][1]) for h in pg.headings]
    bad = any(order[i+1] > order[i]+1 for i in range(len(order)-1))
    if bad: report("WARN", p, f"heading level skip in order: {pg.headings}")
    # --- images ---
    for im in pg.imgs:
        src = im.get("src", "")
        alt = im.get("alt")
        if alt is None: report("ERROR", p, f"img missing alt: {src}")
        elif alt.strip() == "":
            # Blog index thumbs: alt="" is CORRECT here — the image is a
            # decorative duplicate of the article hero, and the card's <h2>
            # link right below it names the article for screen readers.
            if p == "blog/index.html":
                report("OK", p, f"img alt='' is correct (decorative thumb; card h2 link names the article): {src}")
            else:
                report("WARN", p, f"img empty alt (decorative?): {src}")
        if "width" not in im or "height" not in im:
            report("WARN", p, f"img missing width/height (CLS risk): {src}")
        if im.get("loading") != "lazy" and "og.png" not in src and "icon" not in src:
            report("INFO", p, f"img not lazy-loaded: {src}")
    # --- external requests ---
    if pg.external_urls:
        report("ERROR", p, f"external URLs referenced: {sorted(pg.external_urls)}")
    else: report("OK", p, "zero external URLs in markup")
    # --- JSON-LD ---
    if not pg.jsonld: report("ERROR", p, "no JSON-LD")
    for i, raw in enumerate(pg.jsonld):
        try:
            obj = json.loads(raw)
        except Exception as e:
            report("ERROR", p, f"JSON-LD #{i} INVALID JSON: {e}")
            continue
        t = obj.get("@type")
        report("OK", p, f"JSON-LD #{i} parses, @type={t}")
        if t == "ItemList":
            n = obj.get("numberOfItems")
            items = obj.get("itemListElement", [])
            if n != len(data): report("ERROR", p, f"ItemList numberOfItems={n} but data has {len(data)}")
            if len(items) != len(data): report("ERROR", p, f"ItemList has {len(items)} elements but data has {len(data)}")
            # Authoritative check: regenerate with round3-jsonld.py and diff.
            import importlib.util
            spec = importlib.util.spec_from_file_location("r3jsonld", ROOT / "round3-jsonld.py")
            gen = importlib.util.module_from_spec(spec); spec.loader.exec_module(gen)
            expected = json.loads(gen.build())
            exp_items = expected["itemListElement"]
            if expected != obj:
                for i, (got, exp) in enumerate(zip(items, exp_items)):
                    if got != exp:
                        g, e = got.get("item", {}), exp.get("item", {})
                        for k in sorted(set(g) | set(e)):
                            if g.get(k) != e.get(k):
                                report("ERROR", p, f"ItemList pos {i+1} field {k}: page={json.dumps(g.get(k), ensure_ascii=False)[:120]} regen={json.dumps(e.get(k), ensure_ascii=False)[:120]}")
                if len(items) != len(exp_items):
                    report("ERROR", p, f"ItemList length {len(items)} vs regenerated {len(exp_items)}")
            else:
                report("OK", p, f"ItemList byte-identical to round3-jsonld.py regeneration: {len(items)} pharmacies")
        if t == "Article":
            for f in ("headline","author","datePublished","dateModified","mainEntityOfPage"):
                if f not in obj: report("ERROR", p, f"Article JSON-LD missing {f}")
            if obj.get("dateModified") != "2026-11-29":
                report("WARN", p, f"Article dateModified={obj.get('dateModified')} (expected 2026-11-29)")
            if obj.get("headline") != (pg.title or "").replace(" | RaatPharmacy","").strip():
                report("INFO", p, f"Article headline vs title differ: {obj.get('headline')!r} vs {pg.title!r}")
        if t == "BreadcrumbList":
            els = obj.get("itemListElement", [])
            for el in els:
                it = el.get("item", "")
                if isinstance(it, str) and it.startswith(BASE):
                    rel = it[len(BASE):]
                    f = ROOT / ("index.html" if rel in ("", "/") else (rel.rstrip("/") + "/index.html" if rel.endswith("/") else rel))
                    if not f.exists():
                        report("ERROR", p, f"BreadcrumbList URL 404s locally: {it}")
            else:
                report("OK", p, f"BreadcrumbList URLs resolve ({len(els)} items)")
    # --- internal links ---
    for href in pg.anchors:
        if not href or href.startswith(("#", "tel:", "mailto:", "javascript:")):
            continue
        if href.startswith(("http://", "https://")):
            if href.startswith(BASE):
                rel = href[len(BASE):]
                if rel and not (ROOT / rel).exists() and not (ROOT / (rel.rstrip("/") + "/index.html")).exists():
                    report("ERROR", p, f"absolute internal link to missing file: {href}")
            continue
        # relative
        base_dir = (ROOT / p).parent
        target = href.split("#")[0].split("?")[0]
        if not target: continue
        cand = (base_dir / target)
        ok = cand.exists() or (cand.is_dir() and (cand / "index.html").exists()) or ((base_dir / (target.rstrip("/") + "/index.html")).exists())
        if not ok:
            report("ERROR", p, f"broken internal link: {href!r} (from {p})")

# --- duplicates across pages ---
titles = {}
for p in PAGES:
    pg, _ = parsed[p]
    t = (pg.title or "").strip()
    if t in titles: report("ERROR", p, f"duplicate title with {titles[t]}: {t!r}")
    titles[t] = p
descs = {}
for p in PAGES:
    pg, _ = parsed[p]
    d = pg.meta.get("description", [""])[0]
    if d in descs: report("ERROR", p, f"duplicate meta description with {descs[d]}")
    descs[d] = p

# --- sitemap ---
import xml.etree.ElementTree as ET
sm = ET.parse(ROOT / "sitemap.xml").getroot()
ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
urls = [(u.find("s:loc", ns).text, (u.find("s:lastmod", ns).text if u.find("s:lastmod", ns) is not None else None)) for u in sm.findall("s:url", ns)]
print(f"\nSITEMAP: {len(urls)} URLs")
for loc, lm in urls:
    rel = loc[len(BASE):] if loc.startswith(BASE) else loc
    f = ROOT / (rel if rel else "index.html")
    if rel == "": f = ROOT / "index.html"
    elif rel.endswith("/"): f = ROOT / rel / "index.html"
    if not f.exists():
        report("ERROR", "sitemap.xml", f"URL {loc} -> missing file {f}")
    if lm != "2026-11-29":
        report("WARN", "sitemap.xml", f"lastmod {lm} for {loc} (not 2026-11-29)")
# missing pages in sitemap?
sitemap_set = {loc[len(BASE):] for loc, _ in urls}
for p in PAGES:
    key = "" if p == "index.html" else ("blog/" if p == "blog/index.html" else p)
    if key not in sitemap_set:
        report("ERROR", "sitemap.xml", f"page missing from sitemap: {p}")

# --- robots ---
rb = (ROOT / "robots.txt").read_text()
print(f"\nROBOTS:\n{rb}")
if "Sitemap:" not in rb: report("ERROR", "robots.txt", "no Sitemap reference")
if "Disallow: /" in rb and "Disallow: /$" not in rb:
    report("ERROR", "robots.txt", "blocks everything")

# --- external requests in CSS/JS ---
for f in ["styles.css", "app.js", "blog/blog.css", "sw.js"]:
    txt = (ROOT / f).read_text(errors="ignore")
    ext = re.findall(r"https?://(?!buildempirecr\.github\.io|schema\.org|www\.w3\.org)[^\s\"'\)]+", txt)
    # wa.me / google.com/maps are outbound links opened only when the user
    # taps Call/WhatsApp/Directions — not fetched resources. Not an error.
    real = [u for u in set(ext) if not u.startswith(("https://wa.me", "https://www.google.com/maps"))]
    if real: report("ERROR", f, f"external URLs fetched: {sorted(real)}")
    elif ext: report("OK", f, "no external resource fetches (only user-tap outbound links: wa.me, google.com/maps)")
    else: report("OK", f, "no external URLs (fonts self-hosted)")

# --- page weight ---
total = 0
for f in ROOT.rglob("*"):
    if f.is_file() and ".git" not in f.parts:
        total += f.stat().st_size
print(f"\nTotal repo size: {total/1024:.0f} KB")
for f in ["index.html", "styles.css", "app.js", "data/pharmacies.json", "blog/blog.css"]:
    print(f"  {f}: {(ROOT/f).stat().st_size/1024:.1f} KB")

# --- manifest ---
man = json.loads((ROOT / "manifest.webmanifest").read_text())
for icon in man.get("icons", []):
    if not (ROOT / icon["src"]).exists():
        report("ERROR", "manifest", f"icon missing: {icon['src']}")
print(f"\nManifest theme_color={man.get('theme_color')}, start_url={man.get('start_url')}")
# theme-color meta vs manifest mismatch check
pg, _ = parsed["index.html"]
tc = pg.meta.get("theme-color", [""])[0]
if tc and tc.lower() != man.get("theme_color", "").lower():
    report("WARN", "index.html", f"theme-color meta {tc} != manifest {man.get('theme_color')}")

errs = [f for f in findings if f[0] == "ERROR"]
warns = [f for f in findings if f[0] == "WARN"]
print(f"\n=== SUMMARY: {len(errs)} ERRORS, {len(warns)} WARNINGS ===")
sys.exit(1 if errs else 0)
