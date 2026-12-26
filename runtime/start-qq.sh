#!/usr/bin/env bash
# Start Linux QQ (QQNT) + Liuli theme + Xvfb + x11vnc + browser VNC viewer.
set -euo pipefail
W="$(cd "$(dirname "$0")" && pwd)"
P="$W/prefix"
RUNDIR="$W/run"; LOGDIR="$W/logs"
mkdir -p "$RUNDIR" "$LOGDIR"

unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY NODE_USE_ENV_PROXY
export LD_LIBRARY_PATH="$P/usr/lib/aarch64-linux-gnu:$P/usr/lib:$P/opt/QQ${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
export PATH="$P/usr/bin:$PATH"
export DISPLAY="${DISPLAY:-:99}"
export LITELOADERQQNT_PROFILE="${LITELOADERQQNT_PROFILE:-/root/.config/QQ/LiteLoaderQQNT}"

# Xvfb calls xkbcomp by absolute path
if [ ! -e /usr/bin/xkbcomp ]; then
  ln -s "$P/usr/bin/xkbcomp" /usr/bin/xkbcomp
fi

isrun() { [ -f "$1" ] && kill -0 "$(cat "$1" 2>/dev/null)" 2>/dev/null; }

if ! isrun "$RUNDIR/xvfb.pid"; then
  setsid nohup Xvfb :99 -screen 0 1280x800x24 -nolisten tcp -ac >"$LOGDIR/xvfb.log" 2>&1 </dev/null &
  echo $! >"$RUNDIR/xvfb.pid"
  sleep 1
fi
if ! isrun "$RUNDIR/x11vnc.pid"; then
  setsid nohup x11vnc -display :99 -forever -shared -localhost -rfbport 5900 -nopw -quiet >"$LOGDIR/x11vnc.log" 2>&1 </dev/null &
  echo $! >"$RUNDIR/x11vnc.pid"
  sleep 1
fi
if ! isrun "$RUNDIR/viewer.pid"; then
  setsid nohup python3 "$W/viewer/wsproxy.py" --root "$W/viewer" --port 6080 --bind 127.0.0.1 --vnc-port 5900 >"$LOGDIR/viewer.log" 2>&1 </dev/null &
  echo $! >"$RUNDIR/viewer.pid"
  sleep 1
fi
if ! isrun "$RUNDIR/qq.pid"; then
  ( cd "$P/opt/QQ" && setsid nohup ./qq --no-sandbox --disable-gpu --disable-dev-shm-usage --no-proxy-server >"$LOGDIR/qq.log" 2>&1 </dev/null & echo $! >"$RUNDIR/qq.pid" )
  sleep 1
fi
echo "QQ started. Open in browser on this phone: http://127.0.0.1:6080/"
echo "Logs: $LOGDIR/ ; stop with: $W/stop-qq.sh"
