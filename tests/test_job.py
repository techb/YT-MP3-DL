import threading

import pytest

from yt_mp3_dl import core
from yt_mp3_dl.job import Job


def run(monkeypatch, tmp_path, download, urls=("a", "b")):
    monkeypatch.setattr(core, "download", download)
    job = Job(list(urls), tmp_path, 192, False)
    job.start()
    job.join(5)
    assert not job.running
    return job.snapshot()


def test_tracks_each_item(monkeypatch, tmp_path):
    def download(urls, out_dir, *, quality, playlist, on_event):
        on_event(core.Event("start", "a"))
        on_event(core.Event("progress", "a", title="Song", percent=50))
        on_event(core.Event("converting", "a", title="Song"))
        on_event(core.Event("done", "a", result=core.Result("a")))
        on_event(core.Event("start", "b"))
        on_event(core.Event("done", "b", result=core.Result("b", "gone")))

    a, b = run(monkeypatch, tmp_path, download)["items"]
    assert (a["status"], a["title"], a["saved"]) == ("done", "Song", 1)
    assert (b["status"], b["error"]) == ("failed", "gone")


def test_unexpected_error_is_shown(monkeypatch, tmp_path):
    def download(*args, **kwargs):
        raise RuntimeError("boom")

    items = run(monkeypatch, tmp_path, download)["items"]
    assert [i["status"] for i in items] == ["failed", "failed"]
    assert "boom" in items[0]["error"]


def test_cancel(monkeypatch, tmp_path):
    started, proceed = threading.Event(), threading.Event()

    def download(urls, out_dir, *, quality, playlist, on_event):
        on_event(core.Event("start", "a"))
        on_event(core.Event("done", "a", result=core.Result("a")))
        on_event(core.Event("start", "b"))
        started.set()
        proceed.wait(5)
        on_event(core.Event("progress", "b", percent=1))
        pytest.fail("should have been cancelled")

    monkeypatch.setattr(core, "download", download)
    job = Job(["a", "b"], tmp_path, 192, False)
    job.start()
    assert started.wait(5)
    job.cancel()
    assert job.snapshot()["cancelling"]
    proceed.set()
    job.join(5)
    state = job.snapshot()
    assert not state["running"] and not state["cancelling"]
    assert [i["status"] for i in state["items"]] == ["done", "cancelled"]
