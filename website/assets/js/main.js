/* QNative — qnative.site. No framework, no build step. */
(function () {
  'use strict';

  /* Where the documentation and the code live. Change these two lines when the docs
     move (for example to https://qnative.site/docs/) or development moves to quantag/qnative. */
  var DOCS_URL = 'https://docs.qnative.site/';
  var GITHUB_URL = 'https://github.com/quantag/qnative-releases';   // the public downloads

  var FORM_ENDPOINT = 'https://formspree.io/f/mdkzgzwv';
  var HERO_INTERVAL = 7000;

  document.querySelectorAll('[data-docs]').forEach(function (a) {
    a.href = DOCS_URL + a.getAttribute('data-docs');
  });
  document.querySelectorAll('[data-github]').forEach(function (a) {
    var p = a.getAttribute('data-github');
    a.href = GITHUB_URL + (p ? '/' + p : '');
  });

  var year = document.querySelector('.footer .year');
  if (year) year.textContent = String(new Date().getFullYear());

  /* ---------- theme ---------- */
  var root = document.documentElement;
  var toggle = document.querySelector('.theme-toggle-btn');
  function paintToggle() {
    var light = root.dataset.theme === 'light';
    toggle.innerHTML = light ? '&#9790;' : '&#9788;';
    toggle.title = light ? 'Switch to dark mode' : 'Switch to light mode';
  }
  if (toggle) {
    paintToggle();
    toggle.addEventListener('click', function () {
      var light = root.dataset.theme !== 'light';
      if (light) root.dataset.theme = 'light'; else delete root.dataset.theme;
      try { localStorage.setItem('qnative-theme', light ? 'light' : 'dark'); } catch (e) {}
      paintToggle();
    });
  }

  /* ---------- mobile menu ---------- */
  var burger = document.querySelector('.navigation__hamburger');
  var menu = document.querySelector('.navigation__container');
  if (burger && menu) {
    var setMenu = function (open) {
      burger.classList.toggle('open', open);
      menu.classList.toggle('active', open);
      burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    };
    burger.addEventListener('click', function () { setMenu(!menu.classList.contains('active')); });
    menu.querySelectorAll('a').forEach(function (a) { a.addEventListener('click', function () { setMenu(false); }); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') setMenu(false); });
  }

  /* ---------- sliders ---------- */
  function Slider(el, opts) {
    var items = Array.prototype.slice.call(el.querySelectorAll(':scope > .slider__item'));
    var bar = el.querySelector(':scope > .slider__indicators');
    var current = 0, timer = null, dots = [];

    items.forEach(function (_, i) {
      var d = document.createElement('button');
      d.type = 'button';
      d.className = 'slider__indicator' + (i === 0 ? ' active' : '');
      d.setAttribute('role', 'tab');
      d.setAttribute('aria-label', 'Slide ' + (i + 1));
      if (opts.scaled && i !== 0) d.style.transform = 'scale(' + Math.max(0.5, 1 - i * 0.1) + ')';
      d.addEventListener('click', function () { go(i, true); });
      bar.appendChild(d);
      dots.push(d);
    });

    function go(i, user) {
      i = (i + items.length) % items.length;
      if (i === current) return;
      items[current].classList.remove('active');
      dots[current].classList.remove('active');
      if (opts.scaled) dots[current].style.transform = 'scale(' + Math.max(0.5, 1 - current * 0.1) + ')';
      current = i;
      items[current].classList.add('active');
      dots[current].classList.add('active');
      dots[current].style.transform = '';
      if (opts.onChange) opts.onChange(current);
      if (user) restart();
    }
    var paused = false, hovered = false;
    function restart() {
      clearInterval(timer);
      if (!opts.interval || paused || hovered) return;
      timer = setInterval(function () { go(current + 1); }, opts.interval);
    }
    if (opts.interval) {
      var pauseBtn = document.createElement('button');
      pauseBtn.type = 'button';
      pauseBtn.className = 'slider__pause';
      var paintPause = function () {
        pauseBtn.innerHTML = paused ? '&#9654;' : '&#10073;&#10073;';
        pauseBtn.setAttribute('aria-label', paused ? 'Play slides' : 'Pause slides');
        pauseBtn.setAttribute('aria-pressed', paused ? 'true' : 'false');
      };
      paintPause();
      pauseBtn.addEventListener('click', function () { paused = !paused; paintPause(); restart(); });
      bar.appendChild(pauseBtn);
      // hold still while the pointer or keyboard focus is on the slider
      el.addEventListener('mouseenter', function () { hovered = true; restart(); });
      el.addEventListener('mouseleave', function () { hovered = false; restart(); });
      el.addEventListener('focusin', function () { hovered = true; restart(); });
      el.addEventListener('focusout', function (e) { if (!el.contains(e.relatedTarget)) { hovered = false; restart(); } });
    }

    var prev = el.querySelector('.slider__arrow--left');
    var next = el.querySelector('.slider__arrow--right');
    if (prev) prev.addEventListener('click', function () { go(current - 1, true); });
    if (next) next.addEventListener('click', function () { go(current + 1, true); });

    // swipe
    var x0 = null;
    el.addEventListener('touchstart', function (e) { x0 = e.touches[0].clientX; }, { passive: true });
    el.addEventListener('touchend', function (e) {
      if (x0 === null) return;
      var dx = e.changedTouches[0].clientX - x0;
      if (Math.abs(dx) > 50) go(current + (dx < 0 ? 1 : -1), true);
      x0 = null;
    });

    if (opts.keys) {
      el.tabIndex = 0;
      el.addEventListener('keydown', function (e) {
        if (e.key === 'ArrowLeft') go(current - 1, true);
        if (e.key === 'ArrowRight') go(current + 1, true);
      });
    }

    var reduced = window.matchMedia && window.matchMedia('(prefers-reduced-motion: reduce)').matches;
    if (reduced && opts.interval) { paused = true; paintPause(); }
    restart();
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) clearInterval(timer); else restart();
    });
  }

  var hero = document.querySelector('.slider--hero');
  if (hero) Slider(hero, { interval: HERO_INTERVAL, scaled: true });

  var glow = document.querySelector('.samples__highlight-area');
  var samples = document.querySelector('.slider--samples');
  if (samples) Slider(samples, {
    keys: true,
    onChange: function () {
      if (!glow) return;
      glow.classList.remove('visible');
      setTimeout(function () { glow.classList.add('visible'); }, 500);
    }
  });
  if (glow) {
    if ('IntersectionObserver' in window) {
      new IntersectionObserver(function (entries, obs) {
        if (entries[0].isIntersecting) { glow.classList.add('visible'); obs.disconnect(); }
      }, { threshold: 0.2 }).observe(glow.parentElement);
    } else {
      glow.classList.add('visible');
    }
  }

  /* ---------- contact form (Formspree, as on quantum.quantag-it.com) ---------- */
  var form = document.querySelector('.contact-us__form form');
  if (form) {
    var status = form.querySelector('.contact-us__form__status');
    var button = form.querySelector('button[type=submit]');
    var rules = {
      firstName: function (v) { return !v ? 'First name is required' : v.length < 2 ? 'Must be at least 2 characters' : ''; },
      lastName: function (v) { return !v ? 'Last name is required' : v.length < 2 ? 'Must be at least 2 characters' : ''; },
      email: function (v) { return !v ? 'Email is required' : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? 'Please enter a valid email address' : ''; },
      message: function (v) { return !v ? 'Message is required' : v.length < 10 ? 'Message must be at least 10 characters' : ''; }
    };
    var submitted = false;
    function check(name) {
      var input = form.elements[name];
      var msg = rules[name](input.value.trim());
      input.classList.toggle('invalid', !!msg);
      input.parentElement.querySelector('.contact-us__form__error').textContent = msg;
      return !msg;
    }
    Object.keys(rules).forEach(function (name) {
      form.elements[name].addEventListener('input', function () { if (submitted) check(name); });
    });

    form.addEventListener('submit', function (e) {
      e.preventDefault();
      submitted = true;
      var ok = Object.keys(rules).map(check).every(Boolean);
      if (!ok) return;
      button.disabled = true;
      status.className = 'contact-us__form__status';
      status.textContent = 'Sending…';
      fetch(FORM_ENDPOINT, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'Accept': 'application/json' },
        body: JSON.stringify({
          firstName: form.elements.firstName.value.trim(),
          lastName: form.elements.lastName.value.trim(),
          email: form.elements.email.value.trim(),
          message: form.elements.message.value.trim(),
          source: 'qnative.site',
          _subject: 'QNative: message from qnative.site'
        })
      }).then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        status.className = 'contact-us__form__status ok';
        status.textContent = 'Thank you for your message! We will get back to you soon.';
        form.reset();
        submitted = false;
      }).catch(function () {
        status.className = 'contact-us__form__status err';
        status.textContent = 'There was an error submitting your message. Please try again later.';
      }).then(function () { button.disabled = false; });
    });
  }
})();
