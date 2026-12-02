import tempfile,unittest,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server as s
class Core(unittest.TestCase):
 def test_full_flow(self):
  with tempfile.TemporaryDirectory() as tmp:
   s.DB=tmp+'/test.sqlite';s.init()
   with s.connect() as c:
    p={'title':"<script>alert('XSS')</script>",'start_date':'2026-01-01','end_date':'2026-12-31','priority':'high','success_criteria':'3회','estimated_minutes':100}
    pid=s.mutate(c,'plans',p)['id'];s.mutate(c,'plans',{**p,'id':pid,'title':'수정'})
    self.assertEqual(json.loads(s.rows(c,'plan_revisions')[0]['snapshot'])['title'],p['title'])
    tid=s.mutate(c,'todos',{'plan_id':pid,'title':'운동','scheduled_date':'2026-01-01','due_date':'2026-01-01','priority':'high','estimated_minutes':60})['id']
    for _ in range(2):s.mutate(c,'logs',{'todo_id':tid,'started_at':'2026-01-01T10:00:00+09:00','ended_at':'2026-01-01T10:45:00+09:00','blocker':'대기'})
    a=s.aggregate(s.snapshot(c),pid);self.assertEqual(a['values'],{'planned':1,'completed':0,'delayed':1,'blocked':1,'estimated':60,'actual':90.0,'difference':30.0})
    s.mutate(c,'complete',{'id':tid,'key':'key1'});s.mutate(c,'complete',{'id':tid,'key':'key1'});s.mutate(c,'complete',{'id':tid,'key':'key2'})
    self.assertEqual(len(s.rows(c,'completion_records')),1);self.assertEqual(s.aggregate(s.snapshot(c),pid)['values']['delayed'],0)
    s.mutate(c,'undo',{'id':tid});self.assertEqual(s.aggregate(s.snapshot(c),pid)['values']['completed'],0)
    s.mutate(c,'complete',{'id':tid,'key':'key3'});self.assertEqual(len(s.rows(c,'completion_records')),2)
    rid=s.mutate(c,'reflections',{'plan_id':pid,'improvement':'대체 운동 준비','start_date':'2026-01-01','end_date':'2026-01-07'})['id']
    np=s.mutate(c,'plans',{**p,'source_reflection_id':rid})['id']
    self.assertEqual(c.execute('SELECT improvement FROM plans WHERE id=?',(np,)).fetchone()[0],'대체 운동 준비')
    s.mutate(c,'exercises',{'todo_id':tid,'name':'스쿼트','weight':40,'reps':10,'sets':3})
    with self.assertRaises(ValueError):s.mutate(c,'logs',{'todo_id':tid,'started_at':'2026-01-01T11:00:00+09:00','ended_at':'2026-01-01T10:00:00+09:00'})
   with s.connect() as c:
    self.assertEqual(len(s.rows(c,'execution_logs')),2)
    self.assertEqual(s.rows(c,'todos')[0]['estimated_minutes'],60)
    s.mutate(c,'delete',{'id':tid});self.assertEqual(s.aggregate(s.snapshot(c),pid)['values']['planned'],0)
if __name__=='__main__':unittest.main()
