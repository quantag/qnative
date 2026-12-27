/* QNative — qnative.site. Google Analytics, loaded only after the visitor accepts.
   Nothing from Google is loaded and no cookie is set until "Accept" is clicked.
   "Cookie settings" in the footer reopens the banner; declining later removes the GA cookies. */
(function () {
  'use strict';

  var GA_ID = 'G-GP26JBBNZQ';
  var KEY = 'qnative-consent';            // 'granted' | 'denied'
  var LANG = document.documentElement.lang;   // translated pages live under /uk/, /de/, /fr/, /es/, /ar/
  function t(en, uk, de, fr, es, ar) { var v = { uk: uk, de: de, fr: fr, es: es, ar: ar }[LANG]; return v || en; }

  function getChoice() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function setChoice(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }

  var loaded = false;
  function loadGA() {
    if (loaded) return;
    loaded = true;
    window.dataLayer = window.dataLayer || [];
    window.gtag = function () { window.dataLayer.push(arguments); };
    window.gtag('js', new Date());
    window.gtag('config', GA_ID);
    var s = document.createElement('script');
    s.async = true;
    s.src = 'https://www.googletagmanager.com/gtag/js?id=' + GA_ID;
    document.head.appendChild(s);
  }

  function removeGACookies() {
    var host = location.hostname;
    var domains = ['', host, '.' + host, '.' + host.replace(/^www\./, '')];
    document.cookie.split(';').forEach(function (c) {
      var name = c.split('=')[0].trim();
      if (name === '_ga' || name.indexOf('_ga_') === 0 || name === '_gid') {
        domains.forEach(function (d) {
          document.cookie = name + '=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/' + (d ? '; domain=' + d : '');
        });
      }
    });
  }

  var banner;
  function showBanner() {
    if (banner) { banner.hidden = false; return; }
    banner = document.createElement('div');
    banner.className = 'consent';
    banner.setAttribute('role', 'dialog');
    banner.setAttribute('aria-label', t('Cookie consent', 'Згода на cookies', 'Cookie-Einwilligung', 'Consentement aux cookies', 'Consentimiento de cookies', 'الموافقة على ملفات تعريف الارتباط'));
    banner.innerHTML =
      '<p class="consent__text">' + t('We would like to use Google Analytics to understand how visitors use this site. ' +
      'It sets cookies and is loaded only if you agree. ',
      'Ми хотіли б використовувати Google Analytics, щоб розуміти, як відвідувачі користуються сайтом. ' +
      'Він встановлює cookies і завантажується лише з вашої згоди. ',
      'Wir würden gern Google Analytics nutzen, um zu verstehen, wie Besucher diese Website nutzen. ' +
      'Es setzt Cookies und wird nur mit Ihrer Zustimmung geladen. ',
      'Nous aimerions utiliser Google Analytics pour comprendre comment les visiteurs utilisent ce site. ' +
      'Il dépose des cookies et n’est chargé qu’avec votre accord. ',
      'Nos gustaría usar Google Analytics para entender cómo usan los visitantes este sitio. ' +
      'Instala cookies y solo se carga si usted lo acepta. ',
      'نود استخدام Google Analytics لفهم كيفية استخدام الزوار لهذا الموقع. ' +
      'وهو يضبط ملفات تعريف الارتباط ولا يُحمَّل إلا بموافقتك. ') +
      '<a href="privacy.html">' + t('Privacy Policy', 'Політика конфіденційності', 'Datenschutzerklärung', 'Politique de confidentialité', 'Política de privacidad', 'سياسة الخصوصية') + '</a></p>' +
      '<div class="consent__buttons">' +
      '<button type="button" class="btn btn--stroked" data-consent="denied">' + t('Decline', 'Відхилити', 'Ablehnen', 'Refuser', 'Rechazar', 'رفض') + '</button>' +
      '<button type="button" class="btn btn--stroked" data-consent="granted">' + t('Accept', 'Прийняти', 'Akzeptieren', 'Accepter', 'Aceptar', 'قبول') + '</button>' +
      '</div>';
    banner.addEventListener('click', function (e) {
      var b = e.target.closest('[data-consent]');
      if (!b) return;
      var v = b.getAttribute('data-consent');
      var before = getChoice();
      setChoice(v);
      banner.hidden = true;
      if (v === 'granted') loadGA();
      else if (before === 'granted' || loaded) { removeGACookies(); location.reload(); }
    });
    document.body.appendChild(banner);
  }

  document.querySelectorAll('[data-cookie-settings]').forEach(function (a) {
    a.addEventListener('click', function (e) { e.preventDefault(); showBanner(); });
  });

  var choice = getChoice();
  if (choice === 'granted') loadGA();
  else if (choice !== 'denied') showBanner();
})();
