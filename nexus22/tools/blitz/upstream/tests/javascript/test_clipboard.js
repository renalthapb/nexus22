'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

class FakeElement {
  constructor(tag) {
    this.tagName = tag;
    this.children = [];
    this.listeners = {};
    this.attributes = {};
    this.style = {};
    this.parentNode = null;
    this.value = '';
    this.textContent = '';
    this.hidden = false;
    this.className = '';
  }
  append(...nodes) { for (const node of nodes) { node.parentNode = this; this.children.push(node); } }
  appendChild(node) { this.append(node); return node; }
  remove() { if (this.parentNode) this.parentNode.children = this.parentNode.children.filter(node => node !== this); }
  setAttribute(key, value) { this.attributes[key] = value; }
  addEventListener(name, callback) { (this.listeners[name] ||= []).push(callback); }
  async trigger(name, event = {}) { for (const callback of this.listeners[name] || []) await callback(event); }
  focus() { this.ownerDocument.activeElement = this; }
  select() { this.selected = true; }
  setSelectionRange(start, end) { this.selection = [start, end]; }
}

function environment(execResult, clipboard, crypto) {
  const document = {
    activeElement: null,
    listeners: {},
    body: null,
    createElement(tag) { const element = new FakeElement(tag); element.ownerDocument = this; return element; },
    getElementById(id) {
      const visit = node => { if (node.id === id) return node; for (const child of node.children || []) { const found = visit(child); if (found) return found; } return null; };
      return visit(this.body);
    },
    addEventListener(name, callback) { (this.listeners[name] ||= []).push(callback); },
    removeEventListener(name, callback) { this.listeners[name] = (this.listeners[name] || []).filter(item => item !== callback); },
    execCommand() { return execResult; },
  };
  document.body = document.createElement('body');
  const window = {};
  if (crypto) window.crypto = crypto;
  const navigator = clipboard ? { clipboard } : {};
  const context = { document, window, navigator, String, Promise };
  vm.runInNewContext(fs.readFileSync(require('node:path').join(__dirname, '../../static/clipboard.js'), 'utf8'), context);
  return { document, window };
}

(async () => {
  {
    const { window } = environment(true);
    const result = await window.CBClipboard.copy('hello');
    assert.deepEqual({ ok: result.ok, method: result.method }, { ok: true, method: 'execCommand' });
  }
  {
    const { window } = environment(false);
    const result = await window.CBClipboard.copy('hello');
    assert.equal(result.ok, false);
    assert.equal(result.reason, 'unavailable');
  }
  {
    const expected = '123e4567-e89b-42d3-a456-426614174000';
    const { window } = environment(false, null, { randomUUID: () => expected });
    assert.equal(window.CBClipboard.requestId(), expected);
  }
  {
    const { window } = environment(false, null, {
      getRandomValues(bytes) {
        for (let i = 0; i < bytes.length; i += 1) bytes[i] = i;
        return bytes;
      },
    });
    const id = window.CBClipboard.requestId();
    assert.match(id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  }
  {
    const { window } = environment(false);
    const id = window.CBClipboard.requestId();
    assert.match(id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  }
  {
    const { window } = environment(false, null, {
      getRandomValues() { throw new Error('Web Crypto unavailable'); },
    });
    const id = window.CBClipboard.requestId();
    assert.match(id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  }
  {
    const { window } = environment(false, null, {
      randomUUID() { throw new Error('randomUUID unavailable'); },
      getRandomValues(bytes) { bytes.fill(7); return bytes; },
    });
    const id = window.CBClipboard.requestId();
    assert.match(id, /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/);
  }
  {
    let confirmed = 0;
    const { document, window } = environment(false);
    window.CBClipboard.showManual('prompt body', { onConfirm: async () => { confirmed += 1; } });
    const dialog = document.getElementById('clipboardFallback');
    assert.ok(dialog);
    const field = document.getElementById('');
    const find = (node, predicate) => { if (predicate(node)) return node; for (const child of node.children) { const found = find(child, predicate); if (found) return found; } return null; };
    const textarea = find(dialog, node => node.tagName === 'textarea');
    assert.equal(textarea.value, 'prompt body');
    assert.equal(textarea.selected, true);
    const confirm = find(dialog, node => node.textContent === 'Saya sudah menyalin');
    await confirm.trigger('click');
    assert.equal(confirmed, 1);
    assert.equal(document.getElementById('clipboardFallback'), null);
  }
  console.log('clipboard helper: 8 tests passed');
})().catch(error => { console.error(error); process.exitCode = 1; });
