#!/usr/bin/env python3
"""Fixed split-screen tiler for QQ (X11) windows via xdotool.

Layouts:
  left1 (default): 1 window -> full screen; 2 -> halves; 3+ -> left big 1 | right top+bottom
  left2 (toggle):  left top+bottom | right big 1
Windows are ordered by main window first (oldest XID); extra windows (>3) are kept in the last zone.
"""
import json
import os
import subprocess
import threading
import time

XDO = os.environ.get("QQP_XDO", "xdotool")


def _xdo(*args):
    try:
        r = subprocess.run([XDO] + list(args), capture_output=True, text=True, timeout=4)
        return r.stdout.strip()
    except Exception:
        return ""


def screen_size():
    w, h = os.environ.get("QQP_W"), os.environ.get("QQP_H")
    if w and h:
        try:
            return int(w), int(h)
        except ValueError:
            pass
    out = _xdo("getdisplaygeometry")
    try:
        a, b = out.split()
        return int(a), int(b)
    except Exception:
        return 1280, 800


def list_windows():
    out = _xdo("search", "--onlyvisible", "--class", "QQ")
    ids = [int(x) for x in out.split() if x.isdigit()]
    if not ids:
        out = _xdo("search", "--onlyvisible", "--name", "^QQ$")
        ids = [int(x) for x in out.split() if x.isdigit()]
    ids.sort()
    wins = []
    for i in ids:
        g = _xdo("getwindowgeometry", "--shell", str(i))
        d = {}
        for line in g.splitlines():
            if "=" in line:
                k, v = line.split("=", 1)
                d[k.lower()] = v
        try:
            wins.append({"id": i, "x": int(d.get("x", 0)), "y": int(d.get("y", 0)),
                         "w": int(d.get("width", 0)), "h": int(d.get("height", 0))})
        except ValueError:
            pass
    return wins


def zones_for(n, W, H, mode):
    if n <= 1:
        return [(0, 0, W, H)]
    if n == 2:
        return [(0, 0, W // 2, H), (W // 2, 0, W - W // 2, H)]
    if mode == "left2":
        return [(0, 0, W // 2, H // 2), (0, H // 2, W // 2, H - H // 2), (W // 2, 0, W - W // 2, H)]
    return [(0, 0, W // 2, H), (W // 2, 0, W - W // 2, H // 2), (W // 2, H // 2, W - W // 2, H - H // 2)]


class Tiler(object):
    def __init__(self):
        self.mode = "left1"
        self.lock = threading.Lock()
        self.last_sig = None
        self.stop = False

    def status(self):
        with self.lock:
            wins = list_windows()
            W, H = screen_size()
            return {"mode": self.mode, "screen": [W, H], "windows": wins}

    def apply(self, mode=None):
        with self.lock:
            if mode is not None:
                if mode == "toggle":
                    self.mode = "left2" if self.mode == "left1" else "left1"
                elif mode in ("left1", "left2"):
                    self.mode = mode
            wins = list_windows()
            W, H = screen_size()
            zones = zones_for(len(wins), W, H, self.mode)
            for i, win in enumerate(wins):
                if i >= len(zones):
                    break
                x, y, w, h = zones[i]
                if abs(win["x"] - x) > 1 or abs(win["y"] - y) > 1 or abs(win["w"] - w) > 1 or abs(win["h"] - h) > 1:
                    _xdo("windowmove", "--sync", str(win["id"]), str(x), str(y))
                    _xdo("windowsize", "--sync", str(win["id"]), str(w), str(h))
            self.last_sig = (self.mode, tuple((w["id"], w["x"], w["y"], w["w"], w["h"]) for w in wins))
            return {"mode": self.mode, "screen": [W, H], "windows": wins}

    def loop(self, interval=1.2):
        # auto-tile when windows appear/disappear/move
        while not self.stop:
            try:
                wins = list_windows()
                sig = (self.mode, tuple((w["id"], w["x"], w["y"], w["w"], w["h"]) for w in wins))
                if sig != self.last_sig:
                    self.apply()
            except Exception:
                pass
            time.sleep(interval)


if __name__ == "__main__":
    t = Tiler()
    print(json.dumps(t.apply(), ensure_ascii=False))
