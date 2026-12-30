"""The local web server behind the graphical interface.

It only listens on this computer. Other web pages and other users can still
reach it there, so every API call must carry the random token that is part of
the URL we open.
"""

import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files
from pathlib import Path

from yt_mp3_dl import core
from yt_mp3_dl.job import Job

MAX_BODY = 5_000_000

STATIC = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/app.js": ("app.js", "text/javascript; charset=utf-8"),
    "/style.css": ("style.css", "text/css; charset=utf-8"),
    "/favicon.ico": ("favicon.ico", "image/x-icon"),
}


class RequestError(Exception):
    """A problem to show to the user."""


def default_folder() -> Path:
    home = Path.home()
    for name in ("Music", "Downloads"):
        if (home / name).is_dir():
            return home / name
    return home


class Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self):
        super().__init__(("127.0.0.1", 0), Handler)
        self.token = secrets.token_urlsafe(24)
        self.job: Job | None = None
        self._start_lock = threading.Lock()

    @property
    def url(self) -> str:
        return f"http://127.0.0.1:{self.server_port}/?token={self.token}"

    def config(self, _request: dict) -> dict:
        return {
            "folder": str(default_folder()),
            "qualities": core.QUALITIES,
            "quality": core.DEFAULT_QUALITY,
        }

    def state(self, _request: dict) -> dict:
        if self.job is None:
            return {"running": False, "cancelling": False, "folder": None, "items": []}
        return self.job.snapshot()

    def start(self, request: dict) -> dict:
        urls, skipped = core.parse_urls(str(request.get("text", "")))
        if not urls:
            raise RequestError("There are no links in the list.")
        if missing := core.missing_tools():
            raise RequestError(
                f"{' and '.join(missing)} not found. "
                "Install FFmpeg from https://ffmpeg.org, then restart this app."
            )
        quality = request.get("quality", core.DEFAULT_QUALITY)
        if quality not in core.QUALITIES:
            raise RequestError("That quality isn't supported.")
        folder = str(request.get("folder", "")).strip()
        if not folder:
            raise RequestError("Choose a folder to save to.")
        out_dir = Path(folder).expanduser()
        if not out_dir.is_absolute():
            raise RequestError("Give the full path of the folder.")
        try:
            out_dir.mkdir(parents=True, exist_ok=True)
        except OSError as e:
            raise RequestError(f"Can't use that folder: {e}") from e

        with self._start_lock:
            if self.job and self.job.running:
                raise RequestError("Downloads are already running.")
            self.job = Job(urls, out_dir, quality, bool(request.get("playlist")))
            self.job.start()
        return {**self.job.snapshot(), "skipped": skipped}

    def cancel(self, request: dict) -> dict:
        if self.job:
            self.job.cancel()
        return self.state(request)


class Handler(BaseHTTPRequestHandler):
    server: Server

    def do_GET(self):
        path = self.path.partition("?")[0]
        if path not in STATIC:
            return self._send(404, b"Not found", "text/plain")
        name, content_type = STATIC[path]
        body = files("yt_mp3_dl").joinpath("web", name).read_bytes()
        self._send(200, body, content_type)

    def do_POST(self):
        actions = {
            "/api/config": self.server.config,
            "/api/state": self.server.state,
            "/api/start": self.server.start,
            "/api/cancel": self.server.cancel,
        }
        # Read the request even if it gets rejected. Otherwise the system may drop
        # the connection before the reply arrives.
        try:
            length = int(self.headers.get("Content-Length", 0))
        except ValueError:
            length = -1
        if not 0 <= length <= MAX_BODY:
            return self._send_json(400, {"error": "Bad request"})
        body = self.rfile.read(length)

        token = self.headers.get("X-Token", "")
        if not secrets.compare_digest(token.encode(), self.server.token.encode()):
            return self._send_json(403, {"error": "Reopen the app to continue."})
        if self.path not in actions:
            return self._send_json(404, {"error": "Not found"})
        try:
            request = json.loads(body or b"{}")
        except ValueError:
            request = None
        if not isinstance(request, dict):
            return self._send_json(400, {"error": "Bad request"})
        try:
            self._send_json(200, actions[self.path](request))
        except RequestError as e:
            self._send_json(400, {"error": str(e)})

    def _send_json(self, status, data):
        self._send(status, json.dumps(data).encode(), "application/json")

    def _send(self, status, body, content_type):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        pass  # the page polls, so this would only be noise
