#!/usr/bin/env python3
"""Tiny noVNC static server + WebSocket-to-VNC proxy (stdlib only).

Serves the directory given by --root on 127.0.0.1:<port> and proxies
/websockify to a local VNC server (default 127.0.0.1:5900).
"""
import argparse
import asyncio
import base64
import hashlib
import os
import socket
import struct
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from urllib.parse import parse_qs

try:
    import tiler as tiler_mod
except Exception:
    tiler_mod = None

GUID = "258EAFA5-E914-47DA-95CA-C5AB0DC85B11"


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("eof")
        buf += chunk
    return buf


def ws_read_frame(sock):
    hdr = recv_exact(sock, 2)
    b1, b2 = hdr[0], hdr[1]
    opcode = b1 & 0x0F
    masked = b2 & 0x80
    length = b2 & 0x7F
    if length == 126:
        length = struct.unpack("!H", recv_exact(sock, 2))[0]
    elif length == 127:
        length = struct.unpack("!Q", recv_exact(sock, 8))[0]
    mask = recv_exact(sock, 4) if masked else None
    payload = recv_exact(sock, length) if length else b""
    if mask:
        payload = bytes(b ^ mask[i % 4] for i, b in enumerate(payload))
    return opcode, payload


def ws_send_frame(sock, opcode, payload):
    header = bytearray([0x80 | opcode])
    n = len(payload)
    if n < 126:
        header.append(n)
    elif n < 65536:
        header.append(126)
        header += struct.pack("!H", n)
    else:
        header.append(127)
        header += struct.pack("!Q", n)
    sock.sendall(bytes(header) + payload)


class Handler(SimpleHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    vnc_host = "127.0.0.1"
    vnc_port = 5900

    def log_message(self, *args):
        pass

    def do_GET(self):
        parsed = urlparse(self.path)
        path = parsed.path
        q = parse_qs(parsed.query)
        if path == "/websockify":
            self.handle_ws()
            return
        if path == "/api/log":
            name = q.get("name", ["qq.log"])[0]
            safe = "".join(c for c in name if c.isalnum() or c in "._-")
            fpath = "/var/log/" + safe
            try:
                with open(fpath, "rb") as f:
                    f.seek(0, 2)
                    size = f.tell()
                    f.seek(max(0, size - 12000))
                    tail = f.read().decode("utf-8", "replace")
            except Exception as e:
                tail = "log error: %s" % e
            data = tail.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/plain; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)
            return
        if path == "/api/tile":
            if tiler_mod is None:
                self.send_json({"error": "tiler unavailable"})
                return
            mode = q.get("mode", [None])[0]
            try:
                res = self.server.tiler.apply(mode)
                self.send_json(res)
            except Exception as e:
                self.send_json({"error": str(e)})
            return
        if path == "/api/windows":
            if tiler_mod is None:
                self.send_json({"error": "tiler unavailable"})
                return
            self.send_json(self.server.tiler.status())
            return
        return super().do_GET()

    def send_json(self, obj):
        import json
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def handle_ws(self):
        print("ws request", time.strftime("%H:%M:%S"), flush=True)
        key = self.headers.get("Sec-WebSocket-Key")
        if not key:
            self.send_error(400, "missing key")
            return
        accept = base64.b64encode(hashlib.sha1((key + GUID).encode()).digest()).decode()
        self.send_response(101, "Switching Protocols")
        self.send_header("Upgrade", "websocket")
        self.send_header("Connection", "Upgrade")
        self.send_header("Sec-WebSocket-Accept", accept)
        proto = self.headers.get("Sec-WebSocket-Protocol")
        if proto:
            self.send_header("Sec-WebSocket-Protocol", proto.split(",")[0].strip())
        self.end_headers()
        self.wfile.flush()
        client = self.connection
        client.settimeout(None)
        try:
            vnc = socket.create_connection((self.vnc_host, self.vnc_port), timeout=10)
            vnc.settimeout(None)
        except OSError as e:
            print("vnc connect failed", repr(e), flush=True)
            try:
                ws_send_frame(client, 8, b"")
            except OSError:
                pass
            return
        print("ws open", time.strftime("%H:%M:%S"), flush=True)
        stop = threading.Event()

        def vnc_to_ws():
            try:
                while not stop.is_set():
                    data = vnc.recv(65536)
                    if not data:
                        print("vnc closed", time.strftime("%H:%M:%S"), flush=True)
                        break
                    ws_send_frame(client, 2, data)
            except OSError as e:
                print("vnc->ws error", repr(e), time.strftime("%H:%M:%S"), flush=True)
            finally:
                stop.set()
                try:
                    ws_send_frame(client, 8, b"")
                except OSError:
                    pass

        t = threading.Thread(target=vnc_to_ws, daemon=True)
        t.start()
        try:
            while not stop.is_set():
                opcode, payload = ws_read_frame(client)
                if opcode == 8:
                    print("client close frame", time.strftime("%H:%M:%S"), flush=True)
                    break
                if opcode == 2 or opcode == 1:
                    vnc.sendall(payload)
                elif opcode == 9:
                    ws_send_frame(client, 10, payload)
        except (OSError, ConnectionError) as e:
            print("client error", repr(e), time.strftime("%H:%M:%S"), flush=True)
        finally:
            print("ws closed", time.strftime("%H:%M:%S"), flush=True)
            stop.set()
            try:
                vnc.close()
            except OSError:
                pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(os.path.dirname(__file__), "novnc"))
    ap.add_argument("--port", type=int, default=6080)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--vnc-port", type=int, default=5900)
    args = ap.parse_args()
    Handler.vnc_port = args.vnc_port
    os.chdir(args.root)
    httpd = ThreadingHTTPServer((args.bind, args.port), Handler)
    httpd.daemon_threads = True
    if tiler_mod is not None:
        httpd.tiler = tiler_mod.Tiler()
        t = threading.Thread(target=httpd.tiler.loop, daemon=True)
        t.start()
    print(f"viewer on http://{args.bind}:{args.port}/ -> vnc {args.vnc_port}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
