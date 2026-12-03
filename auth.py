"""T07: stdlib scrypt passwords, opaque revocable sessions, account-isolated SQLite."""
import hashlib
import hmac
import os
import re
import secrets
import sqlite3
import time
import uuid
from contextlib import contextmanager
from http.cookies import SimpleCookie
from pathlib import Path

SESSION_SECONDS = 12 * 60 * 60
COOKIE = 'gym_session'
N, R, P = 2**17, 8, 1
FAILURE = '아이디 또는 비밀번호를 확인하세요.'

class Denied(Exception):
    def __init__(self, message='로그인이 필요합니다.', status=401):
        self.message, self.status = message, status

def root():
    import server
    return Path(server.DB).parent / 'private'

@contextmanager
def db():
    root().mkdir(parents=True, exist_ok=True, mode=0o700)
    c = sqlite3.connect(str(root() / 'auth.sqlite3'), timeout=20)
    c.row_factory = sqlite3.Row
    c.execute('PRAGMA foreign_keys=ON')
    try:
        with c:
            yield c
    finally:
        c.close()

def init():
    with db() as c:
        c.executescript('''
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, username TEXT NOT NULL UNIQUE, password_hash TEXT NOT NULL, created_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS sessions(token_hash TEXT PRIMARY KEY,user_id TEXT NOT NULL REFERENCES users(id) ON DELETE CASCADE,csrf TEXT NOT NULL,expires_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS attempts(bucket TEXT PRIMARY KEY,count INTEGER NOT NULL,started_at INTEGER NOT NULL);
        CREATE TABLE IF NOT EXISTS migrations(source TEXT PRIMARY KEY,user_id TEXT NOT NULL,completed_at INTEGER NOT NULL);
        ''')
    try:
        (root() / 'auth.sqlite3').chmod(0o600)
    except OSError:
        pass

def password_hash(password):
    if not isinstance(password, str) or not 12 <= len(password) <= 128:
        raise ValueError('비밀번호는 12~128자로 입력하세요.')
    salt = secrets.token_bytes(16)
    value = hashlib.scrypt(password.encode(), salt=salt, n=N, r=R, p=P, maxmem=256*1024*1024, dklen=32)
    return f'scrypt${N}${R}${P}${salt.hex()}${value.hex()}'

def verify(password, encoded):
    if not isinstance(password, str) or len(password) > 128:
        return False
    try:
        _, n, r, p, salt, expected = encoded.split('$')
        value = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=int(n), r=int(r), p=int(p), maxmem=256*1024*1024, dklen=32)
        return hmac.compare_digest(value.hex(), expected)
    except (ValueError, TypeError):
        return False

# Same cost for missing usernames, with a fixed non-secret salt; no dummy plaintext retained.
DUMMY = f'scrypt${N}${R}${P}$' + '00'*16 + '$' + '00'*32

def throttle(ip, name, registration=False):
    now = int(time.time())
    # Both account and source-IP buckets apply; no password, session, or raw address in records.
    buckets = ['ip:'+ip, ('signup:' if registration else 'user:')+name]
    with db() as c:
        c.execute('DELETE FROM attempts WHERE started_at<?', (now-900,))
        for label in buckets:
            bucket = hashlib.sha256(label.encode()).hexdigest()
            row = c.execute('SELECT count FROM attempts WHERE bucket=?', (bucket,)).fetchone()
            if row and row['count'] >= (40 if label.startswith('ip:') else 10):
                raise Denied('잠시 후 다시 시도하세요.', 429)
        for label in buckets:
            bucket = hashlib.sha256(label.encode()).hexdigest()
            c.execute('INSERT INTO attempts VALUES(?,1,?) ON CONFLICT(bucket) DO UPDATE SET count=count+1', (bucket,now))

def create_user(username, password):
    username = username.strip().lower() if isinstance(username,str) else ''
    if not re.fullmatch(r'[a-z0-9][a-z0-9_.-]{2,39}', username):
        raise ValueError('아이디는 영문 소문자·숫자·._- 3~40자로 입력하세요.')
    encoded = password_hash(password)
    user = {'id': str(uuid.uuid4()), 'username': username}
    try:
        with db() as c:
            c.execute('INSERT INTO users VALUES(?,?,?,?)', (user['id'],username,encoded,int(time.time())))
    except sqlite3.IntegrityError:
        raise ValueError('사용할 수 없는 아이디입니다.') from None
    return user

def login(username, password, ip):
    username = username.strip().lower() if isinstance(username,str) else ''
    throttle(ip, username)
    with db() as c:
        row = c.execute('SELECT * FROM users WHERE username=?', (username,)).fetchone()
    valid = verify(password, row['password_hash'] if row else DUMMY)
    if not row or not valid:
        raise Denied(FAILURE)
    token, csrf = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    expiry = int(time.time()) + SESSION_SECONDS
    with db() as c:
        c.execute('DELETE FROM sessions WHERE expires_at<=?', (int(time.time()),))
        c.execute('INSERT INTO sessions VALUES(?,?,?,?)', (digest(token),row['id'],csrf,expiry))
    return token, {'id':row['id'], 'username':row['username'], 'csrf':csrf, 'expires_at':expiry}

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

def token_from(headers):
    cookie = SimpleCookie()
    try:
        cookie.load(headers.get('Cookie',''))
        return cookie[COOKIE].value if COOKIE in cookie else ''
    except Exception:
        return ''

def session(headers):
    token = token_from(headers)
    with db() as c:
        row = c.execute('SELECT u.id,u.username,s.csrf,s.expires_at FROM sessions s JOIN users u ON u.id=s.user_id WHERE s.token_hash=? AND s.expires_at>?', (digest(token),int(time.time()))).fetchone()
    if not row:
        raise Denied()
    return dict(row)

def csrf_check(headers, user):
    if not hmac.compare_digest(headers.get('X-CSRF-Token',''), user['csrf']):
        raise Denied('요청을 확인할 수 없습니다. 새로고침해 주세요.',403)

def cookie(token='', secure=False):
    value=f'{COOKIE}={token}; Path=/; HttpOnly; SameSite=Lax; Max-Age={SESSION_SECONDS if token else 0}'
    return value + ('; Secure' if secure else '')

def logout(headers):
    with db() as c:
        c.execute('DELETE FROM sessions WHERE token_hash=?', (digest(token_from(headers)),))

def change_password(user, current, new):
    with db() as c:
        row=c.execute('SELECT password_hash FROM users WHERE id=?',(user['id'],)).fetchone()
        if not row or not verify(current,row[0]):
            raise Denied('현재 비밀번호를 확인하세요.',403)
        encoded=password_hash(new)
        c.execute('UPDATE users SET password_hash=? WHERE id=?',(encoded,user['id']))
        c.execute('DELETE FROM sessions WHERE user_id=?',(user['id'],))

def user_path(user, demo=False):
    # Caller identity comes only from the validated session, never request fields.
    folder=root()/'users'/user['id']
    folder.mkdir(parents=True,exist_ok=True,mode=0o700)
    return folder/('demo.sqlite3' if demo else 'gym.sqlite3')

def prepare(user, demo=False):
    import server, companion, demo_data, study
    path=user_path(user,demo)
    with server.connect(str(path)) as c:
        c.executescript((server.ROOT/'schema.sql').read_text())
        study.init(c)
        if demo:
            c.execute('CREATE TABLE IF NOT EXISTS demo_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)')
            c.execute('BEGIN IMMEDIATE')
            if not c.execute("SELECT value FROM demo_meta WHERE key='seeded'").fetchone():
                demo_data.seed(c,vars(server))
                c.execute("INSERT INTO demo_meta VALUES('seeded',?)",(server.now(),))
        companion.sync(c,server.now())
    path.chmod(0o600)
    return str(path)

def delete_account(user, password):
    import shutil
    with db() as c:
        row=c.execute('SELECT password_hash FROM users WHERE id=?',(user['id'],)).fetchone()
        if not row or not verify(password,row[0]):
            raise Denied('비밀번호를 확인하세요.',403)
        c.execute('DELETE FROM users WHERE id=?',(user['id'],))
    folder=root()/'users'/user['id']
    if folder.exists():
        shutil.rmtree(folder)

def authorize(c, path, data):
    """Reject references absent from this account DB before any mutation."""
    checks=[]
    id_tables={'plans':'plans','todos':'todos','calendar-workout':'todos','exercises':'workout_exercises','logs':'execution_logs',
               'delete':'todos','complete':'todos','undo':'todos','restore-todo':'todos','delete-plan':'plans','restore-plan':'plans',
               'delete-exercise':'workout_exercises','meals':'meals','body-metrics':'body_metrics','fitness-goals':'fitness_goals',
               'delete-meal':'meals','delete-body-metric':'body_metrics','delete-fitness-goal':'fitness_goals'}
    if data.get('id') and path in id_tables:
        checks.append((id_tables[path],data['id']))
    for key,table in [('plan_id','plans'),('todo_id','todos'),('source_reflection_id','reflections')]:
        if data.get(key):
            checks.append((table,data[key]))
    for table, ident in checks:
        if not isinstance(ident,str) or not c.execute('SELECT 1 FROM '+table+' WHERE id=?',(ident,)).fetchone():
            raise Denied('기록을 찾을 수 없습니다.',404)
