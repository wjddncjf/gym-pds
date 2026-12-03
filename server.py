import json, os, sqlite3, uuid, math, hashlib
import wellness, demo_data, companion, threading, auth, study
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
ROOT=Path(__file__).parent
DB=os.environ.get('GYM_DB',str(ROOT/'data/gym.sqlite3'))
def now(): return datetime.now(timezone.utc).isoformat()
def uid(): return str(uuid.uuid4())
class Database(sqlite3.Connection):
 def __exit__(self,*args):
  try: return super().__exit__(*args)
  finally: self.close()
def connect(db_path=None):
 c=sqlite3.connect(db_path or DB,timeout=20,factory=Database); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
def init():
 auth.init()
 Path(DB).parent.mkdir(parents=True,exist_ok=True)
 with connect() as c:
  c.executescript((ROOT/'schema.sql').read_text());companion.sync(c,now())
DEMO_LOCK=threading.Lock()
def demo_db_path():
 path=os.environ.get('GYM_DEMO_DB',str(Path(DB).with_name('demo.sqlite3')))
 if Path(path).resolve()==Path(DB).resolve():raise ValueError('시연 DB는 실제 DB와 달라야 합니다')
 return path
def ensure_demo():
 path=demo_db_path();Path(path).parent.mkdir(parents=True,exist_ok=True)
 with DEMO_LOCK,connect(path) as c:
  c.executescript((ROOT/'schema.sql').read_text())
  c.execute('CREATE TABLE IF NOT EXISTS demo_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
  c.execute('BEGIN IMMEDIATE')
  if not c.execute("SELECT value FROM demo_meta WHERE key='seeded'").fetchone():
   demo_data.seed(c,globals());c.execute("INSERT INTO demo_meta VALUES('seeded',?)",(now(),))
  companion.sync(c,now())
  if not c.execute('SELECT id FROM companion_profile').fetchone():companion.profile(c,{'species':'hamster','nickname':'헬쑥이','effects_enabled':True},now())
 return path
def rows(c,t): return [dict(r) for r in c.execute('SELECT * FROM '+t)]
def required(d,keys):
 for k in keys:
  if not isinstance(d.get(k),str) or not d[k].strip(): raise ValueError(k+' 값을 입력하세요')
def date(s):
 if len(s)!=10: raise ValueError('날짜 형식 오류')
 return datetime.strptime(s,'%Y-%m-%d').date()
def integer(v):
 n=float(v)
 if not math.isfinite(n) or not n.is_integer() or n<0 or n>100000: raise ValueError('수치는 0~100000 범위입니다')
 return int(n)
def number(v,maximum=10000):
 n=float(v)
 if not math.isfinite(n) or not 0<=n<=maximum: raise ValueError('중량 범위 오류')
 return n
def validate_performed(value):
 if not isinstance(value,list) or len(value)>100: raise ValueError('운동 종목 목록 형식 오류')
 normalized=[]
 for item in value:
  if not isinstance(item,dict): raise ValueError('운동 종목 형식 오류')
  required(item,['name'])
  if isinstance(item.get('sets'),list):
   if not item['sets'] or len(item['sets'])>100: raise ValueError('세트는 1~100개입니다')
   sets=[]
   for entry in item['sets']:
    if not isinstance(entry,dict): raise ValueError('세트 형식 오류')
    sets.append({'weight':number(entry.get('weight',0)),'reps':integer(entry.get('reps',0))})
   normalized.append({'name':item['name'].strip(),'sets':sets})
  else:
   normalized.append({'name':item['name'].strip(),'weight':number(item.get('weight',0)),'reps':integer(item.get('reps',0)),'sets':integer(item.get('sets',0))})
 return normalized
TABLES=['plans','plan_revisions','todos','workout_exercises','execution_logs','completion_records','reflections','plan_trash','workout_schedule','meals','body_metrics','fitness_goals','companion_profile','companion_rewards']
def snapshot(c): return {t:rows(c,t) for t in TABLES}
def aggregate(s,plan,start='',end=''):
 today=datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()
 deleted_plans={p['plan_id'] for p in s.get('plan_trash',[])}
 ts=[t for t in s['todos'] if t['plan_id'] not in deleted_plans and not t['deleted_at'] and (not plan or t['plan_id']==plan) and (not start or t['scheduled_date']>=start) and (not end or t['scheduled_date']<=end)]
 ids={t['id'] for t in ts}; logs=[l for l in s['execution_logs'] if l['todo_id'] in ids]
 blocked={l['todo_id'] for l in logs if l['blocker'].strip()}
 groups={'planned':ts,'completed':[t for t in ts if t['status']=='completed'],'delayed':[t for t in ts if t['status']=='active' and t['due_date']<today],'blocked':[t for t in ts if t['id'] in blocked],'estimated':ts,'actual':logs,'difference':{'todos':ts,'logs':logs}}
 est=sum(t['estimated_minutes'] for t in ts); act=round(sum(l['actual_minutes'] for l in logs),2)
 return {'period':{'start':start,'end':end},'plan_id':plan,'values':{'planned':len(ts),'completed':len(groups['completed']),'delayed':len(groups['delayed']),'blocked':len(groups['blocked']),'estimated':est,'actual':act,'difference':round(act-est,2)},'evidence':groups,'today':today}
def _mutate(c,path,d):
 if not isinstance(d,dict): raise ValueError('요청은 객체여야 합니다')
 for k,v in d.items():
  if isinstance(v,str) and len(v)>20000: raise ValueError('입력값이 너무 깁니다')
 stamp=now()
 if path=='companion-profile':return companion.profile(c,d,stamp)
 if path in ['calendar-workout','meals','body-metrics','fitness-goals','delete-meal','delete-body-metric','delete-fitness-goal']:
  return wellness.mutate(c,path,d,globals())
 if path in ('delete-plan','restore-plan'):
  required(d,['id'])
  if not c.execute('SELECT id FROM plans WHERE id=?',(d['id'],)).fetchone(): raise ValueError('계획 없음')
  if path=='delete-plan': c.execute('INSERT OR IGNORE INTO plan_trash VALUES(?,?)',(d['id'],stamp))
  else: c.execute('DELETE FROM plan_trash WHERE plan_id=?',(d['id'],))
  return {'id':d['id']}
 # Archived plans and their children cannot be edited through stale screens/API calls.
 target_plan=None
 if path=='plans' and d.get('id'): target_plan=d['id']
 elif path in ('todos','reflections'): target_plan=d.get('plan_id')
 elif path in ('logs','exercises'):
  target=c.execute('SELECT plan_id FROM todos WHERE id=?',(d.get('todo_id'),)).fetchone()
  if target: target_plan=target['plan_id']
 elif path in ('delete','complete','undo','restore-todo'):
  target=c.execute('SELECT plan_id FROM todos WHERE id=?',(d.get('id'),)).fetchone()
  if target: target_plan=target['plan_id']
 elif path=='delete-exercise':
  target=c.execute('SELECT t.plan_id FROM workout_exercises e JOIN todos t ON e.todo_id=t.id WHERE e.id=?',(d.get('id'),)).fetchone()
  if target: target_plan=target['plan_id']
 if path=='todos' and d.get('id'):
  original=c.execute('SELECT plan_id FROM todos WHERE id=?',(d['id'],)).fetchone()
  if original and c.execute('SELECT plan_id FROM plan_trash WHERE plan_id=?',(original['plan_id'],)).fetchone(): raise ValueError('삭제된 계획입니다. 먼저 복원하세요.')
 if target_plan and c.execute('SELECT plan_id FROM plan_trash WHERE plan_id=?',(target_plan,)).fetchone(): raise ValueError('삭제된 계획입니다. 먼저 복원하세요.')
 if path=='plans':
  required(d,['title','start_date','end_date','success_criteria']); date(d['start_date']); date(d['end_date'])
  if d['start_date']>d['end_date']: raise ValueError('종료일은 시작일 이후여야 합니다')
  if d.get('priority') not in ['high','medium','low']: raise ValueError('우선순위 오류')
  ident=d.get('id') or uid(); old=c.execute('SELECT * FROM plans WHERE id=?',(ident,)).fetchone()
  if d.get('id') and not old: raise ValueError('계획 없음')
  source=d.get('source_reflection_id',old['source_reflection_id'] if old else None) or None; improvement=''
  if source:
   ref=c.execute('SELECT * FROM reflections WHERE id=?',(source,)).fetchone()
   if not ref: raise ValueError('출처 회고 없음')
   improvement=ref['improvement']
  if old: c.execute('INSERT INTO plan_revisions VALUES(?,?,?,?)',(uid(),ident,json.dumps(dict(old),ensure_ascii=False),stamp))
  vals=(d['title'],d['start_date'],d['end_date'],d.get('goal',''),d['priority'],d['success_criteria'],integer(d.get('estimated_minutes',0)),source,improvement,stamp)
  if old: c.execute('UPDATE plans SET title=?,start_date=?,end_date=?,goal=?,priority=?,success_criteria=?,estimated_minutes=?,source_reflection_id=?,improvement=?,updated_at=? WHERE id=?',vals+(ident,))
  else: c.execute('INSERT INTO plans VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(ident,)+vals[:-1]+(stamp,stamp))
  return {'id':ident}
 if path=='todos':
  required(d,['plan_id','title','scheduled_date','due_date']); date(d['scheduled_date']); date(d['due_date'])
  if d.get('priority') not in ['high','medium','low']: raise ValueError('우선순위 오류')
  if d['due_date']<d['scheduled_date']: raise ValueError('마감일은 예정일 이후여야 합니다')
  ident=d.get('id') or uid(); old=c.execute('SELECT * FROM todos WHERE id=? AND deleted_at IS NULL',(ident,)).fetchone()
  vals=(d['plan_id'],d['title'],d['scheduled_date'],d['due_date'],d.get('body_part',''),d['priority'],d.get('tags',''),integer(d.get('estimated_minutes',0)),stamp)
  if d.get('id') and not old: raise ValueError('운동 일정 없음')
  if old: c.execute('UPDATE todos SET plan_id=?,title=?,scheduled_date=?,due_date=?,body_part=?,priority=?,tags=?,estimated_minutes=?,updated_at=? WHERE id=?',vals+(ident,))
  else: c.execute('INSERT INTO todos VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?,?)',(ident,)+vals[:-1]+('active',stamp,stamp,None,0))
  return {'id':ident}
 if path=='restore-todo':
  required(d,['id'])
  if not c.execute('SELECT id FROM todos WHERE id=?',(d['id'],)).fetchone(): raise ValueError('운동 일정 없음')
  c.execute('UPDATE todos SET deleted_at=NULL,updated_at=? WHERE id=? AND deleted_at IS NOT NULL',(stamp,d['id']))
  return {'id':d['id']}
 if path=='delete':
  c.execute('UPDATE todos SET deleted_at=?,updated_at=? WHERE id=?',(stamp,stamp,d['id'])); return {}
 if path=='complete':
  required(d,['id','key']); t=c.execute('SELECT * FROM todos WHERE id=? AND deleted_at IS NULL',(d['id'],)).fetchone()
  if not t: raise ValueError('운동 일정 없음')
  prior=c.execute('SELECT * FROM completion_records WHERE request_key=?',(d['key'],)).fetchone()
  if prior:
   if prior['todo_id']!=d['id']: raise ValueError('다른 운동의 요청 키입니다')
   return {'id':prior['id'],'duplicate':True}
  if t['status']=='completed': return {'duplicate':True}
  ident=uid(); c.execute('INSERT INTO completion_records VALUES(?,?,?,?,?)',(ident,d['id'],t['completion_cycle'],d['key'],stamp)); c.execute("UPDATE todos SET status='completed',updated_at=? WHERE id=?",(stamp,d['id'])); return {'id':ident}
 if path=='undo':
  c.execute("UPDATE todos SET status='active',completion_cycle=completion_cycle+1,updated_at=? WHERE id=? AND status='completed'",(stamp,d['id'])); return {}
 if path=='logs':
  required(d,['todo_id','started_at','ended_at'])
  todo=c.execute('SELECT * FROM todos WHERE id=? AND deleted_at IS NULL',(d['todo_id'],)).fetchone()
  if not todo: raise ValueError('운동 일정 없음')
  a=datetime.fromisoformat(d['started_at']); b=datetime.fromisoformat(d['ended_at'])
  if not a.tzinfo or not b.tzinfo or b<a: raise ValueError('시간대와 시작·종료 순서를 확인하세요')
  duration=round((b-a).total_seconds()/60,2)
  performed=validate_performed(d.get('performed_exercises',[]))
  ident=d.get('id') or uid()
  values=(a.astimezone(timezone.utc).isoformat(),b.astimezone(timezone.utc).isoformat(),duration,d.get('content',''),d.get('blocker',''),json.dumps(performed,ensure_ascii=False))
  if d.get('id'):
   if not c.execute('SELECT id FROM execution_logs WHERE id=? AND todo_id=?',(ident,d['todo_id'])).fetchone(): raise ValueError('실행 기록 없음')
   c.execute('UPDATE execution_logs SET started_at=?,ended_at=?,actual_minutes=?,content=?,blocker=?,performed_exercises=? WHERE id=?',values+(ident,))
  else: c.execute('INSERT INTO execution_logs VALUES(?,?,?,?,?,?,?,?,?)',(ident,d['todo_id'])+values[:5]+(stamp,values[5]))
  return {'id':ident}
 if path=='exercises':
  required(d,['todo_id','name']); ident=d.get('id') or uid()
  todo=c.execute('SELECT id FROM todos WHERE id=? AND deleted_at IS NULL',(d['todo_id'],)).fetchone()
  if not todo: raise ValueError('운동 일정 없음')
  if d.get('id') and not c.execute('SELECT id FROM workout_exercises WHERE id=? AND todo_id=?',(ident,d['todo_id'])).fetchone(): raise ValueError('운동 종목 없음')
  vals=(d['todo_id'],d['name'],number(d.get('weight',0)),integer(d.get('reps',0)),integer(d.get('sets',0)))
  if not 0<=vals[2]<=10000: raise ValueError('중량 범위 오류')
  c.execute('INSERT INTO workout_exercises VALUES(?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,weight=excluded.weight,reps=excluded.reps,sets=excluded.sets',(ident,)+vals); return {'id':ident}
 if path=='delete-exercise': c.execute('DELETE FROM workout_exercises WHERE id=?',(d['id'],)); return {}
 if path=='reflections':
  required(d,['plan_id','improvement','start_date','end_date']); date(d['start_date']); date(d['end_date'])
  if d['end_date']<d['start_date']: raise ValueError('회고 기간 오류')
  ident=uid(); c.execute('INSERT INTO reflections VALUES(?,?,?,?,?,?,?)',(ident,d['plan_id'],d['start_date'],d['end_date'],d['improvement'],d.get('note',''),stamp)); return {'id':ident}
 raise ValueError('지원하지 않는 요청')
def mutate(c,path,d):
 result=_mutate(c,path,d)
 companion.sync(c,now())
 return result
class Handler(SimpleHTTPRequestHandler):
 def __init__(self,*a,**kw): super().__init__(*a,directory=str(ROOT/'static'),**kw)
 def log_request(self,code='-',size='-'):
  self.log_message('%s %s',self.command,code)
 def end_headers(self):
  for key,value in getattr(self,'extra_headers',[]): self.send_header(key,value)
  self.send_header('Referrer-Policy','same-origin')
  if not self.path.startswith('/api/'):
   self.send_header('Cache-Control','no-store')
  self.send_header('X-Content-Type-Options','nosniff'); self.send_header('Content-Security-Policy',"default-src 'self'; style-src 'self'; script-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"); super().end_headers()
 def reply(self,data,status=200):
  body=json.dumps(data,ensure_ascii=False).encode(); self.send_response(status); self.send_header('Content-Type','application/json; charset=utf-8'); self.send_header('Cache-Control','no-store'); self.end_headers(); self.wfile.write(body)
 def redirect_login(self):
  self.send_response(303);self.send_header('Location','/login.html');self.end_headers()
 def authenticate(self):
  self.user=auth.session(self.headers)
  return self.user
 def do_HEAD(self):
  try:self.authenticate()
  except auth.Denied:return self.redirect_login()
  return super().do_HEAD()
 def do_GET(self):
  from urllib.parse import urlparse,parse_qs
  u=urlparse(self.path)
  if u.path=='/login.html':return super().do_GET()
  if not u.path.startswith('/api/') and u.path not in ('/','/index.html','/demo','/demo/'):
   if not (u.path.endswith(('.css','.js','.png','.svg','.ico')) and '..' not in u.path):return self.reply({'error':'찾을 수 없습니다'},404)
   if 'If-Modified-Since' in self.headers:del self.headers['If-Modified-Since']
   return super().do_GET()
  try:self.authenticate()
  except auth.Denied as e:
   if u.path.startswith('/api/'):return self.reply({'error':e.message},e.status)
   return self.redirect_login()
  if u.path=='/api/auth/session':return self.reply(self.user)

  if u.path.startswith('/api/'):
   is_demo=u.path.startswith('/api/demo/');endpoint=u.path.replace('/api/demo/','/api/',1) if is_demo else u.path
   db_path=auth.prepare(self.user,is_demo)
   with connect(db_path) as c:
    c.execute('BEGIN'); s=snapshot(c)
    if endpoint=='/api/study':return self.reply(study.data(c))
    if endpoint=='/api/record':
     q=parse_qs(u.query);table=q.get('table',[''])[0];ident=q.get('id',[''])[0]
     if table not in TABLES:return self.reply({'error':'기록을 찾을 수 없습니다.'},404)
     row=c.execute('SELECT * FROM '+table+' WHERE '+('plan_id' if table=='plan_trash' else 'todo_id' if table=='workout_schedule' else 'reward_key' if table=='companion_rewards' else 'id')+'=?',(ident,)).fetchone()
     return self.reply(dict(row) if row else {'error':'기록을 찾을 수 없습니다.'},200 if row else 404)
    if endpoint=='/api/export':
     return self.reply({'schema_version':3,'timezone':'Asia/Seoul','duration_unit':'minutes','exported_at':now(),'data':s,'study':study.data(c)})
   if endpoint=='/api/companion':
    with connect(db_path) as c:return self.reply(companion.status(c))
   if endpoint=='/api/state': return self.reply(s)
   if endpoint=='/api/stats':
    q=parse_qs(u.query); start=q.get('start',[''])[0]; end=q.get('end',[''])[0]
    if q.get('plan',[''])[0] and not any(p['id']==q['plan'][0] for p in s['plans']):return self.reply({'error':'기록을 찾을 수 없습니다.'},404)
    try:
     if start: date(start)
     if end: date(end)
     if start and end and start>end: raise ValueError('기간 순서 오류')
    except (ValueError,TypeError): return self.reply({'error':'올바른 집계 기간을 선택하세요'},400)
    return self.reply(aggregate(s,q.get('plan',[''])[0],start,end))
   return self.reply({'error':'찾을 수 없습니다'},404)
  if u.path in ('/','/index.html','/demo','/demo/'):
   # One content version for all assets prevents a cached core.js/new app.js mismatch.
   assets=['style.css','core.js','calendar.js','partner.js','app.js']
   version=hashlib.sha256(b''.join((ROOT/'static'/name).read_bytes() for name in assets)).hexdigest()[:16]
   html=(ROOT/'static/index.html').read_text()
   for name in assets: html=html.replace('"'+name+'"','"/'+name+'?v='+version+'"')
   body=html.encode('utf-8')
   self.send_response(200);self.send_header('Content-Type','text/html; charset=utf-8');self.send_header('Content-Length',str(len(body)));self.end_headers();self.wfile.write(body);return
  if u.path.endswith(('.js','.css')) and 'If-Modified-Since' in self.headers:
   del self.headers['If-Modified-Since']
  super().do_GET()
 def do_POST(self):
  try:
   self.extra_headers=[]
   origin=self.headers.get('Origin')
   if origin and origin.split('://')[-1]!=self.headers.get('Host'): return self.reply({'error':'허용되지 않은 출처'},403)
   if 'application/json' not in self.headers.get('Content-Type',''): return self.reply({'error':'JSON 요청이 필요합니다'},415)
   n=int(self.headers.get('Content-Length',0))
   if n<0 or n>1000000: raise ValueError('요청이 너무 큽니다')
   d=json.loads(self.rfile.read(n),parse_constant=lambda v: (_ for _ in ()).throw(ValueError('유한한 수치만 허용됩니다')))
   if not isinstance(d,dict):raise ValueError('요청은 객체여야 합니다')
   secure=getattr(self,'secure_request',False) or self.headers.get('Host','').split(':')[0] not in ('localhost','127.0.0.1','[::1]')
   if self.path in ('/api/auth/register','/api/auth/login'):
    if self.path.endswith('register'):
     auth.throttle(self.client_address[0],str(d.get('username','')),True)
     user=auth.create_user(d.get('username'),d.get('password'))
     return self.reply({'username':user['username'],'message':'가입했습니다. 로그인해 주세요.'},201)
    token,user=auth.login(d.get('username'),d.get('password'),self.client_address[0])
    auth.logout(self.headers)
    self.extra_headers=[('Set-Cookie',auth.cookie(token,secure))]
    return self.reply(user)
   self.authenticate();auth.csrf_check(self.headers,self.user)
   if self.path=='/api/auth/logout':
    auth.logout(self.headers);self.extra_headers=[('Set-Cookie',auth.cookie('',secure))];return self.reply({'logged_out':True})
   if self.path=='/api/auth/password':
    auth.change_password(self.user,d.get('current_password'),d.get('new_password'))
    self.extra_headers=[('Set-Cookie',auth.cookie('',secure))];return self.reply({'message':'비밀번호를 변경했습니다. 다시 로그인하세요.'})
   if self.path=='/api/auth/delete-account':
    auth.delete_account(self.user,d.get('password'));self.extra_headers=[('Set-Cookie',auth.cookie('',secure))];return self.reply({'deleted':True})
   is_demo=self.path.startswith('/api/demo/');db_path=auth.prepare(self.user,is_demo)
   with connect(db_path) as c:
    c.execute('BEGIN IMMEDIATE')
    path=self.path.removeprefix('/api/demo/' if is_demo else '/api/')
    auth.authorize(c,path,d)
    if path.startswith('study-'):result=study.mutate(c,path,d,now())
    elif is_demo and path=='reset':
     demo_data.reset(c,globals());result={'reset':True}
    else:result=mutate(c,path,d)
    if not path.startswith('study-'):study.track(c,path,now())
   self.reply(result)
  except auth.Denied as e:self.reply({'error':e.message},e.status)
  except ValueError as e:self.reply({'error':str(e)},400)
  except (KeyError,TypeError,OverflowError,sqlite3.IntegrityError):self.reply({'error':'입력값을 확인하세요. 중복 기록 또는 잘못된 값이 있습니다.'},400)
  except Exception: self.reply({'error':'서버 오류입니다. 다시 시도해 주세요.'},500)
if __name__=='__main__':
 init(); ThreadingHTTPServer(('127.0.0.1' if not os.environ.get('HOST') else os.environ['HOST'],int(os.environ.get('PORT',8000))),Handler).serve_forever()
