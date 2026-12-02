import concurrent.futures, json, tempfile, unittest, sys, sqlite3
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
class Extended(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=s.DB;s.DB=self.tmp.name+'/test.sqlite';s.init()
  self.p={'title':'계획','start_date':'2026-01-01','end_date':'2026-12-31','priority':'high','success_criteria':'5회','estimated_minutes':300}
  self.pid=self.call('plans',self.p)['id']
 def tearDown(self):s.DB=self.old;self.tmp.cleanup()
 def call(self,path,data):
  with s.connect() as c:
   c.execute('BEGIN IMMEDIATE');return s.mutate(c,path,data)
 def todo(self,day='2026-01-01',**values):
  return self.call('todos',dict(plan_id=self.pid,title='운동',scheduled_date=day,due_date=day,priority='medium',estimated_minutes=60,**values))['id']
 def state(self):
  with s.connect() as c:return s.snapshot(c)
 def log(self,tid,**kw):
  d=dict(todo_id=tid,started_at='2026-01-01T18:00:00+09:00',ended_at='2026-01-01T19:15:00+09:00',performed_exercises=[{'name':'벤치프레스','sets':[{'weight':60,'reps':10},{'weight':65,'reps':8}]}]);d.update(kw);return self.call('logs',d)['id']
 def test_plan_versions_and_id(self):
  for title in ['수정1','수정2']:self.call('plans',dict(self.p,id=self.pid,title=title))
  state=self.state();self.assertEqual([json.loads(r['snapshot'])['title'] for r in state['plan_revisions']],['계획','수정1']);self.assertEqual(state['plans'][0]['id'],self.pid)
 def test_todo_crud_and_deleted_exclusion(self):
  tid=self.todo();t=self.state()['todos'][0];self.call('todos',dict(t,title='수정 운동',estimated_minutes=90))
  self.assertEqual(self.state()['todos'][0]['estimated_minutes'],90)
  self.call('complete',{'id':tid,'key':'a'});self.call('delete',{'id':tid})
  self.assertEqual(s.aggregate(self.state(),self.pid)['values'],dict(planned=0,completed=0,delayed=0,blocked=0,estimated=0,actual=0,difference=0))
 def test_atomic_concurrent_completion_and_replay_after_undo(self):
  tid=self.todo()
  with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
   list(pool.map(lambda i:self.call('complete',{'id':tid,'key':'key'+str(i)}),range(8)))
  self.assertEqual(len(self.state()['completion_records']),1)
  self.assertEqual(s.aggregate(self.state(),self.pid)['values']['completed'],1)
  key=self.state()['completion_records'][0]['request_key'];self.call('undo',{'id':tid});self.call('complete',{'id':tid,'key':key})
  self.assertEqual(s.aggregate(self.state(),self.pid)['values']['completed'],0)
  self.call('complete',{'id':tid,'key':'fresh'});self.assertEqual(len(self.state()['completion_records']),2)
 def test_logs_edit_sets_and_plan_unchanged(self):
  tid=self.todo();before=self.state();lid=self.log(tid)
  self.log(tid,id=lid,ended_at='2026-01-01T19:30:00+09:00',blocker='대기')
  st=self.state();self.assertEqual(st['plans'],before['plans']);self.assertEqual(st['todos'],before['todos']);self.assertEqual(len(st['execution_logs']),1);self.assertEqual(st['execution_logs'][0]['actual_minutes'],90)
  self.assertEqual(json.loads(st['execution_logs'][0]['performed_exercises'])[0]['sets'][1]['weight'],65)
 def test_weekly_evidence_counts_and_time(self):
  a=self.todo();b=self.todo('2026-02-01');c=self.todo('2026-01-02')
  self.log(a,blocker='대기');self.log(a,blocker='혼잡');self.log(b);self.call('complete',{'id':a,'key':'done'})
  result=s.aggregate(self.state(),self.pid,'2026-01-01','2026-01-07')
  self.assertEqual(result['values'],dict(planned=2,completed=1,delayed=1,blocked=1,estimated=120,actual=150,difference=30))
  self.assertEqual({t['id'] for t in result['evidence']['planned']},{a,c});self.assertEqual(len(result['evidence']['actual']),2)
  self.assertEqual(sum(l['actual_minutes'] for l in result['evidence']['actual']),result['values']['actual'])
 def test_seoul_today_boundary(self):
  today=s.datetime.now(s.ZoneInfo('Asia/Seoul')).date().isoformat();self.todo(today)
  self.assertEqual(s.aggregate(self.state(),self.pid)['values']['delayed'],0)
 def test_reflection_link_persists_on_edit(self):
  rid=self.call('reflections',dict(plan_id=self.pid,start_date='2026-01-01',end_date='2026-01-07',improvement='대체 운동'))['id']
  pid=self.call('plans',dict(self.p,source_reflection_id=rid))['id'];self.call('plans',dict(self.p,id=pid,title='다음 계획 수정'))
  p=next(p for p in self.state()['plans'] if p['id']==pid);self.assertEqual(p['source_reflection_id'],rid);self.assertEqual(p['improvement'],'대체 운동')
 def test_validation(self):
  tid=self.todo()
  for kwargs in [dict(ended_at='2026-01-01T17:00:00+09:00'),dict(started_at='2026-01-01T18:00:00'),dict(performed_exercises={}),dict(performed_exercises=[dict(name='벤치',sets=[])]),dict(performed_exercises=[dict(name='벤치',sets=[dict(weight=-1,reps=8)])]),dict(performed_exercises=[dict(name='벤치',sets=[dict(weight=60,reps=1.5)])]),dict(performed_exercises=[dict(name='벤치',sets=[dict(weight=float('nan'),reps=8)])])]:
   with self.subTest(kwargs=kwargs),self.assertRaises((ValueError,TypeError)):self.log(tid,**kwargs)
  self.assertEqual(len(self.state()['execution_logs']),0)
 def test_legacy_records_and_reinit_and_export_data(self):
  tid=self.todo();self.log(tid,performed_exercises=[dict(name='벤치',weight=40,reps=8,sets=3)])
  before=self.state();s.init();self.assertEqual(self.state(),before)
  exported=json.loads(json.dumps(dict(schema_version=2,timezone='Asia/Seoul',duration_unit='minutes',data=self.state()),ensure_ascii=False));self.assertEqual(exported['data'],before)
  with s.connect() as c:self.assertEqual(list(c.execute('PRAGMA foreign_key_check')),[])
 def test_xss_payload_preserved_as_text(self):
  payload='<script>alert("XSS")</script>';self.call('plans',dict(self.p,title=payload));self.assertEqual(self.state()['plans'][-1]['title'],payload)
 def test_plan_delete_restore_preserves_all_records(self):
  tid=self.todo();self.log(tid);self.call('complete',{'id':tid,'key':'done'})
  self.call('reflections',dict(plan_id=self.pid,start_date='2026-01-01',end_date='2026-01-07',improvement='개선'))
  self.call('plans',dict(self.p,id=self.pid,title='변경'))
  before=self.state();before_stats=s.aggregate(before,self.pid)
  self.call('delete-plan',{'id':self.pid});self.call('delete-plan',{'id':self.pid})
  deleted=self.state();self.assertEqual(len(deleted['plan_trash']),1)
  for table in s.TABLES:
   if table!='plan_trash':self.assertEqual(deleted[table],before[table])
  self.assertTrue(all(value==0 for value in s.aggregate(deleted,self.pid)['values'].values()))
  self.assertEqual(s.aggregate(deleted,'')['values']['planned'],0)
  for path,data in [('complete',{'id':tid,'key':'blocked'}),('plans',dict(self.p,id=self.pid)),('todos',dict(before['todos'][0])),('reflections',dict(plan_id=self.pid,start_date='2026-01-01',end_date='2026-01-07',improvement='blocked'))]:
   with self.subTest(path=path),self.assertRaises(ValueError):self.call(path,data)
  s.init();self.assertEqual(self.state(),deleted)
  self.call('restore-plan',{'id':self.pid});self.assertEqual(self.state(),before)
  self.assertEqual(s.aggregate(self.state(),self.pid),before_stats)
 def test_plan_trash_additive_migration(self):
  before=self.state()
  with s.connect() as c:c.execute('DROP TABLE plan_trash')
  s.init();self.assertEqual(self.state(),before)
  with self.assertRaises(ValueError):self.call('delete-plan',{'id':'missing'})
 def test_restore_todo_keeps_completion_logs_and_id(self):
  tid=self.todo();self.log(tid);self.call('complete',{'id':tid,'key':'restore-check'})
  before=self.state();before_stats=s.aggregate(before,self.pid)
  self.call('delete',{'id':tid});self.assertEqual(s.aggregate(self.state(),self.pid)['values']['planned'],0)
  self.call('restore-todo',{'id':tid});self.call('restore-todo',{'id':tid})
  restored=self.state();self.assertEqual(restored['todos'][0]['id'],tid);self.assertEqual(restored['todos'][0]['status'],'completed')
  self.assertIsNone(restored['todos'][0]['deleted_at']);self.assertEqual(restored['execution_logs'],before['execution_logs'])
  self.assertEqual(restored['completion_records'],before['completion_records']);self.assertEqual(s.aggregate(restored,self.pid)['values'],before_stats['values'])
  self.call('delete',{'id':tid});self.call('delete-plan',{'id':self.pid})
  with self.assertRaises(ValueError):self.call('restore-todo',{'id':tid})
  self.call('restore-plan',{'id':self.pid});self.assertIsNotNone(self.state()['todos'][0]['deleted_at'])
  self.call('restore-todo',{'id':tid});self.assertEqual(s.aggregate(self.state(),self.pid)['values'],before_stats['values'])
  with self.assertRaises(ValueError):self.call('restore-todo',{'id':'missing'})
if __name__=='__main__':unittest.main()
