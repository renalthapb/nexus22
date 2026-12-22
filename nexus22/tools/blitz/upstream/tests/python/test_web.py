import base64,hashlib,json,os,re,threading,unittest,urllib.request,urllib.error,tempfile
from pathlib import Path
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from app import Handler, build_argument_parser, load_env_file
from feeds import FeedStore
from engine.settings import SettingsStore
ROOT=Path(__file__).resolve().parents[2]
class WebTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp=tempfile.TemporaryDirectory()
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        cls.server.allowed_hosts=set()
        database=Path(cls.temp.name)/'feeds.sqlite3'
        cls.server.feed_store=FeedStore(database)
        cls.server.settings_store=SettingsStore(database)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True);cls.thread.start()
        cls.base=f'http://127.0.0.1:{cls.server.server_port}'
        cls.sample=(ROOT/'engine/contoh.md').read_text(encoding='utf-8')
    @classmethod
    def tearDownClass(cls): cls.server.shutdown();cls.server.server_close();cls.thread.join();cls.temp.cleanup()
    def setUp(self): self.server.settings_store.reset()
    def post(self,path,text): return urllib.request.urlopen(urllib.request.Request(self.base+path,data=json.dumps({'markdown':text}).encode(),headers={'Content-Type':'application/json'}))
    def post_json(self,path,data): return urllib.request.urlopen(urllib.request.Request(self.base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json'}))
    def test_assets(self):
        for path in ('/','/style.css','/clipboard.js','/app.js','/ai-generator.js','/api/template','/api/example','/api/prompt','/api/guide','/api/ai-config'):
            with urllib.request.urlopen(self.base+path) as r: self.assertEqual(r.status,200);self.assertTrue(r.read())

    def test_settings_page_and_assets_are_available(self):
        with urllib.request.urlopen(self.base + '/') as response:
            html=response.read().decode('utf-8')
        self.assertIn('id="settingsView"',html)
        self.assertIn('id="navSettings"',html)
        self.assertIn('id="settingsDateFormat"',html)
        with urllib.request.urlopen(self.base + '/settings.js') as response:
            self.assertIn('previewFilename',response.read().decode('utf-8'))

    def test_clipboard_script_load_order(self):
        with urllib.request.urlopen(self.base + '/') as response:
            html = response.read().decode('utf-8')
        self.assertLess(html.index('/clipboard.js'), html.index('/app.js'))
        self.assertLess(html.index('/clipboard.js'), html.index('/feeds.js'))
        self.assertNotIn('js.puter.com', html)
        self.assertLess(html.index('/ai-generator.js'), html.index('/feeds.js'))

    def test_feed_row_has_individual_refresh_action(self):
        with urllib.request.urlopen(self.base + '/feeds.js') as response:
            script = response.read().decode('utf-8')
        self.assertIn("element('button','btn primary','Perbarui')", script)
        self.assertIn('refreshFeed(f)', script)
        self.assertIn("api('./api/feeds/refresh',{...body,progress_id:token})", script)

    def test_clipboard_permissions_policy(self):
        with urllib.request.urlopen(self.base + '/') as response:
            self.assertEqual(
                response.headers.get('Permissions-Policy'),
                'clipboard-read=(self), clipboard-write=(self)',
            )
        with urllib.request.urlopen(self.base + '/clipboard.js') as response:
            script = response.read().decode('utf-8')
        self.assertIn('document.execCommand', script)
        self.assertIn('navigator.clipboard.writeText', script)
        self.assertIn('showManual', script)

    def test_validate(self):
        with self.post('/api/validate',self.sample) as r: data=json.load(r)
        self.assertEqual([i['total'] for i in data['issues']],[13,11,8]);self.assertEqual(data['edition'],'CONTOH')
    def test_generate(self):
        with self.post('/api/generate',self.sample) as r: data=json.load(r)
        self.assertEqual(data['key'],'cb-buletin:CONTOH:2026-11-30');self.assertEqual(data['title'],'Cyber-Blitz_2026-11-30_CONTOH')
        self.assertEqual(data['body'].count('class="kartu"'),3)
    def test_bulletin_page_policy_allows_only_its_own_inline_code(self):
        with urllib.request.urlopen(self.base+'/buletin') as r: html=r.read().decode();policy=r.headers['Content-Security-Policy']
        self.assertNotIn('unsafe-inline',policy)
        for tag in ('style','script'):
            code=re.search(f'<{tag}>(.*?)</{tag}>',html,re.S).group(1)
            self.assertIn(base64.b64encode(hashlib.sha256(code.encode()).digest()).decode(),policy)
    def test_invalid(self):
        for path in ['/api/validate','/api/generate']:
            with self.assertRaises(urllib.error.HTTPError) as e: self.post(path,'invalid')
            self.assertEqual(e.exception.code,400)
    def test_cross_origin(self):
        req=urllib.request.Request(self.base+'/api/validate',data=b'{}',headers={'Origin':'https://example.com','Content-Type':'application/json'})
        with self.assertRaises(urllib.error.HTTPError) as e: urllib.request.urlopen(req)
        self.assertEqual(e.exception.code,403)
    def test_host_ip_literal_allowed_for_network_binding(self):
        host=f'192.168.1.25:{self.server.server_port}'
        req=urllib.request.Request(self.base+'/',headers={'Host':host})
        with urllib.request.urlopen(req) as response:
            self.assertEqual(response.status,200)

    def test_dns_host_requires_allowlist(self):
        host=f'cyber-blitz.example.test:{self.server.server_port}'
        req=urllib.request.Request(self.base+'/',headers={'Host':host})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code,403)
        self.server.allowed_hosts.add('cyber-blitz.example.test')
        req=urllib.request.Request(self.base+'/',headers={'Host':'cyber-blitz.example.test'})
        with urllib.request.urlopen(req) as response:
            self.assertEqual(response.status,200)
        self.server.allowed_hosts.clear()

    def test_host_wrong_port_rejected_for_ip(self):
        host=f'192.168.1.25:{self.server.server_port + 1}'
        req=urllib.request.Request(self.base+'/',headers={'Host':host})
        with self.assertRaises(urllib.error.HTTPError) as error:
            urllib.request.urlopen(req)
        self.assertEqual(error.exception.code,403)

    def test_server_defaults(self):
        args=build_argument_parser().parse_args([])
        self.assertEqual(args.host,'0.0.0.0')
        self.assertEqual(args.port,9000)

    def test_ai_config_endpoint_exposes_model_and_configured_status_without_key(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'secret-gemini-key', 'GEMINI_MODEL': 'gemini-3.8-flash'}):
            with urllib.request.urlopen(self.base + '/api/ai-config') as response:
                config = json.load(response)
        self.assertEqual(config['model'], 'gemini-3.8-flash')
        self.assertEqual(config['model_alias'], 'gemini-3.8-flash')
        self.assertTrue(config['configured'])
        self.assertNotIn('api_key', config)
        self.assertNotIn('secret-gemini-key', json.dumps(config))

    def test_ai_config_endpoint_reports_missing_key(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY': ''}, clear=False):
            with urllib.request.urlopen(self.base + '/api/ai-config') as response:
                config = json.load(response)
        self.assertEqual(config['model'], 'gemini-3.8-flash')
        self.assertFalse(config['configured'])

    def test_generate_markdown_endpoint_returns_gemini_document(self):
        expected = {'markdown': '# Cyber Blitz\n## Isu\n', 'model': 'gemini-3.8-flash'}
        with patch('app.generate_with_gemini', return_value=expected) as generate:
            with self.post_json('/api/generate-markdown', {'prompt': 'full prompt', 'metadata': {'edisi': '246', 'tanggal': '2026-12-01'}}) as response:
                data = json.load(response)
        generate.assert_called_once_with('full prompt', generation_config={'temperature': 0.2, 'topP': 0.9})
        self.assertEqual(data, {**expected, 'filename': 'Cyber-Blitz_Edisi-246_2026-12-01.md'})

    def test_generate_markdown_endpoint_rejects_missing_prompt(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post_json('/api/generate-markdown', {})
        self.assertEqual(error.exception.code, 400)

    def test_generate_markdown_endpoint_returns_safe_configuration_error(self):
        from engine.gemini import GeminiServiceError
        with patch('app.generate_with_gemini', side_effect=GeminiServiceError('GEMINI_API_KEY belum dikonfigurasi.', 503)):
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post_json('/api/generate-markdown', {'prompt': 'full prompt'})
        self.assertEqual(error.exception.code, 503)
        self.assertIn('GEMINI_API_KEY', error.exception.read().decode())


    def test_settings_endpoint_returns_global_settings_and_safe_runtime_metadata(self):
        with patch.dict(os.environ, {'GEMINI_API_KEY': 'secret-gemini-key', 'GEMINI_MODEL': 'gemini-3.8-flash'}):
            with urllib.request.urlopen(self.base + '/api/settings') as response:
                data=json.load(response)
        self.assertEqual(data['settings']['date_format'], 'yyyy-MM-dd')
        self.assertEqual(data['settings']['gemini_temperature'], 0.2)
        self.assertEqual(data['runtime']['model'], 'gemini-3.8-flash')
        self.assertTrue(data['runtime']['configured'])
        self.assertRegex(data['runtime']['preview_date'], r'^\d{4}-\d{2}-\d{2}$')
        self.assertNotIn('api_key', data['runtime'])
        self.assertNotIn('secret-gemini-key', json.dumps(data))

    def test_settings_save_persists_and_reset_restores_defaults(self):
        payload={'date_format':'yyyyMMdd','html_filename_template':'CB_{yyyy}{mm}{dd}_{edition}.html','markdown_filename_template':'CB_{date}_{edition}.md','gemini_temperature':0.35,'gemini_top_p':0.75}
        with self.post_json('/api/settings/save',payload) as response:
            saved=json.load(response)
        self.assertEqual(saved['settings'],payload)
        with urllib.request.urlopen(self.base + '/api/settings') as response:
            current=json.load(response)
        self.assertEqual(current['settings']['date_format'],'yyyyMMdd')
        with self.post_json('/api/settings/reset',{}) as response:
            reset=json.load(response)
        self.assertEqual(reset['settings']['date_format'],'yyyy-MM-dd')
        self.assertEqual(reset['settings']['gemini_temperature'],0.2)


    def test_settings_api_rejects_secret_fields(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post_json('/api/settings/save', {'GEMINI_API_KEY': 'should-never-be-stored'})
        self.assertEqual(error.exception.code, 400)
        self.assertNotIn('should-never-be-stored', json.dumps(self.server.settings_store.get()))

    def test_guide_route_uses_moved_document(self):
        with urllib.request.urlopen(self.base + '/api/guide') as response:
            content=response.read().decode('utf-8')
        self.assertIn('Cyber Blitz', content)

    def test_settings_save_rejects_invalid_date_format(self):
        with self.assertRaises(urllib.error.HTTPError) as error:
            self.post_json('/api/settings/save',{'date_format':'yyyy/MM/dd'})
        self.assertEqual(error.exception.code,400)

    def test_bulletin_title_uses_configured_filename_and_date_format(self):
        self.server.settings_store.save({'date_format':'yyyyMMdd','html_filename_template':'CyberBlitz_{yyyy}{mm}{dd}_Edisi-{edition}.html'})
        with self.post('/api/generate',self.sample) as response:
            self.assertEqual(json.load(response)['title'],'CyberBlitz_20261130_Edisi-CONTOH')

    def test_generate_markdown_returns_configured_filename_and_generation_parameters(self):
        self.server.settings_store.save({'date_format':'dd-MM-yyyy','markdown_filename_template':'CB_{edition}_{date}.md','gemini_temperature':0.45,'gemini_top_p':0.8})
        expected={'markdown':'# Cyber Blitz\n## Isu\n','model':'gemini-3.8-flash'}
        metadata={'edisi':'245','tanggal':'2026-12-01'}
        with patch('app.generate_with_gemini', return_value=expected) as generate:
            with self.post_json('/api/generate-markdown',{'prompt':'full prompt','metadata':metadata}) as response:
                data=json.load(response)
        generate.assert_called_once_with('full prompt',generation_config={'temperature':0.45,'topP':0.8})
        self.assertEqual(data['filename'],'CB_245_01-12-2026.md')

    def test_markdown_settings_api_persists_and_serves_document(self):
        original=self.server.settings_store.document('prompt')
        content=original+'\nTesting custom instructions.\n'
        try:
            with self.post_json('/api/settings/document',{'name':'prompt','content':content}) as response:
                self.assertEqual(json.load(response)['content'],content)
            with urllib.request.urlopen(self.base+'/api/prompt') as response:
                self.assertEqual(response.read().decode(),content)
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post_json('/api/settings/document',{'name':'../.env','content':'bad'})
            self.assertEqual(error.exception.code,400)
            with self.assertRaises(urllib.error.HTTPError) as error:
                self.post_json('/api/settings/document',{'name':'template','content':'# wrong'})
            self.assertEqual(error.exception.code,400)
        finally: self.server.settings_store.save_document('prompt',original)

    def test_refresh_progress_available_only_during_request(self):
        from uuid import uuid4
        token=str(uuid4()); base=self.base
        def fake_refresh(progress, feed_id=None):
            progress(2,4)
            with urllib.request.urlopen(base+'/api/feeds/progress?id='+token) as response:
                self.assertEqual(json.load(response),{'active':True,'done':2,'total':4})
            return {'refresh':{'added':0,'results':[]}}
        with patch.object(self.server.feed_store,'refresh',side_effect=fake_refresh):
            with self.post_json('/api/feeds/refresh',{'progress_id':token}) as response:
                self.assertEqual(response.status,200)
        with urllib.request.urlopen(base+'/api/feeds/progress?id='+token) as response:
            self.assertEqual(json.load(response),{'active':False})

    def test_dotenv_loader_does_not_override_process_environment(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory() as directory:
            env_file = Path(directory) / '.env'
            env_file.write_text('GEMINI_MODEL=gemini-3.5-flash\nOTHER_VALUE="hello world"\n', encoding='utf-8')
            environ = {'GEMINI_MODEL': 'gemini-3.8-flash'}
            load_env_file(env_file, environ)
        self.assertEqual(environ['GEMINI_MODEL'], 'gemini-3.8-flash')
        self.assertEqual(environ['OTHER_VALUE'], 'hello world')

if __name__=='__main__': unittest.main()
