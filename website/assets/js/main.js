/* QNative — qnative.site. No framework, no build step. */
(function () {
  'use strict';

  /* Where the documentation and the code live. Change these two lines when the docs
     move (for example to https://qnative.site/docs/) or development moves to quantag/qnative. */
  var DOCS_URL = 'https://docs.qnative.site/';
  var GITHUB_URL = 'https://github.com/quantag/qnative-releases';   // the public downloads

  var CONTACT_EMAIL = 'info@quantag-it.com';   // the contact form opens a ready email to this address
  var HERO_INTERVAL = 7000;

  /* Ukrainian pages live under /uk/ with <html lang="uk">, German under /de/ with <html lang="de">;
     t(en, uk, de) picks the visitor's language. */
  var LANG = document.documentElement.lang;
  var LANG_NAME = { uk: 'Ukrainian', de: 'German', fr: 'French', es: 'Spanish', ar: 'Arabic' }[LANG];
  function t(en, uk, de, fr, es, ar) { var v = { uk: uk, de: de, fr: fr, es: es, ar: ar }[LANG]; return v || en; }

  /* the language menu closes on a click elsewhere */
  document.addEventListener('click', function (e) {
    document.querySelectorAll('details.langmenu[open]').forEach(function (d) { if (!d.contains(e.target)) d.removeAttribute('open'); });
  });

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
    toggle.title = light ? t('Switch to dark mode', 'Темна тема', 'Dunkles Design', 'Thème sombre', 'Tema oscuro', 'المظهر الداكن') : t('Switch to light mode', 'Світла тема', 'Helles Design', 'Thème clair', 'Tema claro', 'المظهر الفاتح');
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
      d.setAttribute('aria-label', t('Slide ', 'Слайд ', 'Folie ', 'Diapositive ', 'Diapositiva ', 'الشريحة ') + (i + 1));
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
    function restart() {
      if (!opts.interval) return;
      clearInterval(timer);
      timer = setInterval(function () { go(current + 1); }, opts.interval);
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
    if (!reduced) restart();
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) clearInterval(timer); else if (!reduced) restart();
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

  /* ---------- contact form: opens the visitor's email app with the message (no server, no third party) ---------- */
  var form = document.querySelector('.contact-us__form form');
  if (form) {
    var status = form.querySelector('.contact-us__form__status');
    var button = form.querySelector('button[type=submit]');
    var rules = {
      firstName: function (v) { return !v ? t('First name is required', 'Вкажіть ім’я', 'Bitte Vornamen angeben', 'Le prénom est obligatoire', 'Indique su nombre', 'الاسم الأول مطلوب') : v.length < 2 ? t('Must be at least 2 characters', 'Щонайменше 2 символи', 'Mindestens 2 Zeichen', 'Au moins 2 caractères', 'Al menos 2 caracteres', 'حرفان على الأقل') : ''; },
      lastName: function (v) { return !v ? t('Last name is required', 'Вкажіть прізвище', 'Bitte Nachnamen angeben', 'Le nom est obligatoire', 'Indique sus apellidos', 'اسم العائلة مطلوب') : v.length < 2 ? t('Must be at least 2 characters', 'Щонайменше 2 символи', 'Mindestens 2 Zeichen', 'Au moins 2 caractères', 'Al menos 2 caracteres', 'حرفان على الأقل') : ''; },
      email: function (v) { return !v ? t('Email is required', 'Вкажіть email', 'Bitte E-Mail angeben', 'L’e-mail est obligatoire', 'Indique su correo electrónico', 'البريد الإلكتروني مطلوب') : !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v) ? t('Please enter a valid email address', 'Вкажіть правильну адресу email', 'Bitte eine gültige E-Mail-Adresse angeben', 'Saisissez une adresse e-mail valide', 'Indique una dirección de correo válida', 'أدخل عنوان بريد إلكتروني صالحًا') : ''; },
      message: function (v) { return !v ? t('Message is required', 'Напишіть повідомлення', 'Bitte eine Nachricht schreiben', 'Le message est obligatoire', 'Escriba un mensaje', 'الرسالة مطلوبة') : v.length < 10 ? t('Message must be at least 10 characters', 'Повідомлення має містити щонайменше 10 символів', 'Die Nachricht muss mindestens 10 Zeichen haben', 'Le message doit comporter au moins 10 caractères', 'El mensaje debe tener al menos 10 caracteres', 'يجب أن تتكون الرسالة من 10 أحرف على الأقل') : ''; }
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
      var name = form.elements.firstName.value.trim() + ' ' + form.elements.lastName.value.trim();
      var body = form.elements.message.value.trim() + '\n\n--\n' + name + '\n' + form.elements.email.value.trim()
               + '\n(sent from the ' + (LANG_NAME ? LANG_NAME + ' ' : '') + 'contact form on qnative.site)';
      var href = 'mailto:' + CONTACT_EMAIL + '?subject=' + encodeURIComponent('QNative: message from ' + name)
               + '&body=' + encodeURIComponent(body);
      window.location.href = href;
      status.className = 'contact-us__form__status ok';
      status.innerHTML = '';
      status.appendChild(document.createTextNode(t('Your email app should open with the message ready to send. If it does not, write to ', 'Зараз відкриється ваша поштова програма з готовим листом. Якщо вона не відкрилася, напишіть на ', 'Ihr E-Mail-Programm sollte sich mit der fertigen Nachricht öffnen. Falls nicht, schreiben Sie an ', 'Votre messagerie devrait s’ouvrir avec le message prêt à envoyer. Sinon, écrivez à ', 'Su aplicación de correo debería abrirse con el mensaje listo para enviar. Si no se abre, escriba a ', 'من المفترض أن يفتح تطبيق البريد لديك والرسالة جاهزة للإرسال. وإن لم يفتح، فاكتب إلى ')));
      var a = document.createElement('a');
      a.href = 'mailto:' + CONTACT_EMAIL; a.textContent = CONTACT_EMAIL;
      status.appendChild(a);
      status.appendChild(document.createTextNode('.'));
    });
  }
})();
