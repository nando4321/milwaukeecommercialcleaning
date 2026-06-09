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

  // ---------- Prefill city on city pages ----------
  var pageCity = document.body.getAttribute('data-city');
  if (pageCity) {
    var input = document.querySelector('input[name="City"]');
    if (input && !input.value) input.value = pageCity;
  }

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
