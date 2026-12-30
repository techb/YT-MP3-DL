"""Starts the graphical interface, in its own window or in the browser."""

import argparse
import importlib.util
import os
import sys
import threading
import webbrowser
from importlib.resources import as_file, files

from yt_mp3_dl.server import Server

TITLE = "YT MP3 DL"


class WindowApi:
    """What the page can call through window.pywebview.api."""

    def choose_folder(self, current: str) -> str | None:
        import webview

        chosen = webview.windows[0].create_file_dialog(
            webview.FileDialog.FOLDER, directory=current
        )
        return chosen[0] if chosen else None


def window_available() -> bool:
    if importlib.util.find_spec("webview") is None:
        return False
    if sys.platform == "linux":
        # Without a display Qt ends the whole program, which can't be caught
        return bool(os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    return True


def open_window(server: Server) -> None:
    """Show the page in a desktop window and return when it is closed."""
    import webview

    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        webview.create_window(
            TITLE,
            server.url,
            js_api=WindowApi(),
            width=820,
            height=720,
            min_size=(420, 480),
        )
        with as_file(files("yt_mp3_dl") / "web" / "favicon.ico") as icon:
            webview.start(
                gui="qt" if sys.platform == "linux" else None, icon=str(icon)
            )
    finally:
        server.shutdown()
        server.server_close()


def open_in_browser(server: Server) -> None:
    """Show the page in the default browser and serve it until Ctrl+C."""
    print(f"Open this in your browser if it doesn't open by itself:\n  {server.url}")
    print("Press Ctrl+C here to quit.", flush=True)
    webbrowser.open(server.url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="yt-to-mp3-gui",
        description="Download YouTube videos as MP3s, in a window or your browser.",
    )
    parser.add_argument(
        "--browser",
        action="store_true",
        help="use your browser even if the desktop window is installed",
    )
    args = parser.parse_args(argv)

    if not args.browser and window_available():
        try:
            open_window(Server())
            return 0
        except Exception as e:
            print(f"Can't open a window, using the browser: {e}", file=sys.stderr)
    open_in_browser(Server())
    return 0


if __name__ == "__main__":
    sys.exit(main())
