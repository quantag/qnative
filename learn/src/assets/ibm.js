/* SPDX-License-Identifier: Apache-2.0
   Copyright 2026 Quantag IT Solutions GmbH

   QNative Learn: the connection to the reader's own IBM Quantum account. The key stays in the browser and is sent
   only to IBM (iam.cloud.ibm.com, quantum.cloud.ibm.com). */
(function () {
  'use strict';
  var API_VERSION = '2026-04-15';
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
    return new Error('The browser could not reach ' + where + ' (' + (e && e.message || e) + '). If your key is right, IBM does not accept requests ' +
      'from web pages here (CORS); this site then needs its relay, which is not set up yet.');
  }
  function iam(cfg) {
    if (token && token.until > Date.now()) return Promise.resolve(token.value);
    return fetch('https://iam.cloud.ibm.com/identity/token', {
      method: 'POST', headers: { 'Content-Type': 'application/x-www-form-urlencoded', 'Accept': 'application/json' },
      body: 'grant_type=' + encodeURIComponent('urn:ibm:params:oauth:grant-type:apikey') + '&apikey=' + encodeURIComponent(cfg.apikey)
    }).catch(function (e) { throw blocked('iam.cloud.ibm.com', e); }).then(function (r) {
      return r.json().then(function (j) {
        if (!r.ok) throw new Error('IBM Cloud refused the API key: ' + (j.errorMessage || r.status));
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
            if (!r.ok) throw new Error('IBM Quantum answered ' + r.status + ' to ' + method + ' ' + path + ': ' + ((j && (j.errors && j.errors[0] && j.errors[0].message || j.message)) || s.slice(0, 200)));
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
      if (!kind) throw new Error('"' + g + '" does not run on IBM from this page yet; the simulator runs it');
      if (kind === 1 || kind === 2) Q.qubits(w[1]).forEach(function (q) {
        gates.push(kind === 1 ? [g, q] : [g, q, Q.number(w[2])]); n = Math.max(n, q + 1);
      });
      else { var qs = w.slice(1).map(function (x) { return Q.qubits(x)[0]; }); gates.push([g].concat(qs)); qs.forEach(function (q) { n = Math.max(n, q + 1); }); }
    });
    return { qubits: n, gates: gates };
  }
  var lib = null, devices = {};
  function library() {
    if (!lib) lib = import(new URL('assets/qarm/libqarm.js', document.baseURI).href).then(function (m) {
      return m.Library.load().then(function (q) { q.onMessage(function () {}); return { q: q, Library: m.Library }; });
    });
    return lib;
  }
  function wait(ms) { return new Promise(function (r) { setTimeout(r, ms); }); }
  function runOnIBM(text, shots, say) {
    var cfg = load(), dev = cfg.device || 'ibm_fez', circ, L, id;
    if (!cfg.apikey || !cfg.crn) return Promise.reject(new Error('Connect your IBM Quantum account first, on the page Run on IBM Quantum.'));
    try { circ = gatesOf(text); } catch (e) { return Promise.reject(e); }
    say('Loading the compiler…');
    return library().then(function (x) {
      L = x;
      if (devices[dev]) return devices[dev];
      say('Asking IBM for the layout and calibration of ' + dev + '…');
      return Promise.all([api(cfg, 'GET', '/backends/' + dev + '/configuration'), api(cfg, 'GET', '/backends/' + dev + '/properties')])
        .then(function (r) { devices[dev] = r; return r; });
    }).then(function (r) {
      var job = L.q.ibmJob(circ.qubits, circ.gates, { shots: shots, device: dev, configuration: r[0], properties: r[1] });
      say('Sending the job (' + job.twoQubitGates + ' two-qubit gates on the device)…');
      return api(cfg, 'POST', '/jobs', job.body);
    }).then(function (j) {
      id = j && j.id;
      if (!id) throw new Error('IBM did not return a job number');
      var t0 = Date.now();
      function poll() {
        return api(cfg, 'GET', '/jobs/' + id).then(function (s) {
          var st = (s.state && s.state.status) || s.status || '';
          if (/^completed$/i.test(st)) return;
          if (/^(failed|cancelled)$/i.test(st)) throw new Error('Job ' + id + ': ' + st + ((s.state && s.state.reason) ? ': ' + s.state.reason : ''));
          say('Job ' + id + ' on ' + dev + ': ' + (st || 'waiting').toLowerCase() + ', ' + Math.round((Date.now() - t0) / 1000) + ' s. The page can stay open; jobs may queue for minutes.');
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
    var b = el('button', '', 'Run on IBM'), out = el('div', 'ibm-out');
    b.type = 'button'; b.title = 'Run this circuit on a real IBM quantum computer with your own account';
    row.insertBefore(b, row.children[1] || null); box.appendChild(out);
    b.addEventListener('click', function () {
      var shots = Math.max(1, Math.min(4000, +(shotsIn && shotsIn.value) || 1000));
      out.textContent = ''; b.disabled = true;
      var status = el('p', 'note'); out.appendChild(status);
      runOnIBM(ta.value, shots, function (t) { status.textContent = t; }).then(function (r) {
        out.textContent = '';
        var head = el('p'); head.appendChild(el('span', 'badge badge--hw', r.device + ' · job ' + r.job));
        head.appendChild(document.createTextNode(' ' + shots + ' shots on IBM hardware. Results that the simulator says never happen are noise.'));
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
        if (/Connect your IBM/.test(e.message)) { var a = el('a', '', 'Connect it'); a.href = 'ibm.html'; p.appendChild(a); }
        out.appendChild(p);
      }).then(function () { b.disabled = false; });
    });
  });
  document.querySelectorAll('.ibm-connect').forEach(function (box) {
    box.classList.add('widget');
    box.appendChild(el('div', 'widget__title', 'Your IBM Quantum account'));
    var cfg = load();
    function field(label, name, type, placeholder) {
      var row = el('div', 'row'), lab = el('label', '', label), input = el('input');
      input.type = type; input.value = cfg[name] || ''; input.placeholder = placeholder || ''; input.autocomplete = 'off'; input.spellcheck = false;
      input.style.cssText = 'width:100%;max-width:520px;background:var(--code-bg);color:var(--fg);border:1px solid var(--card-border);border-radius:6px;padding:6px 10px;font:inherit';
      lab.style.cssText = 'display:block;width:100%'; lab.appendChild(el('br')); lab.appendChild(input); row.appendChild(lab); box.appendChild(row);
      return input;
    }
    var key = field('API key', 'apikey', 'password', 'IBM Cloud API key');
    var crn = field('Instance CRN', 'crn', 'text', 'crn:v1:bluemix:public:quantum-computing:...');
    var device = field('Device for your runs: any IBM Heron device of your instance, such as ibm_fez or ibm_marrakesh', 'device', 'text', 'ibm_fez');
    if (!device.value) device.value = 'ibm_fez';
    var rrow = el('div', 'row'), rlab = el('label', '', 'Region '), region = el('select');
    [['us-east', 'us-east (Washington DC)'], ['eu-de', 'eu-de (Frankfurt)']].forEach(function (o) {
      var op = el('option', '', o[1]); op.value = o[0]; region.appendChild(op);
    });
    region.value = cfg.region || 'us-east'; rlab.appendChild(region); rrow.appendChild(rlab);
    var remLab = el('label', ''), rem = el('input'); rem.type = 'checkbox'; rem.checked = !!localStorage.getItem(KEY);
    remLab.appendChild(rem); remLab.appendChild(document.createTextNode(' Remember on this device')); rrow.appendChild(remLab);
    box.appendChild(rrow);
    var row = el('div', 'row'), test = el('button', 'primary', 'Save and test the connection'), del = el('button', '', 'Forget my key');
    row.appendChild(test); row.appendChild(del); box.appendChild(row);
    var out = el('div', 'readout'), err = el('div', 'err');
    box.appendChild(out); box.appendChild(err);
    test.addEventListener('click', function () {
      var c = { apikey: key.value.trim(), crn: crn.value.trim(), region: region.value, device: device.value.trim() || 'ibm_fez' };
      out.textContent = ''; err.textContent = '';
      if (!c.apikey || !c.crn) { err.textContent = 'Enter the API key and the CRN of your instance.'; return; }
      save(c, rem.checked); token = null; test.disabled = true;
      out.textContent = 'Asking IBM Cloud for an access token…';
      api(c, 'GET', '/backends').then(function (j) {
        var list = (j && (j.devices || j.backends)) || [];
        out.textContent = 'Connected. Devices of your instance:';
        var ul = el('ul');
        list.forEach(function (d) {
          var name = typeof d === 'string' ? d : (d.name || d.backend_name), st = d.status && (d.status.name || d.status);
          ul.appendChild(el('li', '', name + (st ? ' (' + st + ')' : '') + (d.qubits ? ', ' + d.qubits + ' qubits' : '')));
        });
        out.appendChild(ul);
      }).catch(function (e) { out.textContent = ''; err.textContent = e.message; })
        .then(function () { test.disabled = false; });
    });
    del.addEventListener('click', function () { forget(); token = null; key.value = ''; crn.value = ''; device.value = 'ibm_fez'; rem.checked = false; out.textContent = 'Forgotten.'; err.textContent = ''; });
  });
})();
