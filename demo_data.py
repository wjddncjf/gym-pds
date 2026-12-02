"""Synthetic showcase data, exclusively for the separate demo database."""
from datetime import datetime,timedelta
from zoneinfo import ZoneInfo

def seed(c,api):
 mutate=api['mutate'];today=datetime.now(ZoneInfo('Asia/Seoul')).date()
 # A rolling 28-day story, with upcoming plans and distinct measured dates.
 first=today-timedelta(days=27)
 for i in range(28):
  day=first+timedelta(days=i)
  if i%7 in (0,2,4,5):
   part=[('가슴·삼두','벤치프레스'),('등·이두','랫풀다운'),('하체','스쿼트'),('어깨·코어','숄더프레스')][(i//2)%4]
   r=mutate(c,'calendar-workout',dict(title=part[0],scheduled_date=day.isoformat(),scheduled_time='18:30',estimated_minutes=60,body_part=part[0],tags='시연, 근력'))
   mutate(c,'exercises',dict(todo_id=r['id'],name=part[1],weight=40+(i//7)*2.5,reps=10,sets=3))
   mutate(c,'exercises',dict(todo_id=r['id'],name='마무리 스트레칭',weight=0,reps=1,sets=1))
   if i<27:
    started=day.isoformat()+'T18:30:00+09:00';ended=day.isoformat()+('T19:45:00+09:00' if i%3==0 else 'T19:30:00+09:00')
    mutate(c,'logs',dict(todo_id=r['id'],started_at=started,ended_at=ended,content='시연용 가상 수행 기록',blocker='기구 대기로 대체 종목 수행' if i%3==0 else '',performed_exercises=[{'name':part[1],'sets':[{'weight':40+(i//7)*2.5,'reps':10},{'weight':42.5+(i//7)*2.5,'reps':8},{'weight':42.5+(i//7)*2.5,'reps':8}]}]))
    if i%11!=0:mutate(c,'complete',{'id':r['id'],'key':'demo-complete-'+day.isoformat()})
  if i%2==0 or i>=23:
   weight=round(76.4-i*.035+(0.12 if i%3==0 else -.06),2);muscle=round(31.8+i*.017,2)
   mutate(c,'body-metrics',dict(record_date=day.isoformat(),height=175,weight=weight,muscle=muscle,note='시연용 가상 측정값 · 실제 인물의 건강 정보가 아닙니다'))
  if i>=20:
   for kind,food,calories,protein in [('breakfast','오트밀·우유·바나나',420,18),('lunch','현미밥·닭가슴살·샐러드',620,38),('dinner','밥·연어·채소',650,32)]:
    mutate(c,'meals',dict(record_date=day.isoformat(),meal_type=kind,food=food,calories=calories,protein=protein,carbs=65,fat=15,note='시연용 가상 식단과 영양값'))
 # Today is always populated, regardless of the rolling routine's phase.
 if not c.execute('SELECT id FROM todos WHERE scheduled_date=?',(today.isoformat(),)).fetchone():
  r=mutate(c,'calendar-workout',dict(title='가슴·삼두',scheduled_date=today.isoformat(),scheduled_time='19:00',estimated_minutes=60,body_part='가슴·삼두'))
  mutate(c,'exercises',dict(todo_id=r['id'],name='벤치프레스',weight=47.5,reps=8,sets=3))
 for n,title in [(2,'등·이두'),(4,'하체')]:mutate(c,'calendar-workout',dict(title=title,scheduled_date=(today+timedelta(days=n)).isoformat(),scheduled_time='18:30',estimated_minutes=60,body_part=title))
 mutate(c,'fitness-goals',dict(purpose='muscle_gain',start_date=first.isoformat(),end_date=(today+timedelta(days=30)).isoformat(),target_weight=75,target_muscle=34,note='시연 목표: 운동 루틴을 이어가며 신체 기록 돌아보기'))
 plans=[dict(r) for r in c.execute('SELECT * FROM plans ORDER BY start_date,id')]
 if plans:
  source=plans[max(0,len(plans)-2)]
  ref=mutate(c,'reflections',dict(plan_id=source['id'],start_date=source['start_date'],end_date=source['end_date'],note='기구 대기가 있는 날에도 대체 종목으로 운동을 이어갔다.',improvement='다음 계획에는 종목별 대체 운동을 미리 적어두기'))
  last=plans[-1];mutate(c,'plans',{**last,'source_reflection_id':ref['id'],'goal':'계획한 종목과 세트를 꾸준히 수행하기'})
  # Showcase recoverable deletion without hiding the active calendar.
  archived=mutate(c,'plans',dict(title='삭제 후 복원 연습용 계획',start_date=first.isoformat(),end_date=first.isoformat(),goal='시연',priority='low',success_criteria='복원 기능 확인',estimated_minutes=0))
  mutate(c,'delete-plan',{'id':archived['id']})
  mutate(c,'companion-profile',{'species':'hamster','nickname':'헬쑥이','effects_enabled':True})

def reset(c,api):
 c.execute('UPDATE plans SET source_reflection_id=NULL')
 for table in ['companion_rewards','companion_profile','workout_schedule','completion_records','execution_logs','workout_exercises','todos','plan_revisions','plan_trash','reflections','plans','meals','body_metrics','fitness_goals']:
  c.execute('DELETE FROM '+table)
 seed(c,api)
