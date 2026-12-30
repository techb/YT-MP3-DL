# YouTube to MP3

Download a single or list of YouTube videos as MP3s, from a desktop window, your browser or the command line. Paste in some links and pick a folder. If there is an issue, usually caused by videos becoming unavailable in your country or being removed by the author, you get a list of the failed URLs and why they failed.

I usually go down the YouTube music rabbit hole on occasion. When I do, I bookmark everything I like to a _new music_ folder and forget about it for 3 months. I wanted an easy way to grab the MP3's, so I hacked together a working script. This is the result so far, enjoy!

## Requires
- [uv](https://docs.astral.sh/uv/getting-started/installation/), which also takes care of Python
- [FFmpeg](https://www.ffmpeg.org/), with `ffmpeg` and `ffprobe` on your `PATH`

## Install
```
uv tool install git+https://github.com/techb/YT-MP3-DL
```
This gives you two commands: `yt-to-mp3-gui` for the graphical version and `yt-to-mp3` for the command line.

## Graphical version
```
yt-to-mp3-gui
```
A page opens in your browser. Paste your links, choose where to save and press _Download_. Lines that aren't links are ignored, so you can copy a whole bookmark folder and paste it in.

The page is served by your own computer and nobody else can reach it. Press Ctrl+C in the terminal to quit.

### In its own window (Windows and Linux)
```
uv tool install "yt-mp3-dl[desktop] @ git+https://github.com/techb/YT-MP3-DL"
```
With this version `yt-to-mp3-gui` opens a window with a folder picker instead. Add `--browser` to use the browser anyway.

On Ubuntu and Debian the window needs a few system libraries:
```
sudo apt install libnss3 libasound2t64 libxkbfile1 libxkbcommon-x11-0 libxcb-cursor0 libxcb-icccm4 libxcb-image0 libxcb-keysyms1 libxcb-render-util0 libxcb-xkb1
```

## Command line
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

![Copy Bookmark Folder](img/copy-bookmark.png)

## When downloads stop working
YouTube changes often, and [yt-dlp](https://github.com/yt-dlp/yt-dlp), which does the downloading, is updated to keep up. Update it first:
```
uv tool upgrade yt-mp3-dl
```

## Development
```
git clone git@github.com:techb/YT-MP3-DL.git
cd YT-MP3-DL
uv run yt-to-mp3 --help
uv run pytest
```
- `src/yt_mp3_dl/core.py` does the downloading and prints nothing, so any interface can use it
- `src/yt_mp3_dl/cli.py` is the command line interface
- `src/yt_mp3_dl/gui.py` starts the graphical one: `server.py` is a small local web server, `job.py` runs the downloads in the background, and the page itself is in `web/`
- `uv lock --upgrade-package yt-dlp` updates yt-dlp for the project
- `graph.py` is an unfinished prototype for cutting clips. Its libraries install with `uv sync --group clip`.

## Licence
[MIT](LICENSE). `SnaptoCursor.py` is adapted from a [matplotlib example](https://matplotlib.org/3.2.2/gallery/misc/cursor_demo_sgskip.html) and remains under the [matplotlib licence](https://matplotlib.org/stable/project/license.html).

Only download what you have the right to: your own videos, freely licensed ones, or ones you have permission for. You are responsible for following copyright law and YouTube's terms where you live. This project is not affiliated with or endorsed by YouTube or Google.
