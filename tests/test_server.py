import json
import threading
import urllib.error
import urllib.request

import pytest

from yt_mp3_dl import core
from yt_mp3_dl.server import Server

A = "https://youtu.be/aaaaaaaaaaa"


@pytest.fixture
def server(monkeypatch):
    monkeypatch.setattr(core, "missing_tools", lambda: [])
    server = Server()
    thread = threading.Thread(target=server.serve_forever, args=(0.01,), daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


def request(server, path, data=None, token=None):
    """Returns (status, body). Sends a POST if there is data."""
    req = urllib.request.Request(f"http://127.0.0.1:{server.server_port}{path}")
    if data is not None:
        req.data = data if isinstance(data, bytes) else json.dumps(data).encode()
        req.add_header("X-Token", server.token if token is None else token)
    try:
        with urllib.request.urlopen(req, timeout=5) as response:
            return response.status, response.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


@pytest.mark.parametrize("path", ["/", "/?token=x", "/app.js", "/style.css"])
def test_serves_the_page(server, path):
    status, body = request(server, path)
    assert status == 200 and body


@pytest.mark.parametrize("path", ["/nope", "/../server.py", "/api/state"])
def test_serves_nothing_else(server, path):
    assert request(server, path)[0] == 404


@pytest.mark.parametrize("action", ["config", "state", "start", "cancel"])
def test_api_needs_the_token(server, action):
    assert request(server, f"/api/{action}", {}, token="wrong")[0] == 403
    assert server.job is None


@pytest.mark.parametrize(
    "path, token, status", [("/api/start", "wrong", 403), ("/api/nope", None, 404)]
)
def test_rejection_arrives_after_a_large_request(server, path, token, status):
    # Replying without reading the request makes the system drop the connection
    data = {"text": "x" * 3_000_000}
    assert request(server, path, data, token=token)[0] == status


def test_only_listens_on_this_computer(server):
    assert server.server_address[0] == "127.0.0.1"


def test_start_runs_the_job(server, monkeypatch, tmp_path):
    calls = []

    def download(urls, out_dir, *, quality, playlist, on_event):
        calls.append((urls, out_dir, quality, playlist))
        for url in urls:
            on_event(core.Event("start", url))
            on_event(core.Event("done", url, result=core.Result(url)))

    monkeypatch.setattr(core, "download", download)
    out = tmp_path / "new"
    status, body = request(
        server,
        "/api/start",
        {"text": f"Mix\n{A}", "folder": str(out), "quality": 320, "playlist": True},
    )
    assert status == 200 and json.loads(body)["skipped"] == ["Mix"]
    server.job.join(5)
    assert calls == [([A], out, 320, True)]
    state = json.loads(request(server, "/api/state", {})[1])
    assert not state["running"] and state["items"][0]["status"] == "done"


@pytest.mark.parametrize(
    "change, error",
    [
        ({"text": "nothing"}, "no links"),
        ({"folder": " "}, "Choose a folder"),
        ({"folder": "relative"}, "full path"),
        ({"quality": 1}, "quality"),
    ],
)
def test_start_rejects_bad_input(server, tmp_path, change, error):
    data = {"text": A, "folder": str(tmp_path), "quality": 192} | change
    status, body = request(server, "/api/start", data)
    assert status == 400 and error in json.loads(body)["error"]
    assert server.job is None


def test_start_while_running(server, monkeypatch, tmp_path):
    release = threading.Event()
    monkeypatch.setattr(core, "download", lambda *a, **k: release.wait(5))
    data = {"text": A, "folder": str(tmp_path)}
    assert request(server, "/api/start", data)[0] == 200
    status, body = request(server, "/api/start", data)
    release.set()
    assert status == 400 and "already running" in json.loads(body)["error"]


@pytest.mark.parametrize("body", [b"not json", b"[]"])
def test_malformed_request(server, body):
    assert request(server, "/api/start", body)[0] == 400
