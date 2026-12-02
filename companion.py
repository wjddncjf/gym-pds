"""Persistent, monotonic companion achievements; never based on body measurements."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo
SPECIES={'bear':'곰','hamster':'햄스터','tiger':'호랑이'}
def sync(c,stamp):
 def award(key,kind,source,xp):
  c.execute('INSERT OR IGNORE INTO companion_rewards VALUES(?,?,?,?,?)',(key,kind,source,xp,stamp))
 active=[dict(r) for r in c.execute('SELECT t.* FROM todos t LEFT JOIN plan_trash x ON x.plan_id=t.plan_id WHERE t.deleted_at IS NULL AND x.plan_id IS NULL')]
 completed={r['todo_id'] for r in c.execute('SELECT DISTINCT todo_id FROM completion_records')}
 logged={r['todo_id'] for r in c.execute('SELECT DISTINCT todo_id FROM execution_logs')}
 # Completion cycles and multiple logs never generate duplicate XP for the same todo.
 for t in active:
  if t['id'] in completed:award('complete:'+t['id'],'workout',t['id'],20)
  if t['id'] in logged:award('log:'+t['id'],'log',t['id'],10)
 for r in c.execute('SELECT r.* FROM reflections r LEFT JOIN plan_trash x ON x.plan_id=r.plan_id WHERE x.plan_id IS NULL'):
  award('reflection:'+r['plan_id'],'reflection',r['plan_id'],15)
 for r in c.execute('SELECT p.* FROM plans p LEFT JOIN plan_trash x ON x.plan_id=p.id WHERE x.plan_id IS NULL AND p.source_reflection_id IS NOT NULL'):
  award('improve:'+r['source_reflection_id'],'improvement',r['source_reflection_id'],15)
 groups={};weeks={}
 for t in active:
  groups.setdefault(t['scheduled_date'],[]).append(t)
  d=datetime.strptime(t['scheduled_date'],'%Y-%m-%d').date();mon=(d-timedelta(days=d.weekday())).isoformat()
  weeks.setdefault(mon,[]).append(t)
 for day,todos in groups.items():
  if all(t['status']=='completed' for t in todos):award('day:'+day,'day',day,10)
 for week,todos in weeks.items():
  if all(t['status']=='completed' for t in todos):award('week:'+week,'week',week,30)
 count=c.execute("SELECT COUNT(*) FROM companion_rewards WHERE kind='workout'").fetchone()[0]
 if count>=10:award('milestone:10','milestone','10',0)
def profile(c,d,stamp):
 species=d.get('species');nickname=d.get('nickname','')
 if species not in SPECIES:raise ValueError('곰·햄스터·호랑이 중에서 선택하세요')
 if not isinstance(nickname,str) or len(nickname.strip())>20:raise ValueError('이름은 20자 이내로 입력하세요')
 enabled=d.get('effects_enabled',True)
 if not isinstance(enabled,bool):raise ValueError('축하 효과 설정 오류')
 nickname=nickname.strip() or SPECIES[species]
 c.execute('INSERT INTO companion_profile VALUES(1,?,?,?,?) ON CONFLICT(id) DO UPDATE SET species=excluded.species,nickname=excluded.nickname,effects_enabled=excluded.effects_enabled,updated_at=excluded.updated_at',(species,nickname,int(enabled),stamp))
 return {'species':species}
def status(c):
 rewards=[dict(r) for r in c.execute('SELECT * FROM companion_rewards ORDER BY created_at,reward_key')]
 xp=sum(r['xp'] for r in rewards);stage=2 if xp>=360 else 1 if xp>=120 else 0
 row=c.execute('SELECT * FROM companion_profile WHERE id=1').fetchone();p=dict(row) if row else None
 return {'profile':p,'xp':xp,'stage':stage,'stage_name':['첫 만남','루틴 적응','든든한 파트너'][stage],'next_xp':[120,360,None][stage],'stage_start':[0,120,360][stage],'rewards':rewards,'badges':{'first_workout':any(r['kind']=='workout' for r in rewards),'ten_workouts':sum(r['kind']=='workout' for r in rewards)>=10,'reflection':any(r['kind']=='reflection' for r in rewards),'improvement':any(r['kind']=='improvement' for r in rewards),'weekly_finish':any(r['kind']=='week' for r in rewards)}}
