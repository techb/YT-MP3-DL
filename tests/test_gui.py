import pytest

from yt_mp3_dl import gui


@pytest.fixture
def opened(monkeypatch):
    opened = []
    for name in ("open_window", "open_in_browser"):
        monkeypatch.setattr(
            gui, name, lambda s, name=name: (opened.append(name), s.server_close())
        )
    monkeypatch.setattr(gui, "window_available", lambda: True)
    return opened


def test_prefers_the_window(opened):
    assert gui.main([]) == 0
    assert opened == ["open_window"]


def test_browser_on_request(opened):
    gui.main(["--browser"])
    assert opened == ["open_in_browser"]


def test_browser_when_window_is_not_installed(opened, monkeypatch):
    monkeypatch.setattr(gui, "window_available", lambda: False)
    gui.main([])
    assert opened == ["open_in_browser"]


def test_browser_when_window_fails(opened, monkeypatch, capsys):
    def broken(server):
        server.server_close()
        raise RuntimeError("no Qt")

    monkeypatch.setattr(gui, "open_window", broken)
    assert gui.main([]) == 0
    assert opened == ["open_in_browser"]
    assert "no Qt" in capsys.readouterr().err


@pytest.mark.parametrize("display, expected", [("", False), (":0", True)])
def test_linux_window_needs_a_display(monkeypatch, display, expected):
    monkeypatch.setattr(gui.importlib.util, "find_spec", lambda name: object())
    monkeypatch.setattr(gui.sys, "platform", "linux")
    monkeypatch.setenv("DISPLAY", display)
    monkeypatch.delenv("WAYLAND_DISPLAY", raising=False)
    assert gui.window_available() is expected
