const $=s=>document.querySelector(s);let state={},stats={},plan='',page=(DEMO_MODE&&new URLSearchParams(location.search).get('view')==='report'?'목표·변화':'대시보드'),period=null;
let guideOpen=null,periodPlan=null;
let filters={search:'',body:'',status:'',priority:'',from:'',to:'',sort:'date'};
const pageInfo={
 '대시보드':{label:'운동 현황',description:'선택한 주간 계획의 운동 횟수와 시간을 한눈에 확인하세요. 숫자를 누르면 어떤 운동이 포함됐는지 볼 수 있습니다.'},
 '운동 계획':{label:'주간 계획 세우기',description:'이번 주 목표를 만들고, 그 안에 날짜별 운동 일정을 추가하세요. 각 일정에서 운동 종목과 계획한 중량·횟수·세트를 정할 수 있습니다.'},
 '오늘의 운동':{label:'오늘 운동 기록',description:'오늘로 예정된 운동을 확인하고, 운동 후 실제 시간과 중량·횟수를 기록하세요. 기록을 저장한 뒤 ‘운동 완료로 표시’를 눌러주세요.'},
 '운동 기록':{label:'전체 운동 기록',description:'선택한 주간 계획의 모든 운동 일정을 검색하고 날짜·부위·상태별로 찾아보세요. ‘종목 보기·운동 기록하기’를 누르면 실제 수행 기록을 확인하거나 추가할 수 있습니다.'},
 '주간 회고':{label:'주간 결과·개선',description:'계획한 운동과 실제 결과를 비교하는 곳입니다. 숫자를 눌러 기록을 확인하고, 다음 주에 바꿀 점을 적어 새 계획에 반영하세요.'}
};
const labels={planned:'계획된 운동',completed:'완료한 운동',delayed:'마감일이 지난 미완료 운동',blocked:'어려움이 있었던 운동',estimated:'예상 시간 · 분',actual:'실제 시간 · 분',difference:'시간 차이 · 분'};
const esc=v=>String(v??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const pri={high:'높음',medium:'보통',low:'낮음'};const seoul=v=>new Date(v).toLocaleString('ko-KR',{timeZone:'Asia/Seoul'});
async function api(path,data){const r=await fetch('/api/'+(DEMO_MODE?'demo/':'')+path,data?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)}:{});const v=await r.json();if(!r.ok)throw Error(v.error||'요청 실패');if(data){const messages={'plans':'주간 계획을 저장했어요.','todos':'운동 일정을 저장했어요.','calendar-workout':'운동 계획을 저장했어요.','exercises':'운동 종목을 저장했어요.','logs':'운동 기록을 저장했어요.','meals':'식단을 저장했어요.','body-metrics':'신체 기록을 저장했어요.','fitness-goals':'목표를 저장했어요.','companion-profile':'파트너 설정을 저장했어요.','reflections':'소감과 개선점을 저장했어요.'};if(messages[path])notifySaved(messages[path]);}return v}
async function load(){try{state=await api('state');if(!activePlans().some(p=>p.id===plan))plan=activePlans()[0]?.id||'';$('#planSelect').innerHTML=activePlans().map(p=>`<option value="${p.id}">${esc(p.title)}</option>`).join('')||'<option>계획을 먼저 등록하세요</option>';$('#planSelect').value=plan;const today=new Intl.DateTimeFormat('en-CA',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit'}).format(new Date());if(!period||periodPlan!==plan){period=GymCore.planPeriod(activePlans(),plan,today);periodPlan=plan;}stats=await api('stats?plan='+encodeURIComponent(plan)+'&start='+period.start+'&end='+period.end);updateCompanion(await api('companion'));$('#today').textContent=stats.today+' · 서울';$('#error').textContent='';render()}catch(e){$('#error').textContent='불러오지 못했습니다: '+e.message}}
const activePlans=()=>state.plans.filter(p=>!(state.plan_trash||[]).some(d=>d.plan_id===p.id));
const todos=()=>activePlans().some(p=>p.id===plan)?state.todos.filter(t=>!t.deleted_at&&t.plan_id===plan):[];
function cards(list){return list.length?list.map(t=>`<article class="card"><div class="row"><h3>${esc(t.title)}</h3><span class="tag">${t.status==='completed'?'완료':'진행 중'}</span></div><div class="muted">${esc(t.scheduled_date)} · ${esc(t.body_part)} · ${pri[t.priority]} · 예상 ${t.estimated_minutes}분<br>마감 ${esc(t.due_date)} · ${esc(t.tags)}</div><div class="actions"><button data-detail="${t.id}">종목 보기·운동 기록하기</button><button data-edit="${t.id}">운동 일정 수정</button><button data-status="${t.id}">${t.status==='completed'?'완료 표시 취소':'운동 완료로 표시'}</button><button data-delete="${t.id}">운동 일정 삭제</button></div></article>`).join(''):'<div class="empty">표시할 운동 일정이 없습니다.<br>‘주간 계획 세우기’에서 날짜별 운동을 추가하거나 선택한 날짜·검색 조건을 확인하세요.</div>'}
function metrics(){return '<div class="metrics">'+Object.entries(labels).map(([k,l])=>`<button class="metric" data-evidence="${k}"><span>${l}</span><strong>${stats.values[k]}</strong><span>이 숫자에 포함된 운동 보기 ↗</span></button>`).join('')+'</div>'}
function progress(value,max=100,label='완료율') {return `<progress class="progress" max="${Math.max(1,max)}" value="${Math.max(0,value)}" aria-label="${esc(label)}"></progress>`;}
function chart(){
 const days={};
 for(const t of stats.evidence.planned){days[t.scheduled_date]??={e:0,a:0};days[t.scheduled_date].e+=t.estimated_minutes;days[t.scheduled_date].a+=stats.evidence.actual.filter(l=>l.todo_id===t.id).reduce((s,l)=>s+l.actual_minutes,0)}
 if(!Object.keys(days).length)return '<div class="empty">선택한 기간에 예정된 운동이 없습니다. 기간을 바꾸거나 ‘주간 계획 세우기’에서 날짜별 운동을 추가하세요.</div>';
 const max=Math.max(1,...Object.values(days).flatMap(v=>[v.e,v.a]));
 return '<p class="legend">베이지: 예상 시간 · 코랄: 실제 시간<br>운동 예정일 기준 / 실제 시간은 연결된 실행 기록 전체 합계</p>'+Object.entries(days).sort().map(([d,v])=>`<div class="barrow">${esc(d)} · 예상 ${v.e} / 실제 ${Math.round(v.a*100)/100}분<progress class="bar" max="${max}" value="${v.e}" aria-label="${d} 예상 시간"></progress><progress class="bar actual" max="${max}" value="${v.a}" aria-label="${d} 실제 시간"></progress></div>`).join('');
}
function periodControls(){return `<section class="period-controls"><p class="muted">통계를 볼 기간 <strong>${esc(period.start)} ~ ${esc(period.end)}</strong> · 운동 예정일 기준</p><div class="filters"><button id="prevWeek">← 이전 주</button><button id="thisWeek">이번 주</button><button id="planPeriod" ${plan?'':'disabled'}>선택한 계획 기간 보기</button><button id="nextWeek">다음 주 →</button><label>기간 시작<input id="statsFrom" type="date" value="${period.start}"></label><label>기간 종료<input id="statsTo" type="date" value="${period.end}"></label><button id="statsFilter">선택한 기간 보기</button></div></section>`;}
function startGuide(){
 const guide=GymCore.guideProgress(state,plan);
 const steps=[
  {title:'주간 목표 만들기',description:'이번 주 운동 목표와 기간을 정해요.',action:guide.done[0]?'주간 목표 확인하기':'주간 계획 만들기',attr:guide.done[0]?'data-go="운동 계획"':'data-start-plan'},
  {title:'날짜별 운동 정하기',description:'운동할 날짜와 종목을 계획해요.',action:guide.done[1]?'운동 일정 확인·추가':'운동 일정 추가하기',attr:guide.done[0]?'data-start-todo':'data-go="운동 계획"'},
  {title:'운동하고 기록하기',description:'실제 시간·중량·횟수를 적고 완료로 표시해요.',action:'운동 기록하러 가기',attr:`data-go="${todos().some(t=>t.scheduled_date===stats.today)?'오늘의 운동':'운동 기록'}"`},
  {title:'돌아보고 다음 계획',description:'바꿀 점을 적고 다음 주 계획에 반영해요.',action:'소감·다음 계획 작성하기',attr:'data-go="주간 회고"'}
 ];
 return `<details id="startGuide" class="start-guide step-guide" ${(guideOpen??!guide.complete)?'open':''}><summary>처음 사용하시나요? 4단계로 시작하세요 <span class="guide-summary-status">${guide.complete?'한 바퀴 완료 ✓':`${guide.next+1}단계부터 이어가세요`}</span></summary><p class="guide-context">선택한 주간 계획 기준입니다. 순서에 상관없이 원하는 단계로 이동할 수 있어요.</p><ol class="guide-flow">${steps.map((step,i)=>`<li class="guide-step ${guide.done[i]?'is-done':''} ${guide.next===i?'is-current':''}" ${guide.next===i?'aria-current="step"':''}><div class="guide-step-top"><span class="guide-number" aria-hidden="true">${guide.done[i]?'✓':i+1}</span><span class="guide-step-state">${guide.done[i]?'완료':guide.next===i?'다음 할 일':'이후 단계'}</span></div><h3>${i+1}. ${step.title}</h3><p>${step.description}</p><button ${step.attr} class="${guide.next===i?'primary':''}">${step.action}</button></li>`).join('')}</ol>${guide.complete?'<p class="guide-finished">계획부터 다음 계획까지 연결했어요. 다음 주에도 기록을 이어가세요.</p>':''}</details>`;
}
function dayLabel(date){return new Intl.DateTimeFormat('ko-KR',{timeZone:'Asia/Seoul',month:'numeric',day:'numeric',weekday:'short'}).format(new Date(date+'T12:00:00+09:00'));}
function dashboardSummary(){
 const v=stats.values,pct=v.planned?Math.round(v.completed/v.planned*100):0;
 return `<section class="dashboard-summary" aria-label="선택한 기간의 운동 요약">${[['planned','예정된 운동','회'],['completed','완료한 운동','회'],['actual','실제 운동 시간','분']].map(([key,title,unit])=>`<button class="summary-item" data-evidence="${key}"><span>${title}</span><strong>${v[key]}<small>${unit}</small></strong><span class="summary-link">포함된 운동 보기 ↗</span></button>`).join('')}<button class="summary-item completion-summary" data-evidence="completed" aria-label="주간 진행률 ${pct}%, ${v.planned}회 중 ${v.completed}회 완료"><span class="completion-ring"><svg viewBox="0 0 72 72" aria-hidden="true"><circle class="ring-track" cx="36" cy="36" r="30"/><circle class="ring-fill" cx="36" cy="36" r="30" pathLength="100" stroke-dasharray="${pct} 100"/></svg><strong>${pct}<small>%</small></strong></span><span><b>주간 진행률</b><span class="completion-caption">${v.completed} / ${v.planned}회 완료</span>${!v.planned?'<span class="completion-caption">운동 일정을 추가해보세요</span>':''}</span></button></section>`;
}
function todayCards(){
 const list=todos().filter(t=>t.scheduled_date===stats.today);
 if(!list.length)return '<div class="empty"><span class="empty-symbol" aria-hidden="true">＋</span>오늘 예정된 운동이 없습니다.<br>일정을 추가하고 나만의 운동 흐름을 만들어보세요.<div class="actions"><button class="primary" data-go="운동 계획">날짜별 운동 추가하러 가기</button></div></div>';
 return list.map(t=>{const ex=state.workout_exercises.filter(e=>e.todo_id===t.id);return `<article class="today-workout"><div class="row"><h3>${esc(t.title)}</h3><span class="tag">${t.status==='completed'?'완료':'운동 예정'}</span></div><p class="muted">${esc(t.body_part)} · 계획 ${t.estimated_minutes}분</p><ul class="exercise-preview">${ex.length?ex.map(e=>`<li><span>${esc(e.name)}</span><small>${e.weight}kg · ${e.reps}회 × ${e.sets}세트</small></li>`).join(''):'<li>아직 계획한 운동 종목이 없습니다.</li>'}</ul><button class="primary full-width" data-detail="${t.id}">${t.status==='completed'?'운동한 기록 확인하기':'종목 보기·운동 기록하기'} →</button><div class="actions"><button data-status="${t.id}">${t.status==='completed'?'완료 표시 취소':'운동 완료로 표시'}</button></div></article>`}).join('');
}
function calendar(){
 const dates=[];let date=period.start;
 while(date<=period.end&&dates.length<366){dates.push(date);date=GymCore.shift({start:date,end:date},1).start;}
 return `<p class="muted calendar-caption">${esc(period.start)} ~ ${esc(period.end)} · 운동을 누르면 기록 화면이 열립니다.</p><div class="calendar-scroll"><div class="calendar-days">${dates.map(d=>{const list=stats.evidence.planned.filter(t=>t.scheduled_date===d);return `<div class="calendar-day ${d===stats.today?'is-today':''}"><div class="calendar-date"><strong>${Number(d.slice(-2))}</strong><span>${dayLabel(d).split(' ').at(-1)}</span></div><div class="calendar-entries">${list.length?list.map(t=>`<button class="calendar-workout ${t.status==='completed'?'is-completed':''}" data-detail="${t.id}"><span class="calendar-state">${t.status==='completed'?'✓ 완료':'○ 예정'}</span><strong>${esc(t.title)}</strong><small>${t.estimated_minutes}분</small></button>`).join(''):'<span class="no-schedule">일정 없음</span>'}</div></div>`}).join('')}</div></div>${date<=period.end?'<p class="muted">처음 366일까지 표시합니다. 기간을 좁혀 확인하세요.</p>':''}`;
}
function reflectionPreview(){
 const ref=state.reflections.filter(r=>r.plan_id===plan&&r.start_date<=period.end&&r.end_date>=period.start).sort((a,b)=>b.created_at.localeCompare(a.created_at))[0];
 return `<div class="journal-note">${ref?`<span class="eyebrow">다음 계획에 반영할 한 가지</span><p class="reflection-quote">${esc(ref.improvement)}</p><p class="muted">${esc(ref.note||'')}</p><span class="muted">${ref.start_date} ~ ${ref.end_date}</span>`:'<span class="eyebrow">작은 변화의 시작</span><p class="reflection-quote">이번 주 운동은 어땠나요?</p><p class="muted">잘된 점과 아쉬운 점을 돌아보고, 다음 주에 바꿔볼 점을 적어보세요.</p>'}</div><button class="full-width" data-go="주간 회고">${ref?'소감 확인하고 다음 계획 만들기':'이번 주 소감·개선점 쓰러 가기'} ↗</button>`;
}
function renderLegacy(){ $('#heading').textContent=pageInfo[page].label;$('#pageDescription').textContent=pageInfo[page].description;$('#nav').innerHTML=Object.entries(pageInfo).map(([key,info])=>`<button data-page="${key}" class="${page===key?'active':''}" ${page===key?'aria-current="page"':''}>${info.label}</button>`).join('');const p=state.plans.find(p=>p.id===plan);let html='';
if(page==='대시보드'){
 html=`${startGuide()}${periodControls()}<div class="diary-heading"><div><span class="eyebrow">MY TRAINING JOURNAL</span><h2>${esc(p?.title||'나의 첫 운동 다이어리')}</h2><p class="muted">${esc(p?.goal||'작은 계획부터 시작해보세요. 오늘의 기록이 내일의 변화를 만듭니다.')}</p></div><button data-go="운동 계획">주간 계획 살펴보기 ↗</button></div>${dashboardSummary()}<div class="dashboard-grid"><section class="panel today-panel"><div class="panel-heading"><h2>오늘의 운동</h2><span class="date-chip">${dayLabel(stats.today)}</span></div>${todayCards()}</section><section class="panel calendar-panel"><div class="panel-heading"><h2>날짜별 운동 계획</h2><button data-go="운동 계획">일정 추가·수정</button></div>${calendar()}</section></div><div class="dashboard-bottom"><section class="panel"><div class="panel-heading"><h2>계획과 실제 운동 시간</h2><span class="muted">분 단위</span></div>${chart()}</section><section class="panel reflection-panel"><div class="panel-heading"><h2>이번 주 돌아보기</h2><span class="note-mark" aria-hidden="true">✎</span></div>${reflectionPreview()}</section></div><details class="extra-stats"><summary>예상 시간·지연·어려움 등 상세 통계 보기</summary>${metrics()}</details>`;
}
if(page==='운동 계획'){html=p?`<section class="panel"><h2>${esc(p.title)}</h2><p>${esc(p.start_date)} ~ ${esc(p.end_date)}</p><p class="muted">목표: ${esc(p.goal)}<br>성공 기준: ${esc(p.success_criteria)}<br>우선순위 ${pri[p.priority]} · 예상 ${p.estimated_minutes}분</p>${p.improvement?`<p class="tag">반영된 개선점: ${esc(p.improvement)}</p><button data-source="${esc(p.source_reflection_id)}">이 개선점이 나온 주간 소감 보기</button>`:''}<div class="actions"><button id="editPlan">주간 목표·기간 수정</button><button id="history">이전 계획·변경 내용 보기</button><button id="deletePlan" class="danger">이 주간 계획 삭제</button><button id="newTodo" class="primary">＋ 날짜별 운동 추가</button></div></section>${cards(todos().sort((a,b)=>a.scheduled_date.localeCompare(b.scheduled_date)||a.id.localeCompare(b.id)))}`:'<div class="empty">상단의 ‘＋ 주간 계획 만들기’로 이번 주 목표를 먼저 등록하세요.</div>'}
if(page==='운동 계획')html='<div class="actions"><button id="planTrash">삭제한 주간 계획 복원</button><button data-trash-todos '+(plan?'':'disabled')+'>삭제한 운동 일정 복원</button></div>'+html;
if(page==='오늘의 운동')html=`<button id="newTodo" class="primary">＋ 날짜별 운동 추가</button>${cards(todos().filter(t=>t.scheduled_date===stats.today))}`;
if(page==='운동 기록')html=`<div class="actions"><button id="newTodo" class="primary">＋ 날짜별 운동 추가</button><button data-trash-todos ${plan?'':'disabled'}>삭제한 운동 일정 복원</button></div><div class="filters"><label>운동 검색<input id="search" placeholder="제목·종목·태그 검색"></label><label>운동 부위<input id="bodyFilter" placeholder="예: 가슴, 하체"></label><select id="statusFilter" aria-label="운동 완료 상태"><option value="">모든 상태</option><option value="active">진행 중</option><option value="completed">완료</option></select><select id="priorityFilter" aria-label="운동 중요도"><option value="">모든 중요도</option>${Object.entries(pri).map(([k,v])=>`<option value="${k}">${v}</option>`).join('')}</select><label>시작일<input type="date" id="from"></label><label>종료일<input type="date" id="to"></label><select id="sort" aria-label="운동 정렬 순서"><option value="date">운동 날짜 빠른 순</option><option value="priority">중요도 높은 순</option><option value="created">최근 추가한 순</option></select></div><p class="muted" id="sortLabel"></p><div id="results"></div>`;
if(page==='주간 회고')queueMicrotask(()=>window.GymStudy?.mount());
if(page==='주간 회고')html=`${periodControls()}${metrics()}<section id="routineReview"></section><div class="grid"><section class="panel"><h2>예상과 실제</h2>${chart()}</section><section class="panel"><h2>완료 현황</h2><p>완료 ${stats.values.completed} / 전체 ${stats.values.planned}</p>${progress(stats.values.completed,stats.values.planned)}<h2>다음 주를 위한 한 가지</h2><button id="newReflection" class="primary">＋ 이번 주 소감·개선점 쓰기</button>${state.reflections.filter(r=>r.plan_id===plan).map(r=>`<div class="card"><p>${esc(r.improvement)}</p><p class="muted">${esc(r.note)}<br>${r.start_date} ~ ${r.end_date}</p><button data-next="${r.id}">이 개선점을 넣어 다음 주 계획 만들기</button></div>`).join('')}</section></div>`;
$('#view').innerHTML=recordNotice()+html;bind();if(page==='운동 기록'){const ids={search:'search',body:'bodyFilter',status:'statusFilter',priority:'priorityFilter',from:'from',to:'to',sort:'sort'};for(const [k,id] of Object.entries(ids))$('#'+id).value=filters[k];filter();}}
function field(name,title,type='text',value='',opts=null,placeholder=''){return `<label>${title}${opts?`<select name="${name}">${opts.map(([k,v])=>`<option value="${esc(k)}" ${k===value?'selected':''}>${esc(v)}</option>`).join('')}</select>`:type==='textarea'?`<textarea name="${name}" placeholder="${esc(placeholder)}">${esc(value)}</textarea>`:`<input name="${name}" type="${type}" value="${esc(value)}" placeholder="${esc(placeholder)}" ${type==='number'?'min="0" step="any"':type==='datetime-local'?'step="1"':''}>`}</label>`}
const guardedDialogs=new WeakMap(),savingForms=new WeakSet();let saveToastTimer;
function formFingerprint(form){return JSON.stringify(Array.from(form.querySelectorAll('input,select,textarea')).filter(el=>!['submit','button'].includes(el.type)).map(el=>[el.name||el.getAttribute('aria-label')||el.dataset.exercise||el.type,el.type==='checkbox'||el.type==='radio'?el.checked:el.value]));}
function guardDialog(dialog){
 const capture=()=>{const form=dialog.querySelector('form');if(form)guardedDialogs.set(dialog,formFingerprint(form));};capture();
 dialog.addEventListener('cancel',guardEscape);queueMicrotask(()=>{if(dialog.open)capture()});
}
function dialogDirty(dialog){const form=dialog.querySelector('form');return !!(dialog.open&&form&&!form.querySelector('[type=submit]')?.hidden&&guardedDialogs.has(dialog)&&guardedDialogs.get(dialog)!==formFingerprint(form));}
function allowDiscard(dialog){const form=dialog.querySelector('form');if(form&&savingForms.has(form))return false;return !dialogDirty(dialog)||confirm('작성한 내용이 아직 저장되지 않았어요. 저장하지 않고 닫을까요?');}
function requestDialogClose(dialog){if(!allowDiscard(dialog))return false;dialog.close();return true;}
function guardEscape(event){event.preventDefault();requestDialogClose(event.currentTarget);}
function notifySaved(message){const toast=$('#saveToast');clearTimeout(saveToastTimer);toast.textContent='✓ '+message;toast.hidden=false;toast.showPopover?.();saveToastTimer=setTimeout(()=>{toast.hidePopover?.();toast.hidden=true},3500);}
async function runFormSave(form,task,onError){
 if(savingForms.has(form))return;savingForms.add(form);
 const button=form.querySelector('[type=submit]'),label=button.textContent;button.disabled=true;button.textContent='저장 중…';button.setAttribute('aria-busy','true');
 const controls=Array.from(form.querySelectorAll('button:not([type=submit])'));const disabled=controls.map(b=>b.disabled);controls.forEach(b=>b.disabled=true);
 try{await task();const dialog=form.closest('dialog');if(dialog&&dialog.querySelector('form')===form)guardedDialogs.set(dialog,formFingerprint(form));}
 catch(error){onError(error);}
 finally{savingForms.delete(form);button.disabled=false;button.textContent=label;button.removeAttribute('aria-busy');controls.forEach((b,i)=>b.disabled=disabled[i]);}
}
window.addEventListener('beforeunload',event=>{if(Array.from(document.querySelectorAll('dialog[open]')).some(dialogDirty)){event.preventDefault();event.returnValue='';}});
function modal(title,fields,save){
 const dialog=$('#dialog');if(dialog.open&&!allowDiscard(dialog))return;
 dialog.classList.remove('partner-dialog');const button=$('#form button[type=submit]');button.hidden=false;button.disabled=false;$('#cancel').textContent='취소';$('#fields').innerHTML='<div class="panel-heading"><h2>'+esc(title)+'</h2></div>'+fields;
 button.textContent=title.includes('소감')?'소감·개선점 저장':title.includes('주간')?'주간 계획 저장':title.includes('날짜별')?'운동 일정 저장':title.includes('기록')?'실제 운동 기록 저장':title.includes('종목')?'운동 종목 저장':'저장하기';$('#formError').textContent='';
 $('#form').onsubmit=async event=>{event.preventDefault();await runFormSave(event.target,async()=>{await save(Object.fromEntries(new FormData(event.target)));dialog.close();await load()},error=>{$('#formError').textContent=error.message});};
 if(!dialog.open)dialog.showModal();guardDialog(dialog);
}
function planForm(p={},source=''){
 const ref=state.reflections.find(r=>r.id===(source||p.source_reflection_id));
 const defaults=ref&&!p.id?GymCore.shift(GymCore.week(ref.end_date),7):GymCore.week(stats.today);
 modal(p.id?'주간 목표·기간 수정':'새 주간 계획 만들기',`${ref?`<p class="notice">연결할 개선점: ${esc(ref.improvement)}<br>출처 회고: ${ref.start_date} ~ ${ref.end_date}</p>`:''}`+field('title','계획 제목','text',p.title,null,'예: 이번 주 주 3회 운동하기')+field('start_date','시작일','date',p.start_date||defaults.start)+field('end_date','종료일','date',p.end_date||defaults.end)+field('goal','운동 목표','textarea',p.goal,null,'예: 월·수·금에 헬스장에 가서 부위별 운동하기')+field('priority','중요도 (운동 강도가 아닙니다)','',p.priority||'medium',Object.entries(pri))+field('success_criteria','완료 목표','text',p.success_criteria,null,'예: 예정한 운동 3회를 모두 완료하기')+field('estimated_minutes','계획 전체 예상 시간 (분)','number',p.estimated_minutes??0)+'',async d=>{const r=await api('plans',{...d,id:p.id,source_reflection_id:source||p.source_reflection_id});plan=r.id});
}
function todoForm(t={}){workoutForm(t.scheduled_date||selectedDate||stats.today,t);}
function filter(){
 const ids={search:'search',body:'bodyFilter',status:'statusFilter',priority:'priorityFilter',from:'from',to:'to',sort:'sort'};
 for(const [key,id] of Object.entries(ids))filters[key]=$('#'+id).value;
 const ts=GymCore.query(state.todos.filter(t=>activePlans().some(p=>p.id===t.plan_id)),state.workout_exercises,state.execution_logs,{...filters,plan});
 $('#sortLabel').textContent='정렬: '+$('#sort').selectedOptions[0].text+' · 동률 시 ID 오름차순';$('#results').innerHTML=cards(ts);bindCards();
}
function infoModal(title,html){modal(title,html,async()=>{});$('#form button[type=submit]').hidden=true;$('#cancel').textContent='닫기';}
function planSummary(p){return `<dl class="summary"><dt>제목</dt><dd>${esc(p.title)}</dd><dt>기간</dt><dd>${esc(p.start_date)} ~ ${esc(p.end_date)}</dd><dt>목표</dt><dd>${esc(p.goal||'미입력')}</dd><dt>성공 기준</dt><dd>${esc(p.success_criteria)}</dd><dt>우선순위</dt><dd>${esc(pri[p.priority])}</dd><dt>예상 시간</dt><dd>${p.estimated_minutes}분</dd></dl>`;}
function showPlanHistory(){
 const current=state.plans.find(p=>p.id===plan);
 const revisions=state.plan_revisions.filter(r=>r.plan_id===plan).sort((a,b)=>a.created_at.localeCompare(b.created_at)||a.id.localeCompare(b.id));
 const keys={title:'제목',start_date:'시작일',end_date:'종료일',goal:'목표',success_criteria:'성공 기준',priority:'우선순위',estimated_minutes:'예상 시간'};
 let html='';
 revisions.forEach((r,i)=>{const before=JSON.parse(r.snapshot);const after=i+1<revisions.length?JSON.parse(revisions[i+1].snapshot):current;const changes=Object.entries(keys).filter(([k])=>before[k]!==after[k]).map(([k,label])=>`<li>${label}: ${esc(k==='priority'?pri[before[k]]:before[k])} → ${esc(k==='priority'?pri[after[k]]:after[k])}</li>`).join('');html+=`<article class="card"><h3>${i===0?'최초 계획':'이전 버전 '+(i+1)}</h3>${planSummary(before)}<p class="muted">${seoul(r.created_at)} 수정</p><ul>${changes||'<li>주요 항목 변경 없음</li>'}</ul></article>`});
 infoModal('이전 계획과 변경 내용',html+`<article class="card"><h3>현재 계획${revisions.length?'':' · 아직 수정 이력 없음'}</h3>${planSummary(current)}</article>`);
}
function exerciseHTML(value){const ex=GymCore.exercises(value);return ex.length?ex.map(e=>`<div class="exercise-result"><strong>${esc(e.name)}</strong><ul>${e.sets.map((s,i)=>`<li>${i+1}세트 · ${s.weight}kg × ${s.reps}회</li>`).join('')||'<li>세트 기록 없음</li>'}</ul></div>`).join(''):'<p class="muted">종목 기록 없음</p>';}
function logHTML(l){return `<article class="card"><p class="muted">${seoul(l.started_at)} ~ ${seoul(l.ended_at)}</p><strong>${l.actual_minutes}분</strong><p>${esc(l.content||'수행 메모 없음')}</p><p>계획대로 못한 이유: ${esc(l.blocker||'없음')}</p>${exerciseHTML(l.performed_exercises)}<button type="button" data-edit-log="${esc(l.id)}">운동한 시간·수행 내용 수정</button></article>`;}
function evidence(key){
 let html=`<p class="muted">${esc(state.plans.find(p=>p.id===plan)?.title)} · ${period.start} ~ ${period.end}<br>선택한 운동 예정일 범위에 연결된 기록입니다.</p>`;
 if(key==='actual'){
  html+=`<p>실제 시간 합계 <strong>${stats.values.actual}분</strong></p>`+stats.evidence.actual.map(l=>{const t=state.todos.find(t=>t.id===l.todo_id);return `<article class="card"><h3>${esc(t?.title)}</h3><p>${seoul(l.started_at)} ~ ${seoul(l.ended_at)} · <strong>${l.actual_minutes}분</strong></p><p>${esc(l.blocker)}</p><button type="button" data-evidence-detail="${esc(l.todo_id)}">이 운동의 종목·수행 기록 보기</button></article>`}).join('');
 }else{
  const list=key==='difference'?stats.evidence.difference.todos:stats.evidence[key];
  if(key==='difference')html+=`<p>실제 ${stats.values.actual} − 예상 ${stats.values.estimated} = <strong>${stats.values.difference}분</strong></p>`;
  html+=list.map(t=>{const logs=stats.evidence.actual.filter(l=>l.todo_id===t.id);const actual=logs.reduce((s,l)=>s+l.actual_minutes,0);return `<article class="card"><h3>${esc(t.title)}</h3><p class="muted">${t.scheduled_date} · ${t.status==='completed'?'완료':'진행 중'} · 마감 ${t.due_date}</p><p>예상 ${t.estimated_minutes}분 · 실제 ${Math.round(actual*100)/100}분 · 차이 ${Math.round((actual-t.estimated_minutes)*100)/100}분</p>${key==='blocked'?logs.filter(l=>l.blocker.trim()).map(l=>`<p>계획대로 못한 이유: ${esc(l.blocker)}</p>`).join(''):''}<button type="button" data-evidence-detail="${esc(t.id)}">이 운동의 종목·수행 기록 보기</button></article>`}).join('');
 }
 if(!stats.values.planned)html+='<p class="empty">이 기간에 해당하는 운동 기록이 없습니다.</p>';
 infoModal(labels[key]+' · 포함된 운동',html);
 document.querySelectorAll('[data-evidence-detail]').forEach(b=>b.onclick=()=>detail(b.dataset.evidenceDetail,key));
}
function exerciseForm(todoId,e={}){modal(e.id?'계획 종목 수정':'계획 종목 추가',field('name','운동 종목','text',e.name||'')+field('weight','계획 중량 (kg)','number',e.weight??0)+field('reps','계획 횟수','number',e.reps??10)+field('sets','계획 세트 수','number',e.sets??3),d=>api('exercises',{...d,id:e.id,todo_id:todoId}));}
function detail(id,backKey=''){
 const t=state.todos.find(t=>t.id===id);if(!t)return;
 const ex=state.workout_exercises.filter(e=>e.todo_id===id);
 const logs=state.execution_logs.filter(l=>l.todo_id===id).sort((a,b)=>b.started_at.localeCompare(a.started_at));
 infoModal(t.title,`${backKey?'<button type="button" id="backEvidence">← 이 숫자에 포함된 운동 목록</button>':''}<p class="muted">${t.scheduled_date} · 예상 ${t.estimated_minutes}분</p><h3>운동 전에 정한 종목</h3>${ex.map(e=>`<div class="card"><strong>${esc(e.name)}</strong><p>${e.weight}kg × ${e.reps}회 × ${e.sets}세트</p><div class="actions"><button type="button" data-edit-ex="${esc(e.id)}">계획 종목 수정</button><button type="button" data-del-ex="${esc(e.id)}">계획 종목 삭제</button></div></div>`).join('')||'<p class="muted">등록된 종목 없음</p>'}<div class="actions"><button type="button" id="addEx">＋ 할 운동 종목 추가</button><button type="button" id="addLog" class="primary">＋ 실제 운동한 내용 기록</button></div><h3 class="section-title">실제로 운동한 기록 · 서울 시간</h3>${logs.map(logHTML).join('')||'<p class="muted">아직 수행 기록 없음</p>'}`);
 if($('#backEvidence'))$('#backEvidence').onclick=()=>evidence(backKey);
 $('#addEx').onclick=()=>exerciseForm(id);
 $('#addLog').onclick=()=>logForm(id);
 document.querySelectorAll('[data-edit-ex]').forEach(b=>b.onclick=()=>exerciseForm(id,ex.find(e=>e.id===b.dataset.editEx)));
 document.querySelectorAll('[data-del-ex]').forEach(b=>b.onclick=async()=>{if(!confirm('계획 종목을 삭제할까요? 실제 수행 기록은 유지됩니다.'))return;try{await api('delete-exercise',{id:b.dataset.delEx});await load();detail(id,backKey)}catch(e){$('#formError').textContent=e.message}});
 document.querySelectorAll('[data-edit-log]').forEach(b=>b.onclick=()=>logForm(id,logs.find(l=>l.id===b.dataset.editLog)));
}
function localInput(timestamp){const parts=new Intl.DateTimeFormat('sv-SE',{timeZone:'Asia/Seoul',year:'numeric',month:'2-digit',day:'2-digit',hour:'2-digit',minute:'2-digit',second:'2-digit',hourCycle:'h23'}).format(new Date(timestamp));return parts.replace(' ','T');}
function logForm(todoId,log={}){
 const t=state.todos.find(t=>t.id===todoId);
 let draft=log.id?GymCore.exercises(log.performed_exercises):GymCore.exercises(state.workout_exercises.filter(e=>e.todo_id===todoId));
 const date=t.scheduled_date;
 modal(log.id?'운동한 기록 수정':'실제 운동한 내용 기록',field('started_at','시작 시각 (서울)','datetime-local',log.started_at?localInput(log.started_at):date+'T18:00')+field('ended_at','종료 시각 (서울)','datetime-local',log.ended_at?localInput(log.ended_at):date+'T19:00')+'<p id="durationPreview" class="muted" aria-live="polite"></p><h3>실제 수행 종목 · 계획과 별도로 저장</h3><div id="exerciseEditor"></div><button type="button" id="addPerformed">＋ 실제로 한 운동 추가</button>'+field('content','실제 수행 내용','textarea',log.content||'')+field('blocker','계획대로 못한 이유 (예: 기구 대기, 없으면 비움)','text',log.blocker||''),async d=>{
   const r=await api('logs',{...d,id:log.id,todo_id:todoId,started_at:d.started_at.length===16?d.started_at+':00+09:00':d.started_at+'+09:00',ended_at:d.ended_at.length===16?d.ended_at+':00+09:00':d.ended_at+'+09:00',performed_exercises:draft});return r;
 });
 const duration=()=>{const a=$('[name=started_at]').value,b=$('[name=ended_at]').value;const min=(Date.parse(b+'+09:00')-Date.parse(a+'+09:00'))/60000;$('#durationPreview').textContent=Number.isFinite(min)&&min>=0?'실제 소요 시간: '+min+'분':'종료 시각은 시작 시각 이후여야 합니다.'};
 $('[name=started_at]').oninput=()=>{duration();draw()};$('[name=ended_at]').oninput=duration;duration();
 function recent(name){return GymCore.latest(state.execution_logs.filter(l=>state.todos.some(t=>t.id===l.todo_id&&!t.deleted_at&&activePlans().some(p=>p.id===t.plan_id))),name,($('[name=started_at]').value.length===16?$('[name=started_at]').value+':00':$('[name=started_at]').value)+'+09:00',log.id||'')}
 function draw(){
  $('#exerciseEditor').innerHTML=draft.map((e,i)=>{const prior=recent(e.name);return `<section class="exercise-editor"><div class="row"><label>운동 종목명<input data-ex-name="${i}" value="${esc(e.name)}" required></label><button type="button" data-remove-performed="${i}">종목 삭제</button></div><div class="previous"><p class="muted">${prior?'최근 수행 · '+seoul(prior.log.started_at)+'<br>'+prior.exercise.sets.map(s=>`${s.weight}kg × ${s.reps}회`).join(' / '):'이전 수행 기록이 없습니다'}</p>${prior?`<button type="button" data-copy="${i}">지난번 중량·횟수 불러오기</button>`:''}</div><div class="set-head"><span>세트</span><span>중량 (kg)</span><span>횟수</span><span></span></div>${e.sets.map((set,j)=>`<div class="set-row"><span>${j+1}</span><input type="number" min="0" max="10000" step="0.5" aria-label="${esc(e.name)} ${j+1}세트 중량" value="${set.weight}" data-set="${i},${j},weight" required><input type="number" min="0" max="100000" step="1" aria-label="${esc(e.name)} ${j+1}세트 횟수" value="${set.reps}" data-set="${i},${j},reps" required><button type="button" data-remove-set="${i},${j}">세트 삭제</button></div>`).join('')}<button type="button" data-add-set="${i}">＋ 세트 추가</button></section>`}).join('')||'<p class="muted">수행 종목을 추가하세요. 종목 없이 시간·메모만 기록할 수도 있습니다.</p>';
  document.querySelectorAll('[data-ex-name]').forEach(input=>{input.oninput=()=>draft[+input.dataset.exName].name=input.value;input.onchange=draw});
  document.querySelectorAll('[data-set]').forEach(input=>input.oninput=()=>{const [i,j,k]=input.dataset.set.split(',');draft[+i].sets[+j][k]=input.value===''?null:Number(input.value)});
  document.querySelectorAll('[data-remove-performed]').forEach(b=>b.onclick=()=>{draft.splice(+b.dataset.removePerformed,1);draw()});
  document.querySelectorAll('[data-remove-set]').forEach(b=>b.onclick=()=>{const [i,j]=b.dataset.removeSet.split(',').map(Number);draft[i].sets.splice(j,1);draw()});
  document.querySelectorAll('[data-add-set]').forEach(b=>b.onclick=()=>{const e=draft[+b.dataset.addSet];e.sets.push(e.sets.length?{...e.sets.at(-1)}:{weight:0,reps:10});draw()});
  document.querySelectorAll('[data-copy]').forEach(b=>b.onclick=()=>{const i=+b.dataset.copy;const prior=recent(draft[i].name);if(prior)draft[i]=structuredClone(prior.exercise);draw()});
 }
 $('#addPerformed').onclick=()=>{draft.push({name:'',sets:[{weight:0,reps:10}]});draw()};draw();
}
async function deletePlan(){
 const p=state.plans.find(p=>p.id===plan);if(!p)return;
 const count=todos().length;
 if(!confirm(`‘${p.title}’ 계획을 삭제할까요?\n연결된 운동 일정 ${count}개와 실행 기록·회고가 화면과 집계에서 제외됩니다.\n‘삭제한 주간 계획 복원’에서 되돌릴 수 있습니다.`))return;
 try{await api('delete-plan',{id:p.id});await load()}catch(e){$('#error').textContent=e.message}
}
function recordNotice(){
 const deletedPlans=state.plan_trash||[];
 if(!activePlans().length&&deletedPlans.length){
  const ids=new Set(deletedPlans.map(p=>p.plan_id));const count=state.todos.filter(t=>ids.has(t.plan_id)).length;
  return `<section class="record-notice" role="status"><strong>기록이 사라진 것이 아니라, 계획이 삭제된 상태예요.</strong><p>주간 계획 ${deletedPlans.length}개와 연결된 운동 일정 ${count}개가 보관되어 있습니다. 계획을 복원하면 다시 볼 수 있어요. 별도로 삭제했던 일정은 일정 복원에서 되돌릴 수 있습니다.</p><button data-trash-plans>삭제한 주간 계획 확인·복원</button></section>`;
 }
 const deleted=state.todos.filter(t=>t.plan_id===plan&&t.deleted_at);
 if(deleted.length)return `<section class="record-notice" role="status"><strong>이 계획에 삭제한 운동 일정이 ${deleted.length}개 있습니다.</strong><p>삭제한 일정은 통계에서 제외됩니다. 기록은 보관되어 있으며 복원할 수 있어요.</p><button data-trash-todos>삭제한 운동 일정 확인·복원</button></section>`;
 return '';
}
function todoTrash(){
 if(!plan)return;
 const deleted=state.todos.filter(t=>t.plan_id===plan&&t.deleted_at).sort((a,b)=>b.deleted_at.localeCompare(a.deleted_at));
 infoModal('삭제한 운동 일정',`<p class="muted">${esc(state.plans.find(p=>p.id===plan)?.title)} · 복원하면 원래 완료 상태와 연결된 실행 기록이 함께 다시 표시됩니다.</p>${deleted.map(t=>`<article class="card"><h3>${esc(t.title)}</h3><p class="muted">예정 ${t.scheduled_date} · 마감 ${t.due_date}<br>${t.status==='completed'?'완료한 운동':'완료 전 운동'} · 예상 ${t.estimated_minutes}분<br>삭제: ${seoul(t.deleted_at)}</p><button type="button" data-restore-todo="${esc(t.id)}">이 운동 일정 복원</button></article>`).join('')||'<p class="empty">삭제한 운동 일정이 없습니다.</p>'}`);
 document.querySelectorAll('[data-restore-todo]').forEach(b=>b.onclick=async()=>{try{await api('restore-todo',{id:b.dataset.restoreTodo});$('#dialog').close();await load()}catch(e){$('#formError').textContent=e.message}});
}
function planTrash(){
 const deleted=(state.plan_trash||[]).map(d=>({...state.plans.find(p=>p.id===d.plan_id),deleted_at:d.deleted_at}));
 infoModal('삭제한 계획',`<p class="muted">연결된 운동 일정·실행 기록·회고는 보존되어 있습니다. 복원하면 다시 표시됩니다.</p>${deleted.map(p=>`<article class="card"><h3>${esc(p.title)}</h3><p class="muted">${esc(p.start_date)} ~ ${esc(p.end_date)}<br>삭제: ${seoul(p.deleted_at)}</p><button type="button" data-restore-plan="${esc(p.id)}">이 주간 계획 복원</button></article>`).join('')||'<p class="empty">삭제한 계획이 없습니다.</p>'}`);
 document.querySelectorAll('[data-restore-plan]').forEach(b=>b.onclick=async()=>{try{await api('restore-plan',{id:b.dataset.restorePlan});plan=b.dataset.restorePlan;$('#dialog').close();await load()}catch(e){$('#formError').textContent=e.message}});
}
function sourceReflection(id){const r=state.reflections.find(r=>r.id===id);if(!r)return;const p=state.plans.find(p=>p.id===r.plan_id);infoModal('개선점의 출처 회고',`<h3>${esc(p?.title||'이전 계획')}</h3><p>${r.start_date} ~ ${r.end_date}</p><p>${esc(r.note)}</p><strong>${esc(r.improvement)}</strong><p class="muted">회고 ID: ${esc(r.id)}</p>`);}
function bindCards(){document.querySelectorAll('[data-edit]').forEach(b=>b.onclick=()=>todoForm(state.todos.find(t=>t.id===b.dataset.edit)));document.querySelectorAll('[data-detail]').forEach(b=>b.onclick=()=>detail(b.dataset.detail));document.querySelectorAll('[data-status]').forEach(b=>{const key=crypto.randomUUID(),t=state.todos.find(t=>t.id===b.dataset.status),action=t.status==='completed'?'undo':'complete';b.onclick=async()=>{try{await api(action,{id:t.id,key});await load()}catch(e){$('#error').textContent=e.message}}});document.querySelectorAll('[data-delete]').forEach(b=>b.onclick=async()=>{if(confirm('이 운동 일정을 삭제할까요? 회고 집계에서 제외됩니다.')){await api('delete',{id:b.dataset.delete});await load()}})}
function bind(){bindCards();document.querySelectorAll('[data-trash-plans]').forEach(b=>b.onclick=planTrash);document.querySelectorAll('[data-trash-todos]').forEach(b=>b.onclick=todoTrash);if($('#planPeriod'))$('#planPeriod').onclick=()=>{period=GymCore.planPeriod(activePlans(),plan,stats.today);load()};if($('#startGuide'))$('#startGuide').ontoggle=()=>{guideOpen=$('#startGuide').open};document.querySelectorAll('[data-start-todo]').forEach(b=>b.onclick=()=>todoForm());document.querySelectorAll('[data-go]').forEach(b=>b.onclick=()=>{page=b.dataset.go;load()});document.querySelectorAll('[data-start-plan]').forEach(b=>b.onclick=()=>planForm());if($('#deletePlan'))$('#deletePlan').onclick=deletePlan;if($('#planTrash'))$('#planTrash').onclick=planTrash;document.querySelectorAll('[data-source]').forEach(b=>b.onclick=()=>sourceReflection(b.dataset.source));if($('#prevWeek'))$('#prevWeek').onclick=()=>{period=GymCore.shift(period,-7);load()};if($('#nextWeek'))$('#nextWeek').onclick=()=>{period=GymCore.shift(period,7);load()};if($('#thisWeek'))$('#thisWeek').onclick=()=>{period=GymCore.week(stats.today);load()};if($('#editPlan'))$('#editPlan').onclick=()=>planForm(state.plans.find(p=>p.id===plan));if($('#newTodo'))$('#newTodo').onclick=()=>todoForm();if($('#history'))$('#history').onclick=showPlanHistory;document.querySelectorAll('[data-evidence]').forEach(b=>b.onclick=()=>evidence(b.dataset.evidence));if($('#search'))for(const s of ['search','bodyFilter','statusFilter','priorityFilter','from','to','sort'])$('#'+s).oninput=filter;if($('#statsFilter'))$('#statsFilter').onclick=async()=>{try{const a=$('#statsFrom').value,b=$('#statsTo').value;if(a&&b&&a>b)throw Error('기간 순서를 확인하세요');if(!a||!b)throw Error('시작일과 종료일을 선택하세요');period={start:a,end:b};await load()}catch(e){$('#error').textContent=e.message}};if($('#newReflection'))$('#newReflection').onclick=()=>{if(!plan)return alert('먼저 계획을 등록하세요');const p=state.plans.find(p=>p.id===plan);modal('이번 주 소감·개선점 쓰기',field('start_date','기간 시작','date',$('#statsFrom').value||p.start_date)+field('end_date','기간 종료','date',$('#statsTo').value||p.end_date)+field('note','이번 주 운동은 어땠나요?','textarea')+field('improvement','다음 주에 바꿀 점 한 가지','textarea'),d=>api('reflections',{...d,plan_id:plan}))};document.querySelectorAll('[data-next]').forEach(b=>b.onclick=()=>planForm({},b.dataset.next))}
$('#calendarHome').onclick=()=>{page='대시보드';load()};$('#bodyReport').onclick=()=>{page='목표·변화';load()};$('#planningTools').onclick=planningTools;$('#nav').onclick=e=>{if(e.target.dataset.page){page=e.target.dataset.page;load()}};$('#newPlan').onclick=()=>planForm();$('#planSelect').onchange=()=>{plan=$('#planSelect').value;load()};$('#cancel').onclick=()=>requestDialogClose($('#dialog'));$('#export').onclick=async()=>{try{const data=await api('export');const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='gym-pds-export.json';a.click();URL.revokeObjectURL(url)}catch(e){$('#error').textContent=e.message}};load();scheduleKoreaDateCheck();
