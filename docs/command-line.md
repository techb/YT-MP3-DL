# Command line and installing with uv

For the ready-made app, see the [README](../README.md). This page is for people who are comfortable in a terminal.

## Install
You need [uv](https://docs.astral.sh/uv/getting-started/installation/), which also takes care of Python, and [FFmpeg](https://www.ffmpeg.org/), with `ffmpeg` and `ffprobe` on your `PATH`.
```
uv tool install git+https://github.com/techb/YT-MP3-DL
```
This gives you two commands: `yt-to-mp3` for the command line and `yt-to-mp3-gui` for the app, which opens in your browser.

To update later, run `uv tool upgrade yt-mp3-dl`.

## Use
```
# One or more videos, saved to the current folder.
# Keep the quotes: links often contain & and ?
yt-to-mp3 "https://www.youtube.com/watch?v=jNQXAC9IVRw"

# A list of links, saved to ~/Music at 320 kbps
yt-to-mp3 -f urls.txt -o ~/Music -q 320

# A list from another program
cat urls.txt | yt-to-mp3 -f -
```

| Option | |
|---|---|
| `-f`, `--file FILE` | Read links from a file, one per line or comma separated. `-` reads standard input. |
| `-o`, `--output DIR` | Folder to save to, created if missing. Default: the current folder. |
| `-q`, `--quality KBPS` | 96, 128, 160, 192, 256 or 320. Default: 192. |
| `--playlist` | For a video link that is part of a playlist, download the whole playlist. |
| `-v`, `--verbose` | Show everything yt-dlp is doing. |

- A video link that is part of a playlist downloads only that video, unless you add `--playlist`. A link to the playlist itself always downloads all of it.
- Files are named after the video title. If an MP3 with that name is already in the folder, the video is skipped.
- The exit code is 0 if everything worked, 1 if any link failed, and 2 if the command couldn't start.

### Example using a bookmark folder
1. Right click the bookmark folder and copy it
2. Paste into a text file, such as `urls.txt`. Lines that aren't links, like the folder name, are ignored.
3. Run `yt-to-mp3 -f urls.txt -o ~/Music`

![Copy Bookmark Folder](../img/copy-bookmark.png)

## The app in its own window (Windows and Linux)
```
uv tool install "yt-mp3-dl[desktop] @ git+https://github.com/techb/YT-MP3-DL"
```
With this version `yt-to-mp3-gui` opens a window with a folder picker instead. Add `--browser` to use the browser anyway.

On Ubuntu and Debian the window needs a few system libraries:
```
sudo apt install libnss3 libasound2t64 libxkbfile1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-shape0 libxcb-xkb1
```
