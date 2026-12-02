import json,sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
class Wellness(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=s.DB;s.DB=self.tmp.name+'/test.sqlite';s.init()
 def tearDown(self):s.DB=self.old;self.tmp.cleanup()
 def call(self,path,data):
  with s.connect() as c:
   c.execute('BEGIN IMMEDIATE');return s.mutate(c,path,data)
 def state(self):
  with s.connect() as c:return s.snapshot(c)
 def workout(self,**kw):
  d=dict(title='가슴 운동',scheduled_date='2026-11-20',scheduled_time='18:30');d.update(kw);return self.call('calendar-workout',d)
 def test_calendar_creates_week_group_once_and_preserves_schedule(self):
  a=self.workout();b=self.workout(title='하체',scheduled_date='2026-11-21')
  st=self.state();self.assertEqual(len(st['plans']),1);self.assertEqual(a['plan_id'],b['plan_id']);self.assertEqual(st['plans'][0]['start_date'],'2026-11-16')
  self.assertEqual(st['workout_schedule'][0]['scheduled_time'],'18:30');self.assertEqual(st['todos'][0]['estimated_minutes'],0)
  self.workout(id=a['id'],plan_id=a['plan_id'],scheduled_time='20:00')
  self.assertEqual(len(self.state()['todos']),2);self.assertEqual(next(x for x in self.state()['workout_schedule'] if x['todo_id']==a['id'])['scheduled_time'],'20:00')
 def test_calendar_invalid_time_or_date_rolls_back(self):
  for values in [dict(scheduled_time='25:61'),dict(scheduled_time='1:30'),dict(scheduled_date='2026-02-30'),dict(due_date='2026-11-19')]:
   with self.subTest(values=values),self.assertRaises(ValueError):self.workout(**values)
  self.assertEqual(len(self.state()['plans']),0)
 def test_calendar_saves_exercises_together_and_rolls_back_invalid_set(self):
  a=self.workout(exercises=[dict(name='벤치프레스',weight=40,reps=10,sets=3),dict(name='턱걸이',weight=0,reps=8,sets=4)])
  st=self.state();self.assertEqual(len(st['workout_exercises']),2)
  self.assertTrue(all(e['todo_id']==a['id'] for e in st['workout_exercises']))
  self.assertEqual(st['workout_exercises'][0]['weight'],40)
  with self.assertRaises(ValueError):self.workout(exercises=[dict(name='스쿼트',weight=60,reps=10,sets=3),dict(name='오류',weight=-1,reps=10,sets=3)])
  self.assertEqual(self.state(),st)
 def test_home_plan_edit_replaces_exercises_without_changing_logs_or_completion(self):
  a=self.workout(exercises=[dict(name='벤치프레스',weight=40,reps=10,sets=3)])
  self.call('logs',dict(todo_id=a['id'],started_at='2026-11-20T18:30:00+09:00',ended_at='2026-11-20T19:30:00+09:00',performed_exercises=[]))
  self.call('complete',dict(id=a['id'],key='home-edit-complete'))
  before=self.state()
  self.workout(id=a['id'],plan_id=a['plan_id'],title='수정한 상체 운동',scheduled_time='20:00',replace_exercises=True,exercises=[dict(name='턱걸이',weight=0,reps=8,sets=4)])
  after=self.state();self.assertEqual(len(after['todos']),1);self.assertEqual(after['todos'][0]['status'],'completed')
  self.assertEqual([e['name'] for e in after['workout_exercises']],['턱걸이'])
  self.assertEqual(after['execution_logs'],before['execution_logs']);self.assertEqual(after['completion_records'],before['completion_records'])
  with self.assertRaises(ValueError):self.workout(id=a['id'],plan_id=a['plan_id'],replace_exercises=True,exercises=[dict(name='오류',weight=-1,reps=10,sets=3)])
  self.assertEqual(self.state(),after)
 def test_meals_optional_macros_update_export_delete(self):
  mid=self.call('meals',dict(record_date='2026-11-20',meal_type='lunch',food='<script>alert(1)</script>'))['id']
  meal=self.state()['meals'][0];self.assertIsNone(meal['calories']);self.assertIsNone(meal['protein'])
  self.call('meals',{**meal,'id':mid,'food':'닭가슴살','calories':200,'protein':25})
  self.assertEqual(self.state()['meals'][0]['protein'],25);self.assertEqual(len(self.state()['meals']),1)
  exported=json.loads(json.dumps(self.state()));self.assertEqual(exported['meals'][0]['id'],mid)
  self.call('delete-meal',{'id':mid});self.assertEqual(self.state()['meals'],[])
 def test_body_optional_values_uniqueness_and_validity(self):
  ident=self.call('body-metrics',dict(record_date='2026-11-20',weight=75))['id']
  self.assertIsNone(self.state()['body_metrics'][0]['muscle'])
  with self.assertRaises(ValueError):self.call('body-metrics',dict(record_date='2026-11-20',weight=74))
  self.call('body-metrics',dict(id=ident,record_date='2026-11-20',weight=74,muscle=30,height=175))
  self.assertEqual(self.state()['body_metrics'][0]['id'],ident)
  for values in [dict(weight=60,muscle=80),dict(weight=-1),dict(height=999),dict(weight=float('nan')),dict()]:
   with self.subTest(values=values),self.assertRaises(ValueError):self.call('body-metrics',dict(record_date='2026-11-21',**values))
  self.call('delete-body-metric',{'id':ident});self.assertEqual(self.state()['body_metrics'],[])
 def test_goal_validation_and_database_reopen(self):
  goal=dict(purpose='muscle_gain',start_date='2026-11-20',end_date='2026-12-20',target_weight=78,target_muscle=32)
  ident=self.call('fitness-goals',goal)['id'];before=self.state();s.init();self.assertEqual(self.state(),before)
  self.call('fitness-goals',{**goal,'id':ident,'target_weight':79});self.assertEqual(len(self.state()['fitness_goals']),1)
  for values in [dict(end_date='2026-11-19'),dict(target_muscle=90),dict(purpose='unknown')]:
   with self.subTest(values=values),self.assertRaises(ValueError):self.call('fitness-goals',{**goal,**values})
  self.call('delete-fitness-goal',{'id':ident});self.assertEqual(self.state()['fitness_goals'],[])
 def test_old_tables_are_unchanged_after_additive_migration(self):
  self.workout();before=self.state()
  with s.connect() as c:
   for table in ['workout_schedule','meals','body_metrics','fitness_goals']:c.execute('DROP TABLE '+table)
  s.init();after=self.state()
  for table in before:
   if table not in ['workout_schedule','meals','body_metrics','fitness_goals']:self.assertEqual(after[table],before[table])
if __name__=='__main__':unittest.main()
