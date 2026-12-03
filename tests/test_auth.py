import io
import json
import os
import secrets
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import auth
import server
import study
import wsgi

class Client:
    def __init__(self):self.cookie='';self.csrf=''
    def call(self,path,data=None,method=None,headers=None):
        body=json.dumps(data).encode() if data is not None else b''
        route,_,query=path.partition('?')
        env={'REQUEST_METHOD':method or ('POST' if data is not None else 'GET'),'PATH_INFO':route,'QUERY_STRING':query,
             'wsgi.input':io.BytesIO(body),'wsgi.url_scheme':'https','CONTENT_LENGTH':str(len(body)),
             'CONTENT_TYPE':'application/json','HTTP_HOST':'gym.test','HTTP_ORIGIN':'https://gym.test',
             'REMOTE_ADDR':'127.0.0.1','HTTP_COOKIE':self.cookie,'HTTP_X_CSRF_TOKEN':self.csrf}
        if headers:env.update(headers)
        result=[]
        payload=b''.join(wsgi.application(env,lambda status,h:result.append((int(status.split()[0]),dict(h)))))
        status,h=result[0]
        if 'Set-Cookie' in h:self.cookie=h['Set-Cookie'].split(';')[0]
        try:value=json.loads(payload)
        except ValueError:value=payload.decode()
        if isinstance(value,dict) and 'csrf' in value:self.csrf=value['csrf']
        return status,value,h

class Authentication(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.original=server.DB
        server.DB=self.tmp.name+'/legacy.sqlite3';wsgi._ready=False
        server.init();self.password=secrets.token_urlsafe(24);self.evidence=[];self.session_labels={}
        self.a,self.b=Client(),Client()
        for client,name in [(self.a,'account_a'),(self.b,'account_b')]:
            self.assertEqual(client.call('/api/auth/register',{'username':name,'password':self.password})[0],201)
            self.assertEqual(client.call('/api/auth/login',{'username':name,'password':self.password})[0],200)
    def tearDown(self):
        server.DB=self.original;wsgi._ready=False;self.tmp.cleanup()
    def record(self,label,client,path,data=None,expected=200,headers=None):
        sent_cookie=client.cookie
        if sent_cookie and sent_cookie not in self.session_labels:self.session_labels[sent_cookie]='검증세션-'+str(len(self.session_labels)+1)
        status,value,h=client.call(path,data,headers=headers)
        self.assertEqual(status,expected,(label,value))
        def clean(v):
            if isinstance(v,dict):return {k:('[마스킹]' if any(t in k.lower() for t in ('password','csrf','token','cookie')) else clean(x)) for k,x in v.items()}
            if isinstance(v,list):return [clean(x) for x in v]
            return v
        sent_headers={'Cookie':'gym_session=[마스킹] ('+self.session_labels[sent_cookie]+')'} if sent_cookie else {}
        if client.csrf:sent_headers['X-CSRF-Token']='[마스킹]'
        for k,v in (headers or {}).items():sent_headers[k[5:].replace('_','-')]='[없음]' if not v else ('[마스킹]' if 'CSRF' in k or 'COOKIE' in k else v)
        self.evidence.append({'검증':label,'요청':('POST' if data is not None else 'GET')+' '+path,'헤더':sent_headers,'본문':clean(data),'응답상태':status,'응답':clean(value)})
        return value
    def plan(self,client,title):
        return client.call('/api/plans',{'title':title,'start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'수행'})[1]['id']
    def test_security_and_evidence(self):
        anon=Client();status,_,h=anon.call('/')
        self.assertEqual(status,303);self.assertEqual(h['Location'],'/login.html')
        self.record('로그인 화면 공개',anon,'/login.html')
        self.record('미인증 자료 요청',anon,'/api/state',expected=401)
        self.record('중복 가입 거절',anon,'/api/auth/register',{'username':'account_a','password':self.password},400)
        one=self.record('아이디 존재/잘못된 비밀번호',anon,'/api/auth/login',{'username':'account_a','password':secrets.token_urlsafe(24)},401)
        two=self.record('없는 아이디',anon,'/api/auth/login',{'username':'missing_user','password':secrets.token_urlsafe(24)},401)
        self.assertEqual(one,two)
        with auth.db() as c:
            hashes=[r[0] for r in c.execute('SELECT password_hash FROM users ORDER BY username')]
        self.assertNotEqual(*hashes);self.assertTrue(all(self.password not in h for h in hashes))
        pa,pb=self.plan(self.a,'A의 계획'),self.plan(self.b,'B의 계획')
        for name,client,own,foreign in [('A→B',self.a,pa,pb),('B→A',self.b,pb,pa)]:
            self.record(name+' 본인 읽기 성공',client,'/api/record?table=plans&id='+own)
            self.record(name+' 본인 수정 성공',client,'/api/plans',{'id':own,'title':'A의 계획' if client is self.a else 'B의 계획','start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'수행'})
            self.record(name+' 본인 삭제 성공',client,'/api/delete-plan',{'id':own})
            self.record(name+' 본인 복원 성공',client,'/api/restore-plan',{'id':own})
            self.record(name+' 타인 읽기 거절',client,'/api/record?table=plans&id='+foreign,expected=404)
            change={'id':foreign,'title':'변조','start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'변조'}
            self.record(name+' 타인 수정 거절',client,'/api/plans',change,404)
            self.record(name+' 타인 삭제 거절',client,'/api/delete-plan',{'id':foreign},404)
            state=self.record(name+' 목록 및 URL·헤더 계정 조작',client,'/api/state?user_id='+foreign,headers={'HTTP_X_USER_ID':foreign,'HTTP_X_ACCOUNT_ID':foreign})
            self.assertEqual([p['id'] for p in state['plans']],[own]);self.assertEqual(state['plan_trash'],[])
            self.record(name+' 타인 부모에 자식 생성 거절',client,'/api/todos',{'plan_id':foreign,'title':'침입','scheduled_date':'2026-12-03','due_date':'2026-12-03','priority':'medium'},404)
        # Body-supplied owner is ignored: account derived only from session.
        self.record('본문 user_id 위조도 본인 식단에만 저장',self.a,'/api/meals',{'user_id':'account_b','food':'테스트 식사','meal_type':'lunch','record_date':'2026-12-03'})
        self.assertEqual(len(self.b.call('/api/state')[1]['meals']),0)
        self.record('CSRF 없는 쓰기 거절',self.a,'/api/delete-plan',{'id':pa},403,{'HTTP_X_CSRF_TOKEN':''})
        self.record('다른 Origin 거절',self.a,'/api/delete-plan',{'id':pa},403,{'HTTP_ORIGIN':'https://evil.test'})
        for client,title in [(self.a,'A의 계획'),(self.b,'B의 계획')]:
            s=client.call('/api/state')[1];self.assertEqual(len(s['plans']),1);self.assertEqual(s['plans'][0]['title'],title);self.assertFalse(s['plan_trash']);self.assertEqual(len(s['todos']),0)
        self.evidence.append({'검증':'양방향 거절 전후','A':{'계획':1,'일정':0,'휴지통':0},'B':{'계획':1,'일정':0,'휴지통':0},'변경없음':True})
        saved=self.a.cookie
        self.record('로그인 상태 성공',self.a,'/api/state')
        self.record('로그아웃',self.a,'/api/auth/logout',{})
        self.a.cookie=saved
        self.record('동일 쿠키 재사용 거절',self.a,'/api/state',expected=401)
        self.a.call('/api/auth/login',{'username':'account_a','password':self.password})
        old=self.a.cookie
        second=Client();second.call('/api/auth/login',{'username':'account_a','password':self.password})
        new=secrets.token_urlsafe(24)
        self.record('비밀번호 변경',self.a,'/api/auth/password',{'current_password':self.password,'new_password':new})
        self.assertEqual(second.call('/api/state')[0],401)
        self.a.cookie=old
        self.record('변경 전 세션 거절',self.a,'/api/state',expected=401)
        self.a.call('/api/auth/login',{'username':'account_a','password':new})
        self.record('새 비밀번호 로그인 후 조회',self.a,'/api/state')
        with auth.db() as c:c.execute('UPDATE sessions SET expires_at=0 WHERE token_hash=?',(auth.digest(auth.token_from({'Cookie':self.a.cookie})),))
        self.record('만료 세션 거절',self.a,'/api/state',expected=401)
        self.a.call('/api/auth/login',{'username':'account_a','password':new})
        export=self.record('본인 전체 내보내기',self.a,'/api/export')
        self.assertNotIn(pb,json.dumps(export));self.assertNotIn('password_hash',json.dumps(export))
        user=auth.session({'Cookie':self.a.cookie});folder=auth.user_path(user).parent
        self.record('계정·자료 삭제',self.a,'/api/auth/delete-account',{'password':new})
        self.assertFalse(folder.exists());self.assertEqual(len(self.b.call('/api/state')[1]['plans']),1)
        self.record('삭제한 계정의 세션 거절',self.a,'/api/state',expected=401)
        if os.environ.get('PDS_EVIDENCE')=='1':
            doc=Path('docs/T07-검증기록.md')
            doc.write_text('# T07 자동 검증 기록\n\n실제 WSGI 요청·응답을 임시 DB의 폐기용 두 계정으로 실행한 결과입니다. 실제 사용자 비밀번호나 세션 원문은 포함하지 않습니다.\n실행일: '+study.today()+'\n환경: Python '+sys.version.split()[0]+' / SQLite '+__import__('sqlite3').sqlite_version+' / stdlib scrypt(OpenSSL '+__import__('ssl').OPENSSL_VERSION+')\n\n## 같은 비밀번호의 서로 다른 저장 해시\n\n임시 계정 A: `'+hashes[0]+'`\n\n임시 계정 B: `'+hashes[1]+'`\n\n입력 비밀번호는 기록하지 않았으며 두 저장값은 다릅니다.\n\n## 요청과 응답\n\n'+ '\n\n'.join('```json\n'+json.dumps(e,ensure_ascii=False,indent=2)+'\n```' for e in self.evidence)+'\n')
    def test_reference_isolation_every_type(self):
        self.b.call('/api/demo/state')
        state=self.b.call('/api/demo/state')[1]
        for path,table in [('todos','todos'),('calendar-workout','todos'),('exercises','workout_exercises'),('logs','execution_logs'),('delete-exercise','workout_exercises'),('delete-meal','meals'),('delete-body-metric','body_metrics'),('delete-fitness-goal','fitness_goals')]:
            ident=state[table][0]['id']
            self.assertEqual(self.a.call('/api/demo/'+path,{'id':ident})[0],404)
        self.assertEqual(self.a.call('/api/plans',{'source_reflection_id':state['reflections'][0]['id']})[0],404)
    def test_study_real_dates_ordering_and_math(self):
        base=datetime(2026,12,3,tzinfo=timezone.utc)
        start={'question':'규칙 변경이 하루 완료 수에 영향을 줄까?','rule':'하루 일정 2개'}
        with patch('server.now',return_value=base.isoformat()):
            self.assertEqual(self.a.call('/api/study-start',start)[0],200)
        self.assertEqual(self.a.call('/api/study-start',start)[0],400)
        self.assertEqual(self.a.call('/api/study')[1]['days'],[])
        for i in range(5):
            day=(base+timedelta(days=i)).date().isoformat()
            if i==2:
                with patch('server.now',return_value=(base+timedelta(days=i)).isoformat()):
                    self.assertEqual(self.a.call('/api/study-change',{'rule':'하루 일정 1개','reason':'첫 이틀을 보고 조정'})[0],200)
                    self.assertEqual(self.a.call('/api/study-change',{'rule':'다른 규칙','reason':'추가'})[0],400)
            with patch('study.today',return_value=day),patch('server.now',return_value=(base+timedelta(days=i,hours=1)).isoformat()):
                # Ordinary diary entries are the only activity; no daily confirmation.
                self.a.call('/api/meals',{'record_date':day,'food':'실제 식단 테스트','meal_type':'lunch'})
                for count in range([2,0,3,1,4][i]):
                    ident=self.a.call('/api/calendar-workout',{'title':'테스트','scheduled_date':day})[1]['id']
                    self.a.call('/api/complete',{'id':ident,'key':secrets.token_hex(16)})
                self.assertEqual(self.a.call('/api/study-day',{})[0],400)
        result=self.a.call('/api/study')[1]
        self.assertEqual(result['summary'],{'days':5,'total':10,'average':'2.00'})
        self.assertEqual(result['before']['average'],'1.00')
        self.assertEqual(result['after']['average'],'2.67')
        self.assertEqual(len(result['days']),5)
        self.assertEqual(result['change']['day1_id'],result['days'][0]['id'])
        self.assertEqual(result['change']['day2_id'],result['days'][1]['id'])
        self.assertGreater(result['change']['changed_at'],result['days'][1]['recorded_at'])
        self.assertLess(result['change']['changed_at'],result['days'][2]['recorded_at'])
        self.a.call('/api/undo',{'id':ident})
        self.assertEqual(self.a.call('/api/study')[1]['summary']['total'],9)
    def test_review_never_blocks_diary_and_rejects_late_rule_change(self):
        base=datetime(2026,12,3,tzinfo=timezone.utc)
        with patch('server.now',return_value=base.isoformat()):
            self.a.call('/api/study-start',{'question':'꾸준히 할 수 있을까?','rule':'하루 한 일정'})
        for i in range(6):
            stamp=(base+timedelta(days=i,hours=1)).isoformat()
            with patch('server.now',return_value=stamp):
                self.assertEqual(self.a.call('/api/calendar-workout',{'title':'평소 계획','scheduled_date':stamp[:10]})[0],200)
        result=self.a.call('/api/study')[1]
        self.assertEqual(len(result['days']),5)
        self.assertIsNone(result['change'])
        self.assertEqual(self.a.call('/api/study-change',{'rule':'나중 변경','reason':'늦음'})[0],400)
        self.assertEqual(self.b.call('/api/study')[1]['days'],[])
    def test_throttle_and_account_transfer(self):
        from scripts.account_transfer import export_account,import_account
        user=auth.session({'Cookie':self.a.cookie})
        self.plan(self.a,'이관 검증')
        archive=Path(self.tmp.name)/'transfer.zip'
        export_account('account_a',archive)
        original=server.DB
        server.DB=self.tmp.name+'/destination/legacy.sqlite3'
        try:
            import_account(archive)
            self.assertEqual(len(list((auth.root()/'users').iterdir())),1)
            self.assertEqual(self.a.call('/api/state')[0],401)  # Sessions intentionally not transferred.
            self.assertEqual(self.a.call('/api/auth/login',{'username':'account_a','password':self.password})[0],200)
            self.assertEqual(self.a.call('/api/state')[1]['plans'][0]['title'],'이관 검증')
            with self.assertRaises(ValueError):import_account(archive)
            for i in range(10):auth.throttle('separate-test-ip','separate-test-user')
            with self.assertRaises(auth.Denied) as context:auth.throttle('separate-test-ip','separate-test-user')
            self.assertEqual(context.exception.status,429)
        finally:server.DB=original
    def test_migration_preserves_ids_and_refuses_overwrite(self):
        from scripts.migrate_t06 import migrate
        with server.connect() as c:
            result=server.mutate(c,'plans',{'title':'기존 계획','start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'실행'})
        migrate('account_a')
        self.assertEqual(self.a.call('/api/state')[1]['plans'][0]['id'],result['id'])
        self.assertEqual(self.b.call('/api/state')[1]['plans'],[])
        with self.assertRaises(ValueError):migrate('account_a')

if __name__=='__main__':unittest.main()
