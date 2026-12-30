import pytest
from yt_dlp.utils import DownloadError

from yt_mp3_dl import core

A = "https://www.youtube.com/watch?v=aaaaaaaaaaa"
B = "https://youtu.be/bbbbbbbbbbb"


def fake_ydl(behaviour):
    """A YoutubeDL stand-in; behaviour(url, options) returns the exit code."""

    class Fake:
        def __init__(self, options):
            self.options = options

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            pass

        def download(self, urls):
            return behaviour(urls[0], self.options)

    return Fake


def convert(options, id="a", title="Song"):
    """Report a conversion the way yt-dlp does, which is twice."""
    (hook,) = options["postprocessor_hooks"]
    info = {"id": id, "title": title}
    for _ in range(2):
        hook({"status": "started", "postprocessor": "ExtractAudio", "info_dict": info})


def test_parse_bookmark_folder_paste():
    urls, skipped = core.parse_urls(f"New Music\n{A}\n\n  {B}  \n")
    assert urls == [A, B]
    assert skipped == ["New Music"]


def test_parse_csv_comments_and_duplicates():
    urls, skipped = core.parse_urls(f"# mix\r\n{A},{B},\r\n,\r\n{A}\r\n")
    assert urls == [A, B]
    assert skipped == []


def test_parse_keeps_url_when_v_is_not_the_first_parameter():
    url = "https://www.youtube.com/watch?list=PL123&v=aaaaaaaaaaa"
    assert core.parse_urls(url) == ([url], [])


def test_parse_adds_missing_scheme():
    urls, _ = core.parse_urls("youtu.be/bbbbbbbbbbb\nwww.youtube.com/watch?v=a")
    assert urls == [B, "https://www.youtube.com/watch?v=a"]


def test_parse_does_not_find_a_url_inside_another():
    url = "https://example.com/?next=www.youtube.com/watch"
    assert core.parse_urls(url) == ([url], [])


def test_one_failure_does_not_stop_the_rest(monkeypatch, tmp_path):
    def behaviour(url, options):
        if url == A:
            options["logger"].error("\x1b[0;31mERROR:\x1b[0m Video unavailable")
            return 1
        convert(options)
        return 0

    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    results = core.download([A, B], tmp_path)
    assert results == [core.Result(A, "Video unavailable"), core.Result(B)]


def test_exceptions_become_failed_results(monkeypatch, tmp_path):
    def behaviour(url, options):
        raise DownloadError("ERROR: boom") if url == A else OSError("disk full")

    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    results = core.download([A, B], tmp_path)
    assert [r.error for r in results] == ["boom", "disk full"]


def test_warnings_do_not_fail_the_download(monkeypatch, tmp_path):
    def behaviour(url, options):
        options["logger"].warning("careful")
        convert(options)
        return 0

    events = []
    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    assert core.download([A], tmp_path, on_event=events.append)[0].ok
    assert core.Event("log", A, level="warning", message="careful") in events


def test_events_and_options(monkeypatch, tmp_path):
    seen = {}

    def behaviour(url, options):
        seen.update(options)
        info = {"id": "a", "title": "Song"}
        (progress,) = options["progress_hooks"]
        progress({"status": "downloading", "downloaded_bytes": 5, "info_dict": info})
        progress(
            {
                "status": "downloading",
                "downloaded_bytes": 5,
                "total_bytes": 10,
                "info_dict": info,
            }
        )
        convert(options)
        return 0

    events = []
    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    core.download([A], tmp_path, quality=320, on_event=events.append)

    assert [e.kind for e in events] == [
        "start",
        "progress",
        "progress",
        "converting",
        "done",
    ]
    assert [e.percent for e in events[1:3]] == [None, 50]
    assert seen["paths"] == {"home": str(tmp_path)}
    assert seen["noplaylist"] is True
    assert seen["postprocessors"][0]["preferredquality"] == "320"


def test_existing_mp3_is_not_reported_as_converting(monkeypatch, tmp_path):
    def behaviour(url, options):
        (progress,) = options["progress_hooks"]
        options["logger"].debug("[download] Song.mp3 has already been downloaded")
        convert(options, "a", "Old")
        # The next video of a playlist does get converted
        progress({"status": "downloading"})
        convert(options, "b", "New")
        return 0

    events = []
    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    core.download([A], tmp_path, on_event=events.append)
    assert [e.kind for e in events if e.kind != "log"] == [
        "start",
        "exists",
        "progress",
        "converting",
        "done",
    ]
    assert [e.title for e in events if e.kind == "converting"] == ["New"]


def test_saving_nothing_is_a_failure(monkeypatch, tmp_path):
    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(lambda url, options: 0))
    assert core.download([A], tmp_path)[0].error == "Nothing to download at this URL"


def test_only_existing_mp3s_is_a_success(monkeypatch, tmp_path):
    def behaviour(url, options):
        options["logger"].debug("[download] Song.mp3 has already been downloaded")
        convert(options)
        return 0

    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    assert core.download([A], tmp_path)[0].ok


def test_callback_can_cancel(monkeypatch, tmp_path):
    seen = []

    def behaviour(url, options):
        seen.append(url)
        options["progress_hooks"][0]({"status": "downloading"})
        return 0

    def on_event(event):
        if event.kind == "progress":
            raise core.Cancelled

    monkeypatch.setattr(core, "YoutubeDL", fake_ydl(behaviour))
    with pytest.raises(core.Cancelled):
        core.download([A, B], tmp_path, on_event=on_event)
    assert seen == [A]
