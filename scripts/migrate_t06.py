"""Local operator-only migration. Never auto-assign legacy records to the first registrant."""
from contextlib import closing
import argparse
import json
from pathlib import Path
import sqlite3
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server
import auth

def migrate(username, source=None):
    auth.init()
    source=Path(source or server.DB).resolve()
    if not source.is_file():raise ValueError('기존 DB가 없습니다.')
    with auth.db() as central:
        user=central.execute('SELECT id,username FROM users WHERE username=?',(username.strip().lower(),)).fetchone()
        if not user:raise ValueError('먼저 본인 계정을 가입해 주세요.')
        if central.execute('SELECT 1 FROM migrations WHERE source=?',(str(source),)).fetchone():raise ValueError('이미 이관한 원본입니다.')
        target=Path(auth.prepare(dict(user)))
        with server.connect(str(target)) as c:
            if any(c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in server.TABLES):
                raise ValueError('받는 계정에 기록이 있습니다. 덮어쓰지 않습니다.')
        # SQLite backup API also captures committed WAL contents consistently.
        backup=auth.root()/('t06-backup-'+user['id']+'.sqlite3')
        with closing(sqlite3.connect(str(source))) as src, closing(sqlite3.connect(str(backup))) as dst:
            src.backup(dst)
        backup.chmod(0o600)
        with closing(sqlite3.connect(str(backup))) as src, closing(sqlite3.connect(str(target))) as dst:
            src.backup(dst)
        auth.prepare(dict(user))
        central.execute('INSERT INTO migrations VALUES(?,?,?)',(str(source),user['id'],int(auth.time.time())))
    with server.connect(str(target)) as c:
        return {t:c.execute('SELECT COUNT(*) FROM '+t).fetchone()[0] for t in server.TABLES}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='본인이 가입한 계정으로 기존 T06 기록 이관')
    parser.add_argument('--username',required=True)
    parser.add_argument('--source')
    args=parser.parse_args()
    try:print(json.dumps(migrate(args.username,args.source),ensure_ascii=False,indent=2))
    except ValueError as error:parser.exit(1,str(error)+'\n')
