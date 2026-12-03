"""Exercise a live deployment using two disposable accounts; redact all credentials."""
import argparse
import http.cookiejar
import json
import secrets
import time
import urllib.request
import urllib.error
from pathlib import Path

class Client:
    def __init__(self,base,name):
        self.base,self.name=base,name
        self.jar=http.cookiejar.CookieJar()
        self.opener=urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))
        self.csrf=''
    def request(self,path,data=None,expected=200):
        body=json.dumps(data).encode() if data is not None else None
        req=urllib.request.Request(self.base+path,data=body,headers={'Content-Type':'application/json','Origin':self.base,'X-CSRF-Token':self.csrf})
        try:
            with self.opener.open(req,timeout=45) as r:status,h,raw=r.status,dict(r.headers),r.read()
        except urllib.error.HTTPError as e:
            status,h,raw=e.code,dict(e.headers),e.read();e.close()
        value=json.loads(raw)
        if 'csrf' in value:self.csrf=value['csrf']
        if status!=expected:raise RuntimeError('Unexpected status '+str(status)+' for '+path)
        return status,value,h

def main(base,output):
    suffix=str(int(time.time()))
    password=secrets.token_urlsafe(32)
    a,b=Client(base,'qa_t07_a_'+suffix),Client(base,'qa_t07_b_'+suffix)
    created=[];evidence=[]
    def record(label,client,path,data=None,expected=200):
        status,value,h=client.request(path,data,expected)
        def safe(v):
            if isinstance(v,dict):return {k:('[마스킹]' if any(x in k.lower() for x in ['password','csrf','cookie','token']) else safe(val)) for k,val in v.items()}
            if isinstance(v,list):return [safe(x) for x in v]
            return v
        evidence.append({'검증':label,'계정':client.name,'요청':('POST' if data is not None else 'GET')+' '+path,'본문':safe(data),'상태':status,'응답':safe(value)})
        return value,h
    try:
        anon=Client(base,'미인증')
        record('로그인 없는 자료 요청',anon,'/api/state',expected=401)
        for client in [a,b]:
            record('폐기용 계정 가입',client,'/api/auth/register',{'username':client.name,'password':password},201);created.append(client)
            _,headers=record('로그인',client,'/api/auth/login',{'username':client.name,'password':password})
            assert all(x in headers['Set-Cookie'] for x in ['Secure','HttpOnly','SameSite=Lax'])
        plans=[]
        for client in [a,b]:
            v,_=record('본인 계획 생성',client,'/api/plans',{'title':'공개 인증 테스트','start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'검증'})
            plans.append(v['id'])
        for client,own,other in [(a,plans[0],plans[1]),(b,plans[1],plans[0])]:
            record('본인 단건 조회 성공',client,'/api/record?table=plans&id='+own)
            record('상대 단건 조회 거절',client,'/api/record?table=plans&id='+other,expected=404)
            record('상대 계획 수정 거절',client,'/api/plans',{'id':other,'title':'변조','start_date':'2026-12-03','end_date':'2026-12-09','priority':'medium','success_criteria':'변조'},404)
            record('상대 계획 삭제 거절',client,'/api/delete-plan',{'id':other},404)
            v,_=record('목록에 상대 자료 없음',client,'/api/state?user_id='+other)
            assert [p['id'] for p in v['plans']]==[own] and not v['plan_trash']
            assert v['plans'][0]['title']=='공개 인증 테스트'
        old=list(a.jar);record('로그아웃 전 성공',a,'/api/state')
        record('로그아웃',a,'/api/auth/logout',{})
        for cookie in old:a.jar.set_cookie(cookie)
        record('로그아웃 후 같은 쿠키와 같은 주소 거절',a,'/api/state',expected=401)
        a.request('/api/auth/login',{'username':a.name,'password':password})
        record('본인 전체 내보내기',a,'/api/export')
    finally:
        for client in created:
            # Only accounts created by this run, with this run's random password.
            client.request('/api/auth/login',{'username':client.name,'password':password})
            record('폐기용 계정 및 기록 삭제',client,'/api/auth/delete-account',{'password':password})
    Path(output).write_text('# T07 공개 HTTPS 서버 검증\n\n대상: '+base+'\n실행일: 2026-12-03\n계정은 이번 실행에서 생성한 폐기용 두 계정이며 검증 후 계정·자료를 삭제했습니다. 본인 실제 기록에는 접근하지 않았습니다. 쿠키·비밀번호·CSRF는 기록하지 않습니다. 로그아웃 전후 비교는 주소/메서드/쿠키가 동일합니다.\n\n'+'\n\n'.join('```json\n'+json.dumps(v,ensure_ascii=False,indent=2)+'\n```' for v in evidence)+'\n')
    print('PASS: live HTTPS login, secure cookie, bidirectional 404 isolation, logout replay 401, export; temporary accounts deleted.')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',required=True);p.add_argument('--output',default='docs/T07-공개서버검증.md');a=p.parse_args();main(a.base.rstrip('/'),a.output)
