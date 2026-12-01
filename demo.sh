URL="http://127.0.0.1:8000/ui/?key=$KEY_UI"
echo "$URL" > .demo_url
cmd //c start "" "$URL" >/dev/null 2>&1 || warn "could not open the browser, open the link from: cat .demo_url"
echo "The page is open and usable now. The cache is still filling, wait for READY before the demo."

URL="http://127.0.0.1:8000/ui/?key=$KEY_UI"
echo "$URL" > .demo_url
cmd //c start "" "$URL" >/dev/null 2>&1 || warn "could not open the browser, open the link from: cat .demo_url"
echo "The page is open and usable now. The cache is still filling, wait for READY before the demo."

URL="http://127.0.0.1:8000/ui/?key=$KEY_UI"
echo "$URL" > .demo_url
cmd //c start "" "$URL" >/dev/null 2>&1 || warn "could not open the browser, open the link from: cat .demo_url"
echo "The page is open and usable now. The cache is still filling, wait for READY before the demo."

if [ "$KEEP" != "1" ]; then
  echo "filling the cache with generic questions (about 2 minutes), progress below..."
  WARMUP_API_KEY="$KEY_WARM" python -u warmup.py --seed-only
fi

R=$(curl -s -m 20 -X POST http://127.0.0.1:8000/chat -H "Content-Type: application/json" -H "X-API-Key: $KEY_WARM" -d '{"prompt":"Which artist painted the Mona Lisa?"}')
if echo "$R" | grep -q '"source":"cache"'; then
  ok "self-test: a rephrased question was answered from the cache"
else
  warn "self-test: no cache hit. Reply was: ${R:0:120}"
fi

echo
echo "READY. The cache is filled, the demo can start. Full link with the key: cat .demo_url"
echo "Press Ctrl+C here to stop the server."
wait $SERVER_PID
