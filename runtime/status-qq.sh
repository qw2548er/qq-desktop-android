#!/usr/bin/env bash
W="$(cd "$(dirname "$0")" && pwd)"
RUNDIR="$W/run"
for name in xvfb x11vnc viewer qq; do
  pidfile="$RUNDIR/$name.pid"
  if [ -f "$pidfile" ] && kill -0 "$(cat "$pidfile" 2>/dev/null)" 2>/dev/null; then
    echo "$name: running (pid $(cat "$pidfile"))"
  else
    echo "$name: stopped"
  fi
done
echo "viewer: http://127.0.0.1:6080/"
