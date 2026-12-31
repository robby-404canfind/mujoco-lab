"""Serve a single local MuJoCo viewer. No arbitrary files, commands or user code."""
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json, os, re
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
FILES.update({"/part03/": ("contact.html", "text/html"), "/contact.css": ("contact.css", "text/css"), "/contact.js": ("contact.js", "text/javascript")})
FILES.update({"/part04/": ("vision.html", "text/html"), "/vision.css": ("vision.css", "text/css"), "/vision.js": ("vision.js", "text/javascript")})
FILES.update({"/part05/": ("gait.html", "text/html"), "/gait.css": ("gait.css", "text/css"), "/gait.js": ("gait.js", "text/javascript")})
FILES.update({"/part06/": ("biped.html", "text/html"), "/biped.css": ("biped.css", "text/css"), "/biped.js": ("biped.js", "text/javascript")})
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
        if re.fullmatch(r"/part03/(axis|transfer|ramp|gate)/(data[.]json|[A-Za-z]+(?:[.]csv|-[0-9]+[.]jpg))", path):
            root = (Path(os.environ.get("LAB_RUNS", "/runs")) / "part03").resolve()
            file = (root / path[8:]).resolve()
            if root in file.parents and file.is_file():
                return self.reply(file.read_bytes(), {".jpg":"image/jpeg",".json":"application/json",".csv":"text/csv"}[file.suffix])
        if re.fullmatch(r"/part04/(view|mask|ik|pick|compare|final)/(data[.]json|[A-Za-z]+(?:[.]csv|[.]png|-[0-9]+[.]jpg))", path):
            root = (Path(os.environ.get("LAB_RUNS", "/runs")) / "part04").resolve()
            file = (root / path[8:]).resolve()
            if root in file.parents and file.is_file():
                mime = {".jpg":"image/jpeg",".png":"image/png",".json":"application/json",".csv":"text/csv"}
                return self.reply(file.read_bytes(), mime[file.suffix])
        if re.fullmatch(r"/part05/(map|walk|edge|low|pool|judge|stress)/(data[.]json|[A-Za-z]+(?:[.]csv|[.]png|-[0-9]+[.]jpg))", path):
            root = (Path(os.environ.get("LAB_RUNS", "/runs")) / "part05").resolve()
            file = (root / path[8:]).resolve()
            if root in file.parents and file.is_file():
                mime = {".jpg":"image/jpeg",".png":"image/png",".json":"application/json",".csv":"text/csv"}
                return self.reply(file.read_bytes(), mime[file.suffix])
        if re.fullmatch(r"/part06/(loads|balance|route|curb|stairs|high|starts|report)/[a-z]+(?:[.]csv|[.]json|[.]mp4|-[0-9]+[.]jpg)", path):
            root = (Path(os.environ.get("LAB_RUNS", "/runs")) / "part06").resolve()
            file = (root / path[8:]).resolve()
            if root in file.parents and file.is_file():
                mime = {".jpg":"image/jpeg",".json":"application/json",".csv":"text/csv",".mp4":"video/mp4"}
                return self.reply(file.read_bytes(), mime[file.suffix])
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
            return self.reply({"error":"Check the joint in part01/models/first.xml, then reload."},status=400)
        except Exception:
            traceback.print_exc()
            return self.reply({"error":"Run docker compose logs lab for details."},status=500)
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
