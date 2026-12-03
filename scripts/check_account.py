"""Read-only migration verification: counts and record-ID fingerprint, no credentials/content."""
import argparse
import hashlib
import json
from pathlib import Path
import platform
import sqlite3
import ssl
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import auth
import server

def check(username):
    with auth.db() as central:
        user=central.execute('SELECT id,username FROM users WHERE username=?',(username,)).fetchone()
        if not user:raise ValueError('계정이 없습니다.')
        sessions=central.execute('SELECT COUNT(*) FROM sessions WHERE user_id=?',(user['id'],)).fetchone()[0]
    path=auth.user_path(dict(user))
    if not path.exists():raise ValueError('계정 DB가 없습니다.')
    with server.connect(str(path)) as c:
        counts={t:c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in server.TABLES}
        ids=[r[0] for r in c.execute('SELECT id FROM plans UNION SELECT id FROM todos ORDER BY id')]
    return {'counts':counts,'plan_todo_id_sha256':hashlib.sha256(json.dumps(ids).encode()).hexdigest(),'sessions':sessions,
            'python':platform.python_version(),'sqlite':sqlite3.sqlite_version,'openssl':ssl.OPENSSL_VERSION}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--username',required=True);a=p.parse_args();print(json.dumps(check(a.username),ensure_ascii=False))
