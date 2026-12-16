// ---------- Mobile nav toggle ----------
(function () {
  var toggle = document.querySelector('.nav-toggle');
  var nav = document.querySelector('.main-nav');
  if (toggle && nav) {
    toggle.addEventListener('click', function () {
      var open = nav.classList.toggle('open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
    nav.querySelectorAll('a').forEach(function (a) {
      a.addEventListener('click', function () {
        nav.classList.remove('open');
        toggle.setAttribute('aria-expanded', 'false');
      });
    });
  }

  // ---------- Analytics events (GA4; no names, emails or phone numbers are sent) ----------
  function track(name, params) {
    try { if (typeof window.gtag === 'function') window.gtag('event', name, params || {}); } catch (e) {}
  }
  document.addEventListener('click', function (event) {
    var link = event.target.closest && event.target.closest('a[href^="tel:"]');
    if (!link) return;
    var where = link.classList.contains('mobile-call') ? 'mobile_call_bar'
      : link.classList.contains('topbar-phone') ? 'topbar'
      : link.closest('footer') ? 'footer' : 'page';
    track('click_to_call', { link_location: where, page_path: location.pathname });
  });

  // ---------- Mobile call bar (stays on screen while scrolling) ----------
  var topPhone = document.querySelector('.topbar-phone');
  if (topPhone && !document.querySelector('.mobile-call')) {
    var call = document.createElement('a');
    call.className = 'mobile-call';
    call.href = topPhone.getAttribute('href');
    call.textContent = topPhone.textContent;
    document.body.appendChild(call);
    document.body.classList.add('has-mobile-call');
  }

  // ---------- Prefill city on city pages ----------
  var pageCity = document.body.getAttribute('data-city');
  if (pageCity) {
    var input = document.querySelector('input[name="City"]');
    if (input && !input.value) input.value = pageCity;
  }

  // ---------- Quote submission (native HTML remains a no-JS fallback) ----------
  document.querySelectorAll('.quote-form').forEach(function (form) {
    if (!window.fetch || !window.FormData || !window.AbortController) return;
    var button = form.querySelector('button[type="submit"]');
    var originalText = button.textContent;
    var busy = false;
    var status = document.createElement('p');
    status.className = 'form-status';
    status.setAttribute('role', 'status');
    status.setAttribute('aria-live', 'polite');
    form.appendChild(status);

    form.addEventListener('submit', function (event) {
      event.preventDefault();
      if (busy || !form.reportValidity()) return;
      var data = new FormData(form);
      var payload = {};
      data.forEach(function (value, key) { payload[key] = value; });
      // Redirect ourselves only after a confirmed API success, never on failure.
      delete payload.redirect;
      if (payload.botcheck) return;
      busy = true;
      var sent = false;
      button.disabled = true;
      button.textContent = 'Sending…';
      form.setAttribute('aria-busy', 'true');
      status.textContent = 'Sending your quote request…';
      var controller = new AbortController();
      var timer = setTimeout(function () { controller.abort(); }, 20000);

      fetch(form.action, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify(payload),
        signal: controller.signal
      }).then(function (response) {
        if (!response.ok) throw new Error('Submission service unavailable');
        return response.json();
      }).then(function (result) {
        if (result.success !== true) throw new Error('Submission was not accepted');
        sent = true;
        status.textContent = 'Your quote request was sent successfully.';
        var leadParams = {
          form_location: location.pathname,
          lead_source: payload['Found Us Via'] || 'not given',
          building_type: payload['Building Type'] || ''
        };
        try { sessionStorage.setItem('mccLastLeadEvent', JSON.stringify({ name: 'generate_lead', params: leadParams })); } catch (e) {}
        var left = false;
        var goThankYou = function () { if (!left) { left = true; window.location.assign('/thank-you'); } };
        track('generate_lead', Object.assign({}, leadParams, { event_callback: goThankYou, event_timeout: 1200 }));
        setTimeout(goThankYou, 1500);
      }).catch(function () {
        status.textContent = 'We could not confirm that your request was sent. Your details are still here. Please try again, or call (262) 216-2462.';
      }).finally(function () {
        clearTimeout(timer);
        if (sent) return; // sent: stay locked until the thank-you page loads
        busy = false;
        button.disabled = false;
        button.textContent = originalText;
        form.removeAttribute('aria-busy');
      });
    });
  });

  // ---------- Scroll reveal (progressive enhancement) ----------
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  if (reduce || !('IntersectionObserver' in window)) return;

  var selectors = [
    '.section-head', '.card', '.split > div', '.feature-list',
    '.faq details', '.price-table', '.price-cards', '.chips',
    '.prose h2', '.prose > p', '.map-copy', '.quote-form', '.quote-copy'
  ];
  var nodes = [];
  selectors.forEach(function (sel) {
    document.querySelectorAll(sel).forEach(function (n) {
      if (n.closest('.hero')) return; // hero has its own load animation
      nodes.push(n);
    });
  });

  // stagger items inside the same grid
  var groups = {};
  nodes.forEach(function (n) {
    n.classList.add('reveal');
    var parent = n.parentElement;
    var key = parent ? (parent.className || 'x') : 'x';
    groups[key] = (groups[key] || 0);
  });

  var io = new IntersectionObserver(function (entries) {
    entries.forEach(function (e) {
      if (e.isIntersecting) {
        var el = e.target;
        var sibs = Array.prototype.slice.call(el.parentElement.children)
          .filter(function (c) { return c.classList.contains('reveal'); });
        var idx = sibs.indexOf(el);
        el.style.transitionDelay = (idx > 0 ? Math.min(idx * 80, 320) : 0) + 'ms';
        el.classList.add('is-visible');
        io.unobserve(el);
      }
    });
  }, { threshold: 0.12, rootMargin: '0px 0px -8% 0px' });

  nodes.forEach(function (n) { io.observe(n); });
})();
