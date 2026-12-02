import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
import companion
class Companion(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.old=s.DB;s.DB=self.tmp.name+'/actual.sqlite';s.init()
 def tearDown(self):s.DB=self.old;self.tmp.cleanup()
 def call(self,path,data):
  with s.connect() as c:
   c.execute('BEGIN IMMEDIATE');return s.mutate(c,path,data)
 def status(self):
  with s.connect() as c:return companion.status(c)
 def workout(self,day='2026-11-20'):
  return self.call('calendar-workout',dict(title='운동',scheduled_date=day))['id']
 def log(self,tid):return self.call('logs',dict(todo_id=tid,started_at='2026-11-20T18:00:00+09:00',ended_at='2026-11-20T19:00:00+09:00'))
 def test_xp_once_despite_repeat_logs_undo_and_redo(self):
  tid=self.workout();self.log(tid);self.log(tid);self.assertEqual(self.status()['xp'],10)
  self.call('complete',{'id':tid,'key':'first'});xp=self.status()['xp'];self.assertEqual(xp,70)
  self.call('complete',{'id':tid,'key':'first'});self.call('undo',{'id':tid});self.call('complete',{'id':tid,'key':'again'})
  self.assertEqual(self.status()['xp'],xp)
  self.call('delete',{'id':tid});self.assertEqual(self.status()['xp'],xp)
  s.init();self.assertEqual(self.status()['xp'],xp)
 def test_species_switch_preserves_xp_and_earned_badges(self):
  tid=self.workout();self.call('complete',{'id':tid,'key':'one'});before=self.status()
  for species in ['bear','hamster','tiger']:
   self.call('companion-profile',dict(species=species,nickname='<script>x</script>',effects_enabled=False))
   current=self.status();self.assertEqual(current['xp'],before['xp']);self.assertEqual(current['badges'],before['badges']);self.assertEqual(current['profile']['species'],species)
  with self.assertRaises(ValueError):self.call('companion-profile',dict(species='lion'))
  with self.assertRaises(ValueError):self.call('companion-profile',dict(species='bear',nickname='x'*21))
  with self.assertRaises(ValueError):self.call('companion-profile',dict(species='bear',effects_enabled='yes'))
 def test_growth_thresholds_and_badges(self):
  for i in range(10):
   tid=self.workout();self.log(tid);self.call('complete',{'id':tid,'key':str(i)})
   if i==2:self.assertEqual(self.status()['stage'],1)
  self.assertTrue(self.status()['badges']['ten_workouts'])
  with s.connect() as c:c.execute("INSERT INTO companion_rewards VALUES('test-threshold','test','test',100,?)",(s.now(),))
  self.assertEqual(self.status()['stage'],2)
 def test_reflection_bonus_is_per_plan_and_improvement_per_source(self):
  tid=self.workout()
  with s.connect() as c:pid=c.execute('SELECT plan_id FROM todos WHERE id=?',(tid,)).fetchone()[0]
  data=dict(plan_id=pid,start_date='2026-11-16',end_date='2026-11-22',improvement='대체 운동 준비')
  rid=self.call('reflections',data)['id'];self.call('reflections',data)
  self.assertEqual(self.status()['xp'],15)
  plan=dict(title='다음 계획',start_date='2026-11-23',end_date='2026-11-29',priority='medium',success_criteria='등록 운동 수행',estimated_minutes=0,source_reflection_id=rid)
  self.call('plans',plan);self.call('plans',plan);self.assertEqual(self.status()['xp'],30)
 def test_body_changes_never_award_xp_and_demo_is_separate(self):
  self.call('body-metrics',dict(record_date='2026-11-20',weight=70,muscle=30));self.assertEqual(self.status()['xp'],0)
  path=s.ensure_demo()
  with s.connect(path) as c:
   demo=companion.status(c);self.assertGreater(demo['xp'],360);self.assertEqual(demo['profile']['species'],'hamster')
  self.assertEqual(self.status()['xp'],0);self.assertIsNone(self.status()['profile'])
if __name__=='__main__':unittest.main()
