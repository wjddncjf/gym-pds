/* Calendar-first view. Existing plans, logs and reflection workflows remain available. */
const DEMO_MODE=/^\/demo(?:\/|$)/.test(location.pathname);
let dayRouteInitialized=false,notebookOpen=false;
let calMonth='',selectedDate='',dayTab='운동',reportMode='month',goalSelection='';
const mealNames={breakfast:'아침',lunch:'점심',dinner:'저녁',snack:'간식'};
const purposeNames={muscle_gain:'근육량 증가',weight_loss:'체중 감량',weight_gain:'체중 증가',maintain:'현재 상태 유지',custom:'직접 설정'};
const safeNum=v=>v===null||v===undefined?'—':Number(v).toLocaleString('ko-KR',{maximumFractionDigits:2});
const allWorkouts=()=>state.todos.filter(t=>!t.deleted_at&&activePlans().some(p=>p.id===t.plan_id));
const plannedTime=id=>(state.workout_schedule||[]).find(s=>s.todo_id===id)?.scheduled_time||'';
function render(){
 if(page==='5일 루틴 실험'&&window.GymStudy){GymStudy.show();return;}
 $('#studyView')?.classList.remove('current-page');
 if(!dayRouteInitialized){const routed=readDayRoute();if(routed){selectedDate=routed;calMonth=routed.slice(0,7);notebookOpen=true;page='대시보드';}dayRouteInitialized=true;}
 if(page==='하루 기록')page='대시보드';
 for(const [id,selected] of [['calendarHome',page==='대시보드'],['bodyReport',page==='목표·변화'],['planningTools',!['대시보드','목표·변화'].includes(page)]]){const button=$('#'+id);button.classList.toggle('current-page',selected);if(selected)button.setAttribute('aria-current','page');else button.removeAttribute('aria-current');}
 $('#reportAddBody').hidden=page!=='목표·변화';
 $('main').classList.toggle('body-report-page',page==='목표·변화');
 if(readDayRoute())window.history.replaceState(null,'',location.pathname+location.search);
 $('.app-bar .brand').href=DEMO_MODE?'/demo/':'/';$('#demoLink').href=DEMO_MODE?'/':'/demo/';$('#demoLink').textContent=DEMO_MODE?'실제 기록으로':'시연 보기';$('#demoBanner').hidden=!DEMO_MODE;
 $('#legacyTools').hidden=page==='대시보드'||page==='목표·변화';$('#newPlan').hidden=page==='대시보드'||page==='목표·변화';
 if(page!=='대시보드'&&page!=='목표·변화'){renderLegacy();return;}
 calMonth||=stats.today.slice(0,7);selectedDate||=stats.today;
 $('#heading').textContent=page==='대시보드'?'운동 캘린더':'내 몸의 변화';$('#pageDescription').textContent='';
 $('#view').innerHTML=(page==='대시보드'?monthView():bodyReportView());
 bindCalendar();
 if(notebookOpen)renderNotebook();
}
function todayOverview(){
 const list=GymCore.todayWorkouts(state,stats.today),completed=list.filter(t=>t.status==='completed').length,finished=list.length>0&&completed===list.length;
 const meals=(state.meals||[]).filter(m=>m.record_date===stats.today).length;
 return `<div class="today-overview-heading"><div><span class="eyebrow">TODAY · KOREA</span><h2>오늘의 운동 <span>${dayLabel(stats.today)}</span></h2>${holidayCaption(stats.today)}</div><button type="button" class="primary" data-today-add>＋ 오늘 운동 추가</button></div>${finished?'<div class="today-congratulations" role="status">🎉 오늘 계획한 운동을 모두 해냈어요! 수고한 나에게 박수!</div>':''}${list.length?`<p class="today-progress">${list.length}개 일정 중 ${completed}개 완료</p><div class="today-agenda">${list.map(t=>{const exercises=state.workout_exercises.filter(e=>e.todo_id===t.id);return `<article class="today-agenda-item ${t.status==='completed'?'finished':''}"><div class="today-agenda-time">${esc(plannedTime(t.id)||'시간 미정')}</div><div><h3>${esc(t.title)} <span class="tag">${t.status==='completed'?'✓ 완료':'예정'}</span></h3><p>${exercises.length?exercises.map(e=>`${esc(e.name)} · ${e.weight}kg × ${e.reps}회 × ${e.sets}세트`).join('<br>'):'아직 등록한 세부 종목이 없습니다.'}</p><div class="today-agenda-actions"><button type="button" data-today-edit="${t.id}">계획 수정</button><button type="button" data-detail="${t.id}">실제 운동 기록</button></div></div></article>`}).join('')}</div>`:'<p class="today-no-plan">오늘 등록된 운동이 없어요. 운동 계획을 추가하거나 편안한 휴식일을 보내세요.</p>'}<div class="today-meal-link"><span>오늘 식단 ${meals}끼 기록</span><button type="button" data-today-note="식단">식단 기록하기</button></div>`;
}
function todayEditorHTML(){
 if(!todayEditor)return '';
 const t=state.todos.find(t=>t.id===todayEditor.id)||{};
 return `<div class="today-plan-editor"><div class="notebook-top"><div><span class="eyebrow">MY DAILY NOTE</span><h2>${t.id?'운동 계획 수정':'오늘 운동 계획 추가'}</h2><p class="today-editor-date">${dayLabel(todayEditor.date)}</p></div><button type="button" id="closeTodayEditor" aria-label="계획 창 닫기">×</button></div><form id="todayPlanForm"><label>운동 이름<input name="title" required maxlength="200" value="${esc(t.title||'')}" placeholder="예: 가슴·삼두 운동"></label><div class="notebook-form-row"><label>운동할 시각 (선택)<input name="scheduled_time" type="time" value="${esc(plannedTime(t.id))}"></label><label>운동 부위 (선택)<input name="body_part" value="${esc(t.body_part||'')}" placeholder="예: 가슴, 삼두"></label></div><fieldset class="notebook-exercises"><legend>운동 종목</legend><div id="todayExercises"></div><button type="button" id="addTodayExercise">＋ 종목 추가</button></fieldset><div class="actions"><button type="submit" class="primary">${t.id?'운동 계획 수정 저장':'오늘 운동 계획 한 번에 저장'}</button><button type="button" id="cancelTodayEditor">취소</button></div><p id="todayPlanError" role="alert"></p></form></div>`;
}
function openTodayEditor(id=''){
 todayEditor={id,date:stats.today};$('#todayPlanEditor').innerHTML=todayEditorHTML();bindTodayOverview();const dialog=$('#todayPlanDialog');dialog.onclose=()=>{todayEditor=null;$('#todayPlanEditor').innerHTML='';document.body.classList.remove('today-editor-open')};document.body.classList.add('today-editor-open');if(!dialog.open)dialog.showModal();guardDialog(dialog);
}
function readExerciseRows(form){
 return Array.from(form.querySelectorAll('.notebook-exercise')).map(row=>Object.fromEntries(Array.from(row.querySelectorAll('[data-exercise]')).map(input=>[input.dataset.exercise,input.value.trim()]))).filter(ex=>ex.name);
}
function bindTodayOverview(){
 document.querySelectorAll('[data-today-add]').forEach(b=>b.onclick=()=>openTodayEditor());
 document.querySelectorAll('[data-today-edit]').forEach(b=>b.onclick=()=>openTodayEditor(b.dataset.todayEdit));
 const form=$('#todayPlanForm');
 if(form&&!form.dataset.bound){
  form.dataset.bound='true';
  const t=state.todos.find(t=>t.id===todayEditor.id);
  const exercises=state.workout_exercises.filter(e=>e.todo_id===t?.id);
  if(exercises.length)exercises.forEach(e=>notebookExerciseRow('#todayExercises',e));else notebookExerciseRow('#todayExercises');
  $('#addTodayExercise').onclick=()=>notebookExerciseRow('#todayExercises').querySelector('input').focus();
  $('#cancelTodayEditor').onclick=()=>requestDialogClose($('#todayPlanDialog'));$('#closeTodayEditor').onclick=()=>requestDialogClose($('#todayPlanDialog'));
  form.onsubmit=async event=>{
   event.preventDefault();await runFormSave(form,async()=>{
    const d=Object.fromEntries(new FormData(form));
    const r=await api('calendar-workout',{...(t||{}),...d,id:t?.id,scheduled_date:todayEditor.date,exercises:readExerciseRows(form),replace_exercises:!!t});
    plan=r.plan_id;$('#todayPlanDialog').close();todayEditor=null;await load();
   },error=>{$('#todayPlanError').textContent=error.message;});
  };
 }

 document.querySelectorAll('[data-today-note]').forEach(b=>b.onclick=()=>{dayTab=b.dataset.todayNote;openDay(stats.today)});
}
let todayEditor=null;
let koreaDateTimer;
function syncKoreaDate(now=new Date()){
 if(!stats?.today||!state)return;
 const today=GymCore.seoulDate(now);if(today===stats.today)return;
 const previous=stats.today;stats.today=today;$('#today').textContent=today+' · 서울';
 const editing=!!document.querySelector('dialog[open], #todayPlanForm');
 if(!editing){if(selectedDate===previous)selectedDate=today;if(calMonth===previous.slice(0,7))calMonth=today.slice(0,7);render();}
 else{
  if($('#todayOverview')){$('#todayOverview').innerHTML=todayOverview();bindTodayOverview();}
  document.querySelectorAll('.month-cell').forEach(cell=>{cell.classList.toggle('today',cell.dataset.date===today);cell.querySelector('.day-number small')?.remove();if(cell.dataset.date===today)cell.querySelector('.day-number').insertAdjacentHTML('beforeend','<small>오늘</small>');});
 }
}
function scheduleKoreaDateCheck(){
 clearTimeout(koreaDateTimer);syncKoreaDate();
 koreaDateTimer=setTimeout(scheduleKoreaDateCheck,Math.min(GymCore.nextSeoulMidnight()+50,60000));
}
document.addEventListener('visibilitychange',()=>{if(!document.hidden)scheduleKoreaDateCheck()});
window.addEventListener('focus',scheduleKoreaDateCheck);
function holidayCaption(date){
 const info=GymCore.koreaDay(date);
 return info.holiday?`<span class="holiday-caption">${esc(info.holiday)}</span>`:'';
}
function monthView(){
 const range=GymCore.monthRange(calMonth),ws=allWorkouts().filter(t=>t.scheduled_date>=range.start&&t.scheduled_date<=range.end);
 const meals=(state.meals||[]).filter(m=>m.record_date.startsWith(calMonth));
 const deleted=state.plan_trash?.length||0;
 return `${partnerPanel()}<section class="today-overview" aria-label="오늘의 운동"><div id="todayOverview">${todayOverview()}</div></section>${weekAchievement()}${!activePlans().length&&deleted?`<div class="archive-strip">삭제한 주간 계획 ${deleted}개가 보관되어 있습니다. <button data-open-archive>확인·복원</button></div>`:''}<section class="month-shell"><div class="month-toolbar"><div class="month-heading"><button id="prevMonth" aria-label="이전 달">‹</button><h2>${Number(calMonth.slice(0,4))}년 ${Number(calMonth.slice(5))}월</h2><button id="nextMonth" aria-label="다음 달">›</button></div><div class="month-actions"><label class="sr-only" for="monthPicker">이동할 월</label><input type="month" id="monthPicker" value="${calMonth}"><button id="goToday">오늘</button></div></div><div class="month-summary"><span>예정 운동 <b>${ws.length}회</b></span><span>완료 <b>${ws.filter(t=>t.status==='completed').length}회</b></span><span>식단 <b>${new Set(meals.map(m=>m.record_date)).size}일</b></span></div>${GymCore.koreaDay(calMonth+'-01').holidayKnown?'':`<p class="holiday-unavailable" role="status">${calMonth.slice(0,4)}년 공휴일 자료가 아직 없습니다. 이 연도는 주말만 표시합니다.</p>`}<div class="month-weekdays" aria-hidden="true">${['일','월','화','수','목','금','토'].map(d=>`<span>${d}</span>`).join('')}</div><div class="month-grid">${GymCore.monthCells(calMonth).map(d=>{
 if(!d)return '<div class="month-blank" aria-hidden="true"></div>';
 const dateInfo=GymCore.koreaDay(d);
 const workouts=allWorkouts().filter(t=>t.scheduled_date===d).sort((a,b)=>plannedTime(a.id).localeCompare(plannedTime(b.id))||a.id.localeCompare(b.id));
 const meal=(state.meals||[]).filter(m=>m.record_date===d).length,body=(state.body_metrics||[]).some(r=>r.record_date===d),dayFinished=workouts.length>0&&workouts.every(t=>t.status==='completed');
 return `<button class="month-cell ${dateInfo.sunday?'is-sunday':''} ${dateInfo.saturday?'is-saturday':''} ${dateInfo.holiday?'is-holiday':''} ${d===stats.today?'today':''} ${d===selectedDate?'selected':''} ${dayFinished?'day-finished':''}" data-date="${d}" aria-label="${d}, ${['일요일','월요일','화요일','수요일','목요일','금요일','토요일'][dateInfo.day]}${dateInfo.holiday?', '+esc(dateInfo.holiday):''}, 운동 ${workouts.length}개, 식단 ${meal}개${body?', 신체 기록 있음':''}${dayFinished?', 계획한 운동 모두 완료':''}" ${d===selectedDate?'aria-pressed="true"':'aria-pressed="false"'}><span class="calendar-date-heading"><span class="day-number">${Number(d.slice(-2))}${d===stats.today?'<small>오늘</small>':''}</span>${dayFinished?'<span class="calendar-complete-stamp" aria-hidden="true">완료</span>':''}</span>${holidayCaption(d)}<span class="day-events">${workouts.slice(0,2).map(t=>`<span class="day-event ${t.status==='completed'?'done':''}">${t.status==='completed'?'✓ ':''}${esc(plannedTime(t.id))} ${esc(t.title)}</span>`).join('')}${workouts.length>2?`<span class="more-event">+${workouts.length-2}개</span>`:''}</span><span class="day-dots">${meal?`<span>식단 ${meal}</span>`:''}${body?'<span>신체</span>':''}</span></button>`;
 }).join('')}</div></section>`;
}
function readDayRoute(){
 const match=location.hash.match(/^#day=(\d{4}-\d{2}-\d{2})$/);if(!match)return '';
 const d=new Date(match[1]+'T12:00:00Z');return !Number.isNaN(d.getTime())&&d.toISOString().slice(0,10)===match[1]?match[1]:'';
}
function openDay(date){
 if($('#dayNotebook').open&&!allowDiscard($('#dayNotebook')))return;
 selectedDate=date;calMonth=date.slice(0,7);notebookOpen=true;page='대시보드';render();
}
function closeNotebook(){
 if(!requestDialogClose($('#dayNotebook')))return;notebookOpen=false;document.body.classList.remove('notebook-open');
 document.querySelector(`[data-date="${selectedDate}"]`)?.focus({preventScroll:true});
}
function notebookComposer(){
 const hasWorkouts=allWorkouts().some(t=>t.scheduled_date===selectedDate);
 return `<details class="notebook-composer" ${hasWorkouts?'':'open'}><summary>＋ 운동 계획 적기</summary><form id="notebookWorkout"><label>오늘 할 운동<input name="title" required maxlength="200" placeholder="예: 가슴·삼두 운동"></label><div class="notebook-form-row"><label>운동할 시각 (선택)<input name="scheduled_time" type="time"></label><label>운동 부위 (선택)<input name="body_part" placeholder="예: 가슴, 삼두"></label></div><fieldset class="notebook-exercises"><legend>운동 종목</legend><div id="notebookExercises"></div><button type="button" id="addNotebookExercise">＋ 종목 추가</button></fieldset><button type="submit" class="primary">운동 계획 한 번에 저장</button><p id="notebookError" role="alert"></p></form></details>`;
}
function notebookExerciseRow(container='#notebookExercises',exercise={}){
 const row=document.createElement('div');row.className='notebook-exercise';
 row.innerHTML=`<div class="notebook-exercise-title"><label>종목명<input data-exercise="name" maxlength="200" value="${esc(exercise.name||'')}" placeholder="예: 벤치프레스, 턱걸이"></label><button type="button" aria-label="이 종목 삭제">삭제</button></div><div class="notebook-exercise-values"><label>중량 (kg)<input data-exercise="weight" type="number" min="0" max="10000" step="0.5" value="${esc(exercise.weight??0)}" required></label><label>횟수<input data-exercise="reps" type="number" min="1" max="100000" step="1" value="${esc(exercise.reps??10)}" required></label><label>세트 수<input data-exercise="sets" type="number" min="1" max="100000" step="1" value="${esc(exercise.sets??3)}" required></label></div>`;
 row.querySelector('button').onclick=()=>row.remove();
 $(container).append(row);return row;
}
function renderNotebook(){
 const notebook=$('#dayNotebook');
 $('#notebookContent').innerHTML=`<div class="notebook-top"><div><span class="eyebrow">MY DAILY NOTE</span><h2>${selectedDate.slice(0,4)}년 ${dayLabel(selectedDate)}</h2>${holidayCaption(selectedDate)}</div><button type="button" id="closeNotebook" aria-label="메모장 닫기">×</button></div><div class="notebook-datebar"><button id="previousDay" aria-label="이전 날짜">‹</button><label><span class="sr-only">기록할 날짜</span><input id="dayPageDate" type="date" value="${selectedDate}"></label><button id="followingDay" aria-label="다음 날짜">›</button></div><div class="day-tabs" role="tablist" aria-label="하루 기록 종류">${['운동','식단','신체 기록'].map(x=>`<button type="button" role="tab" aria-selected="${dayTab===x}" data-day-tab="${x}" class="${dayTab===x?'active':''}">${x}</button>`).join('')}</div><div class="day-content">${dayTab==='운동'?notebookComposer()+dayWorkouts():dayTab==='식단'?dayMeals():dayBody()}</div>`;
 bindCalendar();
 $('#closeNotebook').onclick=closeNotebook;
 notebook.oncancel=null;
 notebook.onclose=()=>{notebookOpen=false;document.body.classList.remove('notebook-open')};
 if($('#notebookWorkout')){notebookExerciseRow();$('#addNotebookExercise').onclick=()=>notebookExerciseRow().querySelector('input').focus();}
 if($('#notebookWorkout'))$('#notebookWorkout').onsubmit=async e=>{
  e.preventDefault();await runFormSave(e.target,async()=>{const d=Object.fromEntries(new FormData(e.target));const exercises=readExerciseRows(e.target);const r=await api('calendar-workout',{...d,scheduled_date:selectedDate,exercises});plan=r.plan_id;await load();}
   ,error=>{$('#notebookError').textContent=error.message;});
 };
 document.body.classList.add('notebook-open');if(!notebook.open)notebook.showModal();guardDialog(notebook);
}
function dayWorkouts(){
 const list=allWorkouts().filter(t=>t.scheduled_date===selectedDate).sort((a,b)=>plannedTime(a.id).localeCompare(plannedTime(b.id))||a.id.localeCompare(b.id));
 const deleted=state.todos.filter(t=>t.scheduled_date===selectedDate&&t.deleted_at&&activePlans().some(p=>p.id===t.plan_id));
 return `<div class="section-actions"><button class="primary" id="addDayWorkout">＋ 운동 계획</button></div>${list.map(t=>`<article class="day-workout"><div class="row"><div><span class="workout-clock">${esc(plannedTime(t.id)||'시간 미정')}</span><h3>${esc(t.title)}</h3></div><span class="tag">${t.status==='completed'?'완료':'예정'}</span></div><div class="workout-preview">${state.workout_exercises.filter(e=>e.todo_id===t.id).map(e=>`<span>${esc(e.name)} · ${e.weight}kg × ${e.reps}회 × ${e.sets}세트</span>`).join('')||'<span>종목을 추가해 루틴을 완성하세요.</span>'}</div><div class="actions"><button class="primary" data-detail="${t.id}">종목·실제 운동 기록</button><button data-edit="${t.id}">일정 수정</button><button data-status="${t.id}">${t.status==='completed'?'완료 취소':'운동 완료'}</button><button data-delete="${t.id}">삭제</button></div></article>`).join('')||'<div class="empty">이 날짜에 계획한 운동이 없습니다.</div>'}${deleted.length?`<button id="dayRestore">삭제한 일정 ${deleted.length}개 복원하기</button>`:''}`;
}
function dayMeals(){
 const list=(state.meals||[]).filter(m=>m.record_date===selectedDate).sort((a,b)=>['breakfast','lunch','dinner','snack'].indexOf(a.meal_type)-['breakfast','lunch','dinner','snack'].indexOf(b.meal_type)||a.created_at.localeCompare(b.created_at));
 const known=list.filter(m=>m.calories!==null);
 return `<div class="section-actions"><button class="primary" id="addMeal">＋ 식단 기록</button></div>${list.length?`<div class="nutrition-summary">입력한 식사 ${list.length}개 · 열량 ${known.length?safeNum(known.reduce((s,m)=>s+m.calories,0))+' kcal (입력한 '+known.length+'끼 합계)':'미입력'} · 단백질 ${list.some(m=>m.protein!==null)?safeNum(list.reduce((s,m)=>s+(m.protein||0),0))+' g':'미입력'}</div>`:''}${list.map(m=>`<article class="card"><span class="tag">${mealNames[m.meal_type]}</span><h3>${esc(m.food)}</h3><p>${m.calories===null?'열량 미입력':safeNum(m.calories)+' kcal'} · 단백질 ${safeNum(m.protein)}g · 탄수화물 ${safeNum(m.carbs)}g · 지방 ${safeNum(m.fat)}g</p>${m.note?`<p>${esc(m.note)}</p>`:''}<div class="actions"><button data-edit-meal="${m.id}">수정</button><button data-delete-record="delete-meal,${m.id}">삭제</button></div></article>`).join('')||'<div class="empty">아침·점심·저녁·간식을 자유롭게 기록하세요.</div>'}`;
}
function dayBody(){
 const r=(state.body_metrics||[]).find(r=>r.record_date===selectedDate);
 return `<div class="section-actions"><button class="primary" id="editDayBody">${r?'신체 기록 수정':'＋ 신체 기록'}</button><button id="dayGoals">목표·변화 보기</button></div>${r?`<div class="body-values"><div>키<strong>${safeNum(r.height)}<small> cm</small></strong></div><div>체중<strong>${safeNum(r.weight)}<small> kg</small></strong></div><div>근육량<strong>${safeNum(r.muscle)}<small> kg</small></strong></div></div>${r.note?`<p>${esc(r.note)}</p>`:''}<button data-delete-record="delete-body-metric,${r.id}">이 신체 기록 삭제</button>`:'<div class="empty">기록하고 싶은 항목만 입력하세요.</div>'}`;
}
function workoutForm(date,t={}){
 const existing=activePlans().find(p=>p.id===(t.plan_id||plan)&&p.start_date<=date&&p.end_date>=date);
 modal(t.id?'운동 일정 수정':'운동 계획 추가',field('title','운동 이름','text',t.title||'',null,'예: 가슴·삼두')+field('scheduled_date','운동 날짜','date',date)+field('scheduled_time','운동할 시각 (선택)','time',plannedTime(t.id))+field('body_part','운동 부위','text',t.body_part||'',null,'예: 가슴, 삼두')+field('tags','태그','text',t.tags||'',null,'예: 상체, 근력')+`<details class="optional-fields"><summary>기타 계획 정보</summary>${field('due_date','마감일','date',t.due_date||date)}${field('priority','중요도','',t.priority||'medium',Object.entries(pri))}${field('estimated_minutes','대략적인 예상 시간 (분)','number',t.estimated_minutes??0)}</details>`,async d=>{
 const result=await api('calendar-workout',{...d,id:t.id,plan_id:t.plan_id||(existing&&existing.start_date<=d.scheduled_date&&existing.end_date>=d.scheduled_date?existing.id:null),due_date:t.id?d.due_date:(d.due_date<d.scheduled_date?d.scheduled_date:d.due_date)});
 plan=result.plan_id;selectedDate=d.scheduled_date;calMonth=selectedDate.slice(0,7);
 });
 $('#form button[type=submit]').textContent='운동 계획 저장';
}
function mealForm(m={}){
 modal(m.id?'식단 수정':'식단 기록',field('record_date','날짜','date',m.record_date||selectedDate)+field('meal_type','식사 구분','',m.meal_type||'lunch',Object.entries(mealNames))+field('food','먹은 음식과 양','textarea',m.food||'',null,'예: 현미밥 한 공기, 닭가슴살 100g, 샐러드')+`<details class="optional-fields"><summary>영양 정보 (선택)</summary>${field('calories','열량 (kcal)','number',m.calories??'')}${field('protein','단백질 (g)','number',m.protein??'')}${field('carbs','탄수화물 (g)','number',m.carbs??'')}${field('fat','지방 (g)','number',m.fat??'')}</details>`+field('note','메모','textarea',m.note||''),d=>api('meals',{...d,id:m.id}));$('#form button[type=submit]').textContent='식단 저장';
}
function bodyForm(r={}){
 const hasHeight=(state.body_metrics||[]).some(x=>x.height!==null&&x.height!==undefined);
 const height=field('height','키 (cm, 선택)','number',r.height??'');
 modal(r.id?'신체 기록 수정':'오늘 몸 상태 기록',field('weight','체중 (kg, 선택)','number',r.weight??'',null,'예: 75.5')+field('muscle','근육량 (kg, 선택)','number',r.muscle??'',null,'예: 32.2')+(!hasHeight?height:'')+`<details class="optional-fields"><summary>날짜·메모${hasHeight?'·키':''}</summary>${field('record_date','측정일','date',r.record_date||selectedDate)}${hasHeight?height:''}${field('note','메모 (선택)','textarea',r.note||'',null,'예: 아침 공복에 측정')}</details>`,async d=>{
  const existing=(state.body_metrics||[]).find(x=>x.record_date===d.record_date);
  if(existing&&existing.id!==r.id)throw Error('이 날짜의 기록이 있어요. 이전 기록에서 해당 날짜를 수정해 주세요.');
  await api('body-metrics',{...d,id:r.id});
 });$('#form button[type=submit]').textContent='저장';
}
function goalForm(g={}){
 modal(g.id?'목표 수정':'목표 설정',field('target_weight','목표 체중 (kg, 선택)','number',g.target_weight??'',null,'예: 75')+field('target_muscle','목표 근육량 (kg, 선택)','number',g.target_muscle??'',null,'예: 34')+`<details class="optional-fields"><summary>운동 목적·기간·메모</summary>${field('purpose','운동 목적','',g.purpose||'muscle_gain',Object.entries(purposeNames))}${field('start_date','목표 시작일','date',g.start_date||stats.today)}${field('end_date','목표 확인일','date',g.end_date||GymCore.shift({start:stats.today,end:stats.today},30).end)}${field('note','메모 (선택)','textarea',g.note||'')}</details>`,async d=>{goalSelection=(await api('fitness-goals',{...d,id:g.id})).id});$('#form button[type=submit]').textContent='저장';
}
function bodyReportView(){
 const allRecords=(state.body_metrics||[]),range=GymCore.bodyReportRange(allRecords,reportMode,stats.today);
 const goals=[...(state.fitness_goals||[])].sort((a,b)=>b.created_at.localeCompare(a.created_at));
 const goal=goals.find(g=>g.id===goalSelection)||goals[0];if(goal)goalSelection=goal.id;
 const records=allRecords.filter(r=>r.record_date>=range.start&&r.record_date<=range.end).sort((a,b)=>a.record_date.localeCompare(b.record_date));
 const history=[...allRecords].sort((a,b)=>b.record_date.localeCompare(a.record_date));
 const goalText=goal?[goal.target_weight!==null?'체중 '+safeNum(goal.target_weight)+'kg':'',goal.target_muscle!==null?'근육량 '+safeNum(goal.target_muscle)+'kg':''].filter(Boolean).join(' · '):'';
 return `<div class="body-simple"><div class="body-report-grid">${['weight','muscle'].map(key=>{
  const name=key==='weight'?'체중':'근육량',latest=GymCore.latestBody(allRecords,key,stats.today);
  return `<section class="body-latest"><h2>${name}</h2><strong>${latest.last?safeNum(latest.last[key]):'—'}<small> kg</small></strong><p>${latest.delta===null?(latest.last?'첫 기록이에요':'아직 기록이 없어요'):`지난 기록보다 <b>${latest.delta>0?'+':''}${safeNum(latest.delta)}kg</b>`}</p>${latest.last?`<span class="body-measured-date">마지막 측정 ${latest.last.record_date}</span>`:''}</section>`;
 }).join('')}</div><section class="panel body-trends"><div class="body-trend-heading"><h2>변화 그래프</h2><div class="body-range-tabs" role="group" aria-label="그래프 기간">${[['month','1개월'],['quarter','3개월'],['all','전체']].map(([value,label])=>`<button type="button" data-report="${value}" aria-pressed="${reportMode===value}" class="${reportMode===value?'active':''}">${label}</button>`).join('')}</div></div><p class="body-range-caption">${range.start} ~ ${range.end}${reportMode==='all'?'':reportMode==='month'?' · 최근 30일':' · 최근 90일'}</p><div class="body-report-grid">${['weight','muscle'].map(key=>`<div class="body-trend-item"><h3>${key==='weight'?'체중':'근육량'}</h3>${bodySpark(records,key,range)||'<div class="body-chart-empty">서로 다른 날짜에 두 번 기록하면<br>변화 그래프가 보여요.</div>'}</div>`).join('')}</div></section><div class="body-goal-line"><span>${goalText?'내 목표 · '+goalText:'목표 없이도 기록할 수 있어요'}</span><button id="${goal?'editGoal':'addGoal'}">${goal?'목표 수정':'목표 설정'}</button></div><details class="body-history"><summary>이전 기록 보기 <span>${history.length}개</span></summary>${history.map(r=>`<div class="body-record-row"><span>${r.record_date}</span><span>${[r.weight!==null?'체중 '+safeNum(r.weight)+'kg':'',r.muscle!==null?'근육량 '+safeNum(r.muscle)+'kg':'',r.height!==null?'키 '+safeNum(r.height)+'cm':''].filter(Boolean).join(' · ')}</span><button data-edit-body="${r.id}">수정</button><button class="danger" data-delete-record="delete-body-metric,${r.id}">삭제</button></div>`).join('')||'<p class="muted">아직 기록이 없습니다.</p>'}</details>${goals.length?`<details class="body-history"><summary>목표 관리</summary><label>보는 목표<select id="goalPicker">${goals.map(g=>`<option value="${g.id}" ${g.id===goal.id?'selected':''}>${purposeNames[g.purpose]} · ${g.start_date} ~ ${g.end_date}</option>`).join('')}</select></label><p>${esc(goal.note)}</p><p class="muted">${goal.start_date} ~ ${goal.end_date}</p><div class="actions"><button id="addGoal">＋ 다른 목표 추가</button><button class="danger" data-delete-record="delete-fitness-goal,${goal.id}">목표 삭제</button></div></details>`:''}</div>`;
}
function bodySpark(records,key,range){
 const model=GymCore.trendModel(records,key,range.start,range.end);if(!model)return '';
 const name=key==='weight'?'체중':'근육량';
 return `<figure class="trend-figure ${key==='muscle'?'muscle-trend':''}"><figcaption><span>측정일별 ${name}</span><span>kg</span></figcaption><svg class="trend-chart" viewBox="0 0 600 250" role="img" aria-label="${name}, ${model.points.length}회 측정, ${model.points[0].date} ${safeNum(model.points[0].value)}kg에서 ${model.points.at(-1).date} ${safeNum(model.points.at(-1).value)}kg. 날짜 간격에 맞춘 선 그래프.">${model.ticks.map(t=>`<line class="trend-grid" x1="58" x2="558" y1="${t.y}" y2="${t.y}"/><text class="trend-label" x="48" y="${t.y+5}" text-anchor="end">${t.value.toFixed(2)}</text>`).join('')}<polyline class="trend-line" points="${model.points.map(p=>`${p.x},${p.y}`).join(' ')}"/>${model.points.map(p=>`<circle class="trend-point" cx="${p.x}" cy="${p.y}" r="4.5"><title>${p.date} · ${p.value}kg</title></circle>`).join('')}${model.dates.map((d,i)=>`<text class="trend-label" x="${58+i*250}" y="223" text-anchor="${i===0?'start':i===2?'end':'middle'}">${d.slice(5).replace('-','/')}</text>`).join('')}</svg><p class="chart-caption">점은 측정값, 선은 측정 간 연결입니다. 세로축은 기록 범위에 맞춰 확대했습니다.</p></figure>`;
}
function planningTools(){
 infoModal('계획·회고',`<div class="tools-list"><button data-tool="운동 계획">주간 계획 관리·복원</button><button data-tool="운동 기록">전체 운동 검색·수정</button><button data-tool="주간 회고">회고·다음 계획</button><button data-tool="대시보드">캘린더로 돌아가기</button></div>`);
 document.querySelectorAll('[data-tool]').forEach(b=>b.onclick=()=>{$('#dialog').close();page=b.dataset.tool;load()});
}
function bindCalendar(){
 bindTodayOverview();bindPartner();
 if($('#resetDemo'))$('#resetDemo').onclick=async()=>{if(!confirm('시연 기록만 처음 상태로 되돌릴까요? 실제 기록은 변경되지 않습니다.'))return;try{await api('reset',{});await load()}catch(e){$('#error').textContent=e.message}};
 bindCards();
 const advance=n=>{const d=new Date(calMonth+'-01T12:00:00Z');d.setUTCMonth(d.getUTCMonth()+n);calMonth=d.toISOString().slice(0,7);selectedDate=calMonth+'-01';render()};
 if($('#prevMonth'))$('#prevMonth').onclick=()=>advance(-1);if($('#nextMonth'))$('#nextMonth').onclick=()=>advance(1);
 if($('#monthPicker'))$('#monthPicker').onchange=e=>{if(e.target.value){calMonth=e.target.value;selectedDate=calMonth+'-01';render()}};
 if($('#goToday'))$('#goToday').onclick=()=>{selectedDate=stats.today;calMonth=stats.today.slice(0,7);render()};
 document.querySelectorAll('[data-date]').forEach(b=>b.onclick=()=>openDay(b.dataset.date));
 if($('#previousDay'))$('#previousDay').onclick=()=>openDay(GymCore.shift({start:selectedDate,end:selectedDate},-1).start);
 if($('#followingDay'))$('#followingDay').onclick=()=>openDay(GymCore.shift({start:selectedDate,end:selectedDate},1).start);
 if($('#dayPageDate'))$('#dayPageDate').onchange=e=>{if(e.target.value)openDay(e.target.value)};
 document.querySelectorAll('[data-day-tab]').forEach(b=>b.onclick=()=>{if(!allowDiscard($('#dayNotebook')))return;dayTab=b.dataset.dayTab;render()});
 if($('#addDayWorkout'))$('#addDayWorkout').onclick=()=>workoutForm(selectedDate);
 if($('#addMeal'))$('#addMeal').onclick=()=>mealForm();if($('#editDayBody'))$('#editDayBody').onclick=()=>bodyForm((state.body_metrics||[]).find(r=>r.record_date===selectedDate)||{});
 if($('#dayGoals'))$('#dayGoals').onclick=()=>{closeNotebook();page='목표·변화';render()};
 document.querySelectorAll('[data-edit-meal]').forEach(b=>b.onclick=()=>mealForm(state.meals.find(m=>m.id===b.dataset.editMeal)));
 document.querySelectorAll('[data-edit-body]').forEach(b=>b.onclick=()=>bodyForm(state.body_metrics.find(m=>m.id===b.dataset.editBody)));
 document.querySelectorAll('[data-delete-record]').forEach(b=>b.onclick=async()=>{if(!confirm('이 기록을 삭제할까요? 삭제 후에는 복원할 수 없습니다.'))return;try{const [path,id]=b.dataset.deleteRecord.split(',');await api(path,{id});await load()}catch(e){$('#error').textContent=e.message}});
 if($('#dayRestore'))$('#dayRestore').onclick=()=>{const t=state.todos.find(t=>t.scheduled_date===selectedDate&&t.deleted_at&&activePlans().some(p=>p.id===t.plan_id));plan=t.plan_id;todoTrash()};
 if(document.querySelector('[data-open-archive]'))document.querySelector('[data-open-archive]').onclick=planTrash;
 document.querySelectorAll('[data-report]').forEach(b=>b.onclick=()=>{reportMode=b.dataset.report;render()});
 if($('#reportDate'))$('#reportDate').onchange=e=>{if(e.target.value){selectedDate=e.target.value;render()}};
 if($('#goalPicker'))$('#goalPicker').onchange=e=>{goalSelection=e.target.value;render()};
 if($('#addGoal'))$('#addGoal').onclick=()=>goalForm();if($('#editGoal'))$('#editGoal').onclick=()=>goalForm(state.fitness_goals.find(g=>g.id===goalSelection));
 if($('#reportAddBody'))$('#reportAddBody').onclick=()=>bodyForm((state.body_metrics||[]).find(r=>r.record_date===stats.today)||{record_date:stats.today});
}
