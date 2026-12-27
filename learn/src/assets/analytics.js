// Google Analytics through Google Tag Manager (GTM-MBPW6ZCG, the same container as docs.qnative.site), loaded only
// after the visitor accepts it in the banner. "Cookie settings" in the footer reopens the banner; the privacy page is
// privacy.html.
(function () {
  var KEY = "qn-analytics", ID = "GTM-MBPW6ZCG";
  var me = document.currentScript && document.currentScript.src || "";
  var root = me.replace(/assets\/analytics\.js.*$/, "");
  var LANG = document.documentElement.lang;         // translated pages live under /uk/, /de/ ...
  if (LANG !== "en" && LANG) root += LANG + "/";
  function t(en, uk, de, fr, es, ar) { var v = {uk: uk, de: de, fr: fr, es: es, ar: ar}[LANG]; return v || en; }
  window.dataLayer = window.dataLayer || [];
  function gtag() { window.dataLayer.push(arguments); }
  function saved() { try { return localStorage.getItem(KEY); } catch (e) { return null; } }
  function save(v) { try { localStorage.setItem(KEY, v); } catch (e) {} }
  var loaded = false;
  function load() {
    if (loaded) return;
    loaded = true;
    gtag("consent", "update", {analytics_storage: "granted"});
    window.dataLayer.push({"gtm.start": new Date().getTime(), event: "gtm.js"});
    var s = document.createElement("script");
    s.async = true; s.src = "https://www.googletagmanager.com/gtm.js?id=" + ID;
    document.head.appendChild(s);
  }
  function forget() {                      // Google Analytics' cookies, after a consent is withdrawn
    var host = location.hostname.split("."), names = document.cookie.split(";");
    for (var i = 0; i < names.length; i++) {
      var n = names[i].split("=")[0].replace(/^\s+/, "");
      if (n.indexOf("_ga") !== 0 && n !== "_gid") continue;
      document.cookie = n + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/";
      for (var k = 0; k + 1 < host.length; k++)
        document.cookie = n + "=; expires=Thu, 01 Jan 1970 00:00:00 GMT; path=/; domain=." + host.slice(k).join(".");
    }
  }
  gtag("consent", "default", {analytics_storage: "denied", ad_storage: "denied", ad_user_data: "denied",
                              ad_personalization: "denied"});
  if (saved() === "granted") load();

  var box = null;
  function banner() {
    if (box) return box;
    var cs = getComputedStyle(document.body), bg = cs.backgroundColor, fg = cs.color;
    if (!bg || bg === "transparent" || /,\s*0\)$/.test(bg)) bg = "#fff";
    var st = document.createElement("style");
    st.textContent =
      ".qn-consent{position:fixed;left:16px;right:16px;bottom:16px;z-index:1000;max-width:540px;margin:0 auto;" +
      "display:flex;flex-wrap:wrap;gap:12px 16px;align-items:center;padding:16px 20px;border-radius:8px;" +
      "font-size:15px;line-height:1.45;border:1px solid rgba(128,128,128,.45);box-shadow:0 6px 24px rgba(0,0,0,.18)}" +
      ".qn-consent[hidden]{display:none}.qn-consent p{margin:0;flex:1 1 220px}" +
      ".qn-consent a{color:inherit;text-decoration:underline}" +
      ".qn-consent button{font:inherit;font-size:15px;padding:8px 16px;border-radius:6px;cursor:pointer;" +
      "border:1px solid currentColor;background:none;color:inherit}";
    document.head.appendChild(st);
    box = document.createElement("div");
    box.className = "qn-consent"; box.hidden = true;
    box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "Cookies");
    box.style.background = bg; box.style.color = fg;
    var p = document.createElement("p");
    p.appendChild(document.createTextNode(t("May we count your visit with Google Analytics? It sets cookies. ", "Чи можемо ми врахувати ваш візит у Google Analytics? Він встановлює cookies. ", "Dürfen wir deinen Besuch mit Google Analytics zählen? Es setzt Cookies. ", "Pouvons-nous compter votre visite avec Google Analytics ? Il dépose des cookies. ", "¿Podemos contar su visita con Google Analytics? Usa cookies. ", "هل يمكننا احتساب زيارتك باستخدام Google Analytics؟ يضع ملفات تعريف الارتباط. ")));
    var a = document.createElement("a");
    a.href = root + "privacy.html"; a.textContent = t("Privacy", "Конфіденційність", "Datenschutz", "Confidentialité", "Privacidad", "الخصوصية");
    p.appendChild(a);
    var yes = document.createElement("button"), no = document.createElement("button");
    yes.type = no.type = "button"; yes.textContent = t("Accept", "Прийняти", "Akzeptieren", "Accepter", "Aceptar", "قبول"); no.textContent = t("Decline", "Відхилити", "Ablehnen", "Refuser", "Rechazar", "رفض");
    yes.style.background = fg; yes.style.color = bg; yes.style.borderColor = fg;
    yes.onclick = function () { save("granted"); box.hidden = true; load(); };
    no.onclick = function () {
      var was = saved() === "granted";
      save("denied"); box.hidden = true;
      if (was) { gtag("consent", "update", {analytics_storage: "denied"}); forget(); location.reload(); }
    };
    box.appendChild(p); box.appendChild(yes); box.appendChild(no);
    document.body.appendChild(box);
    box.accept = yes;
    return box;
  }
  function start() {
    if (!saved()) banner().hidden = false;
    var open = document.querySelectorAll("[data-consent-open]");
    for (var i = 0; i < open.length; i++)
      open[i].addEventListener("click", function () { var b = banner(); b.hidden = false; b.accept.focus(); });
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();
