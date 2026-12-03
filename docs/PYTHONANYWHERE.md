# 무료 공개 배포

PythonAnywhere 무료 계정의 Web 메뉴에서 Manual configuration, Python 3.10 이상을 선택합니다.
무료 웹 앱은 매월 갱신이 필요합니다. SQLite 파일은 계정의 저장공간에 보존됩니다.

Bash 콘솔에서 공개 소스를 가져옵니다.

```sh
git clone https://github.com/wjddncjf/gym-pds.git
```

웹 앱의 WSGI configuration file을 다음과 같이 설정합니다. USERNAME을 실제 계정명으로 바꿉니다.

```python
import os
import sys
project = '/home/USERNAME/gym-pds'
sys.path.insert(0, project)
os.environ['GYM_DB'] = '/home/USERNAME/gym-pds-data/gym.sqlite3'
from wsgi import application
```

Web 메뉴에서 Reload 후 HTTPS 주소를 엽니다. 별도 static 매핑은 필요하지 않습니다.
실제 개인 DB는 소스 저장소에 포함하지 않습니다. 최초 공개 서버는 빈 실제 기록으로 시작하며,
`/demo/`에서는 가상 데이터로 기능을 확인할 수 있습니다.
계획 저장 후 새로고침과 Reload 후에도 동일한 ID가 유지되는지 확인합니다.

## 배포 확인 (2026-12-02)

공개 주소: https://wjd999000.pythonanywhere.com/

로그인 없는 화면/API 조회, 시연 DB 저장 및 웹 서버 Reload 후 유지 확인 완료.
최초 실제 DB는 비어 있으며 개인 로컬 DB는 업로드하지 않았습니다.
현재 무료 유지 기한은 2027-01-02이며 Web 메뉴에서 매월 갱신해야 합니다.

## T07 업데이트

`codex/t07-auth` 브랜치에서 `auth.py`, `study.py` 및 새 로그인 화면을 포함해 실행합니다. WSGI 연결 파일은 그대로 사용합니다. 첫 화면은 로그인 화면이며 `/api/state`는 비로그인 시 401입니다.
기존 익명 DB를 첫 가입자에게 자동 배정하지 않습니다. 관리자만 이관 도구를 실행합니다.

본인이 동의한 계정 전송은 로컬에서 `scripts/account_transfer.py export`로 해당 계정 한 개의 비밀번호 **해시**와 계정 DB만 담습니다. 세션·비밀번호 원문·다른 계정은 제외합니다. 비공개 Files로 전송한 뒤 공개 서버에서 기존 WSGI와 같은 `GYM_DB`를 설정하고 `scripts/account_transfer.py import`를 실행합니다. 완료한 전송 ZIP은 로컬에서 삭제하고 서버에서는 비공개 운영자 백업으로 이동해 권한을 600으로 제한했습니다. 이 백업의 보관·삭제는 운영자 관리 대상입니다. 같은 계정이 이미 있으면 덮어쓰기를 거절합니다.

로컬과 공개 서버 사이에는 지속적인 동기화가 없습니다. 초기 이관 이후의 5일 기록은 한 곳에서 계속 사용하세요.
