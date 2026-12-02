let companionState=null,previousRewardKeys=null,previousStage=null,toastTimer=null;
const partnerAnimals={bear:{name:'곰',description:'차분하고 든든한 운동 친구'},hamster:{name:'햄스터',description:'작지만 부지런한 운동 친구'},tiger:{name:'호랑이',description:'활기차고 자신 있는 운동 친구'}};
function partnerSprite(species,stage,extra=''){return `<span class="partner-sprite animal-${species} growth-${stage} ${extra}" role="img" aria-label="${partnerAnimals[species].name} · ${['첫 만남','루틴 적응','든든한 파트너'][stage]}"></span>`;}
function updateCompanion(next){
 const keys=new Set(next.rewards.map(r=>r.reward_key));
 const added=previousRewardKeys?next.rewards.filter(r=>!previousRewardKeys.has(r.reward_key)):[];
 const leveled=previousStage!==null&&next.stage>previousStage;
 if(next.profile?.effects_enabled===0){clearTimeout(toastTimer);if($('#companionToast'))$('#companionToast').hidden=true;}
 companionState=next;previousRewardKeys=keys;previousStage=next.stage;
 if(added.length&&next.profile?.effects_enabled){
  const special=added.find(r=>r.kind==='week')||added.find(r=>r.kind==='day')||added.find(r=>r.kind==='workout')||added.find(r=>r.kind==='improvement');
  if(special||leveled){const message=leveled?`${next.profile.nickname}가 ‘${next.stage_name}’로 성장했어요!`:special.kind==='week'?'주간 완주! 현재 등록한 운동을 모두 마쳤어요.':special.kind==='day'?`${dayLabel(special.source_id)} 운동 계획을 모두 해냈어요!`:special.kind==='improvement'?'회고가 다음 계획으로 이어졌어요!':'운동 완료! 또 하나의 기록을 쌓았어요.';
   setTimeout(()=>companionCelebrate(message,added.reduce((sum,r)=>sum+r.xp,0)),50);
  }
 }
}
function partnerPanel(){
 const buddy=companionState;if(!buddy)return '';
 const p=buddy.profile;
 if(!p)return `<section class="partner-panel unselected"><div class="partner-mini-group">${Object.keys(partnerAnimals).map(k=>partnerSprite(k,0,'mini')).join('')}</div><div class="partner-copy"><h2>나의 운동 파트너</h2><p>함께 기록하고, 함께 성장할 친구를 골라보세요.</p></div><button class="primary" data-select-partner>파트너 선택</button></section>`;
 const next=buddy.next_xp,within=next?buddy.xp-buddy.stage_start:1,range=next?next-buddy.stage_start:1;
 const tasks=allWorkouts().filter(t=>t.scheduled_date===selectedDate),finished=tasks.length&&tasks.every(t=>t.status==='completed');
 const message=finished?'계획한 운동을 모두 해냈네요. 하이파이브!':!tasks.length?'운동이 없는 날도 성장도는 그대로예요.':'계획한 운동을 하나씩, 함께 해봐요.';
 return `<section class="partner-panel ${p.effects_enabled?'partner-motion':''}">${partnerSprite(p.species,buddy.stage)}<div class="partner-copy"><div class="partner-title"><h2>${esc(p.nickname)}</h2><span class="tag">${buddy.stage_name}</span></div><p>${message}</p><div class="partner-xp"><span>누적 ${buddy.xp} XP</span><span>${next?`다음 성장까지 ${next-buddy.xp} XP`:'모든 성장 단계 달성 ✓'}</span></div>${progress(within,range,'파트너 성장 경험치')}</div><div class="partner-buttons"><button data-select-partner>파트너·이름 변경</button><button data-partner-history>성장 기록·배지</button></div></section>`;
}
function selectPartner(){
 const current=companionState?.profile,stage=companionState?.stage||0;
 modal('나의 운동 파트너',`<div class="partner-choices" role="group" aria-label="동물 선택">${Object.entries(partnerAnimals).map(([k,a])=>`<label class="partner-choice"><input type="radio" name="species" value="${k}" ${k===(current?.species||'bear')?'checked':''}><strong>${a.name}</strong><span class="animal-description">${a.description}</span><span class="growth-preview">${partnerSprite(k,0,'preview')}<span aria-hidden="true">→</span>${partnerSprite(k,2,'preview')}</span><span class="choice-note">첫 만남 → 성장한 모습</span></label>`).join('')}</div>${field('nickname','파트너 이름 (20자 이내)','text',current?.nickname||'',null,'예: 든든이')}${field('effects_enabled','짧은 축하 효과','',current?.effects_enabled===0?'off':'on',[['on','켜기'],['off','끄기']])}<p class="muted">어떤 동물을 골라도 보상은 같아요. 바꿔도 경험치와 배지는 유지됩니다.</p>`,d=>api('companion-profile',{species:d.species,nickname:d.nickname,effects_enabled:d.effects_enabled==='on'}));
 $('#dialog').classList.add('partner-dialog');$('#form button[type=submit]').textContent='이 파트너와 함께하기';
}
function partnerHistory(){
 const b=companionState;if(!b)return;
 const badges=[['first_workout','첫 운동 완료','운동 1회 완료'],['ten_workouts','꾸준한 운동 친구','서로 다른 운동 10회 완료'],['reflection','돌아보는 힘','회고 작성'],['improvement','다음으로 한 걸음','회고를 다음 계획에 연결'],['weekly_finish','주간 완주','그 주에 등록한 운동 모두 완료']];
 const range=GymCore.monthRange(calMonth||stats.today.slice(0,7));
 const workouts=allWorkouts().filter(t=>t.scheduled_date>=range.start&&t.scheduled_date<=range.end);
 const days=[...new Set(workouts.map(t=>t.scheduled_date))].filter(d=>workouts.filter(t=>t.scheduled_date===d).every(t=>t.status==='completed'));
 infoModal('함께 쌓은 성장 기록',`<div class="partner-history-heading">${b.profile?partnerSprite(b.profile.species,b.stage,'history'):'<h3>아직 파트너를 고르지 않았어요</h3>'}<div><h3>${esc(b.profile?.nickname||'나의 운동 기록')}</h3><strong>${b.xp} XP · ${b.stage_name}</strong></div></div><h3>${Number(range.start.slice(5,7))}월의 성취</h3><div class="achievement-counts"><span>완료 운동 <b>${workouts.filter(t=>t.status==='completed').length}회</b></span><span>완료 스탬프 <b>${days.length}일</b></span></div><h3>나의 배지</h3><div class="badge-grid">${badges.map(([k,title,condition])=>`<div class="achievement-badge ${b.badges[k]?'earned':''}"><span aria-hidden="true">${b.badges[k]?'★':'○'}</span><strong>${title}</strong><small>${b.badges[k]?'획득 완료':condition}</small></div>`).join('')}</div><details class="reward-rules"><summary>경험치와 성장 기준</summary><ul><li>운동 첫 완료 20 XP, 해당 운동의 첫 실행 기록 10 XP</li><li>하루 운동 모두 완료 10 XP, 주간 운동 모두 완료 30 XP</li><li>계획별 첫 회고 15 XP, 그 회고를 다음 계획에 반영 15 XP</li><li>120 XP: 루틴 적응 · 360 XP: 든든한 파트너</li><li>같은 운동을 취소·재완료하거나 기록을 여러 번 써도 중복 보상되지 않습니다.</li><li>배지·경험치는 달성 시점의 이력입니다. 이후 계획을 바꾸거나 삭제해도 회수하지 않으며, 캘린더 스탬프는 현재 계획 상태를 따릅니다.</li><li>체중·근육량·중량·운동 시간으로 경험치를 주지 않습니다. 쉬어도 성장도는 줄어들지 않습니다.</li></ul></details>`);
}
function weekAchievement(){
 const range=GymCore.week(selectedDate);const list=allWorkouts().filter(t=>t.scheduled_date>=range.start&&t.scheduled_date<=range.end);
 if(!list.length||!list.every(t=>t.status==='completed'))return '';
 return `<section class="weekly-achievement"><span class="finish-mark" aria-hidden="true">✓</span><div><strong>이번 주의 약속을 해냈어요!</strong><p>${range.start} ~ ${range.end} · 현재 계획한 운동 ${list.length}회 모두 완료</p></div><button data-partner-history>성장 기록 보기</button></section>`;
}
function bindPartner(){
 document.querySelectorAll('[data-select-partner]').forEach(b=>b.onclick=selectPartner);
 document.querySelectorAll('[data-partner-history]').forEach(b=>b.onclick=partnerHistory);
}
function companionCelebrate(message,xp){
 if(!companionState?.profile?.effects_enabled)return;
 const toast=$('#companionToast');clearTimeout(toastTimer);
 toast.innerHTML=`${partnerSprite(companionState.profile.species,companionState.stage,'toast-avatar')}<div><strong>${esc(message)}</strong><span>함께 쌓은 경험치 +${xp} XP</span></div><button aria-label="축하 메시지 닫기" id="closeCelebration">×</button><span class="celebration-sparks" aria-hidden="true">✦ ✧ ✦</span>`;
 toast.hidden=false;toast.classList.remove('celebrate');void toast.offsetWidth;toast.classList.add('celebrate');
 $('#closeCelebration').onclick=()=>{toast.hidden=true};toastTimer=setTimeout(()=>{toast.hidden=true},6500);
}
