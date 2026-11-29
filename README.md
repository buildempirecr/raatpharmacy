# RaatPharmacy — Find an Open Pharmacy at Night (Dhaka)

> **One-line pitch:** Find an open pharmacy near you at night — hours, phone, directions in one tap.

**Arohon "Build for Bangladesh" entry.** Submissions close 10 Dec 2026; top two entries win a GTA 6 copy. Submitted 25 Nov 2026 (receipt `01-DDWJFX2`); the live site updates automatically, so later improvements reach the submitted entry without resubmitting.

Live site: https://buildempirecr.github.io/raatpharmacy/
Repo: https://github.com/buildempirecr/raatpharmacy

## The problem

Medicine is needed at night, but nobody knows which pharmacy near them is still open. Opening hours are scattered across websites and listings, and a sick family at 1 AM cannot afford to drive around checking shutters. RaatPharmacy answers one question in seconds: *which pharmacy near me is open right now, and how do I call or reach it?*

## How to run

No build step, no backend, no account. Just serve the folder:

```bash
cd raatpharmacy
python3 -m http.server 8000
# then open http://localhost:8000
```

(Opening `index.html` directly also works for the page itself, but the pharmacy list loads via `fetch`, so a local server is the reliable way.)

## Deploy

**GitHub Pages (live)** — the same files work at a subpath (all local paths are relative):

- Repo Settings → Pages → Deploy from branch → pick the branch and `/` (root) folder.
- The site then lives at `https://<user>.github.io/raatpharmacy/`.

**Vercel** — static site, no build step. `vercel.json` at the repo root enables clean URLs:

```bash
vercel --prod
# or: import the GitHub repo at vercel.com/new — no build command, no output directory needed.
```

## Features

- **110 verified pharmacies** across 45 Dhaka areas (plus one verified Islamia branch in Narsingdi, labelled as outside Dhaka)
- **Emergency strip** — the national emergency number 999 first, then the DGHS health helpline 16263 and the published hotlines of the hospitals already in the data (Square 10616, Evercare 10678, United 10666), each a `tel:` link. Every number was verified 29 Nov 2026 from official or government sources; Dhaka Medical's number was left out because published sources disagree on it.
- **"Tonight at a glance"** — a live-computed line above the results: how many pharmacies are open now, how many stay open late, and which open pharmacy closes latest (24h ones are named separately so they don't always win). Nothing is hardcoded; it recomputes on every render and on the 60-second status refresh.
- **Per-area quick links** — one-tap chips under the hero showing the five areas with the most pharmacies open right now; tapping one applies that area + the open-now filter together.
- **Search** by pharmacy name, area, address or phone number (Bangla + English; a phone search matches `01677…`, `+8801677…` and the spaced display form alike). Bangla chain names work too — \"লাজ\" finds the 50 Lazz branches, \"২৪ আওয়ার\" finds the 24 Hour Pharmacy — and Bangla digits in a phone search are normalised, so \"০১৭৬৩৬৬৬৬৮৬\" finds the same pharmacy as `01763666686` (round 4: Bangla name search used to return nothing at all).
- **Hours in the visitor's language** — the card's hours line is built from the structured open/close times, so Bangla mode shows \"৭:০০ সকাল – ৩:০০ রাত, প্রতিদিন\" instead of the English hours text (round 4). The two entries with day-specific hours or a midday break keep the English text, marked `lang="en"`, until their hours are stored per-day in the data.
- **Empty search suggests the closest area** — a typo like "gulsan" offers "Did you mean Gulshan?" instead of a dead end
- **"Open now" toggle** — computed live from the visitor's own clock, including overnight hours (e.g. 8:00 AM–1:30 AM counts as open at 1:00 AM) and per-day hours where a source states them (see "Day-based hours" below)
- **"Open late into the night" filter** — 24h pharmacies, pharmacies open until midnight (24:00 / 00:00), and overnight ones closing 00:30–03:30. "Late" is decided from that day's real hours (including Friday closures), so a Friday-closed pharmacy never shows the badge on Friday.
- **"Nearest" sort** — after the visitor taps "Nearest" and shares a location, pharmacies with verified coordinates show their distance ("X.X কিমি") and sort nearest-first; pharmacies without coordinates never show a distance. A one-line note under the button explains before asking that the location is used only for sorting, never sent or stored. A shared `?sort=nearest` link asks for location once on load, and falls back to Recommended if denied.
- **Each card:** name, area, address, hours, "Closes at / Opens at" countdown, phone, big Call button (`tel:`), WhatsApp button (verified mobiles only), Google Maps directions link (exact coordinates when known, otherwise a name+address search), and "last verified" date
- **"Call to confirm stock"** on every card — stock is never claimed live
- **"Hours wrong?"** — a visitor can report a correction; it is saved only in their own browser (`localStorage`) and shown as "Correction reported — not yet verified". Listed hours are never silently changed, and the toast says plainly that the team has not been told yet (with a mail link to tell them)
- **Shareable links** — search, filters and sort live in the URL, and every card has a share button (deep link to that pharmacy). A deep link scrolls to its card even when opened while already on the finder, and if the current filters would hide the card they are cleared so the link always lands.
- **Bangla + English toggle** (default Bangla, remembered), mobile-first, dark night-friendly design, big tap targets (≥44px), keyboard focus kept during typing, dialog with focus trap + Escape
- **Offline** — service worker caches the app shell + data; manifest, skeleton loading and a Bangla error message with retry when the data fails to load. The app shell is served stale-while-revalidate, but the pharmacy data is network-first (5s timeout, cache fallback) so a visitor never sees yesterday's hours. The manifest has a maskable 512×512 icon, `categories: ["medical", "health"]` and an `id`, so the install prompt is clean on Android; the offline page shows the cached list with the date it was saved. Fonts are self-hosted in `fonts/` (the exact Google Fonts woff2 files — Hind Siliguri 400/500/600/700, Sora variable wght 400–800) and precached, so there is no external request at all and the offline page renders in the real typefaces.

## What is verified vs not verified

- **Verified:** every phone number, address and opening-hours value in `data/pharmacies.json` was copied from a published source listed in that entry's `source` field. All entries carry a `lastVerified` date (17 on 25 Nov 2026, 7 on 26 Nov 2026, 86 on 29 Nov 2026 — the round-3 re-verification below).
- **Round 3 re-verification (29 Nov 2026):** 74 entries re-checked against live sources (official chain sites, directories, hospital helpline lists). 1 changed — Lazz Pharma Kalabagan's phone, from the directory landline `02-9111843` to the branch mobile `01721 652 925` now published on the chain's official branch list (the old number is kept in the entry's notes). 0 downgraded to unverified. Confirmed unchanged: all 7 Islamia branches, all 33 Lazz branches checked, all 12 Popular branches, all 10 IBN SINA branches, 3 Tamanna branches. Two directory-vs-directory hour conflicts were kept with a note rather than nulled, because the contradicting pages demonstrably conflate listings (wrong phone on the same page): Lazz Uttara 1 and Lazz Panthapath. Lazz Mohammadpur has an ambiguous second number (official list `01707 006 577` at "22/5 Tajmahal Road" vs data `01911 159 025` at "25/5 Tajmahal Road") — left unchanged, flagged here. 16 new entries were added the same day (11 more Lazz branches, 1 Popular, 3 Tamanna, Bangladesh Specialized Hospital Pharmacy), all with `lastVerified: 2026-11-29` and a source. Branches deliberately not added: Lazz Nodda and Vatara (no phone published anywhere), Lazz Rupnagar Road 5 (no phone; likely the same shop as the existing Rupnagar entry), Lazz Shantinagar/Kakrail (same shop as the existing Kakrail entry), IBN SINA Jatrabari and Keraniganj (diagnostic centres, no published pharmacy phone), National Heart Foundation and Ibrahim Cardiac pharmacies (hospitals verified 24/7, no explicit pharmacy evidence), Tamanna Mirpur Section 6 (address conflict, no phone) and Uttara Sector 7 (no phone), and all branches outside Dhaka metro.
- **Not verified / not listed:** where a phone or hours could not be verified, the field is `null` and the UI says "Phone not listed" / "Hours not confirmed" — never a guess. 2 entries have no listed phone; 42 have unconfirmed hours (mostly Lazz branches — the chain's official list publishes phone + address but no hours).
- **Phone verification:** a number is flagged `phoneVerified: false` when it looks like a placeholder (an ascending/descending run of 5+ digits or 5+ identical digits) — e.g. Care Pharmacy Banani `+8801612345680` contains `123456`, so it is shown unverified with no WhatsApp button. A 4-digit repeat alone does not flag a number: Islamia Habib `+8801763666686` (contains `6666`) stays verified because it is published on the chain's own official site. 102 of the 108 listed phones are verified.
- **Conflicts handled:** where two listings disagreed, the official site was used first for Islamia; for Lazz the bdyellowpages listing was used and the conflict noted in the entry. Tamanna Bashundhara lists "24 hours" in one place and "7 AM–1 AM" on the North South University safety page — the safer 7 AM–1 AM is used, with a note. Popular Diagnostics' official homepage shows head-office hotline `09666 787801`, but the site footer and older directories show `09613 787801` — the homepage number is used and the discrepancy is noted on each Popular entry.
- **Stock:** never shown. The app always tells the visitor to call ahead.

## Day-based hours

Most pharmacies keep the same hours every day. Where a source actually states different hours, the entry carries an `hoursByDay` field and the open-now math, countdown and card display use the correct day — nothing is guessed for Fridays:

- **Bangladesh Pharmacy, Uttara (Chalbon)** — closed on Fridays (`hoursByDay.fri: null`); other days 9 AM–2 PM and 4 PM–12 AM, with a `breaks: [["14:00","16:00"]]` interval so the app never claims it is open at 3 PM.
- **Sadiya Pharmacy, Dakshinkhan** — closed on Fridays; other days 9 AM–9:30 PM.
- **Islamia Pharmacy (all 7 branches)** and **Popular Medicine Corner** — open on Fridays, same hours as other days (confirmed on the official sites).
- **Ramadan hours:** no source stated any, so none are recorded.

## Distances

25 of the 110 pharmacies have verified coordinates (`lat`/`lng`). They were geocoded with OpenStreetMap Nominatim and Google Maps place listings, and a point was accepted only when the pharmacy name **and** road/area both matched — no area-centre guesses, no invented points. Round 3 (29 Nov 2026) retried Nominatim for the 89 pharmacies still without coordinates (three query forms per pharmacy, a strict matcher that also rejects a same-chain branch in the same area, Dhaka bounding box) and gained 4: Lazz Gulshan 1, IBN SINA Specialized Hospital Dhanmondi, Tamanna Chamelibagh, Holy Family Eskaton. The other 85 stay without coordinates — Nominatim simply has no point-of-interest entry for most Dhaka pharmacy branches (a direct test: "Lazz Pharma Bashundhara" returns nothing, "Lazz Pharma Kalabagan" returns the Panthapath branch, correctly rejected). Google Maps place search was not retried in round 3 — it needs an API key or a signed-in browser session, neither of which this round had. A distance is shown only for pharmacies that have coordinates, and only after the visitor shares a location; the directions link uses `lat,lng` when known, otherwise a name+address search. Provenance for every point is in `coordinates.json` (25 entries); the round-3 matcher is `round3-geocode.py`.

## Share preview (SEO)

- Canonical URL, Open Graph tags and a Twitter `summary_large_image` card in `index.html`; `og.png` (1200×630, drawn with Python/PIL from the brand — deep emerald + mint, moon mark, no stock photos, no invented claims).
- JSON-LD `ItemList` in `index.html` — one `Pharmacy` item per entry, with `telephone` only where `phoneVerified` is true and `openingHoursSpecification` only where hours are verified. **If the data changes, regenerate this block with `python3 round3-jsonld.py`** (it reproduces the hand-written block exactly — verified by diffing the first 94 items, where the only difference after round 3 is the intended Kalabagan phone change).

## Blog / guides (SEO)

6 Bangla guides under `blog/`, generated by `blog/build_blog.py` from `data/pharmacies.json` — every listed phone/hours comes from the data, never typed by hand. Each article has a flat illustration in `img/` (clearly labelled as an illustration, never presented as a photo of a real pharmacy) with Bangla alt text, plus a thumbnail on the blog index. The finder links to the guides from its own "গাইড ও টিপস" section after the results — never from the hero, which stays focused on one job: finding an open pharmacy right now.

The site carries its own guides at `/blog/` so Google can find it without any social-media posting. The blog index (`blog/index.html`) lists all guides; the finder links to it from its "গাইড ও টিপস" section after the results, the About section and the footer — never from the hero or the header, which stay focused on finding a pharmacy.

- **6 articles, all in Bangla** (26 Nov 2026): how to find a night pharmacy in Dhaka (pillar page), Gulshan–Banani, Dhanmondi–Mohammadpur, Mirpur–Uttara, what to do when emergency medicine is needed at night, and how to tell whether a pharmacy is open. Each article is 615–729 words of prose plus a pharmacy list rendered from the data.
- **Built, not hand-typed:** `blog/build_blog.py` reads `data/pharmacies.json` and renders every article, including each pharmacy list — so no phone, address or hours in an article can ever disagree with the finder. Re-run it after any data change: `python3 blog/build_blog.py`. It also regenerates `sitemap.xml` and `robots.txt`.
- **Per-article SEO:** unique title (≤60 chars) and description (≤155 chars), canonical URL, Open Graph + Twitter tags (reusing `og.png`), JSON-LD `Article` + `BreadcrumbList` inside `<head>`, one `h1`, `lang="bn"`. The guide index carries `CollectionPage` + `ItemList` JSON-LD. Each article ends with a CTA back to the finder (with the right `?area=` / `?open=` query) and links to 2–3 other articles. Blog pages share the finder's header (live Dhaka clock, Finder/Guide nav) and footer, so they read as one product.
- **Honesty rules, same as the finder:** an entry with no verified hours is shown as "সময় নিশ্চিত নয়", an unverified phone is labelled "অযাচাইকৃত", and an entry with no phone shows no phone. Friday closures and the 2–4 PM break are stated where the data says so; nothing is guessed.

## Project structure

```
raatpharmacy/
├── index.html            # Page structure + SEO/OG tags + JSON-LD
├── styles.css            # Night-friendly mobile-first styles, no framework
├── app.js                # All logic: open-now math, filters, i18n, corrections
├── sw.js                 # Service worker (stale-while-revalidate shell, network-first data) — cache v11
├── manifest.webmanifest  # Installable PWA manifest
├── fonts/                # Self-hosted woff2 files (Hind Siliguri + Sora, precached by sw.js)
├── og.png                # Share preview image (1200×630)
├── icon.svg / icon-192.png / icon-512.png
├── vercel.json           # Static hosting config (clean URLs)
├── data/
│   └── pharmacies.json   # 110 verified pharmacies + sources + verification note
├── round3-data-update.py # Research script: round-3 re-verification + 16 new entries (kept for audit)
├── round3-geocode.py     # Research script: Nominatim retry (round 3, +4 coordinates)
├── round3-jsonld.py      # Regenerates the JSON-LD block in index.html from pharmacies.json
├── round3-regression.py  # Playwright regression (Chromium, 5 viewports × light/dark × bn/en)
├── round4-seo-audit.py   # Static technical SEO audit: titles/descriptions/canonicals/OG/JSON-LD (regenerated + diffed)/sitemap/robots/internal links/images/headings/external requests — 0 errors, 0 warnings after round 4
├── round4-regression.py  # Playwright regression incl. tonight-plan vs an independent Python computation, live zero-external-request check, font loading, WCAG contrast, touch targets, keyboard, Nearest (mocked geolocation), share, back/forward, 60s refresh, blog pages, offline reload
├── blog/
│   ├── build_blog.py     # Generates all blog pages + sitemap + robots from pharmacies.json
│   ├── blog.css          # Article typography (reuses styles.css for the rest)
│   ├── index.html        # Guide list (generated — do not edit by hand)
│   └── *.html            # 6 articles (generated — do not edit by hand)
├── sitemap.xml           # Homepage + blog index + 6 articles (generated)
├── robots.txt            # Allow all + sitemap (generated)
├── new-pharmacies.json   # Research output: the 53 entries added 26 Nov 2026
├── coordinates.json      # Research output: the 25 confident geocoding matches
└── README.md
```

## Round 4 — SEO audit, bug hunt, design (29 Nov 2026)

- **Technical SEO audit** (`round4-seo-audit.py`, static + live): every page checked for title/description length and duplicates, canonical correctness, OG + Twitter tags, JSON-LD validity (the home `ItemList` is diffed against a fresh `round3-jsonld.py` regeneration — byte-identical for all 110 pharmacies, phones and hours), sitemap accuracy (all 8 URLs exist, lastmod 2026-11-29), robots, internal links (all resolve), images (alt, width/height, lazy below fold), heading order, lang/viewport/favicon/manifest/theme-color, page weight, and external requests (zero, verified live in Chromium too). **Errors found and fixed:** blog pages had no `theme-color` meta (added in `blog/build_blog.py`, regenerated); articles had `dateModified` in JSON-LD but no `article:modified_time` meta (added); the home `<title>` sat after 90 KB of JSON-LD at the end of `<head>` (moved to line 7). **Not errors:** `hreflang` is deliberately absent — there is one URL per page with a JS language toggle, no `/en/` URLs, so hreflang would be wrong; blog-index thumbnails use `alt=""` correctly (decorative duplicate of the article hero, the card's heading link names the article); article hero images are not lazy-loaded because they are above the fold; the `wa.me` / Google Maps links in `app.js` are outbound links opened on tap, not fetched resources.
- **Bugs found and fixed:** (1) Bangla chain-name search returned nothing — \"লাজ\" found 0 while \"lazz\" found 50. Fixed with a search-only Bangla alias table in `app.js` (`BN_CHAIN_ALIASES`, spellings already used in the site's own guides) plus Bangla-digit and generic-word normalisation, so \"০১৭৬৩৬৬৬৬৮৬\" and \"২৪ আওয়ার\" also work. (2) Hours line was English in Bangla mode on every card (\"7:00 AM – 3:00 AM, every day\"). Fixed by building the line from the structured open/close times with the localised `formatTime` — English output is unchanged. The 2 entries with day-specific hours keep the English text, marked `lang="en"`.
- **Bugs found and fixed (continued):** (3) `?lang=en` in the URL was silently ignored — language came only from `localStorage` or the toggle, so an English deep link opened in Bangla. The URL now wins over the saved choice (invalid values ignored).
- **Design:** no hero image (kept clean, per GM), no new decoration. `text-wrap: pretty` on the tonight-plan line and hero sub, `text-wrap: balance` on card titles, so long names no longer strand a word on the last line at phone widths. Light mode checked as carefully as dark (screenshots at 390/1200 px in both themes); contrast ≥4.5:1 verified by measurement on body, muted, badge, button and link text in both themes.
- **Verification:** `round4-seo-audit.py` 0 errors / 0 warnings; `round4-regression.py` full matrix (320/360/390/768/1200 × dark/light × bn/en) plus tonight-plan numbers recomputed independently in Python from the data, zero external requests live, fonts loaded, contrast and touch targets measured, keyboard correction sheet, Nearest with mocked geolocation, share, back/forward, 60 s refresh, blog pages, offline reload — all passing. Service worker bumped v10 → v11.

## How to add a new article

1. In `blog/build_blog.py`, add a new `body()` function (Bangla prose, 600–900 words) and an entry in `ARTICLES` with `slug`, `title` (≤60 chars), `description` (≤155 chars), `h1`, `lede`, `teaser`, `cta_href` (finder link with query params) and `cta_text`.
2. Add the slug to `RELATED` (2–3 other articles) and to the other articles' related lists where it fits.
3. Add the slug to the `ASSETS` list in `sw.js` and bump the cache name (`raatpharmacy-v11` → `v12`).
4. If the article needs an illustration, add a flat illustration to `img/` (named `blog-<slug>.webp`, 960×540, WebP) and set the article's `image` + `image_alt` fields — never use a photo of a real pharmacy, and label every image as an illustration.
5. Run `python3 blog/build_blog.py` and check the printed word counts and the verification script before pushing.

## Code style (readable code)

This project is judged partly on readable code, so every line is written for a reader years from now: clear descriptive names (no cryptic abbreviations), short functions that do one thing, a short comment above each section explaining **why** it exists (not just what it does), consistent formatting, no clever one-liners, no dead code. If shorter and clearer conflict, clearer wins. The service worker cache name (`raatpharmacy-v11` in `sw.js`) must be bumped on every release that changes a cached file, or visitors keep seeing the old version.

## Design (premium, human — not AI-generic)

One visual system, used everywhere: deep emerald + warm neutrals + one warm amber accent, Sora + Hind Siliguri, one radius scale, one shadow scale. No purple-blue gradients, no glassmorphism-everywhere (the header is the single frosted surface; cards stay solid), no emoji-style icons, no stock-photo look. The background is a restrained night gradient with a soft moon glow and faint stars that fade below the hero (pure CSS, no photo, no motion); light mode is the same idea in warm mint. The hero has one job — finding an open pharmacy right now — with a single big "এখন খোলা ফার্মেসি দেখুন" button; the guides live in their own section after the results. Illustrations are flat and editorial, each captioned as an illustration. Contrast is ≥4.5:1 everywhere; animation is disabled under `prefers-reduced-motion`.

## Tech

- Plain HTML / CSS / JavaScript — no framework, no build step
- `fetch` for the pharmacy list; `localStorage` only for the visitor's own correction reports and language choice
- No tracking, no account, no server
