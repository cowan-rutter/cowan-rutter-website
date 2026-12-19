# Cowan & Rutter website

The public website of Cowan & Rutter Property Services Ltd, served at
[cowanandrutter.com](https://cowanandrutter.com).

It is a plain static site (HTML, CSS and JavaScript, no build step), hosted on
GitHub Pages from the `main` branch of this repository. The `CNAME` file points
Pages at the domain.

Property listings and enquiries are not kept here. They live in the company CRM
(repository `cowan-rutter/cr-property-db`, hosted on Railway), and the site talks
to it only through the CRM's public endpoints.

## Pages

Each page is a folder with an `index.html`, so URLs read `/services/`,
`/contact/` and so on.

| Path | Page |
| --- | --- |
| `index.html` | Home |
| `services/` | Services |
| `properties/` | Property search: every live listing, with filters, a map and a quick-view panel with the "Arrange a Viewing" form |
| `listings/<slug>/` | One full page per listing (generated, see below) |
| `offices-to-let/…`, `shops-to-let/…`, `industrial-units/…` | Area and property-type landing pages, e.g. "Offices to let in Fulham" (generated, see below) |
| `team/`, `about/`, `clients/`, `testimonials/` | About the firm |
| `contact/` | Contact details and the enquiry form |
| `privacy-statement/`, `cookie-statement/` | Legal pages |
| `404.html` | Not-found page |

`contact.html`, `services.html`, `team.html` and `properties.html` in the root
only redirect old links to the folder versions above.

Shared files:

- `css/styles.css`: site-wide styles. `css/property-search.css` and
  `css/leaflet.css` are for the property search page and its map.
- `js/main.js`: navigation, footer and the contact form.
- `js/listings.js`: loads the live listings from the CRM for the search page,
  with a built-in list as a fallback if the CRM cannot be reached.
- `js/property-search.js`: the search page itself, including the viewing form.
- `js/listing-gallery.js`, `js/listing-share.js`: photo gallery and share button
  on the full listing pages.
- `js/analytics.js`: analytics loader. It does nothing until IDs are added to it.
- `img/`: photographs and logo.

## Link to the CRM

The site uses three CRM endpoints, all on
`https://web-production-3d01.up.railway.app`:

| Endpoint | Used by |
| --- | --- |
| `GET /api/listings` | The property search page (live, in the visitor's browser) and the listing page generator (every 30 minutes). |
| `GET /listing-photos/<id>/image?w=<width>` | Listing photos, resized to the size they are shown at. |
| `POST /api/enquiry` | The contact form and the viewing form. |

The CRM only accepts browser requests to its `/api/` addresses from
`https://cowanandrutter.com` and `https://www.cowanandrutter.com`. A copy of the
site served from any other address (a preview, or a local copy) shows the
fallback listings and cannot send enquiries to the CRM.

### Enquiries

Both forms send every enquiry to the CRM **first**, and then send an email copy
through EmailJS. The CRM copy does not depend on EmailJS, so an enquiry still
reaches the CRM when an ad blocker stops the EmailJS script.

Each form includes a hidden "honeypot" field, `company_website`. People never
see it; bots tend to fill it in. When it is filled, the CRM silently drops the
enquiry and the form sends no EmailJS copy either, but still shows the usual
thank-you, so the bot sees nothing different.

Both forms also require a believable name, email address and phone number, and
show a message under any box that needs fixing. A name needs at least two
letters and no digits; an email needs a real-looking domain such as
`company.co.uk`; a phone number may be UK (10–11 digits starting 0, or +44) or
international (10–15 digits). The checks are in `js/main.js` (`CR_ENQUIRY`),
and the CRM applies the same rules again (`enquiry_checks.py`), so anything
posted without the form is refused too. Keep the two in step.

When an enquiry is about a particular listing, the form sends the listing id
(`cr-lst-<n>`) as `ref`, so the CRM files the enquiry against that exact unit
rather than guessing from the address. The full listing pages link to
`/contact/?property=cr-lst-<n>` for this.

## Listing workflow

1. In the CRM, a listing appears on the website when its project's website
   listing has **Show on website** switched on. Switching it off removes it.
2. The property search page reads the CRM live, so changes show there
   straight away.
3. Every 30 minutes the GitHub Action `.github/workflows/generate-listings.yml`
   runs `scripts/generate_listing_pages.py`. It reads `/api/listings` and
   writes:
   - `listings/<slug>/index.html` for each live listing (plus
     `listings/_index.json`),
   - the area landing pages (`scripts/area_pages.py`): what is available now
     in each area and property type, and what Cowan & Rutter has recently let
     or sold there. A listing's area comes from its postcode district (SW6 is
     Fulham, SW10 and SW3 are Chelsea), or from "King's Road" in its address.
     The pages' wording is written by hand in `PAGES` in that file. A page with
     nothing to show is marked `noindex` until it has something,
   - `sitemap.xml`.

   Before generating, it runs `scripts/test_area_pages.py`. If that fails,
   nothing is published.

   It commits any changes to `main` as "Auto-update listing pages and sitemap".
   It can also be run by hand from the repository's Actions tab ("Run
   workflow").

**Do not edit these generated files by hand.** The next run overwrites them.
Change the listing in the CRM, or change the generator script, instead.

## Deployment

GitHub Pages publishes whatever is on `main`, usually within a few minutes of a
push. Changes go through a pull request and are published by merging it.

Browsers cache scripts. When `js/property-search.js` changes, raise the
`?v=` number on its `<script>` tag in `properties/index.html` so visitors get
the new version.

## Viewing locally

```sh
python3 -m http.server 8000
```

Then open http://localhost:8000. Because of the CRM's address restriction above,
a local copy shows the fallback listings and its forms do not reach the CRM.
