"""Download logic, independent of any user interface.

Nothing here prints. Front ends pass an `on_event` callback to follow progress.
"""

import re
import shutil
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from pathlib import Path

from yt_dlp import YoutubeDL
from yt_dlp.utils import DownloadCancelled, YoutubeDLError

QUALITIES = (96, 128, 160, 192, 256, 320)
DEFAULT_QUALITY = 192

# Raise this from an `on_event` callback to stop downloading
Cancelled = DownloadCancelled

# Full URLs, plus YouTube links pasted without the https://
_URL_RE = re.compile(
    r"""(?:https?://|(?<![\w./-])(?:[\w-]+\.)*(?:youtube\.com|youtu\.be)/)[^\s,<>"']+""",
    re.IGNORECASE,
)


@dataclass(frozen=True)
class Event:
    """Something that happened while downloading `url`.

    kind is one of:
      start       the URL is about to be processed
      progress    `percent` changed (None when the size is unknown)
      converting  the download finished and is being converted to MP3
      exists      the MP3 was already in the output folder, so it was skipped
      log         a yt-dlp `message`, with `level` debug, warning or error
      done        the URL finished; see `result`
    """

    kind: str
    url: str
    title: str | None = None
    percent: float | None = None
    level: str | None = None
    message: str | None = None
    result: "Result | None" = None


@dataclass(frozen=True)
class Result:
    url: str
    error: str | None = None

    @property
    def ok(self) -> bool:
        return self.error is None


def parse_urls(text: str) -> tuple[list[str], list[str]]:
    """Find the URLs in pasted text, one per line or comma separated.

    Returns (urls, skipped): unique URLs in order, and the lines that had none,
    such as the folder name in a pasted bookmark folder. Blank lines and
    # comments are ignored.
    """
    urls: dict[str, None] = {}
    skipped = []
    for line in text.splitlines():
        line = line.strip()
        if not line.strip(",") or line.startswith("#"):
            continue
        found = _URL_RE.findall(line)
        if not found:
            skipped.append(line)
        for url in found:
            if not url.lower().startswith(("http://", "https://")):
                url = f"https://{url}"
            urls[url] = None
    return list(urls), skipped


def missing_tools() -> list[str]:
    """Names of the required external programs that aren't on PATH."""
    return [tool for tool in ("ffmpeg", "ffprobe") if shutil.which(tool) is None]


def download(
    urls: Iterable[str],
    out_dir: Path,
    *,
    quality: int = DEFAULT_QUALITY,
    playlist: bool = False,
    on_event: Callable[[Event], None] = lambda event: None,
) -> list[Result]:
    """Save each URL as an MP3 in out_dir. A failed URL doesn't stop the rest.

    Raises Cancelled if on_event does.
    """
    results = []
    for url in urls:
        on_event(Event("start", url))
        error = _download_one(url, out_dir, quality, playlist, on_event)
        result = Result(url, error)
        results.append(result)
        on_event(Event("done", url, result=result))
    return results


def _download_one(url, out_dir, quality, playlist, on_event) -> str | None:
    """Download one URL and return the error message, or None if it worked."""
    logger = _Logger(url, on_event)
    converting = set()

    def progress_hook(d):
        if d["status"] != "downloading":
            return
        logger.exists = False
        total = d.get("total_bytes") or d.get("total_bytes_estimate")
        percent = 100 * d.get("downloaded_bytes", 0) / total if total else None
        title = d.get("info_dict", {}).get("title")
        on_event(Event("progress", url, title=title, percent=percent))

    def postprocessor_hook(d):
        # yt-dlp calls this more than once per video, and also for MP3s that
        # already existed and so won't be converted
        if d["status"] != "started" or d["postprocessor"] != "ExtractAudio":
            return
        info = d.get("info_dict", {})
        if logger.exists or info.get("id") in converting:
            return
        converting.add(info.get("id"))
        on_event(Event("converting", url, title=info.get("title")))

    options = {
        "format": "bestaudio/best",
        "paths": {"home": str(out_dir)},
        # Capped in bytes because most filesystems limit names to 255 of them
        "outtmpl": "%(title).200B.%(ext)s",
        "windowsfilenames": True,
        "noplaylist": not playlist,
        # Within a playlist, carry on past videos that are unavailable
        "ignoreerrors": "only_download",
        # Lets yt-dlp recognise MP3s that are already there
        "final_ext": "mp3",
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": str(quality),
            }
        ],
        "logger": logger,
        "progress_hooks": [progress_hook],
        "postprocessor_hooks": [postprocessor_hook],
    }
    try:
        with YoutubeDL(options) as ydl:
            failed = ydl.download([url]) != 0
    except Cancelled:
        raise
    except (YoutubeDLError, OSError) as e:
        return "; ".join(logger.errors) or _clean(str(e))
    if failed:
        return "; ".join(logger.errors) or "Download failed"
    if not converting and not logger.any_existed:
        # yt-dlp counts this as a success, for example with an empty playlist
        return "Nothing to download at this URL"
    return None


class _Logger:
    """Turns yt-dlp's log messages into events and remembers the errors."""

    def __init__(self, url, on_event):
        self.url = url
        self.on_event = on_event
        self.errors: list[str] = []
        self.exists = False  # whether the current video's MP3 was already there
        self.any_existed = False

    def debug(self, msg):
        if msg.endswith("has already been downloaded"):
            self.exists = self.any_existed = True
            self.on_event(Event("exists", self.url))
        self._log("debug", msg)

    def warning(self, msg):
        self._log("warning", msg)

    def error(self, msg):
        msg = _clean(msg)
        self.errors.append(msg)
        self._log("error", msg)

    def _log(self, level, msg):
        self.on_event(Event("log", self.url, level=level, message=msg))


def _clean(msg: str) -> str:
    """Drop terminal colours and the ERROR: prefix from a yt-dlp message."""
    return re.sub(r"\x1b\[[\d;]*m", "", msg).removeprefix("ERROR: ").strip()
