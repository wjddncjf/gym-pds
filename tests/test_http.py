import http.cookiejar
import json
import os
import secrets
import sys
import tempfile
import threading
import unittest
import urllib.request
import urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

@unittest.skipUnless(os.environ.get('GYM_HTTP_TEST')=='1','Run with GYM_HTTP_TEST=1 and local port permission')
class HTTP(unittest.TestCase):
 def test_http_auth_export_and_restart(self):
  old=server.DB
  with tempfile.TemporaryDirectory() as folder:
   server.DB=folder+'/legacy.sqlite3';server.init()
   class Quiet(server.Handler):
    def log_message(self,*a):pass
   srv=server.ThreadingHTTPServer(('127.0.0.1',0),Quiet)
   thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
   base='http://127.0.0.1:'+str(srv.server_port)
   jar=http.cookiejar.CookieJar();opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(jar));csrf=''
   def request(path,data=None):
    req=urllib.request.Request(base+path,data=json.dumps(data).encode() if data is not None else None,headers={'Content-Type':'application/json','X-CSRF-Token':csrf,'Origin':base})
    with opener.open(req) as r:return r.geturl(),dict(r.headers),r.read()
   try:
    url,headers,html=request('/');self.assertTrue(url.endswith('/login.html'));self.assertNotIn(b'/api/state',html)
    password=secrets.token_urlsafe(24)
    request('/api/auth/register',{'username':'http_user','password':password})
    _,headers,body=request('/api/auth/login',{'username':'http_user','password':password});csrf=json.loads(body)['csrf']
    self.assertIn('HttpOnly',headers['Set-Cookie']);self.assertNotIn('Secure',headers['Set-Cookie'])
    request('/api/calendar-workout',{'title':'실제 HTTP 검증','scheduled_date':'2026-12-03'})
    state=json.loads(request('/api/state')[2]);export=json.loads(request('/api/export')[2]);self.assertEqual(state,export['data'])
    request('/api/auth/logout',{})
    with self.assertRaises(urllib.error.HTTPError) as e:request('/api/state')
    self.assertEqual(e.exception.code,401);e.exception.close()
   finally:
    srv.shutdown();srv.server_close();thread.join();server.DB=old
