/* Cowan & Rutter — property listings + filter/sort helpers.
   Exposes window.CR_LISTINGS and window.CR.
   Listings come from the CRM (see the fetch near the end); none are kept here. */
(function () {

  function img(p, w, h) {
    if (!p) p = 'photo-1497366216548-37526070297c';
    // A full URL (e.g. a photo uploaded in the database) is used as-is —
    // except our own DB photo endpoint, which can return a resized thumbnail.
    // Ask it for one sized to how the image is actually displayed instead of
    // downloading the full-resolution original into a small card.
    if (/^https?:\/\//.test(p)) {
      if (w && /\/listing-photos\/\d+\/image/.test(p)) {
        return p + (p.indexOf('?') === -1 ? '?' : '&') + 'w=' + Math.round(w);
      }
      return p;
    }
    // A real local property photo — serve from the site root regardless of
    // which page (e.g. /properties/) included this script.
    if (/^img\//.test(p)) return '/' + p;
    return 'https://images.unsplash.com/' + p + '?auto=format&fit=crop&w=' + (w || 900) + '&h=' + (h || 640) + '&q=80';
  }
  /* ---- helpers ---- */
  function cap(s) { return s ? s.charAt(0).toUpperCase() + s.slice(1) : s; }
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function formatPrice(l) {
    // A property that has been let or sold shows that, not its old asking price.
    if (!isCurrent(l)) return statusLabel(l);
    if (l.priceDisplay) return l.priceDisplay;
    if (!l.price) return 'Price on application';
    if (l.priceUnit === 'poa') return 'Price on application';
    var n = '£' + Number(l.price).toLocaleString('en-GB');
    if (l.priceUnit === 'pcm') return n + ' pcm';
    if (l.priceUnit === 'pa')  return n + ' per annum';
    return n;
  }

  // Normalise listingStatus — the two admin forms send it differently
  // ("let-agreed" vs "Let Agreed"), so lowercase and hyphenate before matching.
  function normStatus(l) {
    return String(l.listingStatus || 'available').toLowerCase().replace(/\s+/g, '-');
  }

  function statusLabel(l) {
    switch (normStatus(l)) {
      case 'under-offer': return 'Under Offer';
      case 'let-agreed':  return 'Let Agreed';
      case 'sold':        return 'Sold';
      case 'sold-stc':    return 'Sold STC';
      case 'withdrawn':   return 'Withdrawn';
      default:            return l.status === 'sale' ? 'For Sale' : 'To Let';
    }
  }

  // '538 – 1,665' for a listing made up of a range of units, else its size.
  function sizeText(l) {
    var lo = Number(l.sizeFrom), hi = Number(l.sizeTo);
    if (lo && hi && lo !== hi) return lo.toLocaleString('en-GB') + ' – ' + hi.toLocaleString('en-GB');
    return Number(l.sqft).toLocaleString('en-GB');
  }

  function isCurrent(l) {
    var s = normStatus(l);
    return !(s === 'let-agreed' || s === 'sold' || s === 'sold-stc' || s === 'withdrawn');
  }

  function statusBadge(l) {
    var s = normStatus(l), mod = '';
    if (s === 'under-offer') mod = ' ps-badge--uo';
    else if (s === 'let-agreed' || s === 'sold' || s === 'sold-stc' || s === 'withdrawn') mod = ' ps-badge--sold';
    return '<span class="ps-badge' + mod + '">' + statusLabel(l) + '</span>';
  }

  function metaText(l) {
    if (l.category === 'commercial') return esc(cap(l.use)) + ' · ' + sizeText(l) + ' sq ft';
    return esc(l.beds) + ' bed · ' + esc(l.baths) + ' bath · ' + Number(l.sqft).toLocaleString('en-GB') + ' sq ft';
  }

  // Only ever show photographs actually uploaded against this listing. A
  // listing with no photographs gets the house "no photograph" panel — never a
  // stock image, which used to make one property look like another.
  var NO_PHOTO = '/img/no-photo.svg';

  function gallery(l) {
    if (l.photos && l.photos.length) return l.photos.map(function (u) { return img(u, 1100, 760); });
    return [NO_PHOTO];
  }
  // Cover image for cards: first uploaded photo, else the no-photograph panel.
  function cover(l, w, h) {
    if (l.photos && l.photos.length) return img(l.photos[0], w, h);
    return NO_PHOTO;
  }
  function annual(l) { return l.priceUnit === 'pcm' ? l.price * 12 : l.price; }

  function filter(list, f) {
    return list.filter(function (l) {
      if (f.category && f.category !== 'all' && l.category !== f.category) return false;
      // Withdrawn properties are never shown.
      if (normStatus(l) === 'withdrawn') return false;
      if (f.status === 'done') { if (isCurrent(l)) return false; }
      else if (f.status && f.status !== 'all') {
        if (!isCurrent(l)) return false;
        if ((f.status === 'let' || f.status === 'sale') && l.status !== f.status) return false;
      }
      if (f.category === 'commercial') {
        if (f.use && f.use !== 'all' && l.use !== f.use) return false;
        if (f.size && f.size !== 'all') {
          var s = l.sqft;
          if (f.size === '0-1000'    && !(s < 1000))                return false;
          if (f.size === '1000-5000' && !(s >= 1000 && s <= 5000))  return false;
          if (f.size === '5000+'     && !(s > 5000))                 return false;
        }
      } else {
        if (f.type && f.type !== 'all' && l.type !== f.type) return false;
        if (f.beds && f.beds !== 'all' && !(Number(l.beds) >= Number(f.beds))) return false;
        if (f.price && f.price !== 'all') {
          var p = l.price, pu = l.priceUnit;
          if (f.price === 's-0-1m'   && !(pu === 'sale' && p <= 1000000))              return false;
          if (f.price === 's-1-2.5m' && !(pu === 'sale' && p > 1000000 && p <= 2500000)) return false;
          if (f.price === 's-2.5-5m' && !(pu === 'sale' && p > 2500000 && p <= 5000000)) return false;
          if (f.price === 's-5m'     && !(pu === 'sale' && p > 5000000))               return false;
          if (f.price === 'l-0-3k'   && !(pu === 'pcm'  && p <= 3000))                return false;
          if (f.price === 'l-3-5k'   && !(pu === 'pcm'  && p > 3000 && p <= 5000))    return false;
          if (f.price === 'l-5k'     && !(pu === 'pcm'  && p > 5000))                 return false;
        }
      }
      return true;
    });
  }

  function sort(list, key) {
    var a = list.slice();
    if (key === 'price-asc')  a.sort(function (x, y) { return annual(x) - annual(y); });
    else if (key === 'price-desc') a.sort(function (x, y) { return annual(y) - annual(x); });
    else if (key === 'newest') a.sort(function (x, y) { return new Date(y.added) - new Date(x.added); });
    else if (key === 'size')   a.sort(function (x, y) { return y.sqft - x.sqft; });
    else a.sort(function (x, y) { return rank(x) - rank(y) || new Date(y.added) - new Date(x.added); });
    return a;
  }

  // Default order of the results: featured properties first, then what is
  // openly available, then everything that is under way or finished. Within
  // each band the existing order applies — newest first.
  function rank(l) {
    if (l.featured) return 0;                       // featured beats its own status
    switch (normStatus(l)) {
      case 'under-offer': return 3;
      case 'sold':
      case 'sold-stc':    return 4;
      case 'let-agreed':  return 5;
      case 'withdrawn':   return 6;
      default:            return l.status === 'sale' ? 1 : 2;   // For Sale, then To Let
    }
  }

  window.CR_LISTINGS = [];

  /* ── Listings: the CRM, else the website's own copy ────────────────────────
     Every property marked "Show on website" in the CRM comes from its API.
     If the CRM cannot be reached, the page uses /listings/_live.json: the
     same data, saved by the listing generator every 30 minutes. There is no
     hard-coded list: one went out of date and showed let properties as
     available.
     CR_LIVE_STATUS is 'pending' until one of them answers, then 'live',
     'snapshot', or 'fallback' (neither answered: nothing to show). */
  var CR_API_URL = 'https://web-production-3d01.up.railway.app/api/listings';
  var CR_SNAPSHOT_URL = '/listings/_live.json';

  // The listings arrive from the CRM and are written into the page as HTML,
  // so anything that is not plain text is checked here, once, before any page
  // uses it: ids, the sale/let and category switches, numbers and links. A
  // link must point at the CRM itself, so nothing in a listing can send a
  // visitor or load a script from anywhere else.
  var CRM_FILE = /^https:\/\/web-production-3d01\.up\.railway\.app\/[A-Za-z0-9\/_.\-]*(\?[A-Za-z0-9=&_.\-]*)?$/;
  function crmUrl(u) { return (typeof u === 'string' && CRM_FILE.test(u)) ? u : null; }
  function num(v) { var n = Number(v); return isFinite(n) ? n : null; }
  function cleanListing(l) {
    if (!l || typeof l !== 'object' || !/^cr-lst-\d+$/.test(String(l.id))) return null;
    l.id = String(l.id);
    l.status = l.status === 'sale' ? 'sale' : 'let';
    l.category = l.category === 'residential' ? 'residential' : 'commercial';
    l.photos = (Array.isArray(l.photos) ? l.photos : []).map(crmUrl).filter(Boolean);
    l.brochureUrl = crmUrl(l.brochureUrl);
    l.floorPlanUrl = crmUrl(l.floorPlanUrl);
    ['price', 'sqft', 'sizeFrom', 'sizeTo', 'beds', 'baths', 'pricePerSqft', 'yield',
     'leaseYears', 'lat', 'lng'].forEach(function (k) {
      if (l[k] !== undefined && l[k] !== null && l[k] !== '') l[k] = num(l[k]);
    });
    return l;
  }
  window.CR_LIVE_STATUS = 'pending';
  function settleListings(status, list) {
    if (list) window.CR_LISTINGS = list;
    window.CR_LIVE_STATUS = status;
    document.dispatchEvent(new CustomEvent('cr:listings-updated'));
  }
  function getList(url) {
    return fetch(url).then(function (r) {
      if (!r.ok) throw new Error(url + ' ' + r.status);
      return r.json();
    }).then(function (list) {
      // The same checks whichever source answered: the snapshot is the
      // CRM's data too, and is written into the page the same way.
      list = (Array.isArray(list) ? list : []).map(cleanListing).filter(Boolean);
      if (!list.length) throw new Error(url + ' empty');
      return list;
    });
  }
  if (typeof fetch !== 'undefined') {
    getList(CR_API_URL)
      .then(function (list) { settleListings('live', list); })
      .catch(function () {
        return getList(CR_SNAPSHOT_URL)
          .then(function (list) { settleListings('snapshot', list); })
          .catch(function () { settleListings('fallback'); });
      });
  } else {
    window.CR_LIVE_STATUS = 'fallback';
  }

  window.CR = {
    img: img, cap: cap, formatPrice: formatPrice,
    statusLabel: statusLabel, statusBadge: statusBadge,
    metaText: metaText, gallery: gallery, cover: cover, annual: annual, isCurrent: isCurrent, sizeText: sizeText,
    filter: filter, sort: sort,
    typeOptions: [
      { value:'all', label:'Any type' }, { value:'Detached', label:'Detached' },
      { value:'Semi-Detached', label:'Semi-Detached' }, { value:'Terraced', label:'Terraced' },
      { value:'Apartment', label:'Apartment' }
    ],
    bedOptions: [
      { value:'all', label:'Any beds' }, { value:'1', label:'1+ beds' },
      { value:'2', label:'2+ beds' }, { value:'3', label:'3+ beds' },
      { value:'4', label:'4+ beds' }, { value:'5', label:'5+ beds' }
    ],
    useOptions: [
      { value:'all', label:'Any use' }, { value:'retail', label:'Retail' },
      { value:'office', label:'Office' }, { value:'industrial', label:'Industrial' }
    ],
    // Current means on the market (available or under offer). Let agreed and
    // sold properties are shown only when asked for, as recent deals.
    statusOptions: [
      { value:'current', label:'Available & under offer' }, { value:'let', label:'To let' },
      { value:'sale', label:'For sale' }, { value:'done', label:'Recently let or sold' }
    ],
    priceSaleOptions: [
      { value:'all', label:'Any price' }, { value:'s-0-1m', label:'Up to £1m' },
      { value:'s-1-2.5m', label:'£1m – £2.5m' },
      { value:'s-2.5-5m', label:'£2.5m – £5m' },
      { value:'s-5m', label:'£5m +' }
    ],
    priceLetOptions: [
      { value:'all', label:'Any rent' }, { value:'l-0-3k', label:'Up to £3,000 pcm' },
      { value:'l-3-5k', label:'£3,000 – £5,000 pcm' },
      { value:'l-5k', label:'£5,000 pcm +' }
    ],
    sizeOptions: [
      { value:'all', label:'Any size' }, { value:'0-1000', label:'Up to 1,000 sq ft' },
      { value:'1000-5000', label:'1,000 – 5,000 sq ft' }, { value:'5000+', label:'5,000 sq ft +' }
    ],
    sortOptions: [
      { value:'featured', label:'Featured first' }, { value:'price-asc', label:'Price: low to high' },
      { value:'price-desc', label:'Price: high to low' }, { value:'newest', label:'Newest' },
      { value:'size', label:'Largest' }
    ]
  };
})();
