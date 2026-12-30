"""Runs a list of downloads in the background and tracks their state."""

import threading
from dataclasses import asdict, dataclass
from pathlib import Path

from yt_mp3_dl import core


@dataclass
class Item:
    url: str
    # waiting, starting, downloading, converting, done, failed or cancelled
    status: str = "waiting"
    title: str | None = None
    percent: float | None = None
    error: str | None = None
    saved: int = 0  # more than one for a playlist
    existed: int = 0


class Job:
    def __init__(self, urls: list[str], out_dir: Path, quality: int, playlist: bool):
        self.items = [Item(url) for url in urls]
        self.out_dir = out_dir
        self.quality = quality
        self.playlist = playlist
        self._current = -1
        self._cancel = threading.Event()
        self._lock = threading.Lock()
        self._thread = threading.Thread(target=self._run, daemon=True)

    def start(self) -> None:
        self._thread.start()

    def cancel(self) -> None:
        """Stop at the next progress update. A conversion under way finishes."""
        self._cancel.set()

    def join(self, timeout: float | None = None) -> None:
        self._thread.join(timeout)

    @property
    def running(self) -> bool:
        return self._thread.is_alive()

    def snapshot(self) -> dict:
        """The state as plain data, ready for JSON."""
        with self._lock:
            return {
                "running": self.running,
                "cancelling": self.running and self._cancel.is_set(),
                "folder": str(self.out_dir),
                "items": [asdict(item) for item in self.items],
            }

    def _run(self) -> None:
        try:
            core.download(
                [item.url for item in self.items],
                self.out_dir,
                quality=self.quality,
                playlist=self.playlist,
                on_event=self._on_event,
            )
        except core.Cancelled:
            self._finish_rest("cancelled")
        except Exception as e:
            # Nobody sees a traceback from this thread, so show it in the list
            self._finish_rest("failed", f"Unexpected error: {e!r}")

    def _finish_rest(self, status: str, error: str | None = None) -> None:
        with self._lock:
            for item in self.items:
                if item.status not in ("done", "failed"):
                    item.status = status
                    item.error = error

    def _on_event(self, event: core.Event) -> None:
        if self._cancel.is_set() and event.kind != "done":
            raise core.Cancelled
        with self._lock:
            if event.kind == "start":
                self._current += 1
            item = self.items[self._current]
            if event.kind == "start":
                item.status = "starting"
            elif event.kind == "progress":
                item.status = "downloading"
                item.title = event.title or item.title
                item.percent = event.percent
            elif event.kind == "converting":
                item.status = "converting"
                item.title = event.title or item.title
                item.percent = None
                item.saved += 1
            elif event.kind == "exists":
                item.existed += 1
            elif event.kind == "done":
                item.status = "done" if event.result.ok else "failed"
                item.error = event.result.error
                item.percent = None
