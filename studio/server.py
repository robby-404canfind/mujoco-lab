"""Serve a single local MuJoCo viewer. No arbitrary files, commands or user code."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import platform
import traceback
from urllib.parse import urlsplit

import mujoco as mj
from scenes import Lab
import gallery

UI = Path(__file__).resolve().parent
FILES = {"/part02/":("gallery.html","text/html"),"/part02":("gallery.html","text/html"),
         "/gallery.js":("gallery.js","text/javascript"),"/":("index.html","text/html"),"/ui.js":("ui.js","text/javascript"),
         "/style.css":("style.css","text/css")}
lab = Lab()
# All MuJoCo OpenGL context operations must use the same thread.
worker = ThreadPoolExecutor(max_workers=1)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def local(self):
        host = self.headers.get("Host", "")
        origin = self.headers.get("Origin")
        return (host.partition(":")[0] in ("localhost", "127.0.0.1")
                and (not origin or origin == "http://" + host))

    def reply(self, data, mime="application/json", status=200, info=None):
        body = data if isinstance(data, bytes) else json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options","nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; img-src 'self' blob: data:; object-src 'none'; frame-ancestors 'none'")
        if info is not None:
            self.send_header("X-Lab", json.dumps(info,allow_nan=False))
        self.end_headers()
        try:
            self.wfile.write(body)
        except (ConnectionResetError, BrokenPipeError):
            pass

    def do_GET(self):
        if not self.local():
            return self.reply({},status=403)
        path = urlsplit(self.path).path
        if path in FILES:
            file, mime = FILES[path]
            return self.reply((UI/file).read_bytes(),mime+"; charset=utf-8")
        if path == "/part02/index.json":
            return self.reply(gallery.overview())
        if path.startswith("/part02/"):
            name = path.removeprefix("/part02/")
            if gallery.valid(name):
                return self.reply((gallery.RESULTS / name).read_bytes(), "image/png")
            return self.reply({}, status=404)
        if path == "/health":
            return self.reply({"ok":True})
        if path == "/config":
            os_name = platform.freedesktop_os_release()["PRETTY_NAME"] if platform.system()=="Linux" else platform.system()
            return self.reply(dict(version=mj.__version__, machine=platform.machine(), system=os_name))
        return self.reply({},status=404)

    def do_POST(self):
        if not self.local() or self.path!="/frame" or self.headers.get_content_type()!="application/json":
            return self.reply({},status=403)
        try:
            size = int(self.headers.get("Content-Length","0"))
            if not 1 <= size <= 2048:
                return self.reply({},status=413)
            req = json.loads(self.rfile.read(size))
            if not isinstance(req, dict):
                raise TypeError
            info,image = worker.submit(lab.frame,req).result()
        except (KeyError, TypeError, ValueError, OverflowError):
            traceback.print_exc()
            return self.reply({"error":"part01/models/first.xml과 관절 설정을 확인한 뒤 새로고침하세요."},status=400)
        except Exception:
            traceback.print_exc()
            return self.reply({"error":"계산 중 오류가 발생했습니다. docker compose logs lab 에서 원인을 확인하세요."},status=500)
        return self.reply(image, "image/jpeg", info=info)


if __name__ == "__main__":
    bind = "0.0.0.0" if Path("/.dockerenv").exists() else "127.0.0.1"
    server = ThreadingHTTPServer((bind,8765),Handler)
    print("MuJoCo viewer ready", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        worker.submit(lab.close).result()
        worker.shutdown()
