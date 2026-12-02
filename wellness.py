"""Calendar and wellness records. No generated health or nutrition prescriptions."""
from datetime import timedelta

def mutate(c,path,d,api):
 required,date,number,uid,now=api['required'],api['date'],api['number'],api['uid'],api['now']
 stamp=now()
 def optional(key,maximum=10000,minimum=0):
  value=d.get(key)
  if value is None or value=='':return None
  n=number(value,maximum)
  if n<minimum:raise ValueError(key+' 값이 너무 작습니다')
  return n
 def upsert(table,columns,values):
  ident=d.get('id') or uid()
  old=c.execute('SELECT id FROM '+table+' WHERE id=?',(ident,)).fetchone()
  if d.get('id') and not old:raise ValueError('수정할 기록이 없습니다')
  if old:c.execute('UPDATE '+table+' SET '+','.join(k+'=?' for k in columns)+',updated_at=? WHERE id=?',tuple(values)+(stamp,ident))
  else:c.execute('INSERT INTO '+table+' ('+','.join(['id']+columns+['created_at','updated_at'])+') VALUES('+','.join('?' for _ in range(len(columns)+3))+')',(ident,)+tuple(values)+(stamp,stamp))
  return {'id':ident}
 if path=='calendar-workout':
  required(d,['title','scheduled_date']);day=date(d['scheduled_date'])
  scheduled_time=d.get('scheduled_time','')
  if scheduled_time:
   from datetime import datetime
   if len(scheduled_time)!=5:raise ValueError('운동 예정 시각은 HH:MM입니다')
   datetime.strptime(scheduled_time,'%H:%M')
  exercises=d.get('exercises',[])
  if not isinstance(exercises,list) or len(exercises)>100:raise ValueError('운동 종목은 최대 100개까지 입력하세요')
  if any(not isinstance(e,dict) for e in exercises):raise ValueError('운동 종목 형식 오류')
  pid=d.get('plan_id')
  if not pid:
   found=c.execute('SELECT p.id FROM plans p LEFT JOIN plan_trash x ON p.id=x.plan_id WHERE x.plan_id IS NULL AND p.start_date<=? AND p.end_date>=? ORDER BY p.created_at DESC,p.id LIMIT 1',(d['scheduled_date'],d['scheduled_date'])).fetchone()
   if found:pid=found['id']
   else:
    start=day-timedelta(days=day.weekday());end=start+timedelta(days=6)
    pid=api['mutate'](c,'plans',{'title':f'{start.month}월 {start.day}일~{end.month}월 {end.day}일 운동 계획','start_date':start.isoformat(),'end_date':end.isoformat(),'goal':'날짜별 운동 기록','priority':'medium','success_criteria':'등록한 운동 일정 수행','estimated_minutes':0})['id']
  result=api['mutate'](c,'todos',{**d,'plan_id':pid,'due_date':d.get('due_date') or d['scheduled_date'],'priority':d.get('priority','medium'),'estimated_minutes':d.get('estimated_minutes') or 0})
  c.execute('INSERT INTO workout_schedule VALUES(?,?) ON CONFLICT(todo_id) DO UPDATE SET scheduled_time=excluded.scheduled_time',(result['id'],scheduled_time))
  if d.get('replace_exercises') is True:
   c.execute('DELETE FROM workout_exercises WHERE todo_id=?',(result['id'],))
  for exercise in exercises:
   if not 1<=int(exercise.get('reps',0))<=100000 or not 1<=int(exercise.get('sets',0))<=100000:raise ValueError('횟수와 세트 수는 1 이상으로 입력하세요')
   api['mutate'](c,'exercises',{**exercise,'id':None,'todo_id':result['id']})
  return {**result,'plan_id':pid}
 if path=='meals':
  required(d,['record_date','food','meal_type']);date(d['record_date'])
  if d['meal_type'] not in ['breakfast','lunch','dinner','snack']:raise ValueError('식사 구분 오류')
  return upsert('meals',['record_date','meal_type','food','calories','protein','carbs','fat','note'],[d['record_date'],d['meal_type'],d['food'],optional('calories',20000),optional('protein',2000),optional('carbs',3000),optional('fat',2000),d.get('note','')])
 if path=='body-metrics':
  required(d,['record_date']);date(d['record_date'])
  height,weight,muscle=optional('height',260,40),optional('weight',500,10),optional('muscle',200,1)
  if all(v is None for v in [height,weight,muscle]):raise ValueError('키·체중·근육량 중 하나 이상을 입력하세요')
  if weight is not None and muscle is not None and muscle>weight:raise ValueError('근육량은 체중보다 클 수 없습니다')
  if not d.get('id') and c.execute('SELECT id FROM body_metrics WHERE record_date=?',(d['record_date'],)).fetchone():raise ValueError('이 날짜의 신체 기록이 있습니다. 기존 기록을 수정하세요')
  return upsert('body_metrics',['record_date','height','weight','muscle','note'],[d['record_date'],height,weight,muscle,d.get('note','')])
 if path=='fitness-goals':
  required(d,['purpose','start_date','end_date']);date(d['start_date']);date(d['end_date'])
  if d['purpose'] not in ['muscle_gain','weight_loss','weight_gain','maintain','custom']:raise ValueError('목적 오류')
  if d['end_date']<d['start_date']:raise ValueError('목표 종료일은 시작일 이후여야 합니다')
  weight,muscle=optional('target_weight',500,10),optional('target_muscle',200,1)
  if weight is not None and muscle is not None and muscle>weight:raise ValueError('목표 근육량은 목표 체중보다 클 수 없습니다')
  return upsert('fitness_goals',['purpose','start_date','end_date','target_weight','target_muscle','note'],[d['purpose'],d['start_date'],d['end_date'],weight,muscle,d.get('note','')])
 if path in ['delete-meal','delete-body-metric','delete-fitness-goal']:
  required(d,['id']);table={'delete-meal':'meals','delete-body-metric':'body_metrics','delete-fitness-goal':'fitness_goals'}[path]
  c.execute('DELETE FROM '+table+' WHERE id=?',(d['id'],));return {}
 return None
