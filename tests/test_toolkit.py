import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import toolkit


class ToolkitTests(unittest.TestCase):
    def test_status(self):
        self.assertIn('cpu_percent', toolkit.system_status())

    def test_health_invalid_url(self):
        with self.assertRaises(ValueError):
            toolkit.http_health('file:///etc/passwd')

    def test_health_success(self):
        with patch('toolkit.urllib.request.urlopen') as request:
            request.return_value.__enter__.return_value.status = 200
            self.assertEqual(toolkit.http_health('http://localhost:8000'), {'ok': True, 'status': 200})

    def test_recover_rejects_unlisted(self):
        with self.assertRaises(ValueError):
            toolkit.recover_service('unlisted', ['example'])

    def test_recover_default_no_execution(self):
        with patch('toolkit.service_status', return_value={'status': 'stopped'}), patch('toolkit.subprocess.run') as run:
            self.assertEqual(toolkit.recover_service('example', ['example'])['action'], 'would_start')
            run.assert_not_called()

    def test_running_service_unchanged(self):
        with patch('toolkit.service_status', return_value={'status': 'running'}), patch('toolkit.subprocess.run') as run:
            self.assertEqual(toolkit.recover_service('example', ['example'], True)['action'], 'none')
            run.assert_not_called()

    def test_backup(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp); source = root / 'source'; source.mkdir()
            (source / 'hello.txt').write_text('hello')
            result = toolkit.backup(source, root / 'output')
            with zipfile.ZipFile(result['archive']) as archive:
                self.assertEqual(archive.read('hello.txt'), b'hello')
            with self.assertRaises(ValueError):
                toolkit.backup(source, source / 'inside')

    def test_ollama_fixed_endpoint(self):
        with patch('toolkit.urllib.request.build_opener') as build, patch('toolkit.json.load', return_value={'response': 'hello'}):
            result = toolkit.ask_ollama('example', 'hello')
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(request.full_url, 'http://127.0.0.1:11434/api/generate')
            self.assertEqual(result['response'], 'hello')


if __name__ == '__main__':
    unittest.main()
