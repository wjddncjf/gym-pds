"""Review five actual usage dates from ordinary diary records, without daily confirmation."""
import json
import uuid
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from zoneinfo import ZoneInfo

def today():
    return datetime.now(ZoneInfo('Asia/Seoul')).date().isoformat()

def init(c):
    c.executescript('''
    CREATE TABLE IF NOT EXISTS study_config(id INTEGER PRIMARY KEY CHECK(id=1),question TEXT NOT NULL,metric TEXT NOT NULL,unit TEXT NOT NULL,initial_rule TEXT NOT NULL,created_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS study_days(id TEXT PRIMARY KEY,record_date TEXT NOT NULL UNIQUE,value INTEGER NOT NULL CHECK(value>=0),evidence TEXT NOT NULL,note TEXT NOT NULL,recorded_at TEXT NOT NULL);
    CREATE TABLE IF NOT EXISTS study_changes(id INTEGER PRIMARY KEY CHECK(id=1),new_rule TEXT NOT NULL,reason TEXT NOT NULL,day1_id TEXT NOT NULL REFERENCES study_days(id),day2_id TEXT NOT NULL REFERENCES study_days(id),changed_at TEXT NOT NULL);
    ''')
    if 'source' not in [r[1] for r in c.execute('PRAGMA table_info(study_days)')]:
        c.execute("ALTER TABLE study_days ADD COLUMN source TEXT NOT NULL DEFAULT 'legacy'")

def refresh(c):
    for day in c.execute("SELECT id,record_date FROM study_days WHERE source='calendar'").fetchall():
        ids=[r[0] for r in c.execute("SELECT t.id FROM todos t LEFT JOIN plan_trash x ON x.plan_id=t.plan_id WHERE t.scheduled_date=? AND t.status='completed' AND t.deleted_at IS NULL AND x.plan_id IS NULL ORDER BY t.id",(day['record_date'],))]
        c.execute('UPDATE study_days SET value=?,evidence=? WHERE id=?',(len(ids),json.dumps(ids),day['id']))

def track(c,path,stamp):
    # Read-only visits, login, settings and demo reset are not usage evidence.
    if path not in {'plans','todos','calendar-workout','exercises','logs','complete','undo','reflections','meals','body-metrics','fitness-goals','delete','delete-plan','restore-plan','restore-todo','delete-exercise','delete-meal','delete-body-metric','delete-fitness-goal'}:return
    config=c.execute('SELECT * FROM study_config').fetchone()
    if not config:return
    day=datetime.fromisoformat(stamp).astimezone(ZoneInfo('Asia/Seoul')).date().isoformat()
    if stamp<config['created_at']:return
    if not c.execute('SELECT 1 FROM study_days WHERE record_date=?',(day,)).fetchone() and c.execute('SELECT COUNT(*) FROM study_days').fetchone()[0]<5:
        c.execute("INSERT INTO study_days(id,record_date,value,evidence,note,recorded_at,source) VALUES(?,?,0,'[]','',?,'calendar')",(str(uuid.uuid4()),day,stamp))
    refresh(c)

def data(c):
    refresh(c)
    config=c.execute('SELECT * FROM study_config').fetchone()
    days=[dict(r) for r in c.execute('SELECT * FROM study_days ORDER BY recorded_at,id')]
    change=c.execute('SELECT * FROM study_changes').fetchone()
    def summary(rows):
        total=sum(r['value'] for r in rows)
        avg=str((Decimal(total)/len(rows)).quantize(Decimal('.01'),rounding=ROUND_HALF_UP)) if rows else None
        return {'days':len(rows),'total':total,'average':avg}
    return {'config':dict(config) if config else None,'days':days,'change':dict(change) if change else None,
            'summary':summary(days),'before':summary(days[:2]),'after':summary(days[2:]),'today':today(),
            'rules':{'metric':'완료한 운동 수','unit':'회','calculation':'기록하는 날에 예정되어 있고 현재 완료인, 삭제되지 않은 운동 일정의 개수',
            'missing':'실제 기록을 작성·수정하지 않은 날은 결측으로 두고 평균에서 제외합니다. 식단·신체 등 일상 기록만 남긴 날의 운동 완료 수는 0회입니다.',
            'duplicate':'같은 서울 날짜의 기록은 하루로 묶고 완료 일정 ID를 중복 집계하지 않습니다. 원본을 수정하면 집계도 갱신합니다.',
            'outlier':'음수는 불가하며 완료 기록의 고유 일정 ID를 세어 중복을 제거합니다. 높은 실제 값은 임의로 제외하지 않습니다.',
            'rounding':'합계는 정수, 평균은 일별 값의 합/기록 일수이며 소수 둘째 자리에서 표시(셋째 자리 사사오입).',
            'week_start':'월요일','timezone':'Asia/Seoul'}}

def mutate(c,path,d,stamp):
    def text(key):
        v=d.get(key)
        if not isinstance(v,str) or not v.strip() or len(v)>1000:
            raise ValueError('질문·규칙·이유를 1~1000자로 입력하세요.')
        return v.strip()
    if path=='study-start':
        if c.execute('SELECT 1 FROM study_config').fetchone():
            raise ValueError('시작한 관찰의 질문·지표·계산 규칙은 변경할 수 없습니다.')
        c.execute('INSERT INTO study_config VALUES(1,?,?,?,?,?)',(text('question'),'완료한 운동 수','회',text('rule'),stamp))
    elif path=='study-day':
        raise ValueError('별도의 하루 확정은 필요 없습니다. 캘린더에서 평소처럼 기록하세요.')
    elif path=='study-change':
        days=c.execute('SELECT * FROM study_days ORDER BY recorded_at,id').fetchall()
        if len(days)!=2:raise ValueError('첫 이틀의 실제 기록 뒤, 세 번째 기록일이 시작되기 전에 변경하세요.')
        if c.execute('SELECT 1 FROM study_changes').fetchone():raise ValueError('계획 규칙은 한 번만 변경할 수 있습니다.')
        new=text('rule');reason=text('reason')
        if new==c.execute('SELECT initial_rule FROM study_config').fetchone()[0]:raise ValueError('기존과 다른 규칙 하나를 입력하세요.')
        c.execute('INSERT INTO study_changes VALUES(1,?,?,?,?,?)',(new,reason,days[0]['id'],days[1]['id'],stamp))
    else:raise ValueError('관찰 요청 오류')
    return data(c)
