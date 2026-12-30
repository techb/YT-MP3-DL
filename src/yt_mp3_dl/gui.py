"""Starts the graphical interface."""

import argparse
import sys
import webbrowser

from yt_mp3_dl.server import Server


def open_in_browser(server: Server) -> None:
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
    argparse.ArgumentParser(
        prog="yt-to-mp3-gui",
        description="Download YouTube videos as MP3s, from a page in your browser.",
    ).parse_args(argv)
    open_in_browser(Server())
    return 0


if __name__ == "__main__":
    sys.exit(main())
