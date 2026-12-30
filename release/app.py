"""Entry point of the packaged app, which brings its own ffmpeg and Deno."""

import os
import subprocess
import sys
import threading
from pathlib import Path

TOOLS = Path(getattr(sys, "_MEIPASS", "build")) / "tools" / "bin"
os.environ["PATH"] = str(TOOLS) + os.pathsep + os.environ.get("PATH", "")

from yt_mp3_dl import gui  # noqa: E402
from yt_mp3_dl.server import Server  # noqa: E402


def show_error(message: str) -> None:
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.user32.MessageBoxW(None, message, gui.TITLE, 0x10)
    else:
        print(message, file=sys.stderr)


def self_test(report: Path) -> int:
    """Check that the bundled parts work here, without downloading anything.

    The result goes to a file because the Windows app has no console.
    """
    lines = []

    def check(name, ok, detail=""):
        lines.append(f"{'ok  ' if ok else 'FAIL'} {name} {detail}".rstrip())

    try:
        from yt_dlp.dependencies import yt_dlp_ejs
        from yt_dlp.utils import Popen

        check("YouTube solver", yt_dlp_ejs is not None)
        for tool, flag in (
            ("ffmpeg", "-version"),
            ("ffprobe", "-version"),
            ("deno", "--version"),
        ):
            out, _, code = Popen.run(
                [str(TOOLS / tool), flag],
                text=True,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            check(tool, code == 0, out.partition("\n")[0])
        check("window", _page_works())
    except Exception as e:
        check("self-test", False, repr(e))
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return any(line.startswith("FAIL") for line in lines)


def _page_works() -> bool:
    """Open the window and wait for the page to have talked to the server."""
    import webview

    ready = []

    def look():
        while not webview.windows:
            threading.Event().wait(0.1)
        window = webview.windows[0]
        try:
            window.events.loaded.wait(60)
            for _ in range(100):
                if window.evaluate_js(
                    "!document.getElementById('browse').hidden"
                    " && document.getElementById('quality').value === '192'"
                ):
                    ready.append(True)
                    break
                threading.Event().wait(0.1)
        finally:
            window.destroy()

    threading.Thread(target=look, daemon=True).start()
    gui.open_window(Server())
    return bool(ready)


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--self-test":
        return self_test(Path(sys.argv[2]))
    try:
        gui.open_window(Server())
    except Exception as e:
        message = f"The window couldn't be opened.\n\n{e}"
        if sys.platform == "win32":
            message += (
                "\n\nIt needs the Microsoft Edge WebView2 Runtime:\n"
                "https://developer.microsoft.com/microsoft-edge/webview2/"
            )
        show_error(message)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
