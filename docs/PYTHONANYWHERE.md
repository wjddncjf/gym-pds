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
