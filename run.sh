#!/usr/bin/env bash
# start | stop | status for the local dashboard (bound to 127.0.0.1 only)
cd "$(dirname "$0")"; PY=${PY:-python3}; PORT=${PORT:-5180}
case "$1" in
  start) nohup $PY money.py serve --port $PORT > data/server.log 2>&1 & echo $! > data/server.pid; sleep 2; echo "started on http://127.0.0.1:$PORT (pid $(cat data/server.pid))";;
  stop) [ -f data/server.pid ] && kill "$(cat data/server.pid)" && rm data/server.pid && echo stopped || echo "not running";;
  status) [ -f data/server.pid ] && kill -0 "$(cat data/server.pid)" 2>/dev/null && echo "running (pid $(cat data/server.pid))" || echo "not running";;
  *) echo "usage: run.sh start|stop|status";;
esac
