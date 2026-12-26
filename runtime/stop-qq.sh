#!/usr/bin/env bash
# Stop the QQ port components started by start-qq.sh.
W="$(cd "$(dirname "$0")" && pwd)"
RUNDIR="$W/run"
for name in qq viewer x11vnc xvfb; do
  pidfile="$RUNDIR/$name.pid"
  if [ -f "$pidfile" ]; then
    pid="$(cat "$pidfile" 2>/dev/null || true)"
    if [ -n "${pid:-}" ] && kill -0 "$pid" 2>/dev/null; then
      kill "$pid" 2>/dev/null || true
    fi
    rm -f "$pidfile"
  fi
done
# Fallback for stray processes from this prefix only
pkill -f "$W/prefix/opt/QQ/qq" 2>/dev/null || true
pkill -f "$W/viewer/wsproxy.py" 2>/dev/null || true
sleep 1
echo "stopped."
