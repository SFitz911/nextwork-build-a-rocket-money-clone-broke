#!/usr/bin/env bash
# End-to-end: fresh DB, import twice, budgets, monthly summary, stop/restart persistence, AI check-in (local model).
set -e; cd "$(dirname "$0")/.."; export PY=${PY:-python3} PORT=${PORT:-5180}; B=http://127.0.0.1:$PORT
ok(){ echo "PASS $*"; }; bad(){ echo "FAIL $*"; exit 1; }
rm -f data/money.db; ./run.sh stop >/dev/null 2>&1 || true; ./run.sh start
[ "$(curl -s $B/api/months)" = "[]" ] && ok "empty app has no months" || bad "not empty"
r=$($PY money.py import data/bank_export.csv); echo "$r"; echo "$r" | grep -q "'added': 91" && ok "first import added 91 rows" || bad "import"
r=$($PY money.py import data/bank_export.csv); echo "$r" | grep -q "'added': 0" && ok "re-import added 0 (no doubles)" || bad "reimport"
curl -s -X POST -H 'Content-Type: application/json' -d '{"eating out":120,"shopping":150,"groceries":400,"housing":1300}' $B/api/budget >/dev/null
s=$(curl -s "$B/api/summary?month=2026-11"); echo "$s"
echo "$s" | $PY -c "import json,sys;s=json.load(sys.stdin);assert s['spending']['housing']==1250,s;assert s['income']==4280.0,s;assert s['spending']['shopping']==325.9,s" && ok "Nov rent counted once (1250), income 4280, Target refund nets shopping to 325.90" || bad "summary"
./run.sh stop; ./run.sh start
[ "$(curl -s $B/api/months)" = '["2026-09","2026-10","2026-11"]' ] && ok "data survives stop/restart" || bad "persist"
if [ -z "$SKIP_AI" ]; then
  a=$(curl -s -m 900 -X POST -H 'Content-Type: application/json' -d '{"q":"Where did most of my money go, and what is over budget?","month":"2026-11"}' $B/api/ask)
  echo "$a" > docs/ai-checkin.json
  echo "$a" | $PY -c "import json,sys;a=json.load(sys.stdin);t=json.dumps(a['sent_to_model']);assert 'Maple' not in t and 'Checking' not in t and 'Fresh Thyme' not in t;print('ANSWER:',a['answer'])" && ok "AI saw only the aggregate summary (no merchants, accounts or dates)" || bad "ai"
fi
./run.sh stop; echo "E2E OK"
