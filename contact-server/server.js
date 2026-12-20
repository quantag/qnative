#!/usr/bin/env node
/*
 * Contact form backend of qnative.site. Plain Node.js, no dependencies.
 *
 * Listens on 127.0.0.1:PORT (default 8787); Apache forwards POST /api/contact to it.
 * Each message is appended as one CSV row to $CONTACT_DIR/messages.csv (default /var/lib/qnative-contact):
 * time (UTC), first name, last name, email, message, IP, user agent. Opens in Excel (UTF-8 BOM).
 *
 * Spam protection: hidden honeypot field "website", minimum fill time 3 s, same-site Origin,
 * body size limit, 5 messages per IP per hour.
 */
'use strict';
const http = require('http');
const fs = require('fs');
const path = require('path');

const PORT = parseInt(process.env.PORT || '8787', 10);
const HOST = process.env.HOST || '127.0.0.1';
const DIR = process.env.CONTACT_DIR || '/var/lib/qnative-contact';
const FILE = path.join(DIR, 'messages.csv');
const ALLOWED_HOSTS = (process.env.ALLOWED_HOSTS || 'qnative.site,www.qnative.site').split(',').map(s => s.trim().toLowerCase());
const MAX_BODY = 20000;
const RATE_MAX = 5, RATE_WINDOW = 3600 * 1000;

fs.mkdirSync(DIR, { recursive: true, mode: 0o700 });
const rate = new Map();   // ip -> [timestamps]; in memory, resets on restart

function send(res, code, obj) {
  res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' });
  res.end(JSON.stringify(obj));
}

function field(o, name, max) {
  let v = o && typeof o[name] === 'string' ? o[name].trim() : '';
  v = v.replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, '');
  return Array.from(v).slice(0, max).join('');
}

// CSV cell; a leading = + - @ is prefixed with ' so Excel does not run it as a formula.
function cell(v) {
  v = String(v);
  if (/^[=+\-@\t\r]/.test(v)) v = "'" + v;
  return /[",\r\n]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
}

function clientIp(req) {
  const xff = (req.headers['x-forwarded-for'] || '').split(',').pop().trim();   // Apache appends the real client last
  return xff || req.socket.remoteAddress || '';
}

const EMAIL = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;

const server = http.createServer((req, res) => {
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return send(res, 405, { ok: false, error: 'POST only' }); }

  const origin = req.headers.origin;
  if (origin) {
    let host = '';
    try { host = new URL(origin).hostname.toLowerCase(); } catch (e) { /* bad origin */ }
    if (!ALLOWED_HOSTS.includes(host)) return send(res, 403, { ok: false, error: 'Forbidden' });
  }

  let size = 0; const chunks = [];
  req.on('data', c => {
    size += c.length;
    if (size > MAX_BODY) { send(res, 413, { ok: false, error: 'Too large' }); req.destroy(); return; }
    chunks.push(c);
  });
  req.on('end', () => {
    if (res.writableEnded) return;
    const raw = Buffer.concat(chunks).toString('utf8');
    let input = null;
    try { input = JSON.parse(raw); } catch (e) { input = Object.fromEntries(new URLSearchParams(raw)); }

    const first = field(input, 'firstName', 100), last = field(input, 'lastName', 100);
    const email = field(input, 'email', 200), message = field(input, 'message', 5000);
    const trap = field(input, 'website', 200);
    const elapsed = Number(input && input.elapsed) || 0;

    if (trap || (elapsed > 0 && elapsed < 3000)) return send(res, 200, { ok: true });   // bot: store nothing
    if (first.length < 2 || last.length < 2 || message.length < 10 || !EMAIL.test(email)) {
      return send(res, 422, { ok: false, error: 'Invalid input' });
    }

    const ip = clientIp(req), now = Date.now();
    const times = (rate.get(ip) || []).filter(t => t > now - RATE_WINDOW);
    if (times.length >= RATE_MAX) return send(res, 429, { ok: false, error: 'Too many messages, please try later' });
    times.push(now); rate.set(ip, times);

    let header = '';
    if (!fs.existsSync(FILE)) header = '\uFEFF' + ['time_utc', 'first_name', 'last_name', 'email', 'message', 'ip', 'user_agent'].join(',') + '\r\n';
    const row = [new Date(now).toISOString().replace('T', ' ').slice(0, 19), first, last, email, message, ip,
                 (req.headers['user-agent'] || '').slice(0, 300)].map(cell).join(',') + '\r\n';
    fs.appendFile(FILE, header + row, { mode: 0o600 }, err => {
      if (err) { console.error('contact: cannot write ' + FILE + ': ' + err.message); return send(res, 500, { ok: false, error: 'Storage unavailable' }); }
      console.log('contact: message from ' + email);
      send(res, 200, { ok: true });
    });
  });
});

// Drop old rate-limit entries once an hour.
setInterval(() => {
  const cut = Date.now() - RATE_WINDOW;
  for (const [ip, t] of rate) { const k = t.filter(x => x > cut); if (k.length) rate.set(ip, k); else rate.delete(ip); }
}, RATE_WINDOW).unref();

server.listen(PORT, HOST, () => console.log('qnative contact form on ' + HOST + ':' + PORT + ', writing ' + FILE));
