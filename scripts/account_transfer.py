"""Operator-only account transfer; never transfers live sessions or password plaintext."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import zipfile
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import auth
import server


def export_account(username, output):
    auth.init()
    with auth.db() as c:
        row=c.execute('SELECT * FROM users WHERE username=?',(username,)).fetchone()
        if not row:raise ValueError('계정이 없습니다.')
        user=dict(row)
    path=Path(auth.prepare(user))
    with tempfile.TemporaryDirectory() as temp:
        copy=Path(temp)/'gym.sqlite3'
        with closing(sqlite3.connect(str(path))) as src,closing(sqlite3.connect(str(copy))) as dst:
            src.backup(dst)
        with zipfile.ZipFile(output,'w',compression=zipfile.ZIP_DEFLATED) as z:
            z.writestr('account.json',json.dumps(user))
            z.write(copy,'gym.sqlite3')
    Path(output).chmod(0o600)


def import_account(archive):
    auth.init()
    with zipfile.ZipFile(archive) as z:
        if set(z.namelist())!={'account.json','gym.sqlite3'}:raise ValueError('계정 전송 파일 형식 오류')
        if any(i.file_size>32*1024*1024 for i in z.infolist()):raise ValueError('전송 파일이 너무 큽니다.')
        user=json.loads(z.read('account.json'))
        import uuid
        uuid.UUID(user['id'])
        with auth.db() as c:
            if c.execute('SELECT 1 FROM users WHERE id=? OR username=?',(user['id'],user['username'])).fetchone():raise ValueError('같은 계정이 이미 있습니다. 덮어쓰지 않습니다.')
            path=auth.user_path(user)
            if path.exists():raise ValueError('받는 DB가 이미 있습니다. 덮어쓰지 않습니다.')
            path.write_bytes(z.read('gym.sqlite3'));path.chmod(0o600)
            try:
                with server.connect(str(path)) as check:
                    if check.execute('PRAGMA integrity_check').fetchone()[0]!='ok':raise ValueError('DB 검사 실패')
                c.execute('INSERT INTO users VALUES(?,?,?,?)',(user['id'],user['username'],user['password_hash'],user['created_at']))
            except Exception:
                path.unlink(missing_ok=True)
                raise
    auth.prepare(user)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='본인 동의 후 관리자가 실행하는 계정 전송 도구')
    sub=parser.add_subparsers(dest='action',required=True)
    exp=sub.add_parser('export');exp.add_argument('--username',required=True);exp.add_argument('--output',required=True)
    imp=sub.add_parser('import');imp.add_argument('archive')
    args=parser.parse_args()
    if args.action=='export':export_account(args.username,args.output)
    else:import_account(args.archive)
    print('Account transfer completed; credentials and sessions were not printed.')
