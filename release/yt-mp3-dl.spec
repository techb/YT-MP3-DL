# PyInstaller recipe. Windows gets a single .exe, Linux a folder that
# build_appimage.sh turns into an AppImage.
import sys
from pathlib import Path

ROOT = Path(SPECPATH).parent
WINDOWS = sys.platform == "win32"
NAME = "YT-MP3-DL"

a = Analysis(
    [str(ROOT / "release" / "app.py")],
    datas=[
        (str(ROOT / "src" / "yt_mp3_dl" / "web"), "yt_mp3_dl/web"),
        (str(ROOT / "LICENSE"), "."),
    ],
    excludes=[
        # GPL, which would then apply to the whole release. yt-dlp only uses
        # mutagen for embedding thumbnails.
        "mutagen",
        "readline",
        # Never used
        "curl_cffi",
        "secretstorage",
        "tkinter",
    ],
)
# Added after the analysis, which would otherwise bundle ffmpeg's libraries a
# second time as if they were our own
a.datas += Tree(str(ROOT / "build" / "tools"), prefix="tools")
pyz = PYZ(a.pure)
options = dict(
    name=NAME,
    console=False,
    icon=str(ROOT / "src" / "yt_mp3_dl" / "web" / "favicon.ico"),
    upx=False,
)
if WINDOWS:
    exe = EXE(pyz, a.scripts, a.binaries, a.datas, **options)
else:
    exe = EXE(pyz, a.scripts, exclude_binaries=True, **options)
    COLLECT(exe, a.binaries, a.datas, name=NAME, upx=False)
