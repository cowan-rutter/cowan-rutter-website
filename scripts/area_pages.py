"""
Area and property-type landing pages: "Offices to let in Fulham",
"Shops to let on the King's Road" and so on.

These are the searches tenants and landlords make. Each page is rebuilt from
the CRM's live listings every time generate_listing_pages.py runs, so it lists
what is available now, plus what Cowan & Rutter has recently let or sold in the
same patch (the record a landlord looks for before instructing an agent).

Where a listing is counts by its postcode district, not the CRM's free-text
"area" field, which mixes streets, buildings and postcodes.

The copy for each page is written by hand below. It says only what is true of
the area and of the firm; anything about current stock comes from the data.
"""
import json
import os
import re

import generate_listing_pages as g

SITE_URL = g.SITE_URL


# ── Where and what ───────────────────────────────────────────────────────────

def district(listing):
    """'SW6' from 'SW6 2EH'; '' when there is no usable postcode."""
    pc = (listing.get("postcode") or "").strip().upper()
    m = re.match(r"^([A-Z]{1,2}\d{1,2}[A-Z]?)\b", pc)
    return m.group(1) if m else ""


def on_kings_road(listing):
    """On the King's Road itself, not the New King's Road."""
    text = " ".join(str(listing.get(k) or "") for k in ("title", "address")).lower()
    text = text.replace("\u2019", "'").replace("king's", "kings")
    return bool(re.search(r"(?<!new )kings road", text))


PLACES = {
    "fulham": lambda l: district(l) == "SW6",
    "chelsea": lambda l: district(l) in ("SW3", "SW10"),
    "kings-road": on_kings_road,
}

KINDS = {
    "office": "Offices and studios",
    "retail": "Retail and showrooms",
    "industrial": "Industrial, warehouse and mixed use",
}


def kind_of(listing):
    for key, group in KINDS.items():
        if g.space_group(listing) == group:
            return key
    return "office"


def is_commercial(listing):
    return listing.get("id") and listing.get("category", "commercial") != "residential"


# ── The pages ────────────────────────────────────────────────────────────────
#
# path        where the page lives (and its URL)
# kind/place  which listings it shows
# deals       "let" or "sale" listings, or both
# noun        what the space is called in running text
# intro       paragraphs under the heading (plain text, escaped on output)
# local       short facts about the area, shown as a list

PAGES = [
    {
        "path": "offices-to-let/fulham",
        "kind": "office", "place": "fulham", "deals": ("let",),
        "h1": "Offices to let in Fulham",
        "title": "Offices to Let in Fulham, SW6",
        "eyebrow": "Fulham \u00b7 SW6",
        "noun": "offices",
        "intro": [
            "Office suites, studios and business-park space across Fulham, from Fulham High "
            "Street and Parsons Green to Sands End and Imperial Wharf.",
            "We are based on the King\u2019s Road and let offices across SW6 for owners "
            "large and small, so the space listed here is marketed by the people who know "
            "the buildings.",
        ],
        "local": [
            "District line at Fulham Broadway, Parsons Green and Putney Bridge",
            "London Overground at Imperial Wharf",
            "Business parks and studio buildings around Sulivan Road and Imperial Wharf",
        ],
    },
    {
        "path": "offices-to-let/chelsea",
        "kind": "office", "place": "chelsea", "deals": ("let",),
        "h1": "Offices to let in Chelsea",
        "title": "Offices to Let in Chelsea, SW10 & SW3",
        "eyebrow": "Chelsea \u00b7 SW10 \u00b7 SW3",
        "noun": "offices",
        "intro": [
            "Offices and studios in Chelsea, around World\u2019s End, Lots Road, Chelsea "
            "Harbour and the western King\u2019s Road.",
            "Our own office is at The Plaza, 535 King\u2019s Road, and we let space in many "
            "of the buildings around it.",
        ],
        "local": [
            "Buses along the King\u2019s Road to Sloane Square",
            "London Overground at Imperial Wharf, District line at Fulham Broadway",
            "Design and creative businesses around Chelsea Harbour and Lots Road",
        ],
    },
    {
        "path": "offices-to-let/kings-road",
        "kind": "office", "place": "kings-road", "deals": ("let",),
        "h1": "Offices to let on the King\u2019s Road",
        "title": "Offices to Let on the King\u2019s Road, Chelsea",
        "eyebrow": "King\u2019s Road \u00b7 Chelsea",
        "noun": "offices",
        "intro": [
            "Office suites on and just off the King\u2019s Road, from serviced-style suites "
            "in managed buildings to whole floors.",
            "We are on the King\u2019s Road ourselves, at The Plaza, number 535, and can show "
            "you round at short notice.",
        ],
        "local": [
            "A Chelsea address with shops, restaurants and cafés on the doorstep",
            "Buses along the King\u2019s Road to Sloane Square",
            "District line at Fulham Broadway; London Overground at Imperial Wharf",
        ],
    },
    {
        "path": "shops-to-let/kings-road",
        "kind": "retail", "place": "kings-road", "deals": ("let",),
        "h1": "Shops to let on the King\u2019s Road",
        "title": "Shops & Retail Units to Let on the King\u2019s Road",
        "eyebrow": "King\u2019s Road \u00b7 Retail",
        "noun": "shops and showrooms",
        "intro": [
            "Shops, showrooms and retail units on the King\u2019s Road, including the "
            "Chelsea Design Quarter at its western end.",
            "We let retail space along the road for landlords and advise occupiers on "
            "rent, terms and the right pitch for their business.",
        ],
        "local": [
            "One of London\u2019s best-known shopping streets",
            "Interiors and design showrooms around the Chelsea Design Quarter",
            "Strong local residential spend from Chelsea and Fulham",
        ],
    },
    {
        "path": "shops-to-let/fulham",
        "kind": "retail", "place": "fulham", "deals": ("let",),
        "h1": "Shops to let in Fulham",
        "title": "Shops & Retail Units to Let in Fulham, SW6",
        "eyebrow": "Fulham \u00b7 SW6 \u00b7 Retail",
        "noun": "shops and showrooms",
        "intro": [
            "Shops and showrooms across Fulham: the New King\u2019s Road, Wandsworth Bridge "
            "Road, Fulham Road, Munster Road and the King\u2019s Road\u2019s SW6 end.",
            "We let neighbourhood and destination retail units in SW6 and advise on rent "
            "and terms for landlords and occupiers.",
        ],
        "local": [
            "Independent shopping parades on the New King\u2019s Road and Wandsworth Bridge Road",
            "District line at Fulham Broadway and Parsons Green",
            "Busy residential neighbourhoods with strong local spend",
        ],
    },
    {
        "path": "industrial-units/fulham",
        "kind": "industrial", "place": "fulham", "deals": ("let", "sale"),
        "h1": "Industrial units and studios in Fulham",
        "title": "Industrial Units & Studios to Let and for Sale in Fulham, SW6",
        "eyebrow": "Fulham \u00b7 SW6 \u00b7 Industrial",
        "noun": "industrial units",
        "intro": [
            "Light industrial, warehouse, trade and studio units in Fulham, mainly around "
            "Bagleys Lane, Imperial Road and the business parks of Sands End.",
            "Space like this is hard to find in SW6. We let and sell it for owners and keep "
            "a list of businesses waiting for the right unit.",
        ],
        "local": [
            "Close to Wandsworth Bridge for access south of the river",
            "London Overground at Imperial Wharf",
            "Units on established estates such as the Talina Centre",
        ],
    },
]


def matches(page, listing):
    return (is_commercial(listing)
            and kind_of(listing) == page["kind"]
            and (listing.get("status") or "let") in page["deals"]
            and PLACES[page["place"]](listing))


def pages_for(listing):
    """The area pages a listing appears on, for links from its own page."""
    return [p for p in PAGES if matches(p, listing)]


def url_of(page):
    return f"/{page['path']}/"


# ── HTML ─────────────────────────────────────────────────────────────────────

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{description}" />
  <link rel="canonical" href="{canonical}" />
  {robots}
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{description}" />
  {og_image}
  <meta property="og:type" content="website" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:site_name" content="Cowan &amp; Rutter" />
  <meta property="og:locale" content="en_GB" />
  <meta name="twitter:card" content="summary_large_image" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400;1,500&family=Jost:wght@300;400;500;600&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="/css/styles.css" />
  <link rel="stylesheet" href="/css/property-search.css" />
  <link rel="stylesheet" href="/css/area.css" />
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/png" href="/favicon-512.png" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
  <script type="application/ld+json">{jsonld}</script>
  <script type="application/ld+json">{breadcrumbs}</script>
  <script src="/js/analytics.js" defer></script>
</head>
<body class="area-page">
{nav}

  <section class="page-hero">
    <div class="container">
      <nav class="area-crumbs" aria-label="Breadcrumb"><a href="/">Home</a> / <a href="/commercial-property/">Commercial property</a> / <span aria-current="page">{h1}</span></nav>
      <span class="eyebrow">{eyebrow}</span>
      <h1>{h1}</h1>
      {intro}
    </div>
  </section>

  <section class="ps-results" aria-labelledby="available-heading">
    <div class="container">
      <div class="area-head">
        <h2 id="available-heading">{available_heading}</h2>
        <a href="/properties/" class="area-link">Search all properties &rarr;</a>
      </div>
      {available}
    </div>
  </section>

  {track_record}

  <section class="section area-local">
    <div class="container area-columns">
      <div>
        <span class="eyebrow">The area</span>
        <h2>Why {place_name}</h2>
        <ul class="feature-list">
          {local}
        </ul>
      </div>
      <div>
        <span class="eyebrow">Looking for space?</span>
        <h2>Tell us your requirement</h2>
        <p>Not every instruction reaches the portals before it is let. Tell us the size, use and budget and we will send you what fits, including space before it is advertised.</p>
        <a href="/contact/" class="btn">Register your requirement</a>
      </div>
    </div>
  </section>

  <section class="cta-band">
    <div class="container">
      <span class="eyebrow">Landlords &amp; owners</span>
      <h2>Have {noun} to let in {place_name}?</h2>
      <p>We will tell you what your space should let for, how long it is likely to take, and what we would do to market it. Call 020 7349 6666 or send us a few details.</p>
      <a href="/contact/" class="btn btn-light">Ask for a rental appraisal</a>
    </div>
  </section>

  <section class="section area-more">
    <div class="container">
      <h2>More commercial property</h2>
      <ul class="area-more-list">
        {more}
      </ul>
    </div>
  </section>

{footer}

  <script src="/js/main.js"></script>
</body>
</html>
"""

PLACE_NAMES = {"fulham": "Fulham", "chelsea": "Chelsea", "kings-road": "the King\u2019s Road"}


def esc(text):
    return g.esc(text)


def listing_href(listing):
    address = listing.get("title") or listing.get("address") or "Property"
    return f"/{g.OUT_DIR}/{g.slugify(address + '-' + listing['id'])}/"


def track_record_html(page, done):
    if not done:
        return ""
    verb = "let and sold" if "sale" in page["deals"] else "let"
    items = []
    for l in done[:12]:
        address = l.get("title") or l.get("address") or "Property"
        bits = []
        if l.get("sqft"):
            bits.append(f"{g.size_text(l)} sq ft")
        word = {"let-agreed": "Let", "sold": "Sold", "sold-stc": "Sold STC"}.get(g.norm_status(l))
        if word:
            bits.append(word)
        items.append(
            f'<li><a href="{listing_href(l)}">{esc(address)}</a>'
            + (f'<span>{esc(" · ".join(bits))}</span>' if bits else "") + "</li>"
        )
    return (
        '<section class="section bg-cream-deep area-record" aria-labelledby="record-heading">\n'
        '    <div class="container">\n'
        '      <span class="eyebrow">Our record</span>\n'
        f'      <h2 id="record-heading">Recently {verb} by Cowan &amp; Rutter</h2>\n'
        f'      <ul class="area-record-list">\n        ' + "\n        ".join(items) + "\n      </ul>\n"
        "    </div>\n  </section>"
    )


def build(page, listings):
    """(html, sitemap entry or None) for one area page."""
    mine = [l for l in listings if matches(page, l)]
    live = [l for l in mine if g.is_current(l)]
    done = [l for l in mine if g.norm_status(l) in ("let-agreed", "sold", "sold-stc")]
    live.sort(key=lambda l: str(l.get("added") or ""), reverse=True)
    done.sort(key=lambda l: str(l.get("added") or ""), reverse=True)

    place_name = PLACE_NAMES[page["place"]]
    canonical = f"{SITE_URL}{url_of(page)}"
    title = f"{page['title']} | Cowan & Rutter"
    n = len(live)
    if n:
        lead = f"{n} available now."
    else:
        lead = f"Register for {page['noun']} as they come to the market."
    description = g.trim_words(f"{page['h1']}. {lead} {page['intro'][0]}")

    if live:
        cards = "\n".join(g.card_html(l) for l in live)
        available = f'<div class="ps-grid">\n{cards}\n      </div>'
        available_heading = f"Available now ({n})"
    else:
        available = (
            '<div class="ps-empty"><h3>Nothing available at the moment</h3>'
            f'<p>New {esc(page["noun"])} come in regularly, often before they reach the portals.</p>'
            '<a href="/contact/" class="btn">Register your requirement</a></div>'
        )
        available_heading = "Available now"

    photos = [p for l in live for p in (l.get("photos") or [])[:1] if p]
    og_image = (f'<meta property="og:image" content="{esc(g.sized(photos[0], 1400))}" />'
                if photos else "")

    # A page with nothing on it now and no record to show is thin: keep it
    # out of the index until it has something, but let its links be followed.
    indexable = bool(live or done)
    robots = "" if indexable else '<meta name="robots" content="noindex, follow" />'

    jsonld = json.dumps({
        "@context": "https://schema.org",
        "@type": "CollectionPage",
        "name": page["h1"],
        "description": description,
        "url": canonical,
        "about": {"@id": f"{SITE_URL}/#organisation"},
        "mainEntity": {
            "@type": "ItemList",
            "numberOfItems": n,
            "itemListElement": [
                {"@type": "ListItem", "position": i + 1, "url": SITE_URL + listing_href(l)}
                for i, l in enumerate(live)
            ],
        },
    })
    breadcrumbs = json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Commercial property",
             "item": f"{SITE_URL}/commercial-property/"},
            {"@type": "ListItem", "position": 3, "name": page["h1"], "item": canonical},
        ],
    })

    more = "\n        ".join(
        f'<li><a href="{url_of(p)}">{esc(p["h1"])}</a></li>' for p in PAGES if p is not page
    ) + '\n        <li><a href="/properties/">All properties</a></li>'

    html_out = PAGE_TEMPLATE.format(
        title=esc(title),
        description=esc(description),
        canonical=canonical,
        robots=robots,
        og_image=og_image,
        jsonld=jsonld,
        breadcrumbs=breadcrumbs,
        nav=g.NAV_HTML.format(root="/"),
        footer=g.FOOTER_HTML.format(root="/"),
        eyebrow=esc(page["eyebrow"]),
        h1=esc(page["h1"]),
        intro="\n      ".join(f"<p>{esc(p)}</p>" for p in page["intro"]),
        available_heading=available_heading,
        available=available,
        track_record=track_record_html(page, done),
        place_name=esc(place_name),
        local="\n          ".join(f"<li>{esc(x)}</li>" for x in page["local"]),
        noun=esc(page["noun"]),
        more=more,
    )
    entry = {"path": url_of(page), "priority": "0.8"} if indexable else None
    return html_out, entry


def write_area_pages(listings):
    """Write every area page; return the sitemap entries for the indexable ones."""
    entries = []
    for page in PAGES:
        html_out, entry = build(page, listings)
        out = os.path.join(*page["path"].split("/"), "index.html")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        old = open(out).read() if os.path.exists(out) else None
        if old != html_out:
            with open(out, "w") as f:
                f.write(html_out)
        if entry:
            entries.append(entry)
    print(f"Area pages: {len(PAGES)} written, {len(entries)} indexable")
    return entries


LINKS_START = "<!-- AREA-LINKS:START -->"
LINKS_END = "<!-- AREA-LINKS:END -->"


def write_area_links(path):
    """The 'Browse by area' list on a static page, between the markers."""
    if not os.path.exists(path):
        return
    with open(path) as f:
        src = f.read()
    if LINKS_START not in src or LINKS_END not in src:
        return
    items = "\n".join(f'<li><a href="{url_of(p)}">{esc(p["h1"])}</a></li>' for p in PAGES)
    block = f'\n<ul class="feature-list">\n{items}\n</ul>\n'
    new_src = re.sub(re.escape(LINKS_START) + r".*?" + re.escape(LINKS_END),
                     lambda m: LINKS_START + block + LINKS_END, src, flags=re.S)
    if new_src != src:
        with open(path, "w") as f:
            f.write(new_src)
