#!/bin/zsh
cd -- "${0:A:h}" || exit 1
PYTHON_BIN="$(command -v python3)"
if [[ -z "$PYTHON_BIN" ]]; then
  echo 'Python 3가 필요합니다. Python을 설치한 후 다시 실행하세요.'
  read '?Enter를 누르면 종료합니다.'
  exit 1
fi
if curl -fsS --max-time 2 http://127.0.0.1:8000/login.html >/dev/null 2>&1; then
  open 'http://127.0.0.1:8000'
  exit 0
fi
(
  for attempt in {1..30}; do
    if curl -fsS --max-time 1 http://127.0.0.1:8000/login.html >/dev/null 2>&1; then
      open 'http://127.0.0.1:8000'
      exit 0
    fi
    sleep 1
  done
) &
echo 'GYM PDS를 실행합니다. 종료하려면 이 창에서 Control+C를 누르세요.'
"$PYTHON_BIN" server.py
read '?서버가 종료되었습니다. Enter를 누르면 창을 닫습니다.'
