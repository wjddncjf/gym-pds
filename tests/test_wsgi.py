import io
import json
import tempfile
import unittest
from pathlib import Path
import server
import wsgi


class WSGITest(unittest.TestCase):
    def test_persistent_api_and_static_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            original = server.DB
            server.DB = str(Path(directory) / 'gym.sqlite3')
            wsgi._ready = False
            def request(path, payload=None, origin='https://gym.example'):
                data = json.dumps(payload).encode() if payload is not None else b''
                result = []
                env = {'REQUEST_METHOD': 'POST' if payload is not None else 'GET',
                       'PATH_INFO': path, 'wsgi.input': io.BytesIO(data),
                       'CONTENT_LENGTH': str(len(data)), 'CONTENT_TYPE': 'application/json',
                       'HTTP_HOST': 'gym.example', 'HTTP_ORIGIN': origin}
                body = b''.join(wsgi.application(env, lambda status, headers: result.append((status, headers))))
                return result[0][0], body
            try:
                self.assertTrue(request('/')[0].startswith('200'))
                self.assertTrue(request('/core.js')[0].startswith('200'))
                payload = {'title': '공개 배포 검증', 'start_date': '2026-12-02',
                           'end_date': '2026-12-08', 'success_criteria': '기록 저장', 'priority': 'medium'}
                status, body = request('/api/plans', payload)
                self.assertTrue(status.startswith('200'), body)
                ident = json.loads(body)['id']
                wsgi._ready = False  # Simulate worker restart; same SQLite file.
                self.assertEqual(json.loads(request('/api/state')[1])['plans'][0]['id'], ident)
                self.assertTrue(request('/api/plans', payload, 'https://other.example')[0].startswith('403'))
            finally:
                server.DB = original
                wsgi._ready = False
