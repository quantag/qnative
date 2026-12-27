/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Learn: the connection to the reader's own IBM Quantum account. The key stays in the browser and is sent
   only to IBM (iam.cloud.ibm.com, quantum.cloud.ibm.com). */
(function () {
  'use strict';
  var API_VERSION = '2026-04-15';
  /* Ukrainian pages (under /uk/) have <html lang="uk">; U(en, uk) picks the text */
  var LANG = document.documentElement.lang || 'en';
  function U(en, uk, de) { var v = {uk: uk, de: de}[LANG]; return v === undefined ? en : v; }
  var KEY = 'learn-ibm';
  function load() {
    try { return JSON.parse(sessionStorage.getItem(KEY) || localStorage.getItem(KEY)) || {}; } catch (e) { return {}; }
  }
  function save(cfg, remember) {
    try {
      sessionStorage.setItem(KEY, JSON.stringify(cfg));
      if (remember) localStorage.setItem(KEY, JSON.stringify(cfg)); else localStorage.removeItem(KEY);
    } catch (e) {}
  }
  function forget() { try { sessionStorage.removeItem(KEY); localStorage.removeItem(KEY); } catch (e) {} }
  function base(region) { return region === 'eu-de' ? 'https://eu-de.quantum.cloud.ibm.com/api/v1' : 'https://quantum.cloud.ibm.com/api/v1'; }

  var token = null;
  function blocked(where, e) {
    return new Error(U('The browser could not reach ', 'Браузер не зміг зв’язатися з ', 'Der Browser konnte nicht erreichen: ') + where + ' (' + (e && e.message || e) + U('). If your key is right, IBM does not accept requests ' +
      'from web pages here (CORS); this site then needs its relay, which is not set up yet.', '). Якщо ключ правильний, IBM не приймає тут запитів ' +
      'з вебсторінок (CORS); тоді цьому сайту потрібен ретранслятор, який ще не налаштовано.', '). Wenn dein Schlüssel stimmt, nimmt IBM hier keine Anfragen von Webseiten an (CORS); diese Website braucht dann ihr Relais, das noch nicht eingerichtet ist.'));
  }
  function iam(cfg) {
    if (token && token.until > Date.now()) return Promise.resolve(token.value);
    return fetch('https://iam.cloud.ibm.com/identity/token', {
      method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json' },
      body: 'grant_type=' + encodeURIComponent('urn:ibm:params:oauth:grant-type:apikey') + '&apikey=' + encodeURIComponent(cfg.apikey)
    }).catch(function (e) { throw blocked('iam.cloud.ibm.com', e); }).then(function (r) {
      return r.json().then(function (j) {
        if (!r.ok) throw new Error(U('IBM Cloud refused the API key: ', 'IBM Cloud відхилив ключ API: ', 'IBM Cloud hat den API-Schlüssel abgelehnt: ') + (j.errorMessage || r.status));
        token = { value: j.access_token, until: Date.now() + 1000 * ((j.expires_in || 3600) - 120) };
        return token.value;
      });
    });
  }
  function api(cfg, method, path, body) {
    return iam(cfg).then(function (t) {
      var h = { 'Authorization': 'Bearer ' + t, 'Service-CRN': cfg.crn, 'IBM-API-Version': API_VERSION, 'Accept': 'application/json' };
      if (body) h['Content-Type'] = 'application/json';
      return fetch(base(cfg.region) + path, { method: method, headers: h, body: body ? JSON.stringify(body) : undefined })
        .catch(function (e) { throw blocked('quantum.cloud.ibm.com', e); })
        .then(function (r) {
          return r.text().then(function (s) {
            var j = null; try { j = JSON.parse(s); } catch (e) {}
            if (!r.ok) throw new Error(U('IBM Quantum answered ', 'IBM Quantum відповів ', 'IBM Quantum antwortete ') + r.status + U(' to ', ' на ', ' auf ') + method + ' ' + path + ': ' + ((j && (j.errors && j.errors[0] && j.errors[0].message || j.message)) || s.slice(0, 200)));
            return j;
          });
        });
    });
  }
  window.QNativeIBM = { load: load, api: api };

  var Q = window.QNativeLearn; if (!Q) return;
  var el = Q.el;

  /* ---------- a circuit of the book on the reader's device ---------- */
  var NAMES = { x: 1, y: 1, z: 1, h: 1, s: 1, sdg: 1, t: 1, tdg: 1, sx: 1, rx: 2, ry: 2, rz: 2, cx: 3, cz: 3, swap: 3, ccx: 4 };
  function gatesOf(text) {                    // the text language of the lessons as libqarm.js gates
    Q.parse(text);                            // the same errors as the simulator gives
    var gates = [], n = 0;
    String(text).toLowerCase().split(/[;\n]/).forEach(function (st) {
      var w = st.trim().split(/[\s,]+/).filter(Boolean);
      if (!w.length || /^(gate|op|operation)$/.test(w[0])) return;
      var g = w[0] === 'cnot' ? 'cx' : w[0] === 'toffoli' ? 'ccx' : w[0], kind = NAMES[g];
      if (!kind) throw new Error('"' + g + U('" does not run on IBM from this page yet; the simulator runs it', '" ще не запускається на IBM із цієї сторінки; симулятор його запускає', '" läuft von dieser Seite aus noch nicht auf IBM; der Simulator führt es aus'));
      if (kind === 1 || kind === 2) Q.qubits(w[1]).forEach(function (q) {
        gates.push(kind === 1 ? [g, q] : [g, q, Q.number(w[2])]); n = Math.max(n, q + 1);
      });
      else { var qs = w.slice(1).map(function (x) { return Q.qubits(x)[0]; }); gates.push([g].concat(qs)); qs.forEach(function (q) { n = Math.max(n, q + 1); }); }
    });
    return { qubits: n, gates: gates };
  }
  var lib = null, devices = {};
  function library() {
    if (!lib) lib = import(new URL((LANG !== 'en' ? '../' : '') + 'assets/qarm/libqarm.js', document.baseURI).href).then(function (m) {
      return m.Library.load().then(function (q) { q.onMessage(function () {}); return { q: q, Library: m.Library }; });
    });
    return lib;
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function runOnIBM(text, shots, say) {
    var cfg = load(), dev = cfg.device || 'ibm_fez', circ, L, id;
    if (!cfg.apikey || !cfg.crn) return Promise.reject(new Error(U('Connect your IBM Quantum account first, on the page Run on IBM Quantum.', 'Спершу підключіть свій обліковий запис IBM Quantum на сторінці «Запуск на IBM Quantum».', 'Verbinde zuerst dein IBM-Quantum-Konto, auf der Seite „Auf IBM Quantum ausführen“.')));
    try { circ = gatesOf(text); } catch (e) { return Promise.reject(e); }
    say(U('Loading the compiler…', 'Завантаження компілятора…', 'Compiler wird geladen…'));
    return library().then(function (x) {
      L = x;
      if (devices[dev]) return devices[dev];
      say(U('Asking IBM for the layout and calibration of ', 'Запит до IBM про топологію і калібрування ', 'Frage IBM nach Aufbau und Kalibrierung von ') + dev + '…');
      return Promise.all([api(cfg, 'GET', '/backends/' + dev + '/configuration'), api(cfg, 'GET', '/backends/' + dev + '/properties')])
        .then(function (r) { devices[dev] = r; return r; });
    }).then(function (r) {
      var job = L.q.ibmJob(circ.qubits, circ.gates, { shots: shots, device: dev, configuration: r[0], properties: r[1] });
      say(U('Sending the job (' + job.twoQubitGates + ' two-qubit gates on the device)…', 'Надсилання задачі (двокубітних гейтів на пристрої: ' + job.twoQubitGates + ')…', 'Auftrag wird gesendet (' + job.twoQubitGates + ' Zwei-Qubit-Gatter auf dem Gerät)…'));
      return api(cfg, 'POST', '/jobs', job.body);
    }).then(function (j) {
      id = j && j.id;
      if (!id) throw new Error(U('IBM did not return a job number', 'IBM не повернув номер задачі', 'IBM hat keine Auftragsnummer geliefert'));
      var t0 = Date.now();
      function poll() {
        return api(cfg, 'GET', '/jobs/' + id).then(function (s) {
          var st = (s.state && s.state.status) || s.status || '';
          if (/^completed$/i.test(st)) return;
          if (/^(failed|cancelled)$/i.test(st)) throw new Error(U('Job ', 'Задача ', 'Auftrag ') + id + ': ' + st + ((s.state && s.state.reason) ? ': ' + s.state.reason : ''));
          say(U('Job ', 'Задача ', 'Auftrag ') + id + U(' on ', ' на ', ' auf ') + dev + ': ' + (st || U('waiting', 'очікування', 'wartet')).toLowerCase() + ', ' + Math.round((Date.now() - t0) / 1000) + U(' s. The page can stay open; jobs may queue for minutes.', ' с. Сторінку можна лишити відкритою; задачі можуть чекати в черзі хвилинами.', ' s. Die Seite kann offen bleiben; Aufträge können minutenlang in der Warteschlange stehen.'));
          return wait(4000).then(poll);
        });
      }
      return poll();
    }).then(function () { return api(cfg, 'GET', '/jobs/' + id + '/results'); })
      .then(function (res) { return { counts: L.Library.ibmCounts(res, circ.qubits), device: dev, job: id, qubits: circ.qubits }; });
  }
  window.QNativeIBM.run = runOnIBM;
  window.QNativeIBM.gatesOf = gatesOf;

  document.querySelectorAll('.qsim').forEach(function (box) {
    var row = box.querySelector('.row'), ta = box.querySelector('textarea'), shotsIn = box.querySelector('input[type=number]');
    if (!row || !ta) return;
    var b = el('button', '', U('Run on IBM', 'Запустити на IBM', 'Auf IBM ausführen')), out = el('div', 'ibm-out');
    b.type = 'button'; b.title = U('Run this circuit on a real IBM quantum computer with your own account', 'Запустити цю схему на справжньому квантовому комп’ютері IBM через ваш обліковий запис', 'Diesen Schaltkreis mit deinem eigenen Konto auf einem echten Quantencomputer von IBM ausführen');
    row.insertBefore(b, row.children[1] || null); box.appendChild(out);
    b.addEventListener('click', function () {
      var shots = Math.max(1, Math.min(4000, +(shotsIn && shotsIn.value) || 1000));
      out.textContent = ''; b.disabled = true;
      var status = el('p', 'note'); out.appendChild(status);
      runOnIBM(ta.value, shots, function (t) { status.textContent = t; }).then(function (r) {
        out.textContent = '';
        var head = el('p'); head.appendChild(el('span', 'badge badge--hw', r.device + U(' · job ', ' · задача ', ' · Auftrag ') + r.job));
        head.appendChild(document.createTextNode(U(' ' + shots + ' shots on IBM hardware. Results that the simulator says never happen are noise.', ' Пострілів на обладнанні IBM: ' + shots + '. Результати, яких за симулятором не буває, — це шум.', ' ' + shots + ' Shots auf Hardware von IBM. Ergebnisse, die laut Simulator nie vorkommen, sind Rauschen.')));
        out.appendChild(head);
        var bars = el('div', 'bars');
        Object.keys(r.counts).sort(function (a, c) { return r.counts[c] - r.counts[a]; }).slice(0, 32).forEach(function (k) {
          var bar = el('div', 'bar'), track = el('div', 'bar__track'), fill = el('div', 'bar__fill');
          fill.style.width = (100 * r.counts[k] / shots) + '%'; fill.style.background = 'var(--warm)';
          track.appendChild(fill); bar.appendChild(el('span', '', k)); bar.appendChild(track);
          bar.appendChild(el('span', '', r.counts[k] + '  (' + (100 * r.counts[k] / shots).toFixed(1) + '%)'));
          bars.appendChild(bar);
        });
        out.appendChild(bars);
      }).catch(function (e) {
        out.textContent = '';
        var p = el('p', 'err', e.message + ' ');
        if (/Connect your IBM|Спершу підключіть/.test(e.message)) { var a = el('a', '', U('Connect it', 'Підключити', 'Verbinden')); a.href = 'ibm.html'; p.appendChild(a); }
        out.appendChild(p);
      }).then(function () { b.disabled = false; });
    });
  });
  document.querySelectorAll('.ibm-connect').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', U('Your IBM Quantum account', 'Ваш обліковий запис IBM Quantum', 'Dein IBM-Quantum-Konto')));
    var cfg = load();
    function field(label, name, type, placeholder) {
      var row = el('div', 'row'), lab = el('label', '', label), input = el('input');
      input.type = type; input.value = cfg[name] || ''; input.placeholder = placeholder || ''; input.autocomplete = 'off'; input.spellcheck = false;
      input.style.cssText = 'width:100%;max-width:520px;background:var(--code-bg);color:var(--fg);border:1px solid var(--card-border);border-radius:6px;padding:6px 10px;font:inherit';
      lab.style.cssText = 'display:block;width:100%'; lab.appendChild(el('br')); lab.appendChild(input); row.appendChild(lab); box.appendChild(row);
      return input;
    }
    var key = field(U('API key', 'Ключ API', 'API-Schlüssel'), 'apikey', 'password', U('IBM Cloud API key', 'Ключ API IBM Cloud', 'API-Schlüssel für IBM Cloud'));
    var crn = field(U('Instance CRN', 'CRN екземпляра', 'CRN der Instanz'), 'crn', 'text', 'crn:v1:bluemix:public:quantum-computing:...');
    var device = field(U('Device for your runs: any IBM Heron device of your instance, such as ibm_fez or ibm_marrakesh', 'Пристрій для запусків: будь-який пристрій IBM Heron вашого екземпляра, наприклад ibm_fez або ibm_marrakesh', 'Gerät für deine Läufe: jedes IBM-Heron-Gerät deiner Instanz, etwa ibm_fez oder ibm_marrakesh'), 'device', 'text', 'ibm_fez');
    if (!device.value) device.value = 'ibm_fez';
    var rrow = el('div', 'row'), rlab = el('label', '', U('Region ', 'Регіон ', 'Region ')), region = el('select');
    [['us-east', 'us-east (Washington DC)'], ['eu-de', 'eu-de (Frankfurt)']].forEach(function (o) {
      var op = el('option', '', o[1]); op.value = o[0]; region.appendChild(op);
    });
    region.value = cfg.region || 'us-east'; rlab.appendChild(region); rrow.appendChild(rlab);
    var remLab = el('label', ''), rem = el('input'); rem.type = 'checkbox'; rem.checked = !!localStorage.getItem(KEY);
    remLab.appendChild(rem); remLab.appendChild(document.createTextNode(U(' Remember on this device', ' Запам’ятати на цьому пристрої', ' Auf diesem Gerät merken'))); rrow.appendChild(remLab);
    box.appendChild(rrow);
    var row = el('div', 'row'), test = el('button', 'primary', U('Save and test the connection', 'Зберегти й перевірити з’єднання', 'Speichern und Verbindung testen')), del = el('button', '', U('Forget my key', 'Забути мій ключ', 'Meinen Schlüssel vergessen'));
    row.appendChild(test); row.appendChild(del); box.appendChild(row);
    var out = el('div', 'readout'), err = el('div', 'err');
    box.appendChild(out); box.appendChild(err);
    test.addEventListener('click', function () {
      var c = { apikey: key.value.trim(), crn: crn.value.trim(), region: region.value, device: device.value.trim() || 'ibm_fez' };
      out.textContent = ''; err.textContent = '';
      if (!c.apikey || !c.crn) { err.textContent = U('Enter the API key and the CRN of your instance.', 'Введіть ключ API і CRN вашого екземпляра.', 'Gib den API-Schlüssel und die CRN deiner Instanz ein.'); return; }
      save(c, rem.checked); token = null; test.disabled = true;
      out.textContent = U('Asking IBM Cloud for an access token…', 'Запит токена доступу в IBM Cloud…', 'Frage IBM Cloud nach einem Zugriffstoken…');
      api(c, 'GET', '/backends').then(function (j) {
        var list = (j && (j.devices || j.backends)) || [];
        out.textContent = U('Connected. Devices of your instance:', 'Підключено. Пристрої вашого екземпляра:', 'Verbunden. Geräte deiner Instanz:');
        var ul = el('ul');
        list.forEach(function (d) {
          var name = typeof d === 'string' ? d : (d.name || d.backend_name), st = d.status && (d.status.name || d.status);
          ul.appendChild(el('li', '', name + (st ? ' (' + st + ')' : '') + (d.qubits ? ', ' + d.qubits + U(' qubits', ' кубітів', ' Qubits') : '')));
        });
        out.appendChild(ul);
      }).catch(function (e) { out.textContent = ''; err.textContent = e.message; })
        .then(function () { test.disabled = false; });
    });
    del.addEventListener('click', function () { forget(); token = null; key.value = ''; crn.value = ''; device.value = 'ibm_fez'; rem.checked = false; out.textContent = U('Forgotten.', 'Забуто.', 'Vergessen.'); err.textContent = ''; });
  });
})();
