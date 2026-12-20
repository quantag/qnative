// SPDX-License-Identifier: Apache-2.0
// Copyright 2026 Quantag IT Solutions GmbH
// The simulator of Learn (learn/src/assets/learn.js) loaded in node, without a page, for the tests of Lab.
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import vm from 'node:vm';

export const root = fileURLToPath(new URL('../../', import.meta.url));
const nothing = { querySelector: () => null, querySelectorAll: () => [], addEventListener() {}, documentElement: { dataset: {} } };
const ctx = { document: nothing, window: { addEventListener() {}, document: nothing }, localStorage: { getItem: () => null }, console, Math, Float64Array };
vm.runInNewContext(readFileSync(root + 'learn/src/assets/learn.js', 'utf8').replace('window.QNativeLearn =', 'globalThis.QNativeLearn = window.QNativeLearn ='), ctx);
export const Q = ctx.QNativeLearn;
if (!Q || !Q.parse) throw new Error('learn.js did not load');
