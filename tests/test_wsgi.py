import tempfile
import unittest
from pathlib import Path
import secrets
import server
import wsgi
from test_auth import Client

class WSGITest(unittest.TestCase):
    def test_persistent_api_and_static_assets(self):
        with tempfile.TemporaryDirectory() as directory:
            original=server.DB
            server.DB=str(Path(directory)/'legacy.sqlite3');wsgi._ready=False
            try:
                client=Client();password=secrets.token_urlsafe(24)
                self.assertEqual(client.call('/')[0],303)
                self.assertEqual(client.call('/core.js')[0],200)
                self.assertEqual(client.call('/api/auth/register',{'username':'wsgi_user','password':password})[0],201)
                self.assertEqual(client.call('/api/auth/login',{'username':'wsgi_user','password':password})[0],200)
                response=client.call('/api/plans',{'title':'공개 배포 검증','start_date':'2026-12-03','end_date':'2026-12-09','success_criteria':'기록 저장','priority':'medium'})
                self.assertEqual(response[0],200,response[1]);ident=response[1]['id']
                wsgi._ready=False
                self.assertEqual(client.call('/api/state')[1]['plans'][0]['id'],ident)
                self.assertEqual(client.call('/api/delete-plan',{'id':ident},headers={'HTTP_ORIGIN':'https://other.example'})[0],403)
                cookie=client.call('/api/auth/login',{'username':'wsgi_user','password':password})[2]['Set-Cookie']
                for option in ['Secure','HttpOnly','SameSite=Lax','Max-Age=43200']:
                    self.assertIn(option,cookie)
            finally:
                server.DB=original;wsgi._ready=False
