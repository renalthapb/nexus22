"""Optional end-to-end browser test (requires Playwright + Chromium).
Run: uv run python tests/e2e/browser_e2e.py ; set CB_CHROMIUM to an installed executable if needed.
Uses fixture feeds and a temporary DB, never real external news sources.
"""
import os, sys, tempfile, threading, unittest
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from app import Handler
from feeds import FeedStore
from engine.settings import SettingsStore
from tests.python.test_feeds import fixture, ATOM


def browser_articles(data, _base):
    raw = data.encode() if isinstance(data, str) else bytes(data)
    if b'<feed' in raw:
        return [{'title': 'Imported Atom issue', 'url': 'https://example.org/story', 'published': '2026-12-01T00:00:00+00:00'}]
    return [
        {'title': f'Fixture issue {index}', 'url': f'https://news.example.org/issue-{index}', 'published': '2026-12-01T00:00:00+00:00'}
        for index in range(1, 9)
    ]

class BrowserTest(unittest.TestCase):
    def test_workflow(self):
        from playwright.sync_api import sync_playwright, expect
        with tempfile.TemporaryDirectory() as temp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            database=Path(temp)/'feeds.sqlite3'
            server.feed_store=FeedStore(database)
            server.settings_store=SettingsStore(database)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with patch.dict(os.environ, {'GEMINI_API_KEY': 'e2e-test-key', 'GEMINI_MODEL': 'gemini-3.8-flash'}), patch('feeds.fetch_feed',side_effect=fixture), patch('feeds.parse_feed',side_effect=browser_articles), sync_playwright() as p:
                    options={'headless':True,'args':['--disable-dev-shm-usage','--no-sandbox']}
                    if os.environ.get('CB_CHROMIUM'): options['executable_path']=os.environ['CB_CHROMIUM']
                    browser=p.chromium.launch(**options)
                    context=browser.new_context(permissions=['clipboard-read','clipboard-write'],viewport={'width':1440,'height':1000},accept_downloads=True)
                    page=context.new_page(); errors=[];page.on('pageerror',lambda error: errors.append(str(error)))
                    page.goto(base);page.locator('#copyPrompt').click();expect(page.locator('#toast')).to_contain_text('Instruksi AI dan template disalin.'); self.assertIn('TEMPLATE MARKDOWN',page.evaluate('navigator.clipboard.readText()'))
                    page.locator('#navFeeds').click();expect(page.locator('#feedActive')).to_have_text('8');page.locator('#refreshFeeds').click();expect(page.locator('#articleTotal')).to_have_text('8');expect(page.locator('#feedStatus')).to_contain_text('8 feed berhasil')
                    expect(page.locator('#generateMarkdown')).to_be_disabled()
                    for index in range(7): page.locator('#feedList input').nth(index).check()
                    expect(page.locator('#selectionCount')).to_have_text('7 isu dipilih');expect(page.locator('#generateMarkdown')).to_be_enabled();page.locator('#navGenerator').click();page.locator('#navFeeds').click();expect(page.locator('#selectionCount')).to_have_text('7 isu dipilih')
                    if os.environ.get('CB_SCREENSHOT'): page.screenshot(path=os.environ['CB_SCREENSHOT'],full_page=True)
                    page.locator('#promptEdition').fill('246');page.locator('#promptDate').fill('2026-12-01');page.locator('#copySelectedPrompt').click();expect(page.locator('#historyTotal')).to_have_text('7');expect(page.locator('#selectionCount')).to_have_text('0 isu dipilih');text=page.evaluate('navigator.clipboard.readText()');self.assertIn('DATA PILIHAN (JSON)',text);self.assertIn('246',text);self.assertIn('https://news.example.org/',text)
                    page.reload();page.locator('#navFeeds').click();expect(page.locator('#historyTotal')).to_have_text('7');page.locator('#historyFilter').select_option('used');expect(page.locator('#feedList')).to_contain_text('PERNAH DIPILIH');page.locator('#feedList input').first.check();page.once('dialog',lambda d:d.accept());page.locator('#copySelectedPrompt').click();expect(page.locator('#feedList')).to_contain_text('2 kali')
                    page.locator('#manageFeeds').click();page.locator('#feedName').fill('Custom RSS');page.locator('#feedUrl').fill('https://example.org/feed');page.locator('#feedFallback').fill('https://example.org/alternate');page.locator('#saveFeed').click();expect(page.locator('#feedRows')).to_contain_text('Custom RSS');expect(page.locator('#feedTotal')).to_have_text('9 sumber terdaftar');row=page.locator('.feed-row').filter(has_text='Custom RSS');expect(row).to_contain_text('https://example.org/alternate');page.once('dialog',lambda d:d.accept('https://example.org/feed'));
                    with page.expect_file_chooser() as chooser: row.get_by_role('button',name='Impor XML').click()
                    chooser.value.set_files({'name':'fixture.atom','mimeType':'application/atom+xml','buffer':ATOM});expect(page.locator('#feedStatus')).to_contain_text('1 isu baru');expect(row).to_contain_text('Impor XML');row.get_by_role('button',name='Nonaktifkan').click();expect(row).to_contain_text('NONAKTIF');row.get_by_role('button',name='Edit').click();page.locator('#feedName').fill('Custom Edited');page.locator('#saveFeed').click();expect(page.locator('#feedRows')).to_contain_text('Custom Edited');page.once('dialog',lambda d:d.accept());page.locator('.feed-row').filter(has_text='Custom Edited').get_by_role('button',name='Hapus').click();expect(page.locator('#feedTotal')).to_have_text('8 sumber terdaftar')
                    page.locator('#navGenerator').click();page.locator('#loadExample').click();expect(page.locator('#export')).to_be_enabled();
                    with page.expect_popup() as popup: page.locator('#export').click()
                    doc=popup.value;doc.on('pageerror',lambda error: errors.append(str(error)));doc.wait_for_selector('html[data-siap]')
                    expect(doc.locator('.page')).to_have_count(5);expect(doc.locator('.cve .chip')).to_have_text('KRITIS');expect(doc.locator('#peringatan')).to_be_empty()
                    # Judul singkat tersinkron, label CVSS mengikuti editan, dan editan bertahan setelah muat ulang.
                    doc.locator('.daftar [data-sync=judul-1]').fill('Judul baru');expect(doc.locator('.kartu [data-sync=judul-1]')).to_have_text('Judul baru')
                    doc.locator('[data-cvss]').fill('5.0');expect(doc.locator('.cve .chip')).to_have_text('SEDANG')
                    # Skor isu ketiga dinaikkan: total, label, urutan, nomor, dan sorotan ikut berubah; lalu dikembalikan.
                    third=doc.locator('.page.isu').filter(has=doc.locator('[data-isu="3"]'));buttons=third.locator('[data-skor]')
                    def click(index,times):
                        for _ in range(times): buttons.nth(index).click()
                    for index,times in enumerate((1,2,1,2,1)): click(index,times)
                    expect(third.locator('[data-total]')).to_have_text('15 / 15');expect(third.locator('.nomor')).to_have_text('#1')
                    expect(doc.locator('.daftar tbody tr').first).to_contain_text('SANGAT TINGGI - 15');expect(doc.locator('.kartu').first).to_have_attribute('data-isu','3')
                    for index,times in enumerate((2,1,2,1,2)): click(index,times)
                    expect(third.locator('.nomor')).to_have_text('#3');expect(doc.locator('.daftar tbody tr').last).to_contain_text('SEDANG - 8')
                    # Ukuran teks hanya berubah pada kotak terpilih dan isu tetap satu halaman.
                    box=doc.locator('#isu-2 ~ .blok [data-flow=ringkasan]');box.click()
                    for _ in range(3): doc.locator('#besar').click()
                    self.assertEqual(box.get_attribute('data-ukuran'),'115');expect(doc.locator('.page')).to_have_count(5)
                    # Isi panjang membuat halaman lanjutan; kursor tetap pada teks yang diketik, dan halaman menyatu lagi saat isi dipendekkan.
                    analysis=doc.locator('#isu-1 ~ .blok [data-flow=analisis]');analysis.click();doc.keyboard.press('Control+End')
                    for _ in range(30): doc.keyboard.press('Enter');doc.keyboard.insert_text('Kalimat tambahan. '*12)
                    expect(doc.locator('.page.lanjutan')).not_to_have_count(0);expect(doc.locator('#peringatan')).to_contain_text('Isu #1 melebihi 1 halaman');doc.keyboard.insert_text('PENANDA')
                    self.assertIn('PENANDA',doc.evaluate('getSelection().anchorNode.textContent'))
                    doc.wait_for_function("[...document.querySelectorAll('.isi')].every(c=>[...c.children].every(b=>b.getBoundingClientRect().bottom<=c.getBoundingClientRect().bottom+1.5))",timeout=5000)
                    self.assertEqual(doc.evaluate("[...document.querySelectorAll('[data-flow=analisis]')].map(n=>n.textContent).join('').split('Kalimat tambahan.').length-1"),360)
                    expect(doc.locator('#status')).to_contain_text('tersimpan');doc.reload();doc.wait_for_selector('html[data-siap]')
                    expect(doc.locator('.kartu [data-sync=judul-1]')).to_have_text('Judul baru');expect(doc.locator('.page.lanjutan')).not_to_have_count(0)
                    with doc.expect_download() as download: doc.locator('#unduh').click()
                    self.assertTrue(download.value.suggested_filename.endswith('.html'));local=Path(temp)/'buletin.html';download.value.save_as(local)
                    copy=context.new_page();copy.on('pageerror',lambda error: errors.append(str(error)));copy.goto(local.as_uri());copy.wait_for_selector('html[data-siap]')
                    self.assertEqual(copy.locator('.page').count(),doc.locator('.page').count());expect(copy.locator('.kartu [data-sync=judul-1]')).to_have_text('Judul baru')
                    pdf=copy.pdf(prefer_css_page_size=True,print_background=True);import re;self.assertEqual(len(re.findall(rb'/Type\s*/Page\b',pdf)),copy.locator('.page').count())
                    # Membuat ulang edisi yang sama tidak menimpa editan tanpa persetujuan.
                    page.once('dialog',lambda d:d.dismiss())
                    with page.expect_popup() as popup: page.locator('#export').click()
                    popup.value.wait_for_selector('html[data-siap]');expect(popup.value.locator('.kartu [data-sync=judul-1]')).to_have_text('Judul baru')
                    self.assertEqual(errors,[]);browser.close()
            finally:
                server.shutdown();server.server_close();thread.join()

    def test_manual_clipboard_fallback_and_history_confirmation(self):
        from playwright.sync_api import sync_playwright, expect
        with tempfile.TemporaryDirectory() as temp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            database=Path(temp)/'feeds.sqlite3'
            server.feed_store=FeedStore(database)
            server.settings_store=SettingsStore(database)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with patch('feeds.fetch_feed',side_effect=fixture), sync_playwright() as p:
                    options={'headless':True,'args':['--disable-dev-shm-usage','--no-sandbox']}
                    if os.environ.get('CB_CHROMIUM'): options['executable_path']=os.environ['CB_CHROMIUM']
                    browser=p.chromium.launch(**options)
                    context=browser.new_context(viewport={'width':1280,'height':900})
                    page=context.new_page()
                    page.add_init_script("Object.defineProperty(navigator,'clipboard',{configurable:true,value:undefined}); document.execCommand=()=>false;")
                    page.goto(base)
                    page.locator('#copyPrompt').click()
                    expect(page.locator('#clipboardFallback')).to_be_visible()
                    self.assertIn('TEMPLATE MARKDOWN',page.locator('.clipboard-manual-text').input_value())
                    page.get_by_role('button',name='Tutup').click()
                    page.locator('#navFeeds').click()
                    page.locator('#refreshFeeds').click()
                    expect(page.locator('#articleTotal')).to_have_text('2')
                    page.locator('#feedList input').first.check()
                    page.locator('#copySelectedPrompt').click()
                    expect(page.locator('#clipboardFallback')).to_be_visible()
                    self.assertIn('DATA PILIHAN (JSON)',page.locator('.clipboard-manual-text').input_value())
                    expect(page.locator('#historyTotal')).to_have_text('0')
                    page.get_by_role('button',name='Saya sudah menyalin').click()
                    expect(page.locator('#historyTotal')).to_have_text('1')
                    expect(page.locator('#selectionCount')).to_have_text('0 isu dipilih')
                    browser.close()
            finally:
                server.shutdown();server.server_close();thread.join()


    def test_settings_page_saves_global_settings_and_previews_filenames(self):
        from playwright.sync_api import sync_playwright, expect
        with tempfile.TemporaryDirectory() as temp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            database=Path(temp)/'feeds.sqlite3'
            server.feed_store=FeedStore(database)
            server.settings_store=SettingsStore(database)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with sync_playwright() as p:
                    options={'headless':True,'args':['--disable-dev-shm-usage','--no-sandbox']}
                    if os.environ.get('CB_CHROMIUM'): options['executable_path']=os.environ['CB_CHROMIUM']
                    browser=p.chromium.launch(**options)
                    page=browser.new_page()
                    page.goto(base)
                    page.locator('#navSettings').click()
                    expect(page.locator('#settingsStatus')).to_contain_text('berhasil dimuat')
                    page.locator('#settingsDateFormat').fill('yyyyMMdd')
                    page.locator('#settingsHtmlTemplate').fill('CB_{yyyy}{mm}{dd}_{edition}.html')
                    page.locator('#settingsMarkdownTemplate').fill('CB_{edition}_{date}.md')
                    page.locator('#settingsTemperature').fill('0.45')
                    page.locator('#settingsTopP').fill('0.8')
                    expect(page.locator('#settingsHtmlPreview')).to_contain_text('CB_')
                    expect(page.locator('#settingsMarkdownPreview')).to_contain_text('CB_245_')
                    page.locator('#settingsSave').click()
                    expect(page.locator('#settingsStatus')).to_contain_text('berhasil disimpan')
                    page.reload()
                    page.locator('#navSettings').click()
                    expect(page.locator('#settingsDateFormat')).to_have_value('yyyyMMdd')
                    expect(page.locator('#settingsTemperature')).to_have_value('0.45')
                    expect(page.locator('#settingsTopP')).to_have_value('0.8')
                    self.assertEqual(server.settings_store.get()['date_format'], 'yyyyMMdd')
                    original=server.settings_store.document('prompt')
                    page.locator('[data-edit-document=prompt]').click()
                    expect(page.locator('#templateEditor')).to_have_value(original)
                    page.locator('#templateEditor').fill(original+'\nDiscard me')
                    page.locator('#templateCancel').click()
                    self.assertEqual(server.settings_store.document('prompt'),original)
                    page.locator('[data-edit-document=prompt]').click()
                    expect(page.locator('#templateEditor')).to_have_value(original)
                    page.locator('#templateEditor').fill(original+'\nSaved instructions')
                    page.locator('#templateSave').click()
                    expect(page.locator('#templateDialog')).not_to_be_visible()
                    self.assertEqual(server.settings_store.document('prompt'),original+'\nSaved instructions')
                    browser.close()
            finally:
                server.shutdown();server.server_close();thread.join()

    def test_gemini_generation_downloads_markdown_then_records_history(self):
        from playwright.sync_api import sync_playwright, expect
        markdown = '# Cyber Blitz\n- Edisi: 246\n- Tanggal: 2026-12-01\n\n## Isu uji Gemini\nKonten hasil uji.\n'
        with tempfile.TemporaryDirectory() as temp:
            server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
            database=Path(temp)/'feeds.sqlite3'
            server.feed_store=FeedStore(database)
            server.settings_store=SettingsStore(database)
            thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
            base=f'http://127.0.0.1:{server.server_port}'
            try:
                with patch.dict(os.environ, {'GEMINI_API_KEY': 'e2e-test-key', 'GEMINI_MODEL': 'gemini-3.8-flash'}), patch('feeds.fetch_feed',side_effect=fixture), patch('app.generate_with_gemini',return_value={'markdown':markdown,'model':'gemini-3.8-flash'}), sync_playwright() as p:
                    options={'headless':True,'args':['--disable-dev-shm-usage','--no-sandbox']}
                    if os.environ.get('CB_CHROMIUM'): options['executable_path']=os.environ['CB_CHROMIUM']
                    browser=p.chromium.launch(**options)
                    context=browser.new_context(viewport={'width':1280,'height':900},accept_downloads=True)
                    page=context.new_page()
                    page.goto(base)
                    page.locator('#navFeeds').click()
                    page.locator('#refreshFeeds').click()
                    expect(page.locator('#articleTotal')).to_have_text('2')
                    page.locator('#feedList input').first.check()
                    page.locator('#promptEdition').fill('246')
                    page.locator('#promptDate').fill('2026-12-01')
                    with page.expect_download() as download_info:
                        page.locator('#generateMarkdown').click()
                    download=download_info.value
                    self.assertEqual(download.suggested_filename, 'Cyber-Blitz_Edisi-246_2026-12-01.md')
                    output=Path(temp)/download.suggested_filename
                    download.save_as(output)
                    result=output.read_text(encoding='utf-8')
                    self.assertIn('# Cyber Blitz',result)
                    self.assertIn('## Isu uji Gemini',result)
                    expect(page.locator('#historyTotal')).to_have_text('1')
                    expect(page.locator('#selectionCount')).to_have_text('0 isu dipilih')
                    browser.close()
            finally:
                server.shutdown();server.server_close();thread.join()

if __name__=='__main__': unittest.main()
