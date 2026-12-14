(function () {
  var body = document.body;
  var header = document.querySelector('.site-header');
  var navToggle = document.querySelector('.nav-toggle');

  function onScroll() {
    header.classList.toggle('scrolled', window.scrollY > 10);
  }
  onScroll();
  window.addEventListener('scroll', onScroll, { passive: true });

  function closeNav() {
    body.classList.remove('nav-open');
    navToggle.setAttribute('aria-expanded', 'false');
  }

  navToggle.addEventListener('click', function () {
    var open = body.classList.toggle('nav-open');
    navToggle.setAttribute('aria-expanded', String(open));
  });

  document.querySelectorAll('.sub-toggle').forEach(function (btn) {
    btn.addEventListener('click', function () {
      var li = btn.parentElement;
      var open = !li.classList.contains('open');
      document.querySelectorAll('.has-sub.open').forEach(function (other) {
        if (other !== li) {
          other.classList.remove('open');
          other.querySelector('.sub-toggle').setAttribute('aria-expanded', 'false');
        }
      });
      li.classList.toggle('open', open);
      btn.setAttribute('aria-expanded', String(open));
    });
  });

  document.addEventListener('click', function (ev) {
    if (!ev.target.closest('.has-sub')) {
      document.querySelectorAll('.has-sub.open').forEach(function (li) {
        li.classList.remove('open');
        li.querySelector('.sub-toggle').setAttribute('aria-expanded', 'false');
      });
    }
  });

  document.addEventListener('keydown', function (ev) {
    if (ev.key === 'Escape') {
      closeNav();
      document.querySelectorAll('.has-sub.open').forEach(function (li) { li.classList.remove('open'); });
    }
  });

  document.querySelectorAll('.main-nav a').forEach(function (a) {
    a.addEventListener('click', closeNav);
  });

  var reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  function countUp(el) {
    var to = parseInt(el.getAttribute('data-to'), 10);
    if (reduced || !to) return;
    var start = null;
    var duration = 1600;
    function step(ts) {
      if (!start) start = ts;
      var p = Math.min((ts - start) / duration, 1);
      el.textContent = Math.round(to * (1 - Math.pow(1 - p, 3)));
      if (p < 1) requestAnimationFrame(step);
    }
    el.textContent = '0';
    requestAnimationFrame(step);
  }

  var reveals = document.querySelectorAll('.reveal');
  var counters = document.querySelectorAll('.count');
  if ('IntersectionObserver' in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (entry) {
        if (!entry.isIntersecting) return;
        if (entry.target.classList.contains('count')) countUp(entry.target);
        else entry.target.classList.add('in');
        io.unobserve(entry.target);
      });
    }, { rootMargin: '0px 0px -8% 0px' });
    reveals.forEach(function (el) { io.observe(el); });
    counters.forEach(function (el) { io.observe(el); });
  } else {
    reveals.forEach(function (el) { el.classList.add('in'); });
  }

  document.querySelectorAll('.contact-form').forEach(function (form) {
    form.addEventListener('submit', function (ev) {
      var endpoint = form.getAttribute('data-endpoint');
      if (!endpoint || !window.fetch) return;
      ev.preventDefault();
      var status = form.querySelector('.form-status');
      var button = form.querySelector('button[type="submit"]');
      var data = {};
      new FormData(form).forEach(function (value, key) { data[key] = value; });
      if (data._honey) return;
      data._url = window.location.href;
      button.disabled = true;
      status.className = 'form-status';
      status.textContent = 'Skickar…';
      fetch(endpoint, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', Accept: 'application/json' },
        body: JSON.stringify(data)
      })
        .then(function (res) { return res.json().then(function (json) { return { ok: res.ok, json: json }; }); })
        .then(function (r) {
          if (!r.ok || String(r.json.success) !== 'true') throw new Error(r.json.message || 'Fel');
          form.reset();
          status.classList.add('ok');
          status.textContent = 'Tack! Vi kontaktar dig inom 24 timmar.';
        })
        .catch(function () {
          status.classList.add('err');
          status.textContent = 'Något gick fel. Ring oss gärna på 073-375 77 82 eller mejla info@saneserviceab.se.';
        })
        .then(function () { button.disabled = false; });
    });
  });
})();
