#!/usr/bin/env python3
"""
Generates a static, crawlable HTML page for every live website listing.

Reads from the cr-property-db public API (/api/listings) and writes one
page per listing to listings/<slug>/index.html, with a unique <title>,
meta description, and schema.org RealEstateListing JSON-LD block, so each
property is individually indexable by Google (the search page itself is
JS-rendered and not crawlable per-listing).

Run from the repo root: python3 generate_listing_pages.py
"""
import datetime
import html
import json
import os
import re
import sys
import urllib.request

API_URL = "https://web-production-3d01.up.railway.app/api/listings"
SITE_URL = "https://cowanandrutter.com"
OUT_DIR = "listings"

NAV_HTML = """  <header class="site-header">
    <div class="container nav-inner">
      <a class="brand" href="{root}">
        <img src="{root}img/logo.png" alt="Cowan &amp; Rutter" class="brand-logo" />
      </a>
      <nav class="nav-links">
        <a href="{root}">Home</a>
        <a href="{root}services/">Services</a>
        <a href="{root}properties/">Properties</a>
        <a href="{root}team/">Our Team</a>
        <a href="{root}contact/">Contact</a>
      </nav>
      <button class="nav-toggle" aria-label="Open menu"><span></span><span></span><span></span></button>
    </div>
  </header>"""

FOOTER_HTML = """  <footer class="site-footer">
    <div class="container">
      <div class="footer-top">
        <div class="footer-brand">
          <span class="brand-name">Cowan &amp; Rutter</span>
          <p>Established property consultants, advising across Chelsea and West London.</p>
        </div>
        <div class="footer-col">
          <h4>Navigate</h4>
          <a href="{root}">Home</a>
          <a href="{root}services/">Services</a>
          <a href="{root}properties/">Properties</a>
          <a href="{root}team/">Our Team</a>
          <a href="{root}contact/">Contact</a>
        </div>
        <div class="footer-col">
          <h4>Visit Us</h4>
          <p>319 The Plaza<br />535 King&rsquo;s Road<br />London SW10 0SZ</p>
          <a href="tel:+442073496666">020 7349 6666</a>
          <a href="mailto:bc@cowanandrutter.co.uk">bc@cowanandrutter.co.uk</a>
        </div>
      </div>
      <div class="footer-bottom">
        <span>&copy; <span id="year">2026</span> Cowan &amp; Rutter Property Services Limited. All rights reserved. &middot; <a href="{root}privacy-statement/">Privacy</a> &middot; <a href="{root}cookie-statement/">Cookies</a></span>
        <span>Chelsea &middot; Kensington &middot; Fulham &middot; Putney</span>
      </div>
    </div>
  </footer>"""

PAGE_TEMPLATE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>{title}</title>
  <meta name="description" content="{description}" />
  <link rel="canonical" href="{canonical}" />
  <meta property="og:title" content="{title}" />
  <meta property="og:description" content="{description}" />
  {og_image}
  <meta property="og:type" content="website" />
  <link rel="preconnect" href="https://fonts.googleapis.com" />
  <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin />
  <link href="https://fonts.googleapis.com/css2?family=Cormorant+Garamond:ital,wght@0,400;0,500;1,400;1,500&family=Jost:wght@300;400;500;600&display=swap" rel="stylesheet" />
  <link rel="stylesheet" href="../../css/styles.css" />
  <link rel="stylesheet" href="../../css/property-search.css" />
  <link rel="icon" href="/favicon.ico" sizes="any" />
  <link rel="icon" type="image/png" href="/favicon-512.png" />
  <link rel="apple-touch-icon" href="/apple-touch-icon.png" />
  <meta property="og:url" content="{canonical}" />
  <meta property="og:site_name" content="Cowan &amp; Rutter" />
  <meta property="og:locale" content="en_GB" />
  <meta name="twitter:card" content="summary_large_image" />
  <meta name="twitter:title" content="{title}" />
  <meta name="twitter:description" content="{description}" />
  {twitter_image}
  <script type="application/ld+json">{jsonld}</script>
  <script type="application/ld+json">{breadcrumbs}</script>
  <script src="/js/analytics.js" defer></script>
</head>
<body class="ps-page">
{nav}

  <section class="ps-hero" style="padding-bottom:44px">
    <div class="container">
      <span class="eyebrow">{category_label} &middot; {status_label}</span>
      <h1>{address}</h1>
      <p class="ps-hero-sub">{price_display}{sqft_line}</p>
    </div>
  </section>

  <section class="container" style="max-width:820px;margin:56px auto 60px;padding:0 20px">
    {gone_note}
    {image_block}

    <div style="display:flex;flex-wrap:wrap;gap:24px;margin:28px 0;font-size:.95rem;color:#3a4560">
      {facts_html}
    </div>

    {blurb_html}
    {accommodation_html}
    {key_terms_html}
    {location_html}

    <div style="margin-top:40px;padding-top:28px;border-top:1px solid rgba(14,31,68,.1)">
      <a href="../../contact/?property={listing_id}" class="btn btn-primary">Enquire about this property</a>
      <button type="button" id="share-property" class="btn btn-share" style="margin-left:12px">
        <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.9"
             stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">
          <circle cx="18" cy="5" r="3"></circle>
          <circle cx="6" cy="12" r="3"></circle>
          <circle cx="18" cy="19" r="3"></circle>
          <line x1="8.6" y1="10.5" x2="15.4" y2="6.5"></line>
          <line x1="8.6" y1="13.5" x2="15.4" y2="17.5"></line>
        </svg><span class="share-label">Share</span>
      </button>
      <a href="../../properties/" class="btn btn-light" style="margin-left:12px">&larr; Back to all properties</a>
    </div>
  </section>

{footer}

  <script src="../../js/main.js"></script>
  <script src="../../js/listing-gallery.js"></script>
  <script src="../../js/listing-share.js"></script>
</body>
</html>
"""


def slugify(text):
    text = re.sub(r"[^\w\s-]", "", text.lower())
    text = re.sub(r"[\s_-]+", "-", text).strip("-")
    return text or "listing"


def esc(value):
    return html.escape(str(value)) if value is not None else ""


def sized(url, width):
    """Ask the photo API for a resized copy.

    The admin app serves the raw upload by default — often 3MB per photograph —
    and supports a ?w= parameter that returns a cached, resized JPEG instead.
    """
    if not url or "?" in url:
        return url
    return f"{url}?w={width}"


def fmt_price(listing):
    if listing.get("priceDisplay"):
        return esc(listing["priceDisplay"])
    price = listing.get("price")
    unit = listing.get("priceUnit")
    if not price:
        return "Price on application"
    amount = "£{:,.0f}".format(price)
    if unit == "pa":
        return amount + " per annum"
    if unit == "pcm":
        return amount + " per calendar month"
    if unit == "sale":
        return amount
    return amount


def build_facts(listing):
    facts = []
    if listing.get("beds"):
        facts.append(f"<div><strong>{esc(listing['beds'])}</strong><br>Bedrooms</div>")
    if listing.get("baths"):
        facts.append(f"<div><strong>{esc(listing['baths'])}</strong><br>Bathrooms</div>")
    if listing.get("sqft"):
        facts.append(f"<div><strong>{esc(size_text(listing))} sq ft</strong><br>{esc(listing.get('measurement') or '')}</div>")
    if listing.get("yield"):
        facts.append(f"<div><strong>{esc(listing['yield'])}%</strong><br>Yield</div>")
    if listing.get("tenure"):
        facts.append(f"<div><strong>{esc(listing['tenure'])}</strong><br>Tenure</div>")
    if listing.get("leaseYears"):
        facts.append(f"<div><strong>{esc(listing['leaseYears'])} yrs</strong><br>Lease Remaining</div>")
    # Both arrive from the CRM already worded — the service charge as
    # "£4.50 per sq ft" or "Included", the EPC as its band. Nothing is phrased
    # here, so the website, the brochure and the CRM cannot describe the same
    # figure in three different ways.
    if listing.get("serviceCharge"):
        facts.append(f"<div><strong>{esc(listing['serviceCharge'])}</strong><br>Service Charge</div>")
    if listing.get("epc"):
        facts.append(f"<div><strong>{esc(listing['epc'])}</strong><br>EPC Rating</div>")
    return "\n      ".join(facts)


def kind_label(listing):
    """What the unit is, in words a searcher uses: Office, Retail, Industrial.

    The CRM's property type where it says something ("Office Suite", "Retail
    Unit", "Creative / Art Studio"), otherwise the use class.
    """
    t = (listing.get("type") or "").strip()
    if t and t.lower() not in ("property", "residential"):
        return t
    if listing.get("category") == "residential":
        return "Residential property"
    use = (listing.get("use") or "").strip()
    return use.capitalize() if use else "Commercial property"


DONE_STATUSES = ("let-agreed", "sold", "sold-stc", "withdrawn")


def norm_status(listing):
    return str(listing.get("listingStatus") or "available").lower().replace(" ", "-")


def is_current(listing):
    """On the market: available or under offer. Let agreed, sold and
    withdrawn are not, and their old asking price is not shown."""
    return norm_status(listing) not in DONE_STATUSES


def photo_alt(listing, address, i, total):
    """What photo i shows: its CRM caption where one has been written, else
    which photo it is. Never the same words on every photo."""
    caps = listing.get("photoCaptions") or []
    cap = (caps[i] if i < len(caps) else "") or ""
    cap = re.sub(r"\s+", " ", cap).strip()
    if cap:
        return cap
    return f"{address}: photo {i + 1} of {total}" if total > 1 else address


def is_available(status_label):
    return status_label in ("To Let", "For Sale", "Available")


def offer_phrase(listing, status_label):
    """' to let' / ' for sale' while available, otherwise ', let agreed' etc."""
    if is_available(status_label):
        return " for sale" if listing.get("status") == "sale" else " to let"
    return ", " + status_label.lower()


def trim_words(text, limit=155):
    """Cut text to the limit at a sentence end if one is close, else a word."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if len(text) <= limit:
        return text
    cut = text[:limit]
    stop = cut.rfind(". ")
    if stop >= limit * 0.6:
        return cut[:stop + 1]
    space = cut.rfind(" ")
    return (cut[:space] if space > 0 else cut).rstrip(",;:—- ") + "…"


def page_title(listing, address, status_label, duplicate=False):
    """e.g. 'Retail to let — 591-593 Kings Road, SW6 2EH | Cowan & Rutter'."""
    where = address
    pc = (listing.get("postcode") or "").strip()
    if pc and pc.replace(" ", "").lower() not in where.replace(" ", "").lower():
        where = f"{where}, {pc}"
    if duplicate and listing.get("sqft"):
        where = f"{where} ({size_text(listing)} sq ft)"
    return f"{kind_label(listing)}{offer_phrase(listing, status_label)} — {where} | Cowan & Rutter"


def sqm_text(value):
    """Square metres as the particulars print them: whole above 100."""
    try:
        v = float(value)
    except (TypeError, ValueError):
        return ""
    if v >= 100:
        return f"{round(v):,}"
    return f"{v:.1f}".rstrip("0").rstrip(".")


def build_accommodation(listing, h3_style):
    """The accommodation schedule, the same rows the particulars print.

    Sent by the CRM already worked out, in both units, with a whole building
    bringing its other units in. Nothing is added up or converted here, so the
    website and the brochure cannot give two different totals.
    """
    rows = listing.get("accommodation") or []
    if not rows:
        return ""
    cell = "padding:9px 12px 9px 0;border-bottom:1px solid rgba(14,31,68,.08);vertical-align:top"
    num = cell + ";text-align:right;white-space:nowrap"
    body = []
    for r in rows:
        label = esc(r.get("label") or "")
        if r.get("status"):
            label += f' <span style="color:#6b7590;font-size:.85em">({esc(r["status"])})</span>'
        ft = f"{sqft_text(r['sqft'])} sq ft" if r.get("sqft") else "&ndash;"
        m = f"{sqm_text(r['sqm'])} sq m" if r.get("sqm") else "&ndash;"
        body.append(f'<tr><td style="{cell}">{label}</td>'
                    f'<td style="{num}">{ft}</td><td style="{num}">{m}</td></tr>')
    total = listing.get("accommodationTotal")
    if total and len(rows) > 1:
        strong = num + ";font-weight:600;border-bottom:0"
        body.append(f'<tr><td style="{cell};font-weight:600;border-bottom:0">Total</td>'
                    f'<td style="{strong}">{sqft_text(total["sqft"])} sq ft</td>'
                    f'<td style="{strong}">{sqm_text(total["sqm"])} sq m</td></tr>')
    return (f'<div style="margin-top:20px"><h2 style="{h3_style}">Accommodation</h2>'
            f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:.95rem;color:#3a4560">'
            f'<caption style="position:absolute;left:-9999px">Floor areas, approximately</caption>'
            f'<thead><tr><th scope="col" style="text-align:left;font-weight:500;padding:0 12px 6px 0;color:#6b7590">Floor / use</th>'
            f'<th scope="col" colspan="2" style="text-align:right;font-weight:500;padding:0 12px 6px 0;color:#6b7590">Area</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table></div>'
            f'<p style="margin:8px 0 0;font-size:.8rem;color:#6b7590">All areas are approximate.</p></div>')


def size_text(listing):
    """'538 – 1,665' where the listing is a range of units, else its size."""
    lo, hi = listing.get("sizeFrom"), listing.get("sizeTo")
    if lo and hi and int(lo) != int(hi):
        return f"{sqft_text(lo)} – {sqft_text(hi)}"
    return sqft_text(listing.get("sqft"))


def sqft_text(value):
    try:
        return f"{int(float(value)):,}"
    except (TypeError, ValueError):
        return str(value)


def build_page(listing, duplicate_titles=frozenset()):
    address = listing.get("title") or listing.get("address") or "Property"
    area = listing.get("area") or ""
    category = listing.get("category") or "commercial"
    category_label = "Residential" if category == "residential" else "Commercial"
    status = listing.get("status") or "available"
    # The marketing status (Under Offer / Let Agreed / Sold / Withdrawn) takes
    # precedence over the transaction type, matching what the search cards show
    # via statusLabel() in js/listings.js. Without this a withdrawn or
    # let-agreed property still read "To Let" on its own details page.
    listing_status = str(listing.get("listingStatus") or "available").lower().replace(" ", "-")
    status_label = {
        "under-offer": "Under Offer",
        "let-agreed": "Let Agreed",
        "sold": "Sold",
        "sold-stc": "Sold STC",
        "withdrawn": "Withdrawn",
    }.get(listing_status)
    if not status_label:
        status_label = {"let": "To Let", "sale": "For Sale", "sold": "Sold",
                        "available": "Available"}.get(status, status.title())

    blurb = listing.get("blurb") or ""
    blurb_plain = re.sub(r"\s+", " ", blurb).strip()
    lead = f"{kind_label(listing)}"
    if is_available(status_label):
        lead += offer_phrase(listing, status_label)
    lead += f" at {address}"
    pc = (listing.get("postcode") or "").strip()
    if pc and pc.replace(" ", "").lower() not in address.replace(" ", "").lower():
        lead += f", {pc}"
    if not is_available(status_label):
        lead += f" ({status_label.lower()})"
    bits = []
    if listing.get("sqft"):
        bits.append(f"{size_text(listing)} sq ft")
    price_text = html.unescape(fmt_price(listing)) if is_current(listing) else ""
    if price_text and price_text != "Price on application":
        bits.append(price_text)
    lead += (": " + ", ".join(bits) + "." if bits else ".")
    description = trim_words(f"{lead} {blurb_plain}" if blurb_plain else lead)
    description = esc(description)

    slug = slugify(f"{address}-{listing['id']}")
    canonical = f"{SITE_URL}/{OUT_DIR}/{slug}/"

    # Real photographs of the property come first (uploaded in the admin app and
    # served by the API); the Unsplash placeholder is only used when a listing
    # genuinely has no photos yet.
    # Only this property's own photographs are ever shown. With none uploaded
    # the page falls back to the house "no photograph" panel — never a stock
    # image, which previously made unrelated buildings look like the listing.
    photos = [p for p in (listing.get("photos") or []) if p]
    og_image = ""
    twitter_image = ""
    image_block = ""
    hero_url = sized(photos[0], 1400) if photos else ""

    if not hero_url:
        image_block = (
            f'<img src="{SITE_URL}/img/no-photo.svg" alt="No photograph available for {esc(address)}" '
            f'style="width:100%;border-radius:8px;aspect-ratio:16/9;object-fit:cover" />'
        )

    if hero_url:
        og_image = f'<meta property="og:image" content="{esc(hero_url)}" />'
        twitter_image = f'<meta name="twitter:image" content="{esc(hero_url)}" />'

        # Every photograph uploaded against this listing, at display size. The
        # gallery script reads this list, so the page carries one copy of the
        # image data and no more.
        full_urls = [sized(p, 1400) for p in photos] or [hero_url]
        photos_json = esc(json.dumps(full_urls))

        arrows = ""
        counter = ""
        if len(full_urls) > 1:
            arrows = (
                '<button type="button" class="lg-nav lg-prev" aria-label="Previous photograph">'
                '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<polyline points="15 18 9 12 15 6"></polyline></svg></button>'
                '<button type="button" class="lg-nav lg-next" aria-label="Next photograph">'
                '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" '
                'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
                '<polyline points="9 18 15 12 9 6"></polyline></svg></button>'
            )
            counter = f'<div class="lg-count">1 / {len(full_urls)}</div>'

        alts = [photo_alt(listing, address, i, len(full_urls)) for i in range(len(full_urls))]
        image_block = (
            f'<div class="lg-frame" data-photos="{photos_json}" tabindex="0" '
            f'role="group" aria-label="Photographs of {esc(address)}">'
            # No width/height attributes: they become presentational hints that
            # beat the CSS aspect-ratio and stretch the image. aspect-ratio
            # already reserves the space, so there is no layout shift.
            f'<img class="lg-main" src="{esc(hero_url)}" alt="{esc(alts[0])}" '
            f'data-alt-base="{esc(address)}" data-alts="{esc(json.dumps(alts))}" fetchpriority="high" />'
            f'{arrows}{counter}</div>'
        )

        if len(full_urls) > 1:
            thumbs = "".join(
                f'<button type="button" class="lg-thumb" '
                f'aria-label="Show photograph {i + 1} of {len(full_urls)}">'
                f'<img src="{esc(sized(p, 500))}" alt="{esc(alts[i])}" '
                f'loading="lazy" decoding="async" /></button>'
                for i, p in enumerate(photos[:12])
            )
            image_block += (
                '<div style="display:grid;grid-template-columns:repeat(auto-fill,minmax(120px,1fr));'
                f'gap:10px;margin-top:10px">{thumbs}</div>'
            )

    price_display = fmt_price(listing) if is_current(listing) else esc(status_label)
    gone_note = ""
    if not is_current(listing):
        gone_word = {"let-agreed": "let", "sold": "sold", "sold-stc": "sold"}.get(
            norm_status(listing), "withdrawn")
        gone_note = (
            '<p style="margin:0 0 24px;padding:14px 18px;border-left:3px solid var(--brass, #e0303f);'
            'background:rgba(14,31,68,.04);line-height:1.6">'
            f'This property has been {gone_word} '
            'and is no longer available. The details below are kept for reference. '
            '<a href="../../properties/">See current properties</a> or '
            '<a href="../../contact/">tell us what you are looking for</a>.</p>'
        )
    sqft_line = f" &middot; {esc(size_text(listing))} sq ft" if listing.get("sqft") else ""

    facts_html = build_facts(listing)

    # Bold section headings (Jost 600, spaced uppercase — matches the search-panel style)
    h3_style = "font-size:.85rem;font-family:var(--sans);font-weight:600;text-transform:uppercase;letter-spacing:.14em;color:var(--ink);margin:0 0 8px"

    blurb_html = f'<div style="margin-top:20px"><h2 style="{h3_style}">Description</h2><p style="line-height:1.7;margin:0;white-space:pre-line">{esc(blurb.strip())}</p></div>' if blurb_plain else ""

    accommodation_html = build_accommodation(listing, h3_style)

    key_terms = listing.get("keyTerms") or ""
    key_terms_html = ""
    if key_terms.strip():
        items = "".join(f"<li>{esc(t.strip())}</li>" for t in re.split(r"[\r\n·]+", key_terms) if t.strip())
        key_terms_html = f'<div style="margin-top:20px"><h2 style="{h3_style}">Key Terms</h2><ul style="padding-left:20px;margin:0">{items}</ul></div>'

    location_text = listing.get("locationText") or ""
    location_html = ""
    if location_text.strip():
        location_html = f'<div style="margin-top:20px"><h2 style="{h3_style}">Location</h2><p style="line-height:1.7;margin:0;white-space:pre-line">{esc(location_text.strip())}</p></div>'

    listing_schema = {
        "@context": "https://schema.org",
        "@type": "RealEstateListing",
        "name": address,
        "description": description,
        "url": canonical,
        "address": {
            "@type": "PostalAddress",
            "streetAddress": (listing.get("address") or address).strip().rstrip(","),
            "addressLocality": "London",
            "postalCode": listing.get("postcode") or "",
            "addressCountry": "GB",
        },
        "provider": {
            "@type": "RealEstateAgent",
            "@id": f"{SITE_URL}/#organisation",
            "name": "Cowan & Rutter",
            "url": f"{SITE_URL}/",
            "telephone": "+44 20 7349 6666",
        },
    }
    if hero_url:
        listing_schema["image"] = [sized(p, 1400) for p in photos[:9]] if photos else [hero_url]
    if listing.get("added"):
        listing_schema["datePosted"] = listing["added"]
    if listing.get("lat") and listing.get("lng"):
        listing_schema["geo"] = {
            "@type": "GeoCoordinates",
            "latitude": listing["lat"],
            "longitude": listing["lng"],
        }
    if listing.get("sqft"):
        listing_schema["floorSize"] = {
            "@type": "QuantitativeValue",
            "value": listing["sqft"],
            "unitCode": "FTK",
        }
    if listing.get("beds"):
        listing_schema["numberOfBedrooms"] = listing["beds"]
    if listing.get("baths"):
        listing_schema["numberOfBathroomsTotal"] = listing["baths"]
    if listing.get("price") and is_current(listing):
        offer = {
            "@type": "Offer",
            "price": listing["price"],
            "priceCurrency": "GBP",
            "availability": ("https://schema.org/SoldOut"
                             if status == "sold" or listing_status in
                             ("sold", "sold-stc", "let-agreed", "withdrawn")
                             else "https://schema.org/InStock"),
            "url": canonical,
        }
        if listing.get("priceUnit") in ("pa", "pcm"):
            offer["@type"] = "Offer"
            offer["priceSpecification"] = {
                "@type": "UnitPriceSpecification",
                "price": listing["price"],
                "priceCurrency": "GBP",
                "unitText": "per annum" if listing["priceUnit"] == "pa" else "per calendar month",
            }
        listing_schema["offers"] = offer

    jsonld = json.dumps(listing_schema)

    breadcrumbs = json.dumps({
        "@context": "https://schema.org",
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": 1, "name": "Home", "item": f"{SITE_URL}/"},
            {"@type": "ListItem", "position": 2, "name": "Properties", "item": f"{SITE_URL}/properties/"},
            {"@type": "ListItem", "position": 3, "name": address, "item": canonical},
        ],
    })

    nav = NAV_HTML.format(root="../../")
    footer = FOOTER_HTML.format(root="../../")

    page = PAGE_TEMPLATE.format(
        title=esc(page_title(listing, address, status_label,
                             duplicate=address in duplicate_titles)),
        description=description,
        canonical=canonical,
        og_image=og_image,
        twitter_image=twitter_image,
        jsonld=jsonld,
        breadcrumbs=breadcrumbs,
        nav=nav,
        category_label=category_label,
        status_label=status_label,
        gone_note=gone_note,
        address=esc(address),
        price_display=price_display,
        sqft_line=sqft_line,
        image_block=image_block,
        facts_html=facts_html,
        blurb_html=blurb_html,
        accommodation_html=accommodation_html,
        key_terms_html=key_terms_html,
        location_html=location_html,
        listing_id=esc(listing["id"]),
        footer=footer,
    )
    return slug, page


STATIC_SITEMAP_URLS = [
    ("", "1.0"),
    ("properties/", "0.9"),
    ("services/", "0.8"),
    ("commercial-property/", "0.8"),
    ("team/", "0.7"),
    ("contact/", "0.7"),
    ("privacy-statement/", "0.3"),
    ("cookie-statement/", "0.3"),
]


def write_forward(directory, new_slug):
    """A page at an old listing address that sends people and search engines on."""
    url = f"{SITE_URL}/{OUT_DIR}/{new_slug}/"
    with open(os.path.join(directory, "index.html"), "w") as f:
        f.write(
            "<!DOCTYPE html>\n<html lang=\"en\">\n<head>\n  <meta charset=\"UTF-8\" />\n"
            f"  <meta http-equiv=\"refresh\" content=\"0; url={url}\" />\n"
            f"  <link rel=\"canonical\" href=\"{url}\" />\n"
            "  <meta name=\"robots\" content=\"noindex, follow\" />\n"
            "  <title>This property has moved</title>\n</head>\n<body>\n"
            f"  <p>This property is now at <a href=\"{url}\">{url}</a>.</p>\n</body>\n</html>\n"
        )


CARDS_START = "<!-- LISTING-CARDS:START -->"
CARDS_END = "<!-- LISTING-CARDS:END -->"
PROPERTIES_PAGE = os.path.join("properties", "index.html")
STATUS_RANK = {"under-offer": 3, "sold": 4, "sold-stc": 4, "let-agreed": 5, "withdrawn": 6}


def write_cards(listings):
    """Write the commercial property cards into the search page itself.

    The page's script replaces them with the live list as soon as it loads, so
    visitors see exactly what they saw before; search engines get a real link
    to every property page without having to run the script. Same order as
    the page's default sort: featured, then for sale, to let, under offer…,
    newest first within each.
    """
    if not os.path.exists(PROPERTIES_PAGE):
        return
    with open(PROPERTIES_PAGE) as f:
        src = f.read()
    if CARDS_START not in src or CARDS_END not in src:
        print("Skipped property cards: markers missing")
        return

    def rank(l):
        if l.get("featured"):
            return 0
        s = str(l.get("listingStatus") or "available").lower().replace(" ", "-")
        return STATUS_RANK.get(s, 1 if l.get("status") == "sale" else 2)

    live = [l for l in listings if l.get("id") and is_current(l)
            and l.get("category", "commercial") != "residential"]
    live.sort(key=lambda l: str(l.get("added") or ""), reverse=True)
    live.sort(key=rank)
    cards = []
    for l in live:
        address = l.get("title") or l.get("address") or "Property"
        href = f"/{OUT_DIR}/{slugify(address + '-' + l['id'])}/"
        photos = l.get("photos") or []
        img = esc(sized(photos[0], 760)) if photos else "/img/no-photo.svg"
        s = str(l.get("listingStatus") or "available").lower().replace(" ", "-")
        label = {"under-offer": "Under Offer", "let-agreed": "Let Agreed", "sold": "Sold",
                 "sold-stc": "Sold STC", "withdrawn": "Withdrawn"}.get(
            s, "For Sale" if l.get("status") == "sale" else "To Let")
        mod = " ps-badge--uo" if s == "under-offer" else (" ps-badge--sold" if label in ("Let Agreed", "Sold", "Sold STC", "Withdrawn") else "")
        addr = (l.get("address") or "").strip()
        pc = l.get("postcode") or ""
        addr_line = esc(addr) + (", " + esc(pc) if pc else "") if addr and addr != address else esc(pc)
        meta = esc((l.get("use") or "").capitalize())
        if l.get("sqft"):
            meta += f" · {size_text(l)} sq ft"
        cards.append(
            f'<article class="ps-card" data-static="1"><div class="ps-card-media">'
            f'<img src="{img}" alt="{esc(address)}" loading="lazy" decoding="async">'
            f'<div class="ps-badges"><span class="ps-badge{mod}">{label}</span></div></div>'
            f'<div class="ps-card-body"><div class="ps-price">{fmt_price(l)}</div>'
            f'<div class="ps-title"><a class="ps-card-link" href="{href}">{esc(address)}</a></div>'
            f'<div class="ps-addr">{addr_line}</div><div class="ps-rule"></div>'
            f'<div class="ps-meta">{meta}</div></div></article>'
        )
    block = "\n" + "\n".join(cards) + "\n"
    new_src = re.sub(re.escape(CARDS_START) + r".*?" + re.escape(CARDS_END),
                     lambda m: CARDS_START + block + CARDS_END, src, flags=re.S)
    # The count the page shows before its script runs: what is listed above,
    # never a bare "0".
    new_src = re.sub(r'(<strong id="ps-count">)[^<]*(</strong> <span id="ps-count-label">)[^<]*(</span>)',
                     lambda m: f"{m.group(1)}{len(cards)}{m.group(2)}"
                               f"{'property' if len(cards) == 1 else 'properties'}{m.group(3)}",
                     new_src)
    if new_src != src:
        with open(PROPERTIES_PAGE, "w") as f:
            f.write(new_src)
        print(f"Updated property cards ({len(cards)})")


AVAIL_START = "<!-- AVAILABILITY:START -->"
AVAIL_END = "<!-- AVAILABILITY:END -->"
COMMERCIAL_PAGE = os.path.join("commercial-property", "index.html")


def space_group(listing):
    """Offices / Retail and showrooms / Industrial and studios, from the CRM
    type first (it is the more specific), then the use class."""
    t = (listing.get("type") or "").lower()
    use = (listing.get("use") or "").lower()
    if "industrial" in t or "warehouse" in t or "mixed" in t:
        return "Industrial, warehouse and mixed use"
    if "retail" in t or "shop" in t:
        return "Retail and showrooms"
    if "office" in t or "studio" in t:
        return "Offices and studios"
    return {"retail": "Retail and showrooms", "industrial": "Industrial, warehouse and mixed use"}.get(
        use, "Offices and studios")


def write_availability(listings):
    """The commercial page's list of what is on the market today, by type."""
    if not os.path.exists(COMMERCIAL_PAGE):
        return
    with open(COMMERCIAL_PAGE) as f:
        src = f.read()
    if AVAIL_START not in src or AVAIL_END not in src:
        return
    live = [l for l in listings if l.get("id") and is_current(l)
            and l.get("category", "commercial") != "residential"]
    order = ["Offices and studios", "Retail and showrooms", "Industrial, warehouse and mixed use"]
    groups = {g: [] for g in order}
    for l in live:
        groups[space_group(l)].append(l)
    parts = []
    for g in order:
        items = sorted(groups[g], key=lambda l: (l.get("title") or "").lower())
        if not items:
            continue
        lis = []
        for l in items:
            address = l.get("title") or l.get("address") or "Property"
            href = f"/{OUT_DIR}/{slugify(address + '-' + l['id'])}/"
            bits = []
            if l.get("sqft"):
                bits.append(f"{size_text(l)} sq ft")
            price = fmt_price(l)
            if price:
                bits.append(price)
            if norm_status(l) == "under-offer":
                bits.append("under offer")
            if l.get("status") == "sale":
                bits.append("for sale")
            lis.append(f'<li><a href="{href}">{esc(address)}</a>'
                       + (f" &mdash; {' · '.join(bits)}" if bits else "") + "</li>")
        parts.append(f'<h3 style="margin:28px 0 10px">{esc(g)}</h3>\n<ul class="feature-list">\n'
                     + "\n".join(lis) + "\n</ul>")
    if not parts:
        parts.append('<p>Nothing is on the market at the moment. <a href="/contact/">Tell us what you are '
                     'looking for</a> and we will let you know when something suitable comes in.</p>')
    block = "\n" + "\n".join(parts) + "\n"
    new_src = re.sub(re.escape(AVAIL_START) + r".*?" + re.escape(AVAIL_END),
                     lambda m: AVAIL_START + block + AVAIL_END, src, flags=re.S)
    if new_src != src:
        with open(COMMERCIAL_PAGE, "w") as f:
            f.write(new_src)
        print(f"Updated commercial availability ({len(live)})")


def write_sitemap(entries):
    """entries: list of {path, lastmod} for each listing page."""
    today = datetime.date.today().isoformat()
    urls = []
    for path, priority in STATIC_SITEMAP_URLS:
        urls.append(
            f"  <url>\n    <loc>{SITE_URL}/{path}</loc>\n"
            f"    <lastmod>{today}</lastmod>\n    <priority>{priority}</priority>\n  </url>"
        )
    for entry in entries:
        lastmod = entry.get("lastmod") or today
        urls.append(
            f"  <url>\n    <loc>{SITE_URL}{entry['path']}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n    <priority>0.6</priority>\n  </url>"
        )
    xml = '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + "\n".join(urls) + "\n</urlset>\n"
    with open("sitemap.xml", "w") as f:
        f.write(xml)


def index_meta(listing):
    """Short suffix shown after each link in the index — area, size, price."""
    bits = []
    if listing.get("area"):
        bits.append(str(listing["area"]))
    if listing.get("sqft"):
        bits.append(f"{listing['sqft']:,} sq ft" if isinstance(listing["sqft"], (int, float)) else f"{listing['sqft']} sq ft")
    price = fmt_price(listing)
    if price and price != "Price on application":
        bits.append(html.unescape(price))
    return " · ".join(bits)


def main():
    # Optional local file argument: `python3 scripts/generate_listing_pages.py api.json`
    # Useful for testing on a machine whose Python cannot verify the API's TLS
    # certificate; CI always runs without an argument and reads the live API.
    if len(sys.argv) > 1:
        with open(sys.argv[1]) as f:
            listings = json.load(f)
    else:
        with urllib.request.urlopen(API_URL, timeout=30) as resp:
            listings = json.loads(resp.read())

    current_slugs = set()
    written = []
    entries = []
    names = [(l.get("title") or l.get("address") or "Property") for l in listings if l.get("id")]
    duplicate_titles = frozenset(n for n in names if names.count(n) > 1)
    for listing in listings:
        if not listing.get("id"):
            continue
        slug, page = build_page(listing, duplicate_titles)
        current_slugs.add(slug)
        out_path = os.path.join(OUT_DIR, slug, "index.html")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "w") as f:
            f.write(page)
        path = f"/{OUT_DIR}/{slug}/"
        written.append(path)
        entries.append({
            "path": path,
            "title": listing.get("title") or listing.get("address") or "Property",
            "category": "residential" if listing.get("category") == "residential" else "commercial",
            "meta": index_meta(listing),
            "lastmod": listing.get("added") or None,
        })

    # Stale listing directories. A listing still live under a new address
    # (its name was corrected in the CRM, so its slug changed) keeps a page at
    # the old address that forwards to the new one; anything else is removed.
    by_id = {}
    for slug in current_slugs:
        m = re.search(r"(cr-lst-\d+)$", slug)
        if m:
            by_id[m.group(1)] = slug
    if os.path.isdir(OUT_DIR):
        for entry in os.listdir(OUT_DIR):
            entry_path = os.path.join(OUT_DIR, entry)
            if not os.path.isdir(entry_path) or entry in current_slugs:
                continue
            m = re.search(r"(cr-lst-\d+)$", entry)
            if m and m.group(1) in by_id:
                write_forward(entry_path, by_id[m.group(1)])
                print(f"Forwarding {entry} -> {by_id[m.group(1)]}")
                continue
            import shutil
            shutil.rmtree(entry_path)
            print(f"Removed stale listing page: {entry}")

    print(f"Generated {len(written)} listing pages.")

    with open(os.path.join(OUT_DIR, "_index.json"), "w") as f:
        json.dump(written, f)

    write_sitemap(entries)
    print("Updated sitemap.xml")

    write_cards(listings)
    write_availability(listings)



if __name__ == "__main__":
    main()
