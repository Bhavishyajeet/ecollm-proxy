#!/usr/bin/env bash
cd "$(dirname "$0")"
source venv/Scripts/activate

export RATE_LIMIT="${RATE_LIMIT:-60/minute}"
KEY=$(python -c "from app.auth import API_KEYS; print(list(API_KEYS)[-1])")
URL="http://127.0.0.1:8000/ui/?key=$KEY"

echo "optiQ LLM starting, the page opens at: http://127.0.0.1:8000/ui/"

# open the browser once the server is ready
(
  for i in $(seq 1 90); do
    curl -s -o /dev/null http://127.0.0.1:8000/ui/ && break
    sleep 1
  done
  cmd //c start "" "$URL"
) &

python -m uvicorn app.main:app
