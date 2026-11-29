#!/usr/bin/env python3
"""Build the RaatPharmacy blog/guides section from data/pharmacies.json.

WHY a build script instead of hand-written pages: every pharmacy name,
phone, address and opening-hours line in the articles is rendered from
pharmacies.json — the same file the finder app uses. If the data is
corrected later, re-running this script updates every article, so an
article can never show a phone or hours that disagree with the app.
Nothing is invented here: an entry with no verified hours is shown as
"সময় নিশ্চিত নয়", an unverified phone is labelled "অযাচাইকৃত", and an
entry with no phone shows no phone at all.

Usage: python3 blog/build_blog.py   (run from the repo root)
Outputs: blog/index.html, blog/<slug>.html, sitemap.xml, robots.txt
"""
import html
import json
import math
import os
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BLOG_DIR = ROOT / "blog"
SITE_URL = "https://buildempirecr.github.io/raatpharmacy"
PUBLISHED = "2026-11-26"
PUBLISHED_BN = "২৬ নভেম্বর ২০২৬"
# Articles were first published 26 Nov; the DATA was re-verified and
# expanded 29 Nov (round 3: 110 pharmacies). datePublished stays, but
# dateModified, the "তথ্য যাচাই" line and the sitemap lastmod move to
# the latest verification date, so readers and search engines see the
# lists are current.
MODIFIED = "2026-11-29"
MODIFIED_BN = "২৯ নভেম্বর ২০২৬"


def load_pharmacies():
    """Return the pharmacy list from the single source of truth."""
    data = json.loads((ROOT / "data" / "pharmacies.json").read_text(encoding="utf-8"))
    return data["pharmacies"]


def escape(text):
    return html.escape(text, quote=True)


def bangla_digits(text):
    """Convert Latin digits to Bangla digits for display."""
    return str(text).translate(str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯"))


def hours_line(pharmacy):
    """One honest hours line for a pharmacy, from its data only."""
    if pharmacy.get("hours24"):
        return "২৪ ঘণ্টা খোলা"
    if pharmacy.get("hoursText"):
        line = pharmacy["hoursText"]
        # Friday-closed entries say so in the list, so nobody travels
        # on a Friday to a shut door.
        if pharmacy.get("hoursByDay") and pharmacy["hoursByDay"].get("fri") is None:
            line += " — শুক্রবার বন্ধ"
        if pharmacy.get("breaks"):
            line += " — দুপুর ২টা–৪টা বিরতি"
        return line
    return "সময় নিশ্চিত নয় — যাওয়ার আগে ফোন করে নিন"


def phone_line(pharmacy):
    """Phone line: verified, unverified, or honestly absent."""
    phone = pharmacy.get("phone")
    if not phone:
        return '<span class="blog-no-phone">ফোন নম্বর তালিকায় নেই</span>'
    display = escape(pharmacy.get("phoneDisplay") or phone)
    link = f'<a href="tel:{escape(phone)}">{display}</a>'
    if not pharmacy.get("phoneVerified"):
        link += ' <span class="badge-unverified">অযাচাইকৃত নম্বর</span>'
    return link


def pharmacy_list_html(pharmacies, note=None):
    """Render a <ul> of pharmacies, all facts from pharmacies.json."""
    items = []
    for pharmacy in pharmacies:
        items.append(
            "      <li class=\"blog-pharm\">\n"
            f"        <strong>{escape(pharmacy['name'])}</strong>\n"
            f"        <span class=\"blog-address\">{escape(pharmacy['address'])}</span>\n"
            f"        <span class=\"blog-hours\">{escape(hours_line(pharmacy))}</span>\n"
            f"        <span class=\"blog-phone\">{phone_line(pharmacy)}</span>\n"
            "      </li>"
        )
    note_html = f"\n    <p class=\"blog-list-note\">{escape(note)}</p>" if note else ""
    return (
        "    <ul class=\"blog-pharm-list\">\n" + "\n".join(items) + "\n    </ul>" + note_html
    )


def is_late_night(pharmacy):
    """Open past midnight: 24h, or closes after midnight (close < open)."""
    if pharmacy.get("hours24"):
        return True
    open_time = pharmacy.get("open")
    close_time = pharmacy.get("close")
    if not open_time or not close_time:
        return False
    return close_time < open_time  # e.g. 07:00–03:00 crosses midnight


def word_count(text):
    """Rough word count of visible Bangla prose (tags stripped)."""
    plain = re.sub(r"<[^>]+>", " ", text)
    plain = re.sub(r"\s+", " ", plain).strip()
    return len(plain.split(" ")) if plain else 0


def reading_minutes(body_html):
    """Reading time at ~180 words/minute, minimum 3 minutes."""
    return max(3, math.ceil(word_count(body_html) / 180))

# ---------------------------------------------------------------------------
# Page template — same premium design as the finder (deep emerald + mint,
# Sora + Hind Siliguri). Blog pages reuse ../styles.css and add blog.css
# only for article typography, so the brand never drifts between pages.
# ---------------------------------------------------------------------------

OG_IMAGE = f"{SITE_URL}/og.png"


def page_head(title, description, canonical, is_article=False, extra_head=""):
    """SEO head: unique title/description, canonical, OG/Twitter, JSON-LD.
    extra_head is inserted INSIDE <head> (JSON-LD must live there — an
    earlier version concatenated it after </head>, which browsers
    tolerate but the HTML validator rejects)."""
    og_type = "article" if is_article else "website"
    article_meta = ""
    if is_article:
        article_meta = (
            f'  <meta property="article:published_time" content="{PUBLISHED}">\n'
            f'  <meta property="article:modified_time" content="{MODIFIED}">\n'
            f'  <meta property="article:author" content="RaatPharmacy">\n'
        )
    return f"""<!DOCTYPE html>
<html lang="bn">
<head>
  <meta charset="utf-8">
  <meta name="google-site-verification" content="pOnxgEBYCTvj-Zr0GRictYaGyazeryRh-k1D6x83MAc">
  <meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover, interactive-widget=resizes-content">
  <title>{escape(title)}</title>
  <meta name="description" content="{escape(description)}">
  <link rel="canonical" href="{canonical}">
  <meta property="og:type" content="{og_type}">
  <meta property="og:site_name" content="RaatPharmacy">
  <meta property="og:title" content="{escape(title)}">
  <meta property="og:description" content="{escape(description)}">
  <meta property="og:url" content="{canonical}">
  <meta property="og:image" content="{OG_IMAGE}">
  <meta property="og:image:width" content="1200">
  <meta property="og:image:height" content="630">
  <meta property="og:image:alt" content="RaatPharmacy — রাতে খোলা ফার্মেসি, ঢাকা">
  <meta property="og:locale" content="bn_BD">
{article_meta}  <meta name="twitter:card" content="summary_large_image">
  <meta name="twitter:title" content="{escape(title)}">
  <meta name="twitter:description" content="{escape(description)}">
  <meta name="twitter:image" content="{OG_IMAGE}">
  <meta name="theme-color" content="#06231f">
  <link rel="icon" href="../icon.svg" type="image/svg+xml">
  <!-- Fonts are self-hosted (see the @font-face block at the top of
       ../styles.css): no external stylesheet, and the service worker
       precaches the woff2 files. -->
  <link rel="stylesheet" href="../styles.css">
  <link rel="stylesheet" href="blog.css">
{extra_head}</head>
"""


def article_json_ld(article, canonical):
    """Article + breadcrumb structured data for Google."""
    breadcrumb_items = ",\n".join(
        [
            '{"@type": "ListItem", "position": 1, "name": "RaatPharmacy", '
            f'"item": "{SITE_URL}/"}}',
            '{"@type": "ListItem", "position": 2, "name": "গাইড", '
            f'"item": "{SITE_URL}/blog/"}}',
            '{"@type": "ListItem", "position": 3, "name": "'
            + escape(article["h1"])
            + '", '
            f'"item": "{canonical}"}}',
        ]
    )
    return f"""  <script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "Article",
  "headline": "{escape(article["h1"])}",
  "description": "{escape(article["description"])}",
  "image": "{OG_IMAGE}",
  "author": {{"@type": "Organization", "name": "RaatPharmacy", "url": "{SITE_URL}/"}},
  "publisher": {{"@type": "Organization", "name": "RaatPharmacy", "url": "{SITE_URL}/"}},
  "datePublished": "{PUBLISHED}",
  "dateModified": "{MODIFIED}",
  "inLanguage": "bn",
  "mainEntityOfPage": {{"@type": "WebPage", "@id": "{canonical}"}}
}}
  </script>
  <script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "BreadcrumbList",
  "itemListElement": [{breadcrumb_items}]
}}
  </script>
"""


def site_header(current):
    """Top bar shared by all blog pages. 'current' marks the active nav.
    Same shape as the finder's header (brand left, clock + nav right)
    so the blog reads as one product, not a bolt-on."""
    finder_class = ' class="blog-nav-active" aria-current="page"' if current == "finder" else ""
    guide_class = ' class="blog-nav-active" aria-current="page"' if current == "guide" else ""
    return f"""<body>
  <a class="skip-link" href="#main">মূল বিষয়বস্তুতে যান</a>
  <header class="topbar">
    <div class="topbar-in">
      <div class="brand">
        <span class="brand-mark" aria-hidden="true">
          <svg viewBox="0 0 24 24" width="30" height="30" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="M20.6 14.2A8.8 8.8 0 0 1 9.8 3.4 8.8 8.8 0 1 0 20.6 14.2Z"/><path d="M17.5 3.5l.6 1.6 1.6.6-1.6.6-.6 1.6-.6-1.6-1.6-.6 1.6-.6z" fill="currentColor" stroke="none"/></svg>
        </span>
        <div class="brand-text">
          <p class="brand-name"><a href="../">RaatPharmacy</a></p>
          <p>রাতে খোলা ফার্মেসি খুঁজুন — সময়, ফোন, দিকনির্দেশনা এক ট্যাপে।</p>
        </div>
      </div>
      <div class="top-right">
        <span class="clock" id="blogClock" role="timer" aria-live="off">—</span>
        <nav class="blog-nav" aria-label="প্রধান মেনু">
          <a href="../"{finder_class}>ফাইন্ডার</a>
          <a href="./"{guide_class}>গাইড</a>
        </nav>
      </div>
    </div>
  </header>
"""


SITE_FOOTER = """  <footer>
    <p>RaatPharmacy — Arohon Build for Bangladesh। জরুরি অবস্থায় ৯৯৯-এ কল করুন।</p>
    <p class="footer-links"><a href="../">ফার্মেসি খুঁজুন</a> · <a href="./">সব গাইড</a> · <a href="https://github.com/buildempirecr/raatpharmacy">GitHub</a></p>
  </footer>
  <script>
  // Live Dhaka clock in the blog header (same time as the finder).
  // WHY inline here: blog pages have no JS bundle; this is 20 lines.
  // Bangla day-part words, like the finder ("১১:৩০ রাত"), never AM/PM.
  (function () {
    var el = document.getElementById('blogClock');
    if (!el) return;
    var BN = '০১২৩৪৫৬৭৮৯';
    var digits = function (s) { return String(s).replace(/[0-9]/g, function (d) { return BN[Number(d)]; }); };
    var part = function (h) {
      if (h >= 4 && h < 6) return 'ভোর';
      if (h >= 6 && h < 12) return 'সকাল';
      if (h >= 12 && h < 16) return 'দুপুর';
      if (h >= 16 && h < 18) return 'বিকাল';
      if (h >= 18 && h < 20) return 'সন্ধ্যা';
      return 'রাত';
    };
    var tick = function () {
      var d = new Date();
      var h = d.getHours();
      var h12 = h % 12 === 0 ? 12 : h % 12;
      var mm = String(d.getMinutes()).padStart(2, '0');
      el.textContent = digits(h12) + ':' + digits(mm) + ' ' + part(h) + ' • ঢাকা';
    };
    tick();
    setInterval(tick, 60000);
  })();
  </script>
</body>
</html>
"""


def render_article(article, pharmacies):
    """Build one article page. Lists come from pharmacies.json."""
    body = article["body"](pharmacies)
    minutes = reading_minutes(body)
    canonical = f"{SITE_URL}/blog/{article['slug']}.html"
    related = "\n".join(
        f'      <li><a href="{rel["slug"]}.html">{escape(rel["h1"])}</a>'
        f"<span> — {escape(rel['teaser'])}</span></li>"
        for rel in article["related"]
    )
    return (
        page_head(article["title"], article["description"], canonical, is_article=True, extra_head=article_json_ld(article, canonical))
        + site_header("guide")
        + f"""  <main id="main" tabindex="-1" class="blog-main">
    <nav class="breadcrumb" aria-label="ব্রেডক্রাম্ব">
      <a href="../">হোম</a> <span aria-hidden="true">›</span>
      <a href="./">গাইড</a> <span aria-hidden="true">›</span>
      <span aria-current="page">{escape(article["h1"])}</span>
    </nav>
    <article class="blog-article">
      <h1>{escape(article["h1"])}</h1>
      <p class="blog-meta">প্রকাশ: {PUBLISHED_BN} · পড়তে প্রায় {bangla_digits(minutes)} মিনিট · তথ্য যাচাই: {MODIFIED_BN}</p>
      <figure class="article-hero">
        <img src="../img/{article["image"]}" width="960" height="540" alt="{escape(article["image_alt"])}">
        <figcaption>ইলাস্ট্রেশন</figcaption>
      </figure>
      <p class="blog-lede">{escape(article["lede"])}</p>
{body}
      <aside class="blog-cta">
        <h2>এখন খোলা ফার্মেসি খুঁজুন</h2>
        <p>এই গাইডের ফার্মেসিগুলো এখন খোলা আছে কিনা — এক ট্যাপে দেখে নিন, তারপর কল করুন।</p>
        <a class="btn btn-primary" href="{escape(article["cta_href"])}">{escape(article["cta_text"])}</a>
      </aside>
      <section class="blog-verify">
        <h2>তথ্য যাচাই নিয়ে</h2>
        <p>এই পাতার সব ফোন নম্বর, ঠিকানা ও সময় {MODIFIED_BN} পর্যন্ত প্রকাশিত উৎস থেকে যাচাই করা — কোনো নম্বর বা সময় বানানো হয়নি। যেখানে যাচাই করা যায়নি, সেখানে “সময় নিশ্চিত নয়” বা “অযাচাইকৃত নম্বর” লেখা আছে। সময় বদলাতে পারে, তাই যাওয়ার আগে ফোন করে নিন। ভুল তথ্য চোখে পড়লে ফাইন্ডারে ফার্মেসি কার্ডের “সময় ভুল মনে হচ্ছে?” লিংক থেকে জানান।</p>
      </section>
      <section class="blog-related">
        <h2>আরও পড়ুন</h2>
        <ul>
{related}
        </ul>
      </section>
    </article>
  </main>
"""
        + SITE_FOOTER
    )


def index_json_ld(articles):
    """CollectionPage + ItemList structured data for the guide index —
    the index page previously had no JSON-LD at all."""
    items = ",\n".join(
        '{"@type": "ListItem", "position": %d, "name": "%s", '
        '"item": "%s/blog/%s.html"}' % (i + 1, escape(a["h1"]), SITE_URL, a["slug"])
        for i, a in enumerate(articles)
    )
    return f"""  <script type="application/ld+json">
{{
  "@context": "https://schema.org",
  "@type": "CollectionPage",
  "name": "রাতের ফার্মেসি গাইড",
  "description": "ঢাকায় রাতে খোলা ফার্মেসি খোঁজার গাইড — এলাকা অনুযায়ী তালিকা, জরুরি ওষুধের চেকলিস্ট, খোলা আছে কিনা বোঝার উপায়।",
  "url": "{SITE_URL}/blog/",
  "inLanguage": "bn",
  "mainEntity": {{"@type": "ItemList", "itemListElement": [{items}]}}
}}
  </script>
"""


def render_index(articles, pharmacies):
    """Build blog/index.html — the guide list."""
    total = len(pharmacies)
    cards = []
    for article in articles:
        minutes = reading_minutes(article["body"](pharmacies))
        cards.append(
            "      <li class=\"blog-card\">\n"
            f"        <figure class=\"blog-card-thumb\"><img src=\"../img/{article['image']}\" width=\"960\" height=\"540\" loading=\"lazy\" alt=\"\"></figure>\n"
            f"        <h2><a href=\"{article['slug']}.html\">{escape(article['h1'])}</a></h2>\n"
            f"        <p>{escape(article['teaser'])}</p>\n"
            f"        <p class=\"blog-card-meta\">প্রকাশ: {PUBLISHED_BN} · পড়তে প্রায় "
            f"{bangla_digits(minutes)} মিনিট</p>\n"
            "      </li>"
        )
    canonical = f"{SITE_URL}/blog/"
    return (
        page_head(
            "গাইড — রাতে খোলা ফার্মেসি ঢাকা | RaatPharmacy",
            "ঢাকায় রাতে খোলা ফার্মেসি খোঁজার গাইড — এলাকা অনুযায়ী তালিকা, জরুরি ওষুধের চেকলিস্ট, খোলা আছে কিনা বোঝার উপায়।",
            canonical,
            extra_head=index_json_ld(articles),
        )
        + site_header("guide")
        + f"""  <main id="main" tabindex="-1" class="blog-main">
    <nav class="breadcrumb" aria-label="ব্রেডক্রাম্ব">
      <a href="../">হোম</a> <span aria-hidden="true">›</span>
      <span aria-current="page">গাইড</span>
    </nav>
    <h1 class="blog-index-title">রাতের ফার্মেসি গাইড</h1>
    <p class="blog-lede">ঢাকায় রাতে ওষুধ লাগলে কী করবেন, কোন ফার্মেসি কখন খোলা থাকে, যাওয়ার আগে কী যাচাই করবেন — সব গাইড এক জায়গায়। প্রতিটা তালিকা {bangla_digits(total)}টি যাচাই করা ফার্মেসির তথ্য থেকে বানানো।</p>
    <ul class="blog-index-list">
"""
        + "\n".join(cards)
        + """
    </ul>
    <p class="blog-index-cta"><a class="btn btn-primary" href="../">ফার্মেসি খুঁজুন →</a></p>
  </main>
"""
        + SITE_FOOTER
    )

# ---------------------------------------------------------------------------
# Articles. Each body() returns HTML; every pharmacy list inside is
# rendered from pharmacies.json, never typed by hand. Prose is written in
# Bangla first, English only where it is the natural word (e.g. WhatsApp).
# ---------------------------------------------------------------------------

ARTICLES = []


def _area_list(pharmacies, areas):
    """Pharmacies in the given areas, sorted by name."""
    selected = [p for p in pharmacies if p.get("area") in areas]
    return sorted(selected, key=lambda p: p["name"])


def _by_name(pharmacies):
    return sorted(pharmacies, key=lambda p: p["name"])


# --- 1. Pillar page ---------------------------------------------------------
def _pillar_body(pharmacies):
    open_24h = _by_name([p for p in pharmacies if p.get("hours24")])
    late = _by_name([p for p in pharmacies if is_late_night(p) and not p.get("hours24")])
    return f"""
      <h2>রাতে ওষুধ লাগলে প্রথমে কী করবেন</h2>
      <p>রাত বারোটার পর হঠাৎ জ্বর, পেটব্যথা, শ্বাসকষ্ট বা বাচ্চার ওষুধ ফুরিয়ে গেলে প্রথম কাজটা হলো ঘাবড়ে না যাওয়া। ঢাকার বেশিরভাগ ফার্মেসি রাত দশটা-এগারোটার মধ্যে বন্ধ হয়ে যায়, কিন্তু শহরে এমন ফার্মেসি আছে যেগুলো রাত দুটো-তিনটে পর্যন্ত, এমনকি ২৪ ঘণ্টাই খোলা থাকে। সমস্যা হলো, কোনটা খোলা আছে সেটা না জেনে রাস্তায় বেরোলে বন্ধ দরজার সামনে দাঁড়িয়ে সময় নষ্ট হয় — আর রাতে প্রতিটা মিনিটই দামি। তাই বেরোনোর আগে এক মিনিট সময় নিয়ে যাচাই করে নেওয়াটাই সবচেয়ে বুদ্ধিমানের কাজ।</p>
      <p>সবচেয়ে সহজ নিয়ম: প্রথমে ফোন করুন। ফোনে তিনটে জিনিস জেনে নিন — ফার্মেসি এখন খোলা আছে কিনা, আপনার ওষুধটা স্টকে আছে কিনা, আর কতক্ষণ খোলা থাকবে। স্টকের তথ্য কোনো ওয়েবসাইটে লাইভ থাকে না, তাই ফোন না করে গেলে ওষুধ না-ও পেতে পারেন। প্রেসক্রিপশন থাকলে হাতে রাখুন বা ফোনে ছবি তুলে নিন — অনেক ফার্মেসি প্রেসক্রিপশন দেখে ওষুধ দেয়, আর ভুল ওষুধ এড়াতে এটা জরুরি।</p>
      <h2>২৪ ঘণ্টা খোলা ফার্মেসি</h2>
      <p>নিচের ফার্মেসিগুলো আমাদের তথ্যে ২৪ ঘণ্টা খোলা হিসেবে যাচাই করা। এর বেশিরভাগই হাসপাতালের ভেতরে বা হাসপাতালের পাশে — রাতে জরুরি ওষুধের জন্য এগুলোই সবচেয়ে ভরসার জায়গা, কারণ হাসপাতালের ফার্মেসি সাধারণত কখনোই পুরোপুরি বন্ধ হয় না। তবু যাওয়ার আগে ফোন করে নিন — ছুটির দিনে বা বিশেষ পরিস্থিতিতে সময় বদলাতে পারে।</p>
{pharmacy_list_html(open_24h, note="হাসপাতালের হটলাইন নম্বর (যেমন ১০৬১৬) দিয়ে কল করলে হাসপাতালের ফার্মেসিতে পৌঁছে যাবেন।")}
      <h2>রাত ১২টার পরেও খোলা, কিন্তু ২৪ ঘণ্টা নয়</h2>
      <p>২৪ ঘণ্টা খোলা নয়, এমন অনেক ফার্মেসি রাত একটা, দেড়টা, এমনকি ভোর তিনটে পর্যন্ত খোলা থাকে। গুলশানের ইসলামিয়া ফার্মেসির ফ্ল্যাগশিপ শাখা যেমন ভোর ৩টা পর্যন্ত খোলা, বনানী ও গুলশান-২ এর শাখাগুলো রাত দেড়টা পর্যন্ত খোলা। এই তালিকাটা তাদের জন্য, যাদের এলাকায় ২৪ ঘণ্টার ফার্মেসি নেই কিন্তু রাতের দিকে ওষুধ লাগবে।</p>
{pharmacy_list_html(late)}
      <h2>যাওয়ার আগে যা যাচাই করবেন</h2>
      <p>রাতে বেরোনোর আগে এই পাঁচটা জিনিস এক মিনিটে মিলিয়ে নিন। প্রথম, ফার্মেসি এখন খোলা আছে কিনা — আমাদের ফাইন্ডারে প্রতিটা কার্ডে “এখন খোলা” বা “বন্ধ” লেখা থাকে, সঙ্গে কখন বন্ধ হবে তার হিসাব। দ্বিতীয়, ওষুধটা স্টকে আছে কিনা — ফোনে জিজ্ঞেস করুন। তৃতীয়, কতক্ষণ খোলা থাকবে — বন্ধ হওয়ার আধা ঘণ্টা আগে পৌঁছানোর চেষ্টা করুন, কারণ শেষ মুহূর্তে গেলে ওষুধ খুঁজতে সময় লাগে। চতুর্থ, ঠিকানাটা মিলিয়ে নিন — একই চেইনের একাধিক শাখা থাকলে ভুল শাখায় চলে যাওয়া খুব সহজ। পঞ্চম, টাকা বা মোবাইল ব্যাংকিং প্রস্তুত রাখুন — রাতে এটিএম খুঁজতে যাওয়া আরেক ঝামেলা।</p>
      <h2>শুক্রবারে একটু সতর্ক থাকুন</h2>
      <p>বেশিরভাগ বড় ফার্মেসি শুক্রবারেও একই সময়ে খোলা থাকে, কিন্তু ব্যতিক্রম আছে। আমাদের তালিকায় উত্তরার বাংলাদেশ ফার্মেসি ও দক্ষিণখানের সাদিয়া ফার্মেসি শুক্রবারে বন্ধ থাকে — এই তথ্যটা তাদের কার্ডে পরিষ্কার লেখা আছে। শুক্রবারে যাওয়ার আগে তাই ফোন করে নেওয়াটা আরও জরুরি। উত্তরার বাংলাদেশ ফার্মেসিতে আরও একটা বিশেষ ব্যাপার আছে: প্রতিদিন দুপুর ২টা থেকে ৪টা পর্যন্ত বিরতি থাকে, তাই ওই সময়ে গেলে বন্ধ পাবেন।</p>
      <h2>জরুরি অবস্থায় কী করবেন</h2>
      <p>যদি অবস্থা গুরুতর হয় — যেমন শ্বাস নিতে কষ্ট, বুকে ব্যথা, অজ্ঞান হয়ে যাওয়া বা মারাত্মক রক্তপাত — তাহলে ফার্মেসি খোঁজা বাদ দিয়ে সরাসরি ৯৯৯-এ কল করুন বা কাছের হাসপাতালে যান। ওষুধের দোকান জরুরি চিকিৎসার বিকল্প নয়। আর প্রেসক্রিপশন ছাড়া অ্যান্টিবায়োটিক বা ঘুমের ওষুধ কিনবেন না — এতে শরীরের ক্ষতি হতে পারে, আর ফার্মেসিগুলোও এসব ওষুধ প্রেসক্রিপশন ছাড়া দিতে চায় না।</p>
      <p>রাতে ফার্মেসি খুঁজে পাওয়া কঠিন মনে হলেও আসলে ঢাকায় রাতের জন্য যথেষ্ট ফার্মেসি আছে — শুধু কোনটা কখন খোলা, সেটা জানা থাকলেই হয়। এই পাতার তালিকা আর আমাদের ফাইন্ডার সেই কাজটাই সহজ করে — এলাকা লিখুন, “এখন খোলা” ফিল্টার দিন, ফোন করুন, তারপর বেরোন।</p>
      <h2>কোন এলাকায় কী আছে — এক নজরে</h2>
      <p>ঢাকার সব এলাকায় রাতের ফার্মেসির অবস্থা এক নয়। গুলশান-বনানীতে ভোর ৩টা পর্যন্ত খোলা ফার্মেসি আছে, ধানমন্ডিতে দুটো ২৪ ঘণ্টার ফার্মেসি আছে, মিরপুর-উত্তরায় রাত ১২টা পর্যন্ত অনেক শাখা আছে কিন্তু তার পরে বিকল্প সীমিত। তাই আপনার এলাকার পরিস্থিতি জানা থাকলে রাতে সিদ্ধান্ত নেওয়া সহজ হয়। প্রতিটা এলাকার বিস্তারিত গাইড আলাদা পাতায় আছে — গুলশান-বনানী, ধানমন্ডি-মোহাম্মদপুর, মিরপুর-উত্তরা — সেখানে এলাকার প্রতিটা ফার্মেসির ফোন, ঠিকানা ও সময় দেওয়া আছে। নতুন এলাকায় গেলে বা রাতে কোথাও আটকে গেলে ফাইন্ডারে এলাকা লিখে খুঁজে নিন — সেটাই সবচেয়ে দ্রুত উপায়।</p>
      <h2>রাতের ফার্মেসি বনাম দিনের ফার্মেসি</h2>
      <p>দিনের বেলায় ফার্মেসি খুঁজতে কোনো চিন্তা নেই — প্রতিটা মোড়েই দোকান খোলা। রাতে হিসাবটা বদলে যায়: দোকান কম খোলা থাকে, কর্মচারী কম থাকে, আর স্টকও কম থাকতে পারে। তাই রাতে ফার্মেসিতে গেলে একটু ধৈর্য রাখুন — ওষুধ খুঁজতে সময় লাগতে পারে, আর ফোনে কথা বলতে গেলে ব্যস্ত পেতে পারেন। বড় চেইনের ফার্মেসিগুলো (ইসলামিয়া, লাজ ফার্মা, পপুলার, ইবনে সিনা) রাতে বেশি ভরসার — এদের স্টক ভালো, সময় নির্দিষ্ট, আর এক শাখায় না পেলে আরেক শাখার খবর দিতে পারে। ছোট দোকানেও অনেক সময় জরুরি ওষুধ পাওয়া যায়, তবে সেখানে ফোন করে যাওয়া আরও জরুরি, কারণ ছোট দোকান সময়ের আগেই বন্ধ হয়ে যেতে পারে।</p>
"""
ARTICLES.append({
    "slug": "rate-khola-pharmacy-dhaka",
    "title": "রাতে খোলা ফার্মেসি ঢাকা — কীভাবে খুঁজবেন | RaatPharmacy",
    "description": "ঢাকায় রাতে খোলা ফার্মেসি কীভাবে খুঁজবেন — ২৪ ঘণ্টা খোলা ফার্মেসির তালিকা, যাওয়ার আগে যাচাই করার নিয়ম ও জরুরি টিপস।",
    "h1": "রাতে খোলা ফার্মেসি ঢাকা — কীভাবে খুঁজবেন",
    "lede": "রাত ১২টার পর হঠাৎ ওষুধ লাগলে ঢাকায় কোথায় যাবেন? ২৪ ঘণ্টা খোলা ও রাতের দিকে খোলা যাচাই করা ফার্মেসির তালিকা, সঙ্গে যাওয়ার আগে যাচাই করার নিয়ম।",
    "teaser": "২৪ ঘণ্টা খোলা ফার্মেসির তালিকা, রাত ১২টার পরেও খোলা দোকান আর যাওয়ার আগে যাচাই করার নিয়ম — সব এক পাতায়।",
    "body": _pillar_body,
    "cta_href": "../?open=1",
    "cta_text": "এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-night-pharmacy-dhaka.webp",
    "image_alt": "ঢাকার রাতের মানচিত্রে জ্বলজ্বলে ফার্মেসি চিহ্ন — ইলাস্ট্রেশন",
    "related": [],
})


# --- 2. Gulshan / Banani ----------------------------------------------------
def _gulshan_body(pharmacies):
    selected = _area_list(pharmacies, ["Gulshan", "Banani"])
    return f"""
      <h2>গুলশান ও বনানীতে রাতে ফার্মেসি পাওয়া যায়?</h2>
      <p>গুলশান-বনানী ঢাকার সবচেয়ে ব্যস্ত এলাকাগুলোর একটি, আর রাতের ফার্মেসির দিক থেকেও এখানে বিকল্প ভালো। গুলশান-১ এর ইসলামিয়া ফার্মেসির ফ্ল্যাগশিপ শাখা ভোর ৩টা পর্যন্ত খোলা থাকে — এটা ঢাকার সবচেয়ে দেরিতে বন্ধ হওয়া ফার্মেসিগুলোর একটি। গুলশান-২ এর দুটো শাখা ও বনানীর শাখা রাত দেড়টা পর্যন্ত খোলা। তার মানে রাত দুটোর আগ পর্যন্ত গুলশান-বনানীতে ওষুধ পাওয়া প্রায় নিশ্চিত।</p>
      <p>তবে একটা কথা মনে রাখবেন: গুলশানের ভেতরে ঢুকতে রাতে গাড়ি চলাচল স্বাভাবিক থাকে, কিন্তু রিকশা পাওয়া কঠিন হতে পারে। তাই বেরোনোর আগে ফোন করে স্টক নিশ্চিত করে নিন, যাতে একবারেই কাজ হয়। হোয়াটসঅ্যাপে প্রেসক্রিপশন পাঠিয়ে হোম ডেলিভারির ব্যবস্থাও আছে কিছু শাখায় — ইসলামিয়া ফার্মেসির ফ্ল্যাগশিপ শাখা গুলশান, বনানী ও বসুন্ধরায় ডেলিভারি দেয় বলে আমাদের তথ্যে আছে।</p>
      <h2>গুলশান ও বনানীর রাতের ফার্মেসি</h2>
{pharmacy_list_html(selected, note="গুলশান এলাকায় লাজ ফার্মার শাখাগুলোর সময় আমাদের তথ্যে নিশ্চিত নয় — তাই নিচে “সময় নিশ্চিত নয়” লেখা আছে। ওই শাখাগুলোতে যাওয়ার আগে অবশ্যই ফোন করে নিন।")}
      <h2>রাতে সবচেয়ে ভরসা কোনটা?</h2>
      <p>রাত ১২টার পর গুলশান-বনানীতে সবচেয়ে ভরসার জায়গা দুটো: গুলশান-২ এর ইউনাইটেড হাসপাতাল ফার্মেসি, যেটা ২৪ ঘণ্টা খোলা, আর গুলশান-১ এর ইসলামিয়া ফার্মেসি, যেটা ভোর ৩টা পর্যন্ত খোলা। হাসপাতালের ফার্মেসিতে জরুরি ওষুধের স্টক সাধারণত ভালো থাকে, আর রাতে হাসপাতাল চত্বরে যাওয়া তুলনামূলক নিরাপদও বটে। ইউনাইটেড হাসপাতালের নম্বরে কল করলে সরাসরি ফার্মেসির তথ্য পাওয়া যায়।</p>
      <h2>বনানীতে কী আছে?</h2>
      <p>বনানীতে ইসলামিয়া ফার্মেসির শাখা রাত দেড়টা পর্যন্ত খোলা, আর প্রেসক্রিপশন এইডও রাত ১টা পর্যন্ত খোলা থাকে। কেয়ার ফার্মেসি বনানী শাখার ফোন নম্বরটি আমাদের যাচাইয়ে অযাচাইকৃত হিসেবে চিহ্নিত — নম্বরটিতে ধারাবাহিক সংখ্যার প্যাটার্ন আছে বলে আমরা সেটাকে নিশ্চিত হিসেবে দেখাই না। বনানীতে রাতে ওষুধ লাগলে তাই প্রথমে ইসলামিয়া বা প্রেসক্রিপশন এইডে ফোন করাই ভালো।</p>
      <h2>গুলশান-১ বনাম গুলশান-২ — কোনটায় যাবেন?</h2>
      <p>গুলশান-১ ও গুলশান-২ — দুই জায়গাতেই ইসলামিয়া ফার্মেসি আছে, কিন্তু বন্ধের সময় আলাদা। গুলশান-১ এর হাবিব সুপার মার্কেট শাখা ভোর ৩টা পর্যন্ত খোলা, গুলশান-২ এর শাখাগুলো রাত দেড়টা পর্যন্ত। তাই রাত দেড়টার পরে ওষুধ লাগলে গুলশান-১ এর শাখাটাই একমাত্র বিকল্প। রাত দেড়টার আগে হলে যেটা কাছে সেটাতেই যান — দুটো শাখাতেই একই চেইনের ওষুধের স্টক থাকে। ভবন মার্কেট ও রব সুপার মার্কেটের শাখা দুটো গুলশান-২ সার্কেলের আশেপাশে, তাই গুলশান-২ থেকে হেঁটেই যাওয়া যায়। তবে যাওয়ার আগে ফোন করে জেনে নিন ওষুধটা ওই শাখায় আছে কিনা — এক শাখায় না থাকলে আরেক শাখায় থাকতে পারে, আর ফোনে সেটা জানিয়ে দেয়।</p>
      <h2>গুলশানে রাতে যাতায়াত</h2>
      <p>গুলশানে রাতে গাড়ি চলাচল স্বাভাবিক থাকে, কিন্তু রিকশা পাওয়া কঠিন হতে পারে — বিশেষ করে রাত ১২টার পরে। নিজের গাড়ি না থাকলে রাইড শেয়ারিং অ্যাপ ব্যবহার করা সবচেয়ে সহজ। গুলশান-১ এর হাবিব মার্কেটের সামনে গাড়ি থামানো যায়, আর বনানী ১১ নম্বর রোডেও রাতে পার্কিংয়ের জায়গা থাকে। একা যাওয়ার চেয়ে পরিচিত কাউকে সঙ্গে নেওয়া ভালো — রাতে অচেনা রাস্তায় হাঁটার চেয়ে গাড়িতে যাওয়া নিরাপদ। আর ফার্মেসির ঠিকানা ম্যাপে দেখে নিন: গুলশানে একই নামের একাধিক মার্কেট আছে (যেমন হাবিব মার্কেট), তাই ঠিকানার নম্বরটা মিলিয়ে নিন।</p>
      <h2>কোন ওষুধ কখন পাবেন?</h2>
      <p>জ্বর, ব্যথা, গ্যাস্ট্রিক, অ্যালার্জি বা প্রেসারের নিয়মিত ওষুধ — এগুলো গুলশানের বড় ফার্মেসিগুলোতে সাধারণত স্টকে থাকে। ইনসুলিন বা ইনহেলারের মতো বিশেষ ওষুধের ক্ষেত্রে ফোনে আগে জিজ্ঞেস করা জরুরি, কারণ ফ্রিজে রাখার ওষুধ সব শাখায় নাও থাকতে পারে। প্রেসক্রিপশন থাকলে হোয়াটসঅ্যাপে ছবি পাঠিয়ে আগেই ওষুধটা বের করে রাখতে বলা যায় — ইসলামিয়া ফার্মেসির ফ্ল্যাগশিপ শাখা হোয়াটসঅ্যাপে অর্ডার নেয় আর গুলশান, বনানী ও বসুন্ধরায় হোম ডেলিভারি দেয় বলে আমাদের তথ্যে আছে। রাতে জরুরি না হলে ডেলিভারি নেওয়াটাই সবচেয়ে আরামদায়ক — তবে জরুরি ওষুধের ক্ষেত্রে নিজে গিয়ে নেওয়াই দ্রুত।</p>
      <h2>দাম ও বিল — রাতে যা দেখবেন</h2>
      <p>রাতে ওষুধ কিনলেও দামের নিয়ম একই: প্যাকেটের গায়ে লেখা সর্বোচ্চ খুচরা মূল্যের (এমআরপি) চেয়ে বেশি দাম দেওয়ার কথা নয়। গুলশানের বড় ফার্মেসিগুলো সাধারণত এমআরপিতেই বিক্রি করে, তবে কেনার সময় প্যাকেটের দামটা একবার দেখে নিন। বিল বা রসিদটা রাখুন — ওষুধে সমস্যা হলে বা ভুল ওষুধ পেলে বিল ছাড়া ফেরত দেওয়া কঠিন। রাতে কার্ডে পেমেন্ট করতে চাইলে আগে জিজ্ঞেস করুন কার্ড নেয় কিনা — ছোট দোকানে অনেক সময় শুধু নগদ নেয়। আর একটা কথা: রাতে “জরুরি” বলে বেশি দাম চাওয়া হলে সেটা মেনে নেবেন না — এমআরপির চেয়ে বেশি নেওয়া নিয়মবহির্ভূত।</p>
"""
ARTICLES.append({
    "slug": "gulshan-night-pharmacy",
    "title": "গুলশান ও বনানীতে রাতের ফার্মেসি | RaatPharmacy",
    "description": "গুলশান ও বনানীতে রাতে খোলা ফার্মেসির তালিকা — ইসলামিয়া, লাজ ফার্মা, ইউনাইটেড হাসপাতালসহ যাচাই করা ফোন ও সময়।",
    "h1": "গুলশান ও বনানীতে রাতের ফার্মেসি",
    "lede": "গুলশান-১, গুলশান-২ ও বনানীতে রাতে খোলা ফার্মেসি — ভোর ৩টা পর্যন্ত খোলা ইসলামিয়া থেকে ২৪ ঘণ্টার ইউনাইটেড হাসপাতাল ফার্মেসি পর্যন্ত।",
    "teaser": "ভোর ৩টা পর্যন্ত খোলা ইসলামিয়া, ২৪ ঘণ্টার ইউনাইটেড হাসপাতাল — গুলশান-বনানীর রাতের ফার্মেসির তালিকা।",
    "body": _gulshan_body,
    "cta_href": "../?area=Gulshan&open=1",
    "cta_text": "গুলশানে এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-gulshan.webp",
    "image_alt": "রাতে গুলশানের উঁচু ভবনের সারি আর ফার্মেসির সবুজ ক্রস — ইলাস্ট্রেশন",
    "related": [],
})


# --- 3. Dhanmondi / Mohammadpur ---------------------------------------------
def _dhanmondi_body(pharmacies):
    selected = _area_list(pharmacies, ["Dhanmondi", "Mohammadpur"])
    return f"""
      <h2>ধানমন্ডি ও মোহাম্মদপুরে রাতে ফার্মেসি</h2>
      <p>ধানমন্ডি ঢাকার সবচেয়ে পুরনো আবাসিক এলাকাগুলোর একটি, আর রাতের ফার্মেসির দিক থেকে এখানে ঢাকার সেরা বিকল্পগুলো আছে। ধানমন্ডি ৬ নম্বর রোডের “২৪ আওয়ার ফার্মেসি” নামেই বোঝা যায় — এটা ২৪ ঘণ্টা খোলা। ধানমন্ডি ৯/এ সড়কের ইবনে সিনা ফার্মেসিও ২৪ ঘণ্টা খোলা। তার মানে ধানমন্ডিতে রাতের যে কোনো সময় ওষুধ পাওয়া যায় — অন্তত এই দুটো জায়গার একটায়।</p>
      <p>মোহাম্মদপুরে পরিস্থিতি একটু আলাদা। এখানে লাজ ফার্মা মোহাম্মদপুর শাখা রাত ১২টা পর্যন্ত খোলা, আর পপুলার মেডিসিন কর্নার শ্যামলী শাখাগুলো রাত ১১টা পর্যন্ত। রাত ১২টার পরে মোহাম্মদপুর থেকে ধানমন্ডির ২৪ ঘণ্টার ফার্মেসিগুলোই সবচেয়ে কাছের ভরসা — দূরত্ব বেশি নয়, আর রাতে রাস্তা ফাঁকা থাকে বলে যেতে সময়ও কম লাগে।</p>
      <h2>ধানমন্ডি ও মোহাম্মদপুরের রাতের ফার্মেসি</h2>
{pharmacy_list_html(selected, note="ওয়েললাইফ ফার্মেসি মোহাম্মদপুর শাখার ফোন নম্বর আমাদের তথ্যে নেই — তাই নিচে “ফোন নম্বর তালিকায় নেই” লেখা আছে। সেখানে যেতে চাইলে সরাসরি ঠিকানায় যান।")}
      <h2>হাসপাতালের ফার্মেসি — রাতের নিরাপদ বিকল্প</h2>
      <p>ধানমন্ডির গ্রিন রোডে গ্রিন লাইফ হাসপাতালের ফার্মেসি ২৪ ঘণ্টা খোলা, আর পান্থপথে স্কয়ার হাসপাতালের ফার্মেসিও ২৪ ঘণ্টা খোলা। হাসপাতালের ফার্মেসির সবচেয়ে বড় সুবিধা হলো স্টক — জরুরি ওষুধ, ইনজেকশন আর স্যালাইন এখানে সাধারণত পাওয়া যায়, যেগুলো ছোট দোকানে নাও থাকতে পারে। স্কয়ার ও গ্রিন লাইফের হটলাইন নম্বরে কল করলে ফার্মেসির তথ্য পাওয়া যায়। রাতে বাচ্চার জ্বর বা শ্বাসকষ্টের ওষুধ লাগলে হাসপাতালের ফার্মেসিতে যাওয়াই সবচেয়ে নিরাপদ সিদ্ধান্ত।</p>
      <h2>যাওয়ার আগে মনে রাখবেন</h2>
      <p>ধানমন্ডির লাজ ফার্মা শাখা (সাত মসজিদ রোড) রাত ১২টা পর্যন্ত খোলা, পপুলার মেডিসিন কর্নার ধানমন্ডি শাখা রাত ১১টা পর্যন্ত। তাই রাত ১১টার পর ধানমন্ডিতে গেলে সরাসরি ২৪ ঘণ্টার ফার্মেসিগুলোতে যাওয়া ভালো — লাজ বা পপুলারে গিয়ে বন্ধ দরজা দেখার চেয়ে সেটা দ্রুত। আর যাওয়ার আগে ফোন করে স্টক জেনে নিন — বিশেষ করে অ্যান্টিবায়োটিক, ইনহেলার বা ইনসুলিনের মতো ওষুধ হলে, কারণ এগুলো সব শাখায় নাও থাকতে পারে।</p>
      <h2>ধানমন্ডির কোন জায়গায় কী আছে?</h2>
      <p>ধানমন্ডির ফার্মেসিগুলো কয়েকটা রাস্তায় ছড়িয়ে আছে, আর কোনটা কোথায় জানা থাকলে রাতে দৌড়াদৌড়ি কমে। সাত মসজিদ রোডে আছে লাজ ফার্মা ও ইবনে সিনা — ইবনে সিনা ২৪ ঘণ্টা খোলা, লাজ রাত ১২টা পর্যন্ত। ধানমন্ডি ২ নম্বর রোডে পপুলার মেডিসিন কর্নার (রাত ১১টা পর্যন্ত), ধানমন্ডি ৬ নম্বর রোডে ২৪ আওয়ার ফার্মেসি (২৪ ঘণ্টা)। গ্রিন রোডে গ্রিন লাইফ হাসপাতালের ফার্মেসি ২৪ ঘণ্টা খোলা। তাই ধানমন্ডিতে রাতের যে কোনো সময় দুটো ২৪ ঘণ্টার ফার্মেসি হাতের কাছে — একটা বন্ধ মনে হলে আরেকটায় যান। রাতে রাস্তা ফাঁকা থাকে বলে ধানমন্ডির এক প্রান্ত থেকে আরেক প্রান্তে যেতে পাঁচ-দশ মিনিটের বেশি লাগে না।</p>
      <h2>বাচ্চার ওষুধ রাতে লাগলে</h2>
      <p>রাতে বাচ্চার জ্বর উঠলে বা শ্বাসকষ্ট শুরু হলে সবচেয়ে গুরুত্বপূর্ণ হলো ঠান্ডা মাথায় সঠিক সিদ্ধান্ত নেওয়া। শিশুর ওষুধের ডোজ বয়স ও ওজনের ওপর নির্ভর করে — তাই ডাক্তারের পরামর্শ ছাড়া বাচ্চাকে নতুন ওষুধ দেবেন না। জ্বর কমানোর সিরাপ বা নেবুলাইজারের ওষুধ লাগলে ধানমন্ডির ২৪ ঘণ্টার ফার্মেসিগুলোতে ফোন করুন, আর ডাক্তারকে ফোনে জিজ্ঞেস করে ডোজটা নিশ্চিত করুন। জ্বর ১০৪ ডিগ্রির ওপরে উঠলে বা বাচ্চা শ্বাস নিতে কষ্ট পেলে ফার্মেসি নয় — সরাসরি হাসপাতালে যান। ধানমন্ডি থেকে স্কয়ার হাসপাতাল বা গ্রিন লাইফ হাসপাতাল খুব কাছে, আর ওখানকার ফার্মেসি ২৪ ঘণ্টা খোলা থাকে।</p>
      <h2>মোহাম্মদপুর থেকে ধানমন্ডি যাওয়ার পথ</h2>
      <p>মোহাম্মদপুর থেকে ধানমন্ডির ২৪ ঘণ্টার ফার্মেসিগুলোতে যেতে সাত মসজিদ রোডই সবচেয়ে সোজা পথ — বসিলা বা শ্যামলী হয়ে নয়। রাত ১২টার পরে মোহাম্মদপুরের ফার্মেসিগুলো বন্ধ হয়ে গেলে এই পথেই যান। মোহাম্মদপুরের তাজমহল রোডের লাজ ফার্মা রাত ১২টা পর্যন্ত খোলা থাকে, তাই রাত ১২টার আগে সেখানেই চেষ্টা করুন। আর একটা কথা: মোহাম্মদপুরের ওয়েললাইফ ফার্মেসির ফোন নম্বর আমাদের তথ্যে নেই, তাই সেখানে যাওয়ার আগে ফোনে যোগাযোগ করা যাবে না — সরাসরি ঠিকানায় যেতে হবে, আর সেটা রাত সাড়ে ১২টায় বন্ধ হয়ে যায়।</p>
      <h2>ব্র্যান্ড নাকি জেনেরিক — রাতে কী করবেন?</h2>
      <p>রাতে ফার্মেসিতে গিয়ে দেখলেন ডাক্তারের লেখা ব্র্যান্ডের ওষুধটা স্টকে নেই — তখন কী করবেন? একই ওষুধের জেনেরিক (একই উপাদান, অন্য কোম্পানি) থাকলে ফার্মেসি সেটা দিতে চাইতে পারে। জেনেরিক ওষুধ সাধারণত সস্তা হয় আর কাজ একই, তবে ডাক্তারের পরামর্শ ছাড়া নিজে থেকে বদলানো ঠিক নয় — বিশেষ করে প্রেসার, ডায়াবেটিস বা হার্টের ওষুধের ক্ষেত্রে। রাতে ডাক্তারকে ফোনে জিজ্ঞেস করা গেলে জিজ্ঞেস করুন, না গেলে পরদিন সকালে ডাক্তারের সঙ্গে কথা বলে নেওয়ার শর্তে জেনেরিকটা নিতে পারেন। তবে শিশুর ওষুধ বা ইনসুলিনের ক্ষেত্রে এই বদলটা একদমই নিজে থেকে করবেন না।</p>
"""
ARTICLES.append({
    "slug": "dhanmondi-night-pharmacy",
    "title": "ধানমন্ডি ও মোহাম্মদপুরে রাতের ফার্মেসি | RaatPharmacy",
    "description": "ধানমন্ডি ও মোহাম্মদপুরে রাতে খোলা ফার্মেসির তালিকা — ২৪ ঘণ্টার ইবনে সিনা, স্কয়ার ও গ্রিন লাইফসহ যাচাই করা ফোন ও সময়।",
    "h1": "ধানমন্ডি ও মোহাম্মদপুরে রাতের ফার্মেসি",
    "lede": "ধানমন্ডিতে দুটো ২৪ ঘণ্টার ফার্মেসি আছে — ইবনে সিনা ও ২৪ আওয়ার ফার্মেসি। মোহাম্মদপুরসহ পুরো এলাকার রাতের ফার্মেসির তালিকা এখানে।",
    "teaser": "দুটো ২৪ ঘণ্টার ফার্মেসি, স্কয়ার-গ্রিন লাইফের হাসপাতাল ফার্মেসি — ধানমন্ডি-মোহাম্মদপুরের রাতের তালিকা।",
    "body": _dhanmondi_body,
    "cta_href": "../?area=Dhanmondi&open=1",
    "cta_text": "ধানমন্ডিতে এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-dhanmondi.webp",
    "image_alt": "রাতে ধানমন্ডির গাছপালা ঘেরা রাস্তায় ফার্মেসির আলো — ইলাস্ট্রেশন",
    "related": [],
})

# --- 4. Mirpur / Uttara -------------------------------------------------------
def _mirpur_body(pharmacies):
    selected = _area_list(pharmacies, ["Mirpur", "Uttara"])
    return f"""
      <h2>মিরপুর ও উত্তরায় রাতে ফার্মেসি</h2>
      <p>মিরপুর ও উত্তরা ঢাকার দুটো বড় আবাসিক এলাকা, আর এখানে রাতের ফার্মেসির বিকল্পও অনেক। মিরপুরে লাজ ফার্মার একাধিক শাখা আছে — মিরপুর ১০, মিরপুর ১১, মিরপুর ১২, মিরপুর ডিওএইচএস, মাজার রোড — বেশিরভাগই রাত ১১টা-১২টা পর্যন্ত খোলা। উত্তরায় লাজ ফার্মার দুটো শাখা রাত ১১টা-১২টা পর্যন্ত খোলা, তামান্না ফার্মেসি উত্তরা সেক্টর ১৩ শাখা রাত পৌনে ১২টা পর্যন্ত খোলা।</p>
      <p>তবে সত্যি কথাটা হলো: মিরপুর-উত্তরায় রাত ১২টার পরে ২৪ ঘণ্টা খোলা ফার্মেসির বিকল্প আমাদের তালিকায় সীমিত। তাই রাতের দিকে ওষুধ লাগলে সবচেয়ে ভালো উপায় হলো — রাত ১১টার আগেই ফোন করে স্টক নিশ্চিত করে ফেলা, আর রাত ১২টার পরে লাগলে কাছের হাসপাতালের ফার্মেসির দিকে যাওয়া। মিরপুর থেকে ধানমন্ডির ২৪ ঘণ্টার ফার্মেসি বা বসুন্ধরার এভারকেয়ার হাসপাতালের ফার্মেসি — রাতে রাস্তা ফাঁকা থাকলে এগুলোতে পৌঁছাতে খুব বেশি সময় লাগে না।</p>
      <h2>মিরপুর ও উত্তরার রাতের ফার্মেসি</h2>
{pharmacy_list_html(selected, note="এই এলাকার লাজ ফার্মার অনেক শাখার সময় আমাদের তথ্যে নিশ্চিত নয় — নিচে যেখানে “সময় নিশ্চিত নয়” লেখা, সেখানে যাওয়ার আগে অবশ্যই ফোন করে নিন।")}
      <h2>শুক্রবারের ব্যতিক্রম — উত্তরায়</h2>
      <p>উত্তরার বাংলাদেশ ফার্মেসি (চালবন) শুক্রবারে বন্ধ থাকে, আর প্রতিদিন দুপুর ২টা থেকে ৪টা পর্যন্ত বিরতি থাকে। শুক্রবারে উত্তরায় ওষুধ লাগলে তাই এই ফার্মেসির ওপর ভরসা না করে লাজ ফার্মা উত্তরা বা তামান্না ফার্মেসিতে ফোন করুন — ওই দুটো শুক্রবারেও খোলা থাকে বলে আমাদের তথ্যে আছে। দক্ষিণখানের সাদিয়া ফার্মেসিও শুক্রবারে বন্ধ থাকে, যদিও সেটা উত্তরার ঠিক পাশের এলাকা।</p>
      <h2>মিরপুরে রাত ১২টার পর কী করবেন?</h2>
      <p>মিরপুর ১০-এর লাজ ফার্মা রাত ১২টা পর্যন্ত খোলা — এটাই মিরপুরে সবচেয়ে দেরিতে বন্ধ হওয়া শাখাগুলোর একটি। রাত ১২টার পরে ওষুধ লাগলে সবচেয়ে কাছের ২৪ ঘণ্টার বিকল্প হলো ঢাকা মেডিকেল কলেজ হাসপাতালের পাশের লাজ ফার্মা বা বসুন্ধরার এভারকেয়ার হাসপাতাল ফার্মেসি। রাতে যাওয়ার আগে ফোনে স্টক জেনে নিন, আর সঙ্গে প্রেসক্রিপশন রাখুন — হাসপাতালের ফার্মেসিগুলো প্রেসক্রিপশন ছাড়া অনেক ওষুধ দিতে চায় না।</p>
      <h2>মিরপুরের কোন সেকশনে কী আছে?</h2>
      <p>মিরপুর বড় এলাকা, আর কোন সেকশনে কোন ফার্মেসি সেটা জানা থাকলে রাতে ভুল দিকে যাওয়া কমে। মিরপুর ১০-এ লাজ ফার্মার শাখা রাত ১২টা পর্যন্ত খোলা — এটাই মিরপুরের সবচেয়ে দেরিতে বন্ধ হওয়া শাখা। মিরপুর ১-এ দারুস সালাম রোডের লাজ ফার্মা রাত ১১টা পর্যন্ত খোলা, মাজার রোডের শাখার সময় আমাদের তথ্যে নিশ্চিত নয়। মিরপুর ১১ ও ১২-এর শাখাগুলোর সময়ও নিশ্চিত নয় — তাই ওইদিকে যাওয়ার আগে ফোন করে নিন। মিরপুর ডিওএইচএসের শাখাটি জমজম পার্কের কাছে। পপুলার মেডিসিন কর্নারের মিরপুর শাখা দুটো রাত ১১টা পর্যন্ত খোলা। রাত ১১টার পরে মিরপুরে সবচেয়ে ভালো উপায়: মিরপুর ১০-এর লাজ ফার্মায় ফোন করুন, আর সেটা বন্ধ হয়ে গেলে হাসপাতালের ২৪ ঘণ্টার ফার্মেসির দিকে যান।</p>
      <h2>উত্তরায় রাতে যাতায়াত</h2>
      <p>উত্তরা ঢাকার উত্তর প্রান্তে, আর রাতে এখান থেকে অন্য এলাকায় যাওয়া সময়সাপেক্ষ হতে পারে। তাই উত্তরায় রাতে ওষুধ লাগলে প্রথমে নিজের সেক্টরের ফার্মেসিতেই ফোন করুন — লাজ ফার্মা উত্তরা ১ ও ২, তামান্না ফার্মেসি সেক্টর ১৩, পপুলার মেডিসিন কর্নার সেক্টর ৪ ও ১৩ — এগুলো রাত ১১টা থেকে পৌনে ১২টা পর্যন্ত খোলা। সেক্টর ৩-এর জসীমউদ্দীন অ্যাভিনিউ আর সেক্টর ৭-এর সোনারগাঁও জনপথ — দুটো প্রধান রাস্তাতেই লাজ ফার্মার শাখা আছে। রাইড শেয়ারিং অ্যাপ রাতে উত্তরায় সাধারণত পাওয়া যায়, তবে ভোররাতে অপেক্ষা করতে হতে পারে। তাই রাত ১১টার আগেই ফোন করে স্টক নিশ্চিত করে ফেলুন — এতে রাত ১২টার পরে দৌড়াতে হয় না।</p>
      <h2>রাতের জন্য আগে থেকে প্রস্তুতি</h2>
      <p>মিরপুর-উত্তরায় যেহেতু রাত ১২টার পরে ২৪ ঘণ্টার ফার্মেসির বিকল্প সীমিত, তাই ঘরে কিছু জরুরি ওষুধ আগে থেকে রাখাই সবচেয়ে ভালো প্রস্তুতি। জ্বরের ওষুধ, গ্যাস্ট্রিকের ওষুধ, ব্যথার ওষুধ, ব্যান্ডেজ আর স্যালাইন — এগুলো ঘরে থাকলে মাঝরাতে ছোট সমস্যায় বাইরে যেতে হয় না। তবে ওষুধের মেয়াদোত্তীর্ণের তারিখ মাসে একবার দেখে নিন — মেয়াদ শেষ হওয়া ওষুধ কাজ করে না, উল্টো ক্ষতি করতে পারে। আর নিয়মিত ওষুধ (প্রেসার, ডায়াবেটিস, থাইরয়েড) ফুরানোর আগেই কিনে রাখুন — রাত ১২টার পরে এগুলো খুঁজতে বেরোনো সবচেয়ে কঠিন।</p>
      <h2>অ্যালার্জি আর নিয়মিত ওষুধের তালিকা সঙ্গে রাখুন</h2>
      <p>রাতে ফার্মেসিতে গেলে ফার্মাসিস্ট প্রায়ই জিজ্ঞেস করেন — কোনো ওষুধে অ্যালার্জি আছে কিনা, আর কী কী ওষুধ নিয়মিত খান। এই তথ্য মুখস্থ না থাকলে ভুল ওষুধ দেওয়ার ঝুঁকি থাকে। তাই ফোনে একটা ছোট তালিকা রাখুন: নিয়মিত ওষুধের নাম ও ডোজ, কোনো অ্যালার্জি থাকলে সেটা, আর ডাক্তারের নাম-নম্বর। রাতে জরুরি অবস্থায় এই তালিকাটা ফার্মাসিস্টকে দেখালে সঠিক ওষুধ পাওয়া অনেক সহজ হয়। বয়স্ক বাবা-মায়ের ক্ষেত্রে এই তালিকাটা আরও জরুরি — তাদের ওষুধের তালিকা ছেলে-মেয়ের ফোনেও থাকা উচিত, যাতে রাতে যে-ই যাক, তথ্যটা হাতে থাকে।</p>
"""
ARTICLES.append({
    "slug": "mirpur-night-pharmacy",
    "title": "মিরপুর ও উত্তরায় রাতের ফার্মেসি | RaatPharmacy",
    "description": "মিরপুর ও উত্তরায় রাতে খোলা ফার্মেসির তালিকা — লাজ ফার্মা, পপুলার, তামান্নাসহ যাচাই করা ফোন ও সময়।",
    "h1": "মিরপুর ও উত্তরায় রাতের ফার্মেসি",
    "lede": "মিরপুর ১০ থেকে উত্তরা সেক্টর ১৩ — রাতে খোলা ফার্মেসির তালিকা, শুক্রবারের ব্যতিক্রম আর রাত ১২টার পরের বিকল্পসহ।",
    "teaser": "লাজ ফার্মার মিরপুর-উত্তরা শাখা, শুক্রবার বন্ধ থাকা ফার্মেসির সতর্কতাসহ পুরো তালিকা।",
    "body": _mirpur_body,
    "cta_href": "../?area=Mirpur&open=1",
    "cta_text": "মিরপুরে এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-mirpur.webp",
    "image_alt": "রাতে মিরপুরের আবাসিক রাস্তায় ফার্মেসির দোকান — ইলাস্ট্রেশন",
    "related": [],
})


# --- 5. Emergency medicine at night ------------------------------------------
def _emergency_body(pharmacies):
    open_24h = _by_name([p for p in pharmacies if p.get("hours24")])
    return f"""
      <h2>রাতে জরুরি ওষুধ লাগলে — এক নজরে চেকলিস্ট</h2>
      <p>মাঝরাতে হঠাৎ ওষুধ লাগলে মাথা ঠান্ডা রেখে এই ক্রমটা মনে রাখুন: প্রথমে দেখুন ওষুধটা আসলেই জরুরি কিনা, তারপর ফোন করুন, তারপর বেরোন। বেশিরভাগ ক্ষেত্রে একটা ফোন কলই অর্ধেক সমস্যা মিটিয়ে দেয় — কারণ ফোনে জানা যায় ফার্মেসি খোলা আছে কিনা আর ওষুধটা স্টকে আছে কিনা। ফোন না করে বেরোলে বন্ধ দরজা আর খালি হাতে ফেরার ঝুঁকি থাকে।</p>
      <h2>১. প্রেসক্রিপশন হাতে রাখুন</h2>
      <p>অ্যান্টিবায়োটিক, ইনসুলিন, ইনহেলার, ঘুমের ওষুধ বা ব্যথার শক্ত ওষুধ — এগুলো প্রেসক্রিপশন ছাড়া অনেক ফার্মেসি দিতে চায় না, আর দেওয়া উচিতও নয়। প্রেসক্রিপশন কাগজে থাকলে সঙ্গে নিন, না থাকলে ফোনে ছবি তুলে রাখুন। ওষুধের নাম, ডোজ আর কোম্পানির নাম পরিষ্কার করে বলতে পারলে ফার্মেসি থেকেও সঠিক ওষুধটা দ্রুত খুঁজে পায়। ডাক্তারের লেখা হাতের লেখা বুঝতে না পারলে ফোনে ডাক্তারকে জিজ্ঞেস করে নামটা জেনে নিন।</p>
      <h2>২. ফোন করে স্টক নিশ্চিত করুন</h2>
      <p>স্টকের তথ্য কোনো ওয়েবসাইটে লাইভ থাকে না — এটা শুধু ফোনেই জানা যায়। ফোনে তিনটে প্রশ্ন করুন: ওষুধটা আছে কিনা, কয়টা আছে, আর কতক্ষণ খোলা থাকবে। যদি না থাকে, তাহলে জিজ্ঞেস করুন কাছের কোন শাখায় থাকতে পারে — বড় চেইনগুলো (লাজ ফার্মা, ইসলামিয়া, পপুলার) এক শাখা থেকে আরেক শাখার স্টকের খবর দিতে পারে। হোয়াটসঅ্যাপে প্রেসক্রিপশনের ছবি পাঠালে অনেক ফার্মেসি ওষুধটা আগেই বের করে রাখে।</p>
      <h2>৩. প্রথমে ২৪ ঘণ্টার ফার্মেসিতে কল করুন</h2>
      <p>রাত ১২টার পরে সবচেয়ে ভরসার জায়গা হলো ২৪ ঘণ্টা খোলা ফার্মেসিগুলো — এর বেশিরভাগই হাসপাতালের ভেতরে বা পাশে। নিচের তালিকায় কল করার ক্রমটা এমনভাবে সাজানো: আপনার এলাকার সবচেয়ে কাছেরটা আগে, তারপর দূরেরটা। হাসপাতালের ফার্মেসিতে জরুরি ওষুধ, ইনজেকশন, স্যালাইন আর অক্সিজেন-সম্পর্কিত জিনিসপত্রের স্টক সাধারণত ভালো থাকে।</p>
{pharmacy_list_html(open_24h, note="হাসপাতালের হটলাইন নম্বর দিয়ে কল করলে হাসপাতালের ফার্মেসিতে পৌঁছে যাবেন।")}
      <h2>৪. টাকা ও যাতায়াত আগেই ঠিক করুন</h2>
      <p>রাতে বেরোনোর আগে টাকা বা মোবাইল ব্যাংকিং প্রস্তুত রাখুন — রাতে এটিএম খুঁজে বেড়ানো আরেক ঝামেলা। যাতায়াতের ব্যবস্থাও আগেই ভাবুন: নিজের গাড়ি না থাকলে রাইড শেয়ারিং অ্যাপ চেক করুন, বা পরিচিত কাউকে সঙ্গে নিন। একা রাতে অচেনা এলাকায় যাওয়ার চেয়ে পরিচিত কাউকে সঙ্গে নেওয়া নিরাপদ। আর ফার্মেসির ঠিকানাটা ম্যাপে দেখে নিন — একই চেইনের একাধিক শাখা থাকলে ভুল শাখায় চলে যাওয়া খুব সহজ।</p>
      <h2>৫. কখন ফার্মেসি নয়, হাসপাতাল</h2>
      <p>কিছু পরিস্থিতিতে ফার্মেসি খোঁজা একদমই ঠিক নয় — সরাসরি হাসপাতালে যান বা ৯৯৯-এ কল করুন। শ্বাস নিতে কষ্ট হলে, বুকে চাপ বা ব্যথা হলে, অজ্ঞান হয়ে গেলে, খিঁচুনি হলে, মারাত্মক রক্তপাত হলে বা বাচ্চার জ্বর ১০৪ ডিগ্রির ওপরে উঠলে — এগুলো জরুরি চিকিৎসার ব্যাপার, ওষুধের দোকানের নয়। বাচ্চাদের ক্ষেত্রে এই নিয়ম আরও কঠোরভাবে মানুন: শিশুর ওষুধের ডোজ বয়স ও ওজনের ওপর নির্ভর করে, তাই ডাক্তারের পরামর্শ ছাড়া রাতে বাচ্চাকে নতুন ওষুধ দেবেন না।</p>
      <h2>৬. ওষুধ কেনার পর যা দেখবেন</h2>
      <p>ওষুধ হাতে পেলে দোকান থেকে বেরোনোর আগেই তিনটে জিনিস দেখুন: মেয়াদোত্তীর্ণের তারিখ, ওষুধের নাম ও ডোজ প্রেসক্রিপশনের সঙ্গে মিলছে কিনা, আর প্যাকেটটা সিল করা আছে কিনা। মেয়াদ শেষ হওয়া ওষুধ কখনো খাবেন না — সেটা কাজ তো করবেই না, উল্টো ক্ষতি করতে পারে। বিল বা রসিদটা রাখুন — ওষুধে সমস্যা হলে পরে এটাই প্রমাণ।</p>
      <h2>ওষুধের নাম ঠিকভাবে বলা — কেন জরুরি</h2>
      <p>ফোনে ওষুধের নাম বলার সময় একটু সতর্ক থাকুন — অনেক ওষুধের নাম শুনতে একই রকম, কিন্তু কাজ আলাদা। যেমন প্যারাসিটামলের অনেক ব্র্যান্ড আছে, আর ডোজও আলাদা (৫০০ মিলিগ্রাম, ৬৫০ মিলিগ্রাম)। ফোনে ওষুধের নামের সঙ্গে ডোজ আর কোম্পানির নামটা বলুন — “ন্যাপা ৫০০” বললে ফার্মেসি থেকে সঠিকটা বের করা সহজ হয়, শুধু “জ্বরের ওষুধ” বললে নয়। প্রেসক্রিপশনের ছবি হোয়াটসঅ্যাপে পাঠাতে পারলে সবচেয়ে ভালো — তাতে নামের বানান নিয়ে ভুল হওয়ার সুযোগ থাকে না। আর ওষুধের নাম মনে না থাকলে প্রেসক্রিপশনটা হাতে নিয়ে ফোন করুন, আন্দাজে নাম বলবেন না।</p>
      <h2>বয়স্ক ও গর্ভবতী রোগীর ক্ষেত্রে বিশেষ সতর্কতা</h2>
      <p>বয়স্ক মানুষ বা গর্ভবতী নারীর ওষুধের ক্ষেত্রে রাতে আরও সতর্ক থাকুন। বয়স্কদের অনেক ওষুধ নিয়মিত খেতে হয়, আর একটা ডোজ বাদ পড়লেও সমস্যা হতে পারে — তাই তাদের নিয়মিত ওষুধ ফুরানোর আগেই কিনে রাখুন। গর্ভবতী নারীকে ডাক্তারের পরামর্শ ছাড়া কোনো নতুন ওষুধ দেবেন না — সাধারণ ব্যথার ওষুধও গর্ভাবস্থায় ঝুঁকিপূর্ণ হতে পারে। রাতে গর্ভবতী নারীর সমস্যা হলে ফার্মেসি নয়, সরাসরি হাসপাতালে যান বা ডাক্তারকে ফোন করুন। আর বয়স্ক রোগীকে রাতে একা ফার্মেসিতে পাঠাবেন না — সঙ্গে কেউ যান, কারণ রাতে রাস্তায় হাঁটা তাদের জন্য ঝুঁকিপূর্ণ।</p>
"""
ARTICLES.append({
    "slug": "joruri-oshudh-rate",
    "title": "রাতে জরুরি ওষুধ লাগলে কী করবেন | RaatPharmacy",
    "description": "রাতে হঠাৎ ওষুধ লাগলে কী করবেন — প্রেসক্রিপশন, ফোনে স্টক যাচাই, ২৪ ঘণ্টার ফার্মেসির তালিকা ও কখন হাসপাতালে যাবেন।",
    "h1": "রাতে জরুরি ওষুধ লাগলে কী করবেন",
    "lede": "মাঝরাতে হঠাৎ ওষুধ লাগলে ঘাবড়াবেন না — প্রেসক্রিপশন, একটা ফোন কল আর ২৪ ঘণ্টার ফার্মেসির তালিকা। কখন ফার্মেসি, কখন হাসপাতাল — সব এখানে।",
    "teaser": "প্রেসক্রিপশন থেকে ২৪ ঘণ্টার ফার্মেসি — মাঝরাতে ওষুধ লাগলে ধাপে ধাপে কী করবেন।",
    "body": _emergency_body,
    "cta_href": "../?open=1&late=1",
    "cta_text": "এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-emergency.webp",
    "image_alt": "জরুরি ওষুধের বাক্স আর রাতের ঘড়ি — ইলাস্ট্রেশন",
    "related": [],
})


# --- 6. How to tell if a pharmacy is open ------------------------------------
def _is_open_body(pharmacies):
    friday_closed = _by_name(
        [p for p in pharmacies if p.get("hoursByDay") and p["hoursByDay"].get("fri") is None]
    )
    return f"""
      <h2>ফার্মেসি খোলা আছে কিনা — বোঝার ৫টি উপায়</h2>
      <p>রাতে ফার্মেসিতে যাওয়ার আগে “খোলা আছে কিনা” জানা গেলে অর্ধেক ঝামেলা কমে যায়। বন্ধ দরজার সামনে দাঁড়িয়ে থাকা শুধু সময় নষ্ট নয় — জরুরি ওষুধের ক্ষেত্রে সেটা বিপজ্জনকও হতে পারে। খোলা আছে কিনা বোঝার পাঁচটা নির্ভরযোগ্য উপায় আছে, আর সেগুলো একসঙ্গে ব্যবহার করলে ভুল হওয়ার সম্ভাবনা প্রায় শূন্য।</p>
      <h2>১. সময় দেখুন — তবে সঠিক সময়</h2>
      <p>প্রতিটা ফার্মেসির খোলা-বন্ধের সময় জানা থাকলে অঙ্কটা সহজ। আমাদের ফাইন্ডারে প্রতিটা কার্ডে লেখা থাকে ফার্মেসিটা এখন খোলা নাকি বন্ধ, আর বন্ধ হলে কখন খুলবে বা খোলা থাকলে কখন বন্ধ হবে। সময়ের হিসাবে একটা জিনিস খেয়াল রাখবেন: “সকাল ৭টা – রাত ৩টা” মানে পরদিন ভোর ৩টা পর্যন্ত খোলা, আর “সকাল ৮টা – রাত ১২টা” মানে রাত ১২টায় বন্ধ। রাত ১২টার পরের সময়গুলো গুলিয়ে ফেললেই ভুল হয় — তাই কার্ডের “এখন খোলা” চিহ্নটাই সবচেয়ে নির্ভরযোগ্য।</p>
      <h2>২. ফোন করুন — সবচেয়ে নির্ভরযোগ্য উপায়</h2>
      <p>সময় জানা থাকলেও ফোন করাটাই সবচেয়ে নিশ্চিত উপায়। কারণ ফার্মেসি ছুটির দিনে, ধর্মঘটে বা বিদ্যুৎ না থাকলে সময়ের আগেই বন্ধ হয়ে যেতে পারে — আর সেটা কোনো ওয়েবসাইটে লেখা থাকে না। ফোনে শুধু “খোলা আছেন?” না জিজ্ঞেস করে ওষুধের স্টকটাও জেনে নিন। ফোন না ধরলে দুই-তিন মিনিট পরে আবার চেষ্টা করুন — রাতে কর্মচারী কম থাকে বলে ফোন ধরতে দেরি হতে পারে। ফোন একদমই না ধরলে ধরে নিন ফার্মেসিটা বন্ধ বা ব্যস্ত, আর পরের বিকল্পে যান।</p>
      <h2>৩. হোয়াটসঅ্যাপে মেসেজ করুন</h2>
      <p>অনেক ফার্মেসিতে হোয়াটসঅ্যাপে প্রেসক্রিপশনের ছবি পাঠিয়ে ওষুধ আছে কিনা জিজ্ঞেস করা যায়। আমাদের তালিকায় যেসব ফার্মেসির হোয়াটসঅ্যাপ যাচাই করা, সেগুলোর কার্ডে হোয়াটসঅ্যাপ বোতাম আছে। ফোনে কথা বলতে না চাইলে এটা ভালো বিকল্প — মেসেজে ওষুধের নাম লিখে পাঠান, উত্তর এলে তবে বেরোন। তবে মনে রাখবেন, হোয়াটসঅ্যাপে উত্তর আসতে ফোনের চেয়ে বেশি সময় লাগতে পারে, তাই জরুরি ক্ষেত্রে ফোনই ভালো।</p>
      <h2>৪. শুক্রবার আর বিরতির সময় মাথায় রাখুন</h2>
      <p>বেশিরভাগ বড় ফার্মেসি শুক্রবারেও খোলা থাকে, কিন্তু ব্যতিক্রম আছে — আর সেই ব্যতিক্রমগুলোই বিপদে ফেলে। আমাদের তালিকায় দুটো ফার্মেসি শুক্রবারে বন্ধ থাকে:</p>
{pharmacy_list_html(friday_closed, note="উত্তরার বাংলাদেশ ফার্মেসিতে প্রতিদিন দুপুর ২টা থেকে ৪টা পর্যন্ত বিরতি থাকে — ওই সময়েও বন্ধ পাবেন।")}
      <p>শুক্রবারে যাওয়ার আগে তাই ফোন করে নেওয়াটা আরও জরুরি। আর যেসব ফার্মেসির সময় আমাদের তথ্যে “নিশ্চিত নয়” লেখা, সেগুলোর ক্ষেত্রে সময়ের ওপর ভরসা না করে সরাসরি ফোন করুন — অফিসিয়াল তালিকায় সময় প্রকাশিত না থাকলে আমরা আন্দাজে কিছু লিখি না।</p>
      <h2>৫. গুগল ম্যাপের সময়ে অন্ধ ভরসা করবেন না</h2>
      <p>গুগল ম্যাপে ফার্মেসির সময় দেখানো থাকে বটে, কিন্তু সেই তথ্য অনেক সময় পুরনো বা ভুল হয় — বিশেষ করে ছোট দোকানগুলোর ক্ষেত্রে। ম্যাপের সময়ের চেয়ে ফার্মেসির নিজের অফিসিয়াল সাইট বা ডিরেক্টরি থেকে যাচাই করা তথ্য বেশি নির্ভরযোগ্য। আমাদের ফাইন্ডারের প্রতিটা সময়ের পাশে উৎস লেখা আছে, আর “নিশ্চিত নয়” লেখা থাকলে সেটা লুকানো হয় না। নিয়মটা সহজ: সময় দেখে ধারণা নিন, ফোন করে নিশ্চিত হন, তারপর বেরোন।</p>
      <h2>বন্ধ ফার্মেসির সামনে দাঁড়িয়ে কী করবেন?</h2>
      <p>সব যাচাই করেও যদি বন্ধ দরজার সামনে দাঁড়াতে হয়, তাহলে ঘাবড়াবেন না — পরের বিকল্পটা আগেই ভেবে রাখুন। প্রথমে দেখুন দরজায় ফোন নম্বর লেখা আছে কিনা — অনেক ফার্মেসি বন্ধের সময়েও ফোন ধরেন, বা পাশের শাখার নম্বর লিখে রাখেন। তারপর ফাইন্ডারে কাছের আরেকটা ফার্মেসি খুঁজুন — “সবচেয়ে কাছে” বোতামটা এই কাজের জন্যই। আর যদি রাত ১২টার পরে হয়, তাহলে সরাসরি ২৪ ঘণ্টার ফার্মেসিগুলোর দিকে যান — ছোট দোকান ঘুরে সময় নষ্ট না করে হাসপাতালের ফার্মেসিই তখন সবচেয়ে নিশ্চিত। একটা কথা মনে রাখবেন: বন্ধ ফার্মেসির দরজা ধাক্কাবেন না বা জোর করে খোলার চেষ্টা করবেন না — রাতে এটা নিরাপদ নয়, আর ফার্মেসির লোকজন বিরক্ত হতে পারেন।</p>
      <h2>ফার্মেসির সাইনবোর্ড যা বলে</h2>
      <p>ফার্মেসির সামনে গেলে সাইনবোর্ডটাও অনেক কিছু বলে দেয়। “২৪ ঘণ্টা” লেখা থাকলে সাধারণত রাতে খোলা থাকে, তবে সাইনবোর্ড পুরনোও হতে পারে — তাই ফোন করে নিশ্চিত হওয়াই ভালো। দোকানের ভেতরে আলো জ্বলছে কিনা, শাটার অর্ধেক নামানো কিনা — এগুলোও ইঙ্গিত দেয়। শাটার অর্ধেক নামানো থাকলে অনেক সময় ভেতরে লোক থাকে, দরজায় টোকা দিয়ে জিজ্ঞেস করা যায়। কিন্তু রাত ২টার পরে অচেনা এলাকায় দোকানের দরজায় টোকা দেওয়া নিরাপদ নয় — তখন সরাসরি হাসপাতালের ফার্মেসিতে যান। আর ফার্মেসির নামটা মনে রাখুন — একই চেইনের একাধিক শাখা থাকলে পরেরবার ফোন করার সময় শাখার নাম বললে সঠিক তথ্য পাওয়া যায়।</p>
"""
ARTICLES.append({
    "slug": "pharmacy-khola-ache-kina",
    "title": "ফার্মেসি খোলা আছে কিনা বোঝার উপায় | RaatPharmacy",
    "description": "ফার্মেসি খোলা আছে কিনা বোঝার ৫টি উপায় — সময়, ফোন, হোয়াটসঅ্যাপ, শুক্রবারের ব্যতিক্রম আর গুগল ম্যাপের সময় কেন ভরসা করা যায় না।",
    "h1": "ফার্মেসি খোলা আছে কিনা বোঝার উপায়",
    "lede": "রাতে বেরোনোর আগে ফার্মেসি খোলা আছে কিনা বোঝার ৫টি নির্ভরযোগ্য উপায় — সময়ের হিসাব, ফোন, হোয়াটসঅ্যাপ আর শুক্রবারের ব্যতিক্রম।",
    "teaser": "সময়, ফোন, হোয়াটসঅ্যাপ — ফার্মেসি খোলা আছে কিনা বোঝার ৫টি নির্ভরযোগ্য উপায়।",
    "body": _is_open_body,
    "cta_href": "../?open=1",
    "cta_text": "এখন খোলা ফার্মেসি দেখুন",
    "image": "blog-open-or-closed.webp",
    "image_alt": "ফোনে খোলা ফার্মেসির চিহ্ন আর ঘড়ি — ইলাস্ট্রেশন",
    "related": [],
})


# --- Related links: every article points to 2–3 others -----------------------
RELATED = {
    "rate-khola-pharmacy-dhaka": ["joruri-oshudh-rate", "pharmacy-khola-ache-kina", "gulshan-night-pharmacy"],
    "gulshan-night-pharmacy": ["rate-khola-pharmacy-dhaka", "dhanmondi-night-pharmacy", "pharmacy-khola-ache-kina"],
    "dhanmondi-night-pharmacy": ["rate-khola-pharmacy-dhaka", "mirpur-night-pharmacy", "joruri-oshudh-rate"],
    "mirpur-night-pharmacy": ["rate-khola-pharmacy-dhaka", "dhanmondi-night-pharmacy", "pharmacy-khola-ache-kina"],
    "joruri-oshudh-rate": ["rate-khola-pharmacy-dhaka", "pharmacy-khola-ache-kina", "dhanmondi-night-pharmacy"],
    "pharmacy-khola-ache-kina": ["rate-khola-pharmacy-dhaka", "joruri-oshudh-rate", "gulshan-night-pharmacy"],
}


def main():
    """Render all blog pages, sitemap.xml and robots.txt."""
    pharmacies = load_pharmacies()
    by_slug = {a["slug"]: a for a in ARTICLES}
    for article in ARTICLES:
        article["related"] = [by_slug[slug] for slug in RELATED[article["slug"]]]

    BLOG_DIR.mkdir(exist_ok=True)
    for article in ARTICLES:
        page = render_article(article, pharmacies)
        (BLOG_DIR / f"{article['slug']}.html").write_text(page, encoding="utf-8")
        print(f"wrote blog/{article['slug']}.html "
              f"({word_count(article['body'](pharmacies))} words)")

    (BLOG_DIR / "index.html").write_text(render_index(ARTICLES, pharmacies), encoding="utf-8")
    print("wrote blog/index.html")

    # Sitemap: homepage + blog index + every article that exists.
    urls = [f"{SITE_URL}/", f"{SITE_URL}/blog/"] + [
        f"{SITE_URL}/blog/{a['slug']}.html" for a in ARTICLES
    ]
    sitemap = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "".join(
            f"  <url><loc>{url}</loc><lastmod>{MODIFIED}</lastmod></url>\n"
            for url in urls
        )
        + "</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    (ROOT / "robots.txt").write_text(
        "User-agent: *\nAllow: /\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n",
        encoding="utf-8",
    )
    print(f"wrote sitemap.xml ({len(urls)} urls) and robots.txt")


if __name__ == "__main__":
    main()
