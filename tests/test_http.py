import json,os,sys,re,hashlib,tempfile,threading,unittest,urllib.request,urllib.error
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
@unittest.skipUnless(os.environ.get('GYM_HTTP_TEST')=='1','Run with GYM_HTTP_TEST=1 and local port permission')
class HTTP(unittest.TestCase):
 def test_http_export_security_validation_restart(self):
  old=s.DB
  with tempfile.TemporaryDirectory() as tmp:
   s.DB=tmp+'/http.sqlite';s.init()
   class Quiet(s.Handler):
    def log_message(self,*args):pass
   def start():
    srv=s.ThreadingHTTPServer(('127.0.0.1',0),Quiet);thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start();return srv,thread,'http://127.0.0.1:'+str(srv.server_port)
   srv,thread,base=start()
   def request(path,data=None,headers=None):
    body=json.dumps(data).encode() if data is not None else None
    req=urllib.request.Request(base+path,data=body,headers=headers or ({'Content-Type':'application/json'} if body else {}))
    with urllib.request.urlopen(req) as r:return r.status,dict(r.headers),r.read()
   try:
    status,headers,body=request('/');self.assertEqual(status,200);self.assertIn("style-src 'self'",headers['Content-Security-Policy']);self.assertNotIn('unsafe-inline',headers['Content-Security-Policy']);self.assertIn('다른 방문자도'.encode(),body)
    version=hashlib.sha256(b''.join((s.ROOT/'static'/name).read_bytes() for name in ['style.css','core.js','calendar.js','partner.js','app.js'])).hexdigest()[:16]
    self.assertEqual(re.findall(rb'(?:style.css|core.js|calendar.js|partner.js|app.js)\?v=([0-9a-f]+)',body),[version.encode()]*5)
    self.assertEqual(headers['Cache-Control'],'no-store')
    future={'If-Modified-Since':'Wed, 01 Jan 2099 00:00:00 GMT'}
    self.assertEqual(request('/index.html',headers=future)[0],200)
    status,asset_headers,core=request('/core.js?v='+version,headers=future)
    self.assertEqual(status,200);self.assertEqual(asset_headers['Cache-Control'],'no-store');self.assertIn(b'guideProgress',core)
    p=dict(title='<script>alert("XSS")</script>',start_date='2026-01-01',end_date='2026-01-07',priority='high',success_criteria='3회',estimated_minutes=100)
    pid=json.loads(request('/api/plans',p)[2])['id'];self.assertTrue(pid)
    state=json.loads(request('/api/state')[2]);export=json.loads(request('/api/export')[2]);self.assertEqual(export['data'],state)
    demo=json.loads(request('/api/demo/state')[2]);self.assertGreater(len(demo['body_metrics']),2);self.assertGreater(len(demo['execution_logs']),3)
    self.assertTrue(demo['meals']);self.assertTrue(demo['fitness_goals']);self.assertTrue(demo['plan_revisions']);self.assertTrue(demo['reflections'])
    meal=demo['meals'][0];request('/api/demo/delete-meal',{'id':meal['id']})
    self.assertEqual(json.loads(request('/api/state')[2]),state)
    request('/api/demo/reset',{})
    self.assertGreater(len(json.loads(request('/api/demo/state')[2])['meals']),1)
    self.assertEqual(json.loads(request('/api/state')[2]),state)
    demo_page=request('/demo/')[2];self.assertIn(b'/calendar.js?v=',demo_page)

    self.assertNotIn(str(s.DB),json.dumps(export));self.assertEqual(export['duration_unit'],'minutes')
    for path in ['/data/gym.sqlite3','/.env','/../server.py']:
     with self.assertRaises(urllib.error.HTTPError) as cm:request(path)
     self.assertEqual(cm.exception.code,404);cm.exception.close()
    for path in ['/api/stats?start=bad','/api/stats?start=2026-02-01&end=2026-01-01']:
     with self.assertRaises(urllib.error.HTTPError) as cm:request(path)
     self.assertEqual(cm.exception.code,400);cm.exception.close()
    with self.assertRaises(urllib.error.HTTPError) as cm:request('/api/plans',p,{'Content-Type':'application/json','Origin':'https://other.example'})
    self.assertEqual(cm.exception.code,403);cm.exception.close()
    with self.assertRaises(urllib.error.HTTPError) as cm:request('/api/plans',[])
    self.assertEqual(cm.exception.code,400);cm.exception.close()
    srv.shutdown();srv.server_close();thread.join();s.init();srv,thread,base=start()
    self.assertEqual(json.loads(request('/api/state')[2]),state)
   finally:srv.shutdown();srv.server_close();thread.join();s.DB=old
if __name__=='__main__':unittest.main()
