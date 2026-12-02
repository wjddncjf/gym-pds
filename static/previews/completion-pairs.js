const styles=[
['a','A · 날짜 원형 표시','완료는 체크 원, 미완료는 점선 원','✓','○','체크 원 = 완료','점선 원 = 미완료'],
['b','B · 다이어리 도장','완료·미완료 도장을 찍는 방식','완료','미완료','초록 도장 = 완료','주황 도장 = 미완료'],
['c','C · 모서리 표시','완료는 체크, 미완료는 빈 동그라미','✓','○','체크 = 완료','빈 원 = 미완료'],
['d','D · 날짜 칸 배경','초록·살구색 배경으로 넓게 구분','✓','○','초록 배경 = 완료','살구 배경 = 미완료'],
['e','E · 옆줄과 짧은 글씨','칸 왼쪽 선과 상태를 함께 표시','✓ 완료','○ 미완료','초록 선 = 완료','주황 선 = 미완료'],
['f','F · 작은 상태 점','가장 작은 표시로 차분하게 구분','●','○','초록 점 = 완료','주황 빈 점 = 미완료'],
['g','G · 체크와 X','기호만으로 가장 분명하게 구분','✓','×','체크 = 완료','X = 미완료'],
['h','H · 칸 아래 상태선','완료는 굵은 선, 미완료는 가는 선','완료','미완료','굵은 초록 선 = 완료','가는 주황 선 = 미완료']
];
const workouts={16:'어깨·코어',17:'하체 운동',18:'가슴·삼두',19:'등·이두',20:'코어 운동',21:'하체 운동'};
const done=[16,18],miss=[17,19];
document.querySelector('#options').innerHTML=styles.map(([kind,title,desc,yes,no,yesText,noText])=>`<section class="option ${kind}"><div class="heading"><h2>${title}</h2><p>${desc}</p></div><div class="week">${['일','월','화','수','목','금','토'].map(d=>`<span>${d}</span>`).join('')}</div><div class="dates">${Array.from({length:7},(_,i)=>i+15).map(day=>`<div class="day ${done.includes(day)?'done':miss.includes(day)?'miss':''} ${day===20?'today':''}"><span class="number">${day}</span>${workouts[day]?`<span class="event">${workouts[day]}</span>`:''}<span class="mark">${done.includes(day)?yes:miss.includes(day)?no:''}</span></div>`).join('')}</div><div class="legend"><b>${yesText}</b><em>${noText}</em></div></section>`).join('');
