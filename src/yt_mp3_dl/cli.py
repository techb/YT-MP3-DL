"""Command line interface."""

import argparse
import sys
from pathlib import Path

from yt_mp3_dl import core

EXIT_OK = 0
EXIT_FAILED = 1  # at least one URL failed
EXIT_USAGE = 2  # same code argparse uses
EXIT_INTERRUPTED = 130


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="yt-to-mp3", description="Download YouTube videos as MP3s."
    )
    parser.add_argument("urls", nargs="*", metavar="URL", help="video to download")
    parser.add_argument(
        "-f",
        "--file",
        help="read URLs from a file, one per line or comma separated (- for stdin)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        default=Path("."),
        metavar="DIR",
        help="folder to save to, created if missing (default: current folder)",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        choices=(96, 128, 160, 192, 256, 320),
        default=core.DEFAULT_QUALITY,
        help="MP3 bitrate in kbps (default: %(default)s)",
    )
    parser.add_argument(
        "--playlist",
        action="store_true",
        help="for a video link that is part of a playlist, download the whole playlist",
    )
    parser.add_argument(
        "-v", "--verbose", action="store_true", help="show all yt-dlp output"
    )
    return parser


class Reporter:
    """Prints download events."""

    def __init__(self, total: int, verbose: bool):
        self.total = total
        self.verbose = verbose
        self.count = 0
        # Only redraw a progress line where someone is watching it
        self.live = sys.stdout.isatty() and not verbose
        self.line_width = 0

    def __call__(self, event: core.Event) -> None:
        if event.kind == "start":
            self.count += 1
            self.print(f"[{self.count}/{self.total}] {event.url}")
        elif event.kind == "progress" and self.live and event.percent is not None:
            self.redraw(f"  Downloading {event.percent:3.0f}%")
        elif event.kind == "converting":
            self.print(f"  Converting: {event.title}")
        elif event.kind == "exists":
            self.print("  Skipped: an MP3 with this title is already in the folder")
        elif event.kind == "log":
            if event.level == "error":
                self.print(f"  Error: {event.message}", sys.stderr)
            elif event.level == "warning":
                self.print(f"  Warning: {event.message}", sys.stderr)
            elif self.verbose:
                self.print(f"  {event.message}")

    def redraw(self, text: str) -> None:
        print(f"\r{text:<{self.line_width}}", end="", flush=True)
        self.line_width = len(text)

    def print(self, text: str, stream=None) -> None:
        if self.line_width:
            print("\r" + " " * self.line_width + "\r", end="", flush=True)
            self.line_width = 0
        print(text, file=stream or sys.stdout, flush=True)


def fail(message: str) -> int:
    print(f"yt-to-mp3: {message}", file=sys.stderr)
    return EXIT_USAGE


def main(argv: list[str] | None = None) -> int:
    # Titles can hold characters that a Windows console encoding can't print
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")

    parser = build_parser()
    args = parser.parse_args(argv)
    if not args.urls and not args.file:
        parser.error("give at least one URL, or a list with -f FILE")

    text = "\n".join(args.urls)
    if args.file:
        try:
            if args.file == "-":
                text += "\n" + sys.stdin.read()
            else:
                path = Path(args.file).expanduser()
                text += "\n" + path.read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            return fail(f"can't read {args.file}: {e}")

    urls, skipped = core.parse_urls(text)
    for line in skipped:
        print(f"Ignoring, not a URL: {line}", file=sys.stderr)
    if not urls:
        return fail("no URLs found")

    if missing := core.missing_tools():
        return fail(
            f"{' and '.join(missing)} not found. "
            "Install FFmpeg and make sure it is on your PATH: https://ffmpeg.org"
        )

    out_dir = args.output.expanduser().resolve()
    try:
        out_dir.mkdir(parents=True, exist_ok=True)
    except OSError as e:
        return fail(f"can't use output folder {out_dir}: {e}")

    try:
        results = core.download(
            urls,
            out_dir,
            quality=args.quality,
            playlist=args.playlist,
            on_event=Reporter(len(urls), args.verbose),
        )
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return EXIT_INTERRUPTED

    failures = [r for r in results if not r.ok]
    print(f"\n{len(results) - len(failures)} of {len(results)} done. Folder: {out_dir}")
    if failures:
        print("Failed:", file=sys.stderr)
        for r in failures:
            print(f"  {r.url}\n    {r.error}", file=sys.stderr)
        return EXIT_FAILED
    return EXIT_OK
