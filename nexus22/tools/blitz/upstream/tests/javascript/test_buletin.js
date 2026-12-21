const test = require('node:test');
const assert = require('node:assert/strict');
const { severity } = require('../../engine/buletin.js');

test('derives CVSS severity without mistaking the version for a score', () => {
  for (const [text, expected] of [
    ['9.8 (CVSS v3.1)', 'KRITIS'], ['CVSS 3.1: 7,5', 'TINGGI'], ['2.1 (4.0)', 'RENDAH'], ['v3.1 5.3', 'SEDANG'],
    ['CVSS v3 6.5', 'SEDANG'], ['8.8/10', 'TINGGI'], ['10.0', 'KRITIS'], ['CVSS 9.8', 'KRITIS'], ['7', 'TINGGI'],
    ['CVSS:3.1/AV:N/AC:L 4.3 (5 Nov 2026)', 'SEDANG'], ['5.4 dan 9.1', 'KRITIS'],
    ['Belum tersedia', null], ['0.0', null], ['Belum tersedia (CVSS v3.1)', null],
  ]) assert.equal(severity(text), expected, text);
});
