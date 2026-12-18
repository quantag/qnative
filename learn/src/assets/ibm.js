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
      var c = { apikey: key.value.trim(), crn: crn.value.trim(), region: region.value };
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
    del.addEventListener('click', function () { forget(); token = null; key.value = ''; crn.value = ''; rem.checked = false; out.textContent = 'Forgotten.'; err.textContent = ''; });
  });
})();
