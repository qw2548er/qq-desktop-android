#!/bin/bash
export LD_LIBRARY_PATH=/opt/qqport/prefix/usr/lib/aarch64-linux-gnu:/opt/qqport/prefix/usr/lib:/opt/qqport/prefix/opt/QQ
export PATH=/opt/qqport/prefix/usr/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
export DISPLAY=:99
export LITELOADERQQNT_PROFILE=/root/.config/QQ/LiteLoaderQQNT
export XDG_RUNTIME_DIR=/tmp/runtime-root
unset http_proxy https_proxy HTTP_PROXY HTTPS_PROXY all_proxy ALL_PROXY NODE_USE_ENV_PROXY
mkdir -p /tmp /tmp/.X11-unix /var/log /run "$XDG_RUNTIME_DIR" /root/.config/QQ/LiteLoaderQQNT/data /root/.config/QQ/LiteLoaderQQNT/plugins
chmod 700 "$XDG_RUNTIME_DIR"; chmod 1777 /tmp /tmp/.X11-unix
W=${QQP_W:-1798}; H=${QQP_H:-855}
echo "[run] start screen=${W}x${H} $(date)"
rm -f /tmp/.X99-lock /tmp/.X11-unix/X99
/opt/qqport/prefix/usr/bin/Xvfb :99 -screen 0 ${W}x${H}x24 -nolisten tcp -ac -nolock >/var/log/xvfb.log 2>&1 &
XVFB_PID=$!
for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20; do
  [ -e /tmp/.X11-unix/X99 ] && break
  sleep 0.25
done
if ! kill -0 $XVFB_PID 2>/dev/null; then
  echo "[run] Xvfb died:"
  cat /var/log/xvfb.log
fi
/opt/qqport/prefix/usr/bin/x11vnc -display :99 -forever -shared -localhost -rfbport 5900 -nopw -quiet -noshm >/var/log/x11vnc.log 2>&1 &
QQP_W=$W QQP_H=$H QQP_XDO=/opt/qqport/prefix/usr/bin/xdotool /usr/bin/python3 /opt/qqport/viewer/wsproxy.py --root /opt/qqport/viewer --port 6080 --bind 127.0.0.1 --vnc-port 5900 >/var/log/viewer.log 2>&1 &
VIEWER_PID=$!
sleep 1
cd /opt/qqport/prefix/opt/QQ
while true; do
  ./qq --no-sandbox --disable-gpu --disable-dev-shm-usage --no-proxy-server >>/var/log/qq.log 2>&1
  echo "[run] QQ exited code=$? $(date)" >>/var/log/qq.log
  sleep 3
  kill -0 $XVFB_PID 2>/dev/null || break
  kill -0 $VIEWER_PID 2>/dev/null || break
done
