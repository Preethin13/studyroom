"""Local demo: ask the lecture, and compare B1, B2, and M."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from qa.corpus import SLIDE_DIR
from qa.evaluate import run as run_eval
from qa.lecture import Lecture

STATIC = Path(__file__).resolve().parent / "static"
LECTURE = Lecture()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print("[qa]", fmt % args)

    def _send(self, code, body, content_type):
        data = body if isinstance(body, bytes) else body.encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _json(self, code, payload):
        self._send(code, json.dumps(payload), "application/json")

    def do_GET(self):
        path = unquote(self.path.split("?", 1)[0])
        if path in ("/", "/index.html"):
            self._send(200, (STATIC / "index.html").read_bytes(), "text/html; charset=utf-8")
            return
        if path == "/app.js":
            self._send(200, (STATIC / "app.js").read_bytes(), "text/javascript; charset=utf-8")
            return
        if path == "/style.css":
            self._send(200, (STATIC / "style.css").read_bytes(), "text/css; charset=utf-8")
            return
        if path == "/api/meta":
            self._json(
                200,
                {
                    "title": LECTURE.title,
                    "course": LECTURE.course,
                    "source": LECTURE.source,
                    "slides": len(LECTURE.slides),
                    "image_index": LECTURE.images.name if LECTURE.images else None,
                    "image_error": LECTURE.image_error,
                },
            )
            return
        if path == "/api/eval":
            self._json(200, run_eval(LECTURE))
            return
        if path.startswith("/media/"):
            name = Path(path[len("/media/") :]).name
            file = SLIDE_DIR / name
            if file.is_file() and file.suffix == ".png":
                self._send(200, file.read_bytes(), "image/png")
                return
        self._send(404, "Not found", "text/plain; charset=utf-8")

    def do_POST(self):
        path = unquote(self.path.split("?", 1)[0])
        if path != "/api/ask":
            self._send(404, "Not found", "text/plain; charset=utf-8")
            return
        length = int(self.headers.get("Content-Length", "0"))
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "The question body was not valid JSON."})
            return
        question = payload.get("question", "")
        if LECTURE.images is None and LECTURE.image_error is None:
            LECTURE.load_images()
        self._json(200, {"answers": LECTURE.ask_all(question)})


def main():
    print("Loading the image index…", flush=True)
    LECTURE.load_images()
    if LECTURE.image_error:
        print(LECTURE.image_error, flush=True)
    elif LECTURE.images is not None:
        print(LECTURE.images.name, flush=True)
    server = ThreadingHTTPServer(("127.0.0.1", 8780), Handler)
    print("http://127.0.0.1:8780", flush=True)
    server.serve_forever()
