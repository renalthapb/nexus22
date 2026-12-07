'use strict';

const test = require('node:test');
const assert = require('node:assert/strict');
const settings = require('../../static/settings.js');

const sampleDate = '2026-12-01';

test('formats year, month, and day in configurable order', () => {
  assert.equal(settings.formatDate(sampleDate, 'yyyy-MM-dd'), '2026-12-01');
  assert.equal(settings.formatDate(sampleDate, 'dd-MM-yyyy'), '01-12-2026');
  assert.equal(settings.formatDate(sampleDate, 'MM-dd-yyyy'), '12-01-2026');
  assert.equal(settings.formatDate(sampleDate, 'yyyyMMdd'), '20261201');
  assert.equal(settings.formatDate(sampleDate, 'ddMMyyyy'), '01122026');
});

test('rejects date formats with missing or unsafe tokens', () => {
  for (const pattern of ['yyyy-MM', 'yyyy-yyyy-MM-dd', 'yyyy/MM/dd', 'yyyy-MM-dd HH']) {
    assert.throws(() => settings.formatDate(sampleDate, pattern), /tanggal/i);
  }
});

test('previews DOCX and Markdown names with configured templates', () => {
  const values = {
    date_format: 'yyyyMMdd',
    docx_filename_template: 'Cyber-Blitz_{yyyy}{mm}{dd}_Edisi-{edition}.docx',
    markdown_filename_template: 'Cyber-Blitz_Edisi-{edition}_{date}.md',
  };
  assert.equal(
    settings.previewFilename(values.docx_filename_template, 'docx', '245', sampleDate, values.date_format),
    'Cyber-Blitz_20261201_Edisi-245.docx',
  );
  assert.equal(
    settings.previewFilename(values.markdown_filename_template, 'md', '245', sampleDate, values.date_format),
    'Cyber-Blitz_Edisi-245_20261201.md',
  );
});

test('sanitizes edition and uses Draft for an empty edition', () => {
  assert.equal(
    settings.previewFilename('CB_{date}_{edition}.md', 'md', '245/../../x', sampleDate, 'yyyy-MM-dd'),
    'CB_2026-12-01_245-x.md',
  );
  assert.equal(
    settings.previewFilename('CB_{date}_{edition}.md', 'md', '', sampleDate, 'yyyy-MM-dd'),
    'CB_2026-12-01_Draft.md',
  );
});
