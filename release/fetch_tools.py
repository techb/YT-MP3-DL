"""Collects what a release bundles besides Python code, into build/tools.

- ffmpeg and ffprobe, from the LGPL builds at BtbN/FFmpeg-Builds
- deno, from the installed package
- THIRD_PARTY_LICENSES.txt, covering everything that is bundled
"""

import hashlib
import io
import platform
import shutil
import sys
import tarfile
import urllib.request
import zipfile
from importlib.metadata import distributions
from pathlib import Path

from deno import find_deno_bin

FFMPEG_VERSION = "9.1"
FFMPEG_URL = "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest"
LICENCE_URL = "https://raw.githubusercontent.com/spdx/license-list-data/main/text"

# Installed while building, but not part of the release
NOT_BUNDLED = {
    "altgraph",
    "iniconfig",
    "mutagen",
    "packaging",
    "pefile",
    "pluggy",
    "pygments",
    "pyinstaller",
    "pyinstaller-hooks-contrib",
    "pytest",
    "pywin32-ctypes",
    "setuptools",
    "yt-mp3-dl",
}

WINDOWS = sys.platform == "win32"
TOOLS = Path(__file__).parent.parent / "build" / "tools"


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=60) as response:
        return response.read()


def fetch_ffmpeg() -> str:
    """Unpack ffmpeg into TOOLS and return its licence text."""
    if platform.machine().lower() not in ("x86_64", "amd64"):
        sys.exit("Releases are only built for x86-64.")
    system, extension = ("win64", "zip") if WINDOWS else ("linux64", "tar.xz")
    name = (
        f"ffmpeg-n{FFMPEG_VERSION}-latest-{system}-lgpl-shared-"
        f"{FFMPEG_VERSION}.{extension}"
    )
    sums = fetch(f"{FFMPEG_URL}/checksums.sha256").decode()
    expected = {line.split()[1]: line.split()[0] for line in sums.splitlines()}[name]
    data = fetch(f"{FFMPEG_URL}/{name}")
    if hashlib.sha256(data).hexdigest() != expected:
        sys.exit(f"Checksum mismatch for {name}")

    licence = None
    for path, content in read_archive(data):
        folder, _, file = path.partition("/")[2].rpartition("/")
        if file == "LICENSE.txt" and not folder:
            licence = content.decode()
        elif folder == "bin" and "ffplay" not in file:
            write(TOOLS / "bin" / file, content)
        elif folder == "lib" and ".so." in file:
            write(TOOLS / "lib" / file, content)
    if licence is None:
        sys.exit(f"No licence in {name}")
    return licence


def read_archive(data: bytes):
    """Yield (path, content) for each file. Links to other files are resolved
    only for names like libx.so.1, the ones programs load."""
    if WINDOWS:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            for name in archive.namelist():
                if not name.endswith("/"):
                    yield name, archive.read(name)
        return
    with tarfile.open(fileobj=io.BytesIO(data)) as archive:
        members = archive.getmembers()
        linked = {
            m.name.rpartition("/")[0] + "/" + m.linkname for m in members if m.issym()
        }
        for member in members:
            if member.isfile() and member.name not in linked or (
                member.issym() and member.name.partition(".so.")[2].isdigit()
            ):
                yield member.name, archive.extractfile(member).read()


def write(path: Path, content: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    path.chmod(0o755)


def licences(ffmpeg_licence: str) -> str:
    intro = (
        "YT MP3 DL is MIT licensed. This release also contains the software below, "
        "each under its own licence.\n\n"
        "FFmpeg is used under the LGPL and runs as a separate program. Source: "
        "https://ffmpeg.org and https://github.com/BtbN/FFmpeg-Builds"
    )
    if not WINDOWS:
        intro += (
            "\n\nQt and PySide6 are used under the LGPL. To use your own versions, "
            "unpack the AppImage with --appimage-extract and replace the files in "
            "app/_internal/PySide6. Source: https://download.qt.io and "
            "https://code.qt.io/cgit/pyside/pyside-setup.git\n"
            "Qt WebEngine contains Chromium: "
            "https://doc.qt.io/qt-6/qtwebengine-licensing.html"
        )
    sections = [
        intro,
        f"FFmpeg {FFMPEG_VERSION}\n\n{ffmpeg_licence}",
        "Python " + platform.python_version() + "\n\n"
        "PSF License: https://docs.python.org/3/license.html",
    ]
    for dist in sorted(distributions(), key=lambda d: d.name.lower()):
        if dist.name.lower().replace("_", "-") in NOT_BUNDLED:
            continue
        meta = dist.metadata
        name = meta.get("License-Expression") or meta.get("License") or "see below"
        texts = [
            file.read_text(encoding="utf-8")
            for file in dist.files or []
            if any(w in file.name.upper() for w in ("LICENSE", "LICENCE", "COPYING"))
            and file.suffix not in (".py", ".pyc")
        ]
        header = f"{dist.name} {dist.version} ({name.splitlines()[0]})"
        sections.append("\n\n".join([header, *texts]))
    for spdx in ("LGPL-3.0-only", "GPL-3.0-only"):
        text = fetch(f"{LICENCE_URL}/{spdx}.txt").decode()
        sections.append(f"Full text of {spdx}\n\n{text}")
    return f"\n\n{'=' * 78}\n\n".join(sections) + "\n"


def main() -> None:
    shutil.rmtree(TOOLS, ignore_errors=True)
    ffmpeg_licence = fetch_ffmpeg()
    shutil.copy2(find_deno_bin(), TOOLS / "bin")
    (TOOLS / "THIRD_PARTY_LICENSES.txt").write_text(
        licences(ffmpeg_licence), encoding="utf-8"
    )
    for file in sorted(TOOLS.rglob("*")):
        if file.is_file():
            print(f"{file.stat().st_size / 1e6:7.1f} MB  {file.relative_to(TOOLS)}")


if __name__ == "__main__":
    main()
