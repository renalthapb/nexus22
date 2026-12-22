'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const ai = require('../../static/ai-generator.js');

const validMarkdown = '# Cyber Blitz\n- Edisi: 246\n- Tanggal: 2026-12-01\n\n## Isu pertama\n';

function jsonResponse(payload, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    async json() { return payload; },
  };
}

test('buildPrompt includes editorial instructions and every selected issue', () => {
  const metadata = {
    edisi: '250',
    tanggal: '2026-12-01',
    isu: [
      { judul: 'Insiden pertama', sumber: 'Media A', url: 'https://a.example/1' },
      { judul: 'Insiden kedua', sumber: 'Media B', url: 'https://b.example/2' },
    ],
  };
  const prompt = ai.buildPrompt('INSTRUKSI EDITORIAL\nTEMPLATE MARKDOWN', metadata);
  assert.match(prompt, /INSTRUKSI EDITORIAL/);
  assert.match(prompt, /TEMPLATE MARKDOWN/);
  assert.match(prompt, /Insiden pertama/);
  assert.match(prompt, /Insiden kedua/);
  assert.match(prompt, /https:\/\/b\.example\/2/);
  assert.ok(prompt.endsWith(ai.LENGTH_REMINDER));
});

test('generateWithGemini posts the complete prompt to the same-origin backend', async () => {
  let requestUrl = '';
  let requestOptions = null;
  const progress = [];
  const result = await ai.generateWithGemini({
    prompt: 'full editorial prompt',
    metadata: { edisi: '245', tanggal: '2026-12-01' },
    fetchImpl: async (url, options) => {
      requestUrl = url;
      requestOptions = options;
      return jsonResponse({ markdown: validMarkdown, model: 'gemini-4-neon', filename: 'Cyber-Blitz_245_2026-12-01.md' });
    },
    onProgress: item => progress.push(item),
  });
  assert.equal(requestUrl, './api/generate-markdown');
  assert.equal(requestOptions.method, 'POST');
  assert.equal(requestOptions.headers['Content-Type'], 'application/json');
  assert.deepEqual(JSON.parse(requestOptions.body), { prompt: 'full editorial prompt', metadata: { edisi: '245', tanggal: '2026-12-01' } });
  assert.equal(result.markdown, validMarkdown);
  assert.equal(result.model, 'gemini-4-neon');
  assert.equal(result.filename, 'Cyber-Blitz_245_2026-12-01.md');
  assert.ok(progress.length >= 1);
});

test('generateWithGemini reports structured backend errors without object coercion', async () => {
  await assert.rejects(
    ai.generateWithGemini({
      prompt: 'prompt',
      fetchImpl: async () => jsonResponse({ error: { message: 'Quota exhausted', status: 'RESOURCE_EXHAUSTED', code: 429 } }, 502),
    }),
    error => {
      assert.match(error.message, /Quota exhausted/);
      assert.match(error.message, /RESOURCE_EXHAUSTED/);
      assert.match(error.message, /429/);
      assert.doesNotMatch(error.message, /\[object Object\]/);
      return true;
    },
  );
});

test('generateWithGemini rejects a response that is not a Cyber Blitz document', async () => {
  await assert.rejects(
    ai.generateWithGemini({ prompt: 'prompt', fetchImpl: async () => jsonResponse({ markdown: 'A short summary', model: 'gemini-4-neon', filename: 'Cyber-Blitz.md' }) }),
    /dokumen Markdown Cyber Blitz/,
  );
});

test('generateWithGemini rejects missing fetch and empty prompts', async () => {
  await assert.rejects(ai.generateWithGemini({ prompt: '   ', fetchImpl: async () => jsonResponse({}) }), /Instruksi AI kosong/);
  await assert.rejects(ai.generateWithGemini({ prompt: 'prompt', fetchImpl: false }), /fetch/);
});

test('normalizeMarkdownResponse removes only an outer Markdown fence and requires an issue', () => {
  const raw = '```markdown\n# Cyber Blitz\n\n## Isu A\nIsi.\n```';
  assert.equal(ai.normalizeMarkdownResponse(raw), '# Cyber Blitz\n\n## Isu A\nIsi.\n');
  assert.match(ai.normalizeMarkdownResponse('# Cyber Blitz — Edisi 245\n## Isu A\nIsi.'), /Edisi 245/);
  assert.throws(() => ai.normalizeMarkdownResponse('# Cyber Blitz\nBelum ada blok isu.'), /minimal satu isu/);
});

test('buildFilename sanitizes edition metadata and uses a stable date', () => {
  assert.equal(ai.buildFilename({ edisi: '245/../../x', tanggal: '2026-12-01' }), 'Cyber-Blitz_Edisi-245-x_2026-12-01.md');
  assert.equal(ai.buildFilename({}, new Date('2026-12-01T10:00:00Z')), 'Cyber-Blitz_Draft_2026-12-01.md');
});

test('downloadMarkdown creates a text/markdown blob and triggers an anchor download', () => {
  const calls = { appended: 0, clicked: 0, removed: 0, revoked: '' };
  class FakeBlob {
    constructor(parts, options) { this.parts = parts; this.options = options; }
  }
  const anchor = {
    style: {},
    click() { calls.clicked += 1; },
    remove() { calls.removed += 1; },
  };
  const documentRef = {
    body: { append() { calls.appended += 1; } },
    createElement(tag) { assert.equal(tag, 'a'); return anchor; },
  };
  const urlRef = {
    createObjectURL(blob) {
      assert.ok(blob instanceof FakeBlob);
      assert.equal(blob.options.type, 'text/markdown;charset=utf-8');
      return 'blob:cyber-blitz';
    },
    revokeObjectURL(url) { calls.revoked = url; },
  };
  ai.downloadMarkdown('# Cyber Blitz\n## Isu A\n', 'Cyber-Blitz.md', documentRef, urlRef, FakeBlob, callback => callback());
  assert.equal(anchor.download, 'Cyber-Blitz.md');
  assert.deepEqual(calls, { appended: 1, clicked: 1, removed: 1, revoked: 'blob:cyber-blitz' });
});

test('formatError extracts nested Gemini error details without exposing arbitrary values', () => {
  const message = ai.formatError({ error: { message: 'Quota exhausted', status: 'RESOURCE_EXHAUSTED', code: 429 } });
  assert.match(message, /Quota exhausted/);
  assert.match(message, /RESOURCE_EXHAUSTED/);
  assert.match(message, /429/);
  assert.doesNotMatch(message, /\[object Object\]/);
  const secret = ai.formatError({ secret_payload: 'do-not-display', trace_id: 'trace-123' });
  assert.match(secret, /trace_id/);
  assert.doesNotMatch(secret, /do-not-display/);
});
