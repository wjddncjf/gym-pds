/* Shared pure calculations; browser and Node tests use the same implementation. */
// Official annual calendar notices and 2026 holiday amendments; sources: docs/KOREAN_HOLIDAYS.md.
// Store announced dates explicitly: do not guess lunar, substitute, election or temporary holidays.
const KR_HOLIDAYS = {
  '2026': {
    '01-01':'신정','02-16':'설날 연휴','02-17':'설날','02-18':'설날 연휴',
    '03-01':'삼일절','03-02':'대체공휴일 (삼일절)',
    '05-01':'노동절','05-05':'어린이날','05-24':'부처님오신날','05-25':'대체공휴일 (부처님오신날)',
    '06-03':'전국동시지방선거','06-06':'현충일','07-17':'제헌절',
    '08-15':'광복절','08-17':'대체공휴일 (광복절)',
    '09-24':'추석 연휴','09-25':'추석','09-26':'추석 연휴',
    '10-03':'개천절','10-05':'대체공휴일 (개천절)','10-09':'한글날','12-25':'성탄절'
  },
  '2027': {
    '01-01':'신정','02-06':'설날 연휴','02-07':'설날','02-08':'설날 연휴','02-09':'대체공휴일 (설날)',
    '03-01':'삼일절','05-01':'노동절','05-03':'대체공휴일 (노동절)','05-05':'어린이날','05-13':'부처님오신날',
    '06-06':'현충일','07-17':'제헌절','07-19':'대체공휴일 (제헌절)',
    '08-15':'광복절','08-16':'대체공휴일 (광복절)',
    '09-14':'추석 연휴','09-15':'추석','09-16':'추석 연휴',
    '10-03':'개천절','10-04':'대체공휴일 (개천절)','10-09':'한글날','10-11':'대체공휴일 (한글날)',
    '12-25':'성탄절','12-27':'대체공휴일 (성탄절)'
  }
};
const GymCore = {
  koreaDay(date) {
    const day=new Date(date+'T12:00:00+09:00').getUTCDay();
    const supported=Object.prototype.hasOwnProperty.call(KR_HOLIDAYS,date.slice(0,4));
    const holiday=KR_HOLIDAYS[date.slice(0,4)]?.[date.slice(5)]||'';
    return {day,sunday:day===0,saturday:day===6,holiday,holidayKnown:supported};
  },
  seoulDate(now=new Date()) {
    return new Date(new Date(now).getTime()+9*60*60*1000).toISOString().slice(0,10);
  },
  nextSeoulMidnight(now=new Date()) {
    const date=this.seoulDate(now);
    return new Date(date+'T00:00:00+09:00').getTime()+86400000-new Date(now).getTime();
  },
  todayWorkouts(state,today) {
    const active=new Set(state.plans.filter(p=>!(state.plan_trash||[]).some(x=>x.plan_id===p.id)).map(p=>p.id));
    const time=id=>(state.workout_schedule||[]).find(s=>s.todo_id===id)?.scheduled_time||'';
    return state.todos.filter(t=>active.has(t.plan_id)&&!t.deleted_at&&t.scheduled_date===today).sort((a,b)=>Number(!time(a.id))-Number(!time(b.id))||time(a.id).localeCompare(time(b.id))||a.id.localeCompare(b.id));
  },
  trendModel(records,key,start,end) {
    const rows=records.filter(r=>r.record_date>=start&&r.record_date<=end&&Number.isFinite(r[key])).sort((a,b)=>a.record_date.localeCompare(b.record_date));
    if(rows.length<2)return null;
    const values=rows.map(r=>r[key]),minimum=Math.min(...values),maximum=Math.max(...values);
    const padding=Math.max((maximum-minimum)*.2,.1),low=minimum-padding,high=maximum+padding;
    const first=Date.parse(start+'T00:00:00Z'),last=Date.parse(end+'T00:00:00Z');
    const points=rows.map(r=>({date:r.record_date,value:r[key],x:58+(Date.parse(r.record_date+'T00:00:00Z')-first)/(last-first||1)*500,y:190-(r[key]-low)/(high-low)*150}));
    return {points,low,high,ticks:Array.from({length:5},(_,i)=>({value:low+(high-low)*i/4,y:190-i*150/4})),dates:[start,new Date(first+(last-first)/2).toISOString().slice(0,10),end]};
  },
  monthRange(month) {
    const start=month+'-01'; const d=new Date(start+'T12:00:00Z');
    if(!/^\d{4}-\d{2}$/.test(month)||Number.isNaN(d.getTime()))throw Error('월 형식 오류');
    d.setUTCMonth(d.getUTCMonth()+1);d.setUTCDate(0);
    return {start,end:d.toISOString().slice(0,10)};
  },
  monthCells(month) {
    const range=this.monthRange(month), offset=new Date(range.start+'T12:00:00Z').getUTCDay();
    const count=Number(range.end.slice(-2));
    return Array.from({length:Math.ceil((offset+count)/7)*7},(_,i)=>i<offset||i>=offset+count?null:month+'-'+String(i-offset+1).padStart(2,'0'));
  },
  latestBody(records,key,today) {
    const rows=records.filter(r=>r.record_date<=today&&r[key]!==null&&r[key]!==undefined).sort((a,b)=>a.record_date.localeCompare(b.record_date));
    const last=rows.at(-1)||null,previous=rows.at(-2)||null;
    return {last,previous,delta:last&&previous?Math.round((last[key]-previous[key])*100)/100:null};
  },
  bodyReportRange(records,mode,today) {
    const start=mode==='all'?[today,...records.filter(r=>r.record_date<=today).map(r=>r.record_date)].sort()[0]:this.shift({start:today,end:today},mode==='quarter'?-89:-29).start;
    return {start,end:today};
  },
  bodyChange(records,key,start,end) {
    const rows=records.filter(r=>r.record_date>=start&&r.record_date<=end&&r[key]!==null&&r[key]!==undefined).sort((a,b)=>a.record_date.localeCompare(b.record_date));
    return {count:rows.length,first:rows[0]||null,last:rows.at(-1)||null,delta:rows.length<2?null:Math.round((rows.at(-1)[key]-rows[0][key])*100)/100};
  },
  planPeriod(plans, planId, today) {
    const p = plans.find(p => p.id === planId);
    return p ? {start:p.start_date, end:p.end_date} : this.week(today);
  },
  guideProgress(state, planId) {
    const active = (state.plans || []).filter(p => !(state.plan_trash || []).some(t => t.plan_id === p.id));
    const hasPlan = active.some(p => p.id === planId);
    const todos = hasPlan ? (state.todos || []).filter(t => t.plan_id === planId && !t.deleted_at) : [];
    const recordedAndCompleted = todos.some(t => t.status === 'completed' && (state.execution_logs || []).some(l => l.todo_id === t.id));
    const reflections = hasPlan ? (state.reflections || []).filter(r => r.plan_id === planId && r.improvement.trim()) : [];
    const linkedNextPlan = reflections.some(r => active.some(p => p.id !== planId && p.source_reflection_id === r.id));
    const done = [hasPlan, todos.length > 0, recordedAndCompleted, linkedNextPlan];
    const next = done.findIndex(value => !value);
    return {done, next, complete: next === -1};
  },
  week(date) {
    const d = new Date(date + 'T12:00:00Z');
    const offset = (d.getUTCDay() + 6) % 7;
    d.setUTCDate(d.getUTCDate() - offset);
    const start = d.toISOString().slice(0, 10);
    d.setUTCDate(d.getUTCDate() + 6);
    return {start, end: d.toISOString().slice(0, 10)};
  },
  shift(period, days) {
    const move = date => { const d = new Date(date + 'T12:00:00Z'); d.setUTCDate(d.getUTCDate() + days); return d.toISOString().slice(0, 10); };
    return {start: move(period.start), end: move(period.end)};
  },
  exercises(value) {
    let list = value;
    if (typeof value === 'string') { try { list = JSON.parse(value); } catch { return []; } }
    if (!Array.isArray(list)) return [];
    return list.map(e => ({name: String(e.name || ''), sets: Array.isArray(e.sets)
      ? e.sets.map(s => ({weight: Number(s.weight) || 0, reps: Number(s.reps) || 0}))
      : Array.from({length: Math.min(100, Math.max(0, Number(e.sets) || 0))}, () => ({weight: Number(e.weight) || 0, reps: Number(e.reps) || 0}))}));
  },
  latest(logs, name, before = null, excludeId = '') {
    const key = name.trim().toLocaleLowerCase();
    for (const log of [...logs].filter(l => l.id !== excludeId && (!before || Date.parse(l.started_at) < Date.parse(before)))
      .sort((a,b) => Date.parse(b.started_at) - Date.parse(a.started_at) || b.id.localeCompare(a.id))) {
      const exercise = this.exercises(log.performed_exercises).find(e => e.name.trim().toLocaleLowerCase() === key);
      if (exercise) return {exercise, log};
    }
    return null;
  },
  query(todos, exercises, logs, f = {}) {
    const q = (f.search || '').toLocaleLowerCase();
    const result = todos.filter(t => !t.deleted_at && (!f.plan || t.plan_id === f.plan) &&
      (!f.body || t.body_part.includes(f.body)) && (!f.status || t.status === f.status) &&
      (!f.priority || t.priority === f.priority) && (!f.from || t.scheduled_date >= f.from) && (!f.to || t.scheduled_date <= f.to) &&
      (t.title + ' ' + t.tags + ' ' + exercises.filter(e => e.todo_id === t.id).map(e => e.name).join(' ') + ' ' +
       logs.filter(l => l.todo_id === t.id).flatMap(l => this.exercises(l.performed_exercises)).map(e => e.name).join(' ')).toLocaleLowerCase().includes(q));
    return result.sort((a,b) => (f.sort === 'priority' ? ['high','medium','low'].indexOf(a.priority) - ['high','medium','low'].indexOf(b.priority)
      : f.sort === 'created' ? b.created_at.localeCompare(a.created_at) : a.scheduled_date.localeCompare(b.scheduled_date)) || a.id.localeCompare(b.id));
  }
};
if (typeof module !== 'undefined') module.exports = GymCore;
