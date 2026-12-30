import io

import pytest

from yt_mp3_dl import cli, core

A = "https://www.youtube.com/watch?v=aaaaaaaaaaa"
B = "https://youtu.be/bbbbbbbbbbb"


@pytest.fixture
def calls(monkeypatch):
    """Replace the downloader; URLs containing "bad" fail."""
    calls = []

    def fake_download(urls, out_dir, **kwargs):
        calls.append((urls, out_dir, kwargs))
        return [core.Result(u, "gone" if "bad" in u else None) for u in urls]

    monkeypatch.setattr(core, "download", fake_download)
    monkeypatch.setattr(core, "missing_tools", lambda: [])
    return calls


def test_success(calls, tmp_path):
    out = tmp_path / "new" / "folder"
    assert cli.main([A, "-o", str(out), "-q", "320", "--playlist"]) == 0
    urls, out_dir, kwargs = calls[0]
    assert urls == [A]
    assert out_dir == out.resolve() and out.is_dir()
    assert kwargs["quality"] == 320 and kwargs["playlist"] is True


def test_failure_is_reported(calls, tmp_path, capsys):
    bad = "https://youtu.be/bad"
    assert cli.main([A, bad, "-o", str(tmp_path)]) == 1
    captured = capsys.readouterr()
    assert "1 of 2 done" in captured.out
    assert bad in captured.err and "gone" in captured.err


def test_file_is_combined_with_arguments(calls, tmp_path, capsys):
    # The byte order mark is what Windows Notepad may add
    file = tmp_path / "urls.txt"
    file.write_text(f"\ufeffNew Music\n{B},\n", encoding="utf-8")
    assert cli.main([A, "-f", str(file), "-o", str(tmp_path)]) == 0
    assert calls[0][0] == [A, B]
    assert "not a URL: New Music" in capsys.readouterr().err


def test_stdin(calls, tmp_path, monkeypatch):
    monkeypatch.setattr("sys.stdin", io.StringIO(A))
    assert cli.main(["-f", "-", "-o", str(tmp_path)]) == 0
    assert calls[0][0] == [A]


def test_no_arguments(calls):
    with pytest.raises(SystemExit) as e:
        cli.main([])
    assert e.value.code == 2


@pytest.mark.parametrize("args", [["nonsense"], ["-f", "does-not-exist.txt"]])
def test_unusable_input(calls, args):
    assert cli.main(args) == 2
    assert calls == []


def test_missing_ffmpeg(calls, monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(core, "missing_tools", lambda: ["ffmpeg", "ffprobe"])
    assert cli.main([A, "-o", str(tmp_path)]) == 2
    assert "ffmpeg and ffprobe not found" in capsys.readouterr().err
    assert calls == []


def test_interrupt(calls, monkeypatch, tmp_path):
    def interrupted(*args, **kwargs):
        raise KeyboardInterrupt

    monkeypatch.setattr(core, "download", interrupted)
    assert cli.main([A, "-o", str(tmp_path)]) == 130
