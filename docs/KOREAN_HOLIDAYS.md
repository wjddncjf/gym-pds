# 대한민국 달력 표시 기준

자료 확인일: 2026-11-20. 포함 연도: 2026~2027.

- 토요일은 파랑, 일요일과 공휴일은 붉은색으로 표시한다. 공휴일인 토요일은 붉은색을 우선한다.
- 날짜는 Asia/Seoul 기준이다. 공휴일 이름은 달력, 날짜별 메모장, 오늘 카드에 표시한다.
- 공휴일과 대체공휴일은 발표된 실제 날짜를 static/core.js의 KR_HOLIDAYS에 보관한다. 모든 주말 공휴일에 일괄 대체공휴일을 생성하지 않는다. 현충일 등은 별도 대체공휴일을 만들지 않는다.
- 2026년 노동절·제헌절 지정 변경 및 6월 3일 지방선거일을 반영한다.
- 새 임시공휴일, 법령 변경은 자동 동기화되지 않는다. 정부 발표를 확인한 뒤 KR_HOLIDAYS와 테스트, 확인일을 함께 갱신한다. 알려지지 않은 연도는 주말만 표시하고 자료 없음 안내를 표시한다.
- 사용자 운동 일정과 분리된 읽기 전용 자료이며 기존 데이터베이스는 변경하지 않는다.

출처:

- 우주항공청, 2026년 월력요항 발표: https://www.kasa.go.kr/prog/plcyBrf/brief/kor/sub01_01_04/view.do?plcyBrfNo=202
- 우주항공청, 2027년 월력요항 발표(2026-06-29): https://www.kasa.go.kr/prog/plcyBrf/brief/kor/sub01_01_04/view.do?plcyBrfNo=431
- 인사혁신처, 올해부터 노동절·제헌절 공휴일로(2026-04-29): https://www.mpm.go.kr/mpm/comm/newsPress/newsPressRelease/?cntId=4250&mode=view
- 중앙선거관리위원회, 대한민국 유권자가 되다(지방선거일 안내): https://www.nec.go.kr/common/board/Download.do?bcIdx=227983&cbIdx=1129&streFileNm=4d70b48b-4072-4daa-b2fd-4f674c542639.pdf
- 2027년 부처님오신날 날짜 교차 확인: https://holiday.kimgoon.kr/holidays/2027/buddha-birthday

검증: Node에서 주말, 설날·추석, 대체공휴일, 지방선거일, 현충일 이후 비공휴일, 자료 없는 연도를 확인한다. 2026년 개정 이후 및 2027년 일요일 포함 공휴일 수는 각각 72일이다. 이전 연도 법령에 현재 규칙을 소급하지 않도록 연도별 표를 유지한다.
