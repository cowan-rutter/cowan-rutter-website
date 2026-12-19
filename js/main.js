/* Cowan & Rutter — interactions */
(function () {
  "use strict";

  /* ---- Sticky header state ---- */
  var header = document.querySelector(".site-header");
  function onScroll() {
    if (!header) return;
    if (window.scrollY > 40) header.classList.add("scrolled");
    else header.classList.remove("scrolled");
  }
  window.addEventListener("scroll", onScroll, { passive: true });
  onScroll();

  /* ---- Mobile nav ---- */
  var toggle = document.querySelector(".nav-toggle");
  var links = document.querySelector(".nav-links");
  if (toggle && links) {
    toggle.addEventListener("click", function () {
      links.classList.toggle("open");
      document.body.classList.toggle("nav-open");
    });
    links.querySelectorAll("a").forEach(function (a) {
      a.addEventListener("click", function () {
        links.classList.remove("open");
        document.body.classList.remove("nav-open");
      });
    });
  }

  /* ---- Scroll reveal ---- */
  var reveals = document.querySelectorAll(".reveal");
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (e.isIntersecting) {
          e.target.classList.add("in");
          io.unobserve(e.target);
        }
      });
    }, { threshold: 0.15 });
    reveals.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add("in"); });
  }

  /* ---- Subtle parallax on hero media ---- */
  var heroMedia = document.querySelector(".hero-media");
  if (heroMedia && window.matchMedia("(min-width: 720px)").matches) {
    window.addEventListener("scroll", function () {
      var y = window.scrollY;
      if (y < window.innerHeight) {
        heroMedia.style.transform = "translateY(" + y * 0.18 + "px)";
      }
    }, { passive: true });
  }

  /* ---- EmailJS config ---- */
  var EJS_SERVICE  = 'service_j0aq6ii';
  var EJS_TEMPLATE = 'template_868qre6';
  var EJS_KEY      = '7Bnpu7fCbIU5NHxMk';
  if (typeof emailjs !== 'undefined') { emailjs.init({ publicKey: EJS_KEY }); }

  /* ---- Pre-fill property from URL param (e.g. ?property=Plato+Place) ---- */
  var propPrefill = document.getElementById('property-prefill');
  if (propPrefill) {
    var urlProp = new URLSearchParams(window.location.search).get('property');
    if (urlProp) propPrefill.value = decodeURIComponent(urlProp);
  }

  /* ---- A listing page links here as ?property=cr-lst-<n> ----
     That id means nothing in an email, so the listing is looked up: the email
     then names the property and gives its CRM reference (e.g. CR-L012). If
     the lookup has not finished, the id is still sent. */
  var listingInfo = null;
  (function () {
    var raw = (new URLSearchParams(window.location.search).get('property') || '').trim();
    if (!/^cr-lst-\d+$/i.test(raw) || typeof fetch === 'undefined') return;
    fetch('https://web-production-3d01.up.railway.app/api/listings')
      .then(function (r) { return r.ok ? r.json() : []; })
      .then(function (list) {
        for (var i = 0; i < list.length; i++) {
          var l = list[i];
          if ((l.id || '').toLowerCase() !== raw.toLowerCase()) continue;
          listingInfo = {
            title: l.title || '',
            text: (l.title || '') + (l.postcode ? ', ' + l.postcode : ''),
            ref: l.ref || ''
          };
          if (propPrefill) propPrefill.value = listingInfo.text;
          return;
        }
      })
      .catch(function () {});
  })();

  /* ---- Enquiry checks: a real name, email address and phone number ----
     Used by the contact form here and the viewing form in property-search.js.
     The CRM runs the same rules again (enquiry_checks.py in cr-property-db),
     because anything can post to it without the form: keep the two in step. */
  var ENQUIRY_MESSAGES = {
    from_name:  'Please enter your full name.',
    from_email: 'Please enter a valid email address, e.g. name@company.co.uk.',
    phone:      'Please enter a valid phone number, e.g. 07700 900123 or +44 20 7349 6666.'
  };
  var EMAIL_RE = /^[A-Za-z0-9._%+'-]+@(?:[A-Za-z0-9](?:[A-Za-z0-9-]*[A-Za-z0-9])?\.)+[A-Za-z]{2,}$/;

  function nameOk(v) {
    v = (v || '').trim();
    return v.length <= 100 && (v.match(/\p{L}/gu) || []).length >= 2 && !/\d/.test(v);
  }
  function emailOk(v) {
    v = (v || '').trim();
    return v.length <= 254 && v.indexOf('..') === -1 && EMAIL_RE.test(v);
  }
  // UK or international, written however people write them. A UK number
  // starting 0 has 10 or 11 digits, +44 has 12, anything else 10 to 15.
  function phoneOk(v) {
    v = (v || '').trim();
    if (!v || !/^\+?[\d\s().-]+$/.test(v)) return false;
    var digits = v.replace('(0)', '').replace(/\D/g, '');
    if (new Set(digits).size < 3) return false;
    if (v.charAt(0) === '+') return digits.indexOf('44') === 0 ? digits.length === 12 : digits.length >= 10 && digits.length <= 15;
    if (digits.charAt(0) === '0') return digits.length === 10 || digits.length === 11;
    return digits.length >= 10 && digits.length <= 15;
  }

  window.CR_ENQUIRY = {
    problems: function (data) {
      var p = {};
      if (!nameOk(data.from_name))   p.from_name  = ENQUIRY_MESSAGES.from_name;
      if (!emailOk(data.from_email)) p.from_email = ENQUIRY_MESSAGES.from_email;
      if (!phoneOk(data.phone))      p.phone      = ENQUIRY_MESSAGES.phone;
      return p;
    },
    // Puts each message under its box, focuses the first, and returns true
    // when there is nothing to fix. A message clears as the box is edited.
    check: function (formEl, data) {
      var p = this.problems(data), first = null;
      Object.keys(ENQUIRY_MESSAGES).forEach(function (name) {
        var box = formEl.querySelector('[name="' + name + '"]');
        if (!box) return;
        var id = (box.id || formEl.id + '-' + name) + '-error';
        var old = document.getElementById(id);
        if (old) old.remove();
        box.removeAttribute('aria-invalid');
        box.removeAttribute('aria-describedby');
        if (!p[name]) return;
        var msg = document.createElement('p');
        msg.className = 'enq-error'; msg.id = id; msg.textContent = p[name];
        box.insertAdjacentElement('afterend', msg);
        box.setAttribute('aria-invalid', 'true');
        box.setAttribute('aria-describedby', id);
        box.addEventListener('input', function clear() {
          msg.remove(); box.removeAttribute('aria-invalid'); box.removeAttribute('aria-describedby');
          box.removeEventListener('input', clear);
        });
        if (!first) first = box;
      });
      if (first) first.focus();
      return !first;
    }
  };

  /* ---- Contact form (EmailJS) ---- */
  var form = document.getElementById("contact-form");
  if (form) {
    form.addEventListener("submit", function (e) {
      e.preventDefault();
      var data = Object.fromEntries(new FormData(form));
      // A bot that filled the honeypot skips the checks and gets its usual
      // thank-you below; people are asked to fix what is wrong.
      if (!(data.company_website || '').trim() && !window.CR_ENQUIRY.check(form, data)) return;

      var btn = document.getElementById('contact-submit');
      if (btn) { btn.textContent = 'Sending…'; btn.disabled = true; }

      var params = new URLSearchParams(window.location.search);

      // Full listing pages link here as contact/?property=cr-lst-<n>. That id
      // names the exact unit, so it also goes to the CRM as `ref`, which
      // the CRM matches to the unit directly. The URL is checked first, in
      // case the visitor edits the pre-filled property box.
      var LISTING_ID = /^cr-lst-\d+$/i;
      var unitRef = '';
      var urlProperty = (params.get('property') || '').trim();
      var formProperty = (data.property || '').trim();
      if (LISTING_ID.test(urlProperty)) unitRef = urlProperty;
      else if (LISTING_ID.test(formProperty)) unitRef = formProperty;

      // The database is told FIRST, and never depends on EmailJS.
      // This used to sit after an `if (typeof emailjs === 'undefined') return`,
      // so anyone whose ad blocker stopped the EmailJS script — jsdelivr and
      // emailjs are both commonly blocked — submitted the form and the
      // enquiry silently never reached the CRM at all.
      fetch('https://web-production-3d01.up.railway.app/api/enquiry', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          from_name:   data.from_name  || '',
          from_email:  data.from_email || '',
          phone:       data.phone      || '',
          property:    data.property   || '',
          ref:         unitRef,
          interest:    data.interest   || 'General Enquiry',
          message:     data.message    || '',
          transaction: params.get('transaction') || '',
          category:    params.get('category')    || '',
          // Honeypot — hidden from people, filled in by bots. The database
          // drops any submission that has it set.
          company_website: data.company_website || ''
        })
      }).catch(function () { /* DB offline — email still sends fine */ });

      // A bot filled the honeypot. The CRM drops it; the email copy must not
      // go either, or the spam lands in the inbox anyway. Look successful so
      // the bot has no reason to try again.
      if ((data.company_website || '').trim()) {
        var trapped = document.getElementById("form-success");
        if (trapped) trapped.classList.add("show");
        form.reset();
        if (btn) { btn.textContent = 'Send Enquiry'; btn.disabled = false; }
        return;
      }

      if (typeof emailjs === 'undefined') {
        // The enquiry is already in the CRM; only the email copy is lost.
        if (btn) { btn.textContent = 'Sent'; }
        form.reset();
        return;
      }

      var refText = listingInfo && listingInfo.ref ? ' (' + listingInfo.ref + ')' : '';
      emailjs.send(EJS_SERVICE, EJS_TEMPLATE, {
        from_name:  data.from_name  || '',
        from_email: data.from_email || '',
        phone:      data.phone      || '',
        property:   (data.property  || '') + refText,
        property_ref:   listingInfo ? listingInfo.ref : '',
        interest:   data.interest   || 'General Enquiry',
        message:    data.message    || '',
        subject:    data.property
          ? 'Viewing request — ' + data.property + refText
          : 'New enquiry — ' + (data.interest || 'General Enquiry')
      }).then(function () {
        var note = document.getElementById("form-success");
        if (note) note.classList.add("show");
        form.reset();
        if (btn) { btn.textContent = 'Send Enquiry'; btn.disabled = false; }
      }, function () {
        if (btn) { btn.textContent = 'Send Enquiry'; btn.disabled = false; }
        alert('Something went wrong. Please call us on 020 7349 6666 or email bc@cowanandrutter.co.uk');
      });
    });
  }

  /* ---- Footer year ---- */
  var yr = document.getElementById("year");
  if (yr) yr.textContent = new Date().getFullYear();

  /* ---- Property search ---- */
  var resultsEl = document.getElementById("property-results");
  if (resultsEl) {
    // Placeholder listings. Replace fetchProperties() below with a call to
    // the Kato API once credentials are available, returning the same shape:
    // { id, title, address, price, status, type, beds, baths, sqft, image }
    var sampleProperties = [
      {
        id: 1,
        title: "Period Townhouse",
        address: "Cadogan Square, Chelsea SW1X",
        price: 4250000,
        status: "Sale",
        type: "Residential",
        beds: 5,
        baths: 4,
        sqft: 3200,
        image: "https://images.unsplash.com/photo-1560448204-e02f11c3d0e2?auto=format&fit=crop&w=1000&q=80"
      },
      {
        id: 2,
        title: "Retail Unit",
        address: "King's Road, Chelsea SW3",
        price: 95000,
        status: "Let",
        type: "Commercial",
        beds: 0,
        baths: 1,
        sqft: 1450,
        image: "https://images.unsplash.com/photo-1497366216548-37526070297c?auto=format&fit=crop&w=1000&q=80"
      },
      {
        id: 3,
        title: "Riverside Apartment",
        address: "The Plaza, King's Road SW10",
        price: 1850000,
        status: "Sale",
        type: "Residential",
        beds: 2,
        baths: 2,
        sqft: 1100,
        image: "https://images.unsplash.com/photo-1502672260266-1c1ef2d93688?auto=format&fit=crop&w=1000&q=80"
      },
      {
        id: 4,
        title: "Office Suite",
        address: "Fulham Road, SW6",
        price: 65000,
        status: "Let",
        type: "Commercial",
        beds: 0,
        baths: 2,
        sqft: 2800,
        image: "https://images.unsplash.com/photo-1554469384-e58fac16e23a?auto=format&fit=crop&w=1000&q=80"
      }
    ];

    function fetchProperties() {
      return Promise.resolve(sampleProperties);
    }

    function formatPrice(p) {
      return "£" + p.toLocaleString("en-GB");
    }

    function renderProperties(list) {
      var emptyEl = document.getElementById("property-empty");
      resultsEl.innerHTML = "";

      if (!list.length) {
        if (emptyEl) emptyEl.style.display = "block";
        return;
      }
      if (emptyEl) emptyEl.style.display = "none";

      list.forEach(function (p) {
        var card = document.createElement("div");
        card.className = "property-card";

        var metaParts = [];
        if (p.type === "Residential") {
          metaParts.push(p.beds + " Bed");
          metaParts.push(p.baths + " Bath");
        } else {
          metaParts.push(p.type);
        }
        metaParts.push(p.sqft + " sq ft");

        card.innerHTML =
          '<div class="photo" style="background-image:url(\'' + p.image + '\');">' +
            '<span class="tag">' + (p.status === "Sale" ? "For Sale" : "To Let") + '</span>' +
          '</div>' +
          '<div class="body">' +
            '<div class="price">' + formatPrice(p.price) + (p.status === "Let" ? " pcm" : "") + '</div>' +
            '<div class="title">' + p.title + '</div>' +
            '<div class="addr">' + p.address + '</div>' +
            '<div class="meta">' + metaParts.map(function (m) { return "<span>" + m + "</span>"; }).join("") + '</div>' +
          '</div>';

        resultsEl.appendChild(card);
      });
    }

    function applyFilters(all) {
      var form = document.getElementById("property-filters");
      var type = form.elements.type.value;
      var status = form.elements.status.value;
      var maxPrice = form.elements.maxPrice.value;

      return all.filter(function (p) {
        if (type && p.type !== type) return false;
        if (status && p.status !== status) return false;
        if (maxPrice && p.price > Number(maxPrice)) return false;
        return true;
      });
    }

    var allProperties = [];
    fetchProperties().then(function (list) {
      allProperties = list;
      renderProperties(allProperties);
    });

    var filtersForm = document.getElementById("property-filters");
    if (filtersForm) {
      filtersForm.addEventListener("submit", function (e) {
        e.preventDefault();
        renderProperties(applyFilters(allProperties));
      });
    }
  }
})();
