import tempfile
import unittest
from datetime import date
from pathlib import Path

from engine.settings import (
    DEFAULT_SETTINGS,
    SettingsError,
    SettingsStore,
    format_date,
    render_filename,
)


class SettingsStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.database = Path(self.temp.name) / 'settings.sqlite3'
        self.store = SettingsStore(self.database)

    def tearDown(self):
        self.temp.cleanup()

    def test_defaults_are_available(self):
        settings = self.store.get()
        self.assertEqual(settings, DEFAULT_SETTINGS)

    def test_settings_persist_between_store_instances(self):
        self.store.save({'date_format': 'yyyyMMdd', 'gemini_temperature': 0.35})
        reopened = SettingsStore(self.database)
        self.assertEqual(reopened.get()['date_format'], 'yyyyMMdd')
        self.assertEqual(reopened.get()['gemini_temperature'], 0.35)

    def test_reset_restores_all_defaults(self):
        self.store.save({'date_format': 'dd-MM-yyyy', 'gemini_top_p': 0.6})
        self.assertEqual(self.store.reset(), DEFAULT_SETTINGS)

    def test_date_formats_support_year_month_day_order(self):
        day = date(2026, 12, 1)
        self.assertEqual(format_date(day, 'yyyy-MM-dd'), '2026-12-01')
        self.assertEqual(format_date(day, 'dd-MM-yyyy'), '01-12-2026')
        self.assertEqual(format_date(day, 'MM-dd-yyyy'), '12-01-2026')
        self.assertEqual(format_date(day, 'yyyyMMdd'), '20261201')
        self.assertEqual(format_date(day, 'ddMMyyyy'), '01122026')
        self.assertEqual(format_date(day, 'yyyy_mm_dd'), '2026_12_01')

    def test_date_format_requires_each_component_once(self):
        for pattern in ('yyyy-MM', 'yyyy-yyyy-MM-dd', 'yyyy/MM/dd', 'yyyy-MM-dd HH'):
            with self.subTest(pattern=pattern):
                with self.assertRaises(SettingsError):
                    format_date(date(2026, 12, 1), pattern)

    def test_default_filenames_use_date_and_edition(self):
        day = date(2026, 12, 1)
        self.assertEqual(
            self.store.filename('html', '245', day),
            'Cyber-Blitz_2026-12-01_245.html',
        )
        self.assertEqual(
            self.store.filename('markdown', '245', day),
            'Cyber-Blitz_Edisi-245_2026-12-01.md',
        )

    def test_custom_filename_can_use_date_components(self):
        self.store.save({
            'date_format': 'yyyyMMdd',
            'html_filename_template': 'Cyber-Blitz_{yyyy}{mm}{dd}_Edisi-{edition}.html',
        })
        self.assertEqual(
            self.store.filename('html', '245', date(2026, 12, 1)),
            'Cyber-Blitz_20261201_Edisi-245.html',
        )

    def test_filename_sanitizes_edition_and_uses_draft_when_empty(self):
        day = date(2026, 12, 1)
        self.assertEqual(
            render_filename('Cyber-Blitz_{date}_{edition}.html', 'html', '245/../../x', day, 'yyyy-MM-dd'),
            'Cyber-Blitz_2026-12-01_245-x.html',
        )
        self.assertEqual(
            render_filename('Cyber-Blitz_{date}_{edition}.md', 'md', '', day, 'yyyy-MM-dd'),
            'Cyber-Blitz_2026-12-01_Draft.md',
        )

    def test_unknown_placeholders_and_path_components_are_rejected(self):
        for template in ('Cyber-Blitz_{secret}.html', '../outside_{date}.html', 'folder\\file_{date}.html', 'bad:name_{date}.html'):
            with self.subTest(template=template):
                with self.assertRaises(SettingsError):
                    self.store.save({'html_filename_template': template})

    def test_filename_template_requires_expected_extension_and_date(self):
        for template in ('Cyber-Blitz_{date}.md', 'Cyber-Blitz_{edition}.html', 'Cyber-Blitz_{date}.pdf'):
            with self.subTest(template=template):
                with self.assertRaises(SettingsError):
                    self.store.save({'html_filename_template': template})

    def test_gemini_parameters_are_limited_to_zero_through_one(self):
        for key, value in (('gemini_temperature', -0.1), ('gemini_temperature', 1.1), ('gemini_top_p', -1), ('gemini_top_p', 2)):
            with self.subTest(key=key, value=value):
                with self.assertRaises(SettingsError):
                    self.store.save({key: value})


    def test_reset_preserves_unrelated_existing_settings(self):
        with self.store._db() as db:
            db.execute("INSERT INTO settings(key,value) VALUES('legacy_feed_option','keep-me')")
        self.store.save({'date_format': 'yyyyMMdd'})
        self.store.reset()
        with self.store._db() as db:
            value = db.execute("SELECT value FROM settings WHERE key='legacy_feed_option'").fetchone()[0]
        self.assertEqual(value, 'keep-me')

    def test_custom_docx_filename_from_older_version_is_migrated(self):
        with self.store._db() as db:
            db.execute("INSERT INTO settings(key,value) VALUES('docx_filename_template','CB_{date}.docx')")
        self.assertEqual(SettingsStore(self.database).get()['html_filename_template'],'CB_{date}.html')

    def test_filename_template_rejects_format_conversion(self):
        for template in ('CB_{date!r}.html', 'CB_{date:>10}.html'):
            with self.subTest(template=template):
                with self.assertRaises(SettingsError):
                    self.store.save({'html_filename_template': template})

    def test_reserved_windows_device_names_are_prefixed(self):
        self.assertEqual(
            render_filename('CON_{date}.html', 'html', '', date(2026, 12, 1), 'yyyy-MM-dd'),
            'CON_2026-12-01.html',
        )
        self.assertEqual(
            render_filename('CON {date}.html', 'html', '', date(2026, 12, 1), 'yyyy-MM-dd'),
            'CON 2026-12-01.html',
        )

    def test_unknown_setting_keys_are_rejected(self):
        with self.assertRaises(SettingsError):
            self.store.save({'GEMINI_API_KEY': 'do-not-store-this'})


if __name__ == '__main__':
    unittest.main()
