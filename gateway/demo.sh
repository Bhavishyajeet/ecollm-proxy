#!/usr/bin/env bash
# optiQ LLM: one-command demo start.
#   bash demo.sh                 fresh cache, seeded with generic questions
#   KEEP=1 bash demo.sh          keep the existing cache, skip seeding
#   RUN_TESTS=1 bash demo.sh     run pytest before starting
cd "$(dirname "$0")" || exit 1
source venv/Scripts/activate || { echo "[STOP] venv not found"; exit 1; }

ok()   { echo "  [ok]   $1"; }
warn() { echo "  [WARN] $1"; }
die()  { echo "  [STOP] $1"; exit 1; }

echo "== optiQ LLM preflight =="
[ -f .env ] && grep -q '^GROQ_API_KEY=' .env && ok "Groq key found in .env" || die ".env is missing or has no GROQ_API_KEY"
[ -f static/index.html ] && grep -q "PASTE_DEMO_KEY_HERE" static/index.html && ok "optiQ LLM interface is in place" || die "static/index.html is not the optiQ LLM interface (run patch_ui.py)"
[ -f warmup.py ] && ok "warmup.py found" || die "warmup.py is missing from gateway/"
curl -s -o /dev/null -m 6 https://api.groq.com && ok "internet reaches Groq" || die "cannot reach api.groq.com (check wifi, try the phone hotspot)"
if netstat -ano 2>/dev/null | grep -q ":8000 .*LISTENING"; then
  die "port 8000 is busy, an old server is running. Close it, or run: netstat -ano | grep :8000   then   taskkill //F //PID <pid>"
fi
ok "port 8000 is free"

if [ "$RUN_TESTS" = "1" ]; then
  SUMMARY=$(pytest -q 2>&1 | tail -1)
  echo "$SUMMARY" | grep -q "failed" && die "tests failed: $SUMMARY"
  ok "tests: $SUMMARY"
fi

KEY_UI=$(python -c "from app.auth import API_KEYS; print(list(API_KEYS)[0])") || die "could not read the API keys"
KEY_WARM=$(python -c "from app.auth import API_KEYS; print(list(API_KEYS)[-1])")
if [ "$KEY_UI" = "$KEY_WARM" ]; then
  warn "only one API key, so warm-up questions will count in the demo stats (add a second key to API_KEYS_JSON for a clean board)"
else
  ok "separate warm-up key, demo stats start at zero"
fi

if [ "$KEEP" = "1" ]; then
  warn "keeping the existing cache (KEEP=1)"
else
  rm -rf data/chroma_db
  ok "cache reset"
fi

export RATE_LIMIT="${RATE_LIMIT:-60/minute}"
python -m uvicorn app.main:app > server.log 2>&1 &
SERVER_PID=$!
trap 'kill $SERVER_PID 2>/dev/null; echo; echo "server stopped"' EXIT INT TERM
echo "starting the server (the first start can take 30 s)..."
for i in $(seq 1 120); do
  curl -s -o /dev/null http://127.0.0.1:8000/ui/ && break
  kill -0 $SERVER_PID 2>/dev/null || { tail -15 server.log; die "server crashed, see the lines above"; }
  sleep 1
done
curl -s -o /dev/null http://127.0.0.1:8000/ui/ || die "server did not start within 120 s, see server.log"
ok "server is up (rate limit $RATE_LIMIT)"

if [ "$KEEP" != "1" ]; then
  echo "filling the cache with generic questions (1 to 2 minutes)..."
  WARMUP_API_KEY="$KEY_WARM" python warmup.py --seed-only | tail -3
fi

R=$(curl -s -m 20 -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" -H "X-API-Key: $KEY_WARM" -d '{"prompt":"Which artist painted the Mona Lisa?"}')
if echo "$R" | grep -q '"source":"cache"'; then
  ok "self-test: a rephrased question was answered from the cache"
else
  warn "self-test: no cache hit. Reply was: ${R:0:120}"
fi

URL="http://127.0.0.1:8000/ui/?key=$KEY_UI"
echo "$URL" > .demo_url
cmd //c start "" "$URL" >/dev/null 2>&1 || warn "could not open the browser, open the link from: cat .demo_url"
echo
echo "READY. Demo page: http://127.0.0.1:8000/ui/   (full link with the key: cat .demo_url)"
echo "Press Ctrl+C here to stop the server."
wait $SERVER_PID
