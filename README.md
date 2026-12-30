# YouTube to MP3

Paste in YouTube links, get MP3s. It's a free app for Windows and Linux, and it runs in the browser on a Mac.

![The app, with two links pasted in and both songs saved](img/app.png)

## Get it

| Your computer | What to do |
|---|---|
| **Windows** | [**Download for Windows**](https://github.com/techb/YT-MP3-DL/releases/latest/download/YT-MP3-DL-windows-x64.exe), then follow [these steps](#windows) |
| **Linux** | [**Download for Linux**](https://github.com/techb/YT-MP3-DL/releases/latest/download/YT-MP3-DL-linux-x86_64.AppImage), then follow [these steps](#linux) |
| **Mac** | No download yet, but [it takes a few commands](#mac) |

### Windows
1. Open the file you downloaded, `YT-MP3-DL-windows-x64.exe`. There is nothing to install.
2. The first time, Windows will probably say **"Windows protected your PC"**. That's because I haven't paid for a certificate to sign the app. Click **More info**, then **Run anyway**.
3. The app takes a few seconds to open.

Your browser may also warn you about the download. If so, choose to keep the file.

### Linux
1. Right click the file you downloaded, `YT-MP3-DL-linux-x86_64.AppImage`, and open **Properties**. Allow it to run as a program. The wording depends on your system.
2. Double click the file.

Or in a terminal, from the folder it's in:
```
chmod +x YT-MP3-DL-linux-x86_64.AppImage
./YT-MP3-DL-linux-x86_64.AppImage
```

### Mac
On a Mac the app opens as a page in your browser. You only need to do steps 1 to 4 once.

1. Open the **Terminal** app. Press Cmd+Space, type `terminal` and press Enter.
2. Install [Homebrew](https://brew.sh) if you don't have it: copy the command from its website, paste it into Terminal and press Enter. When it finishes, it may show a few commands under "Next steps". Run those too.
3. Paste these in one line at a time, pressing Enter after each and waiting for it to finish:
   ```
   brew install uv ffmpeg
   uv tool install git+https://github.com/techb/YT-MP3-DL
   uv tool update-shell
   ```
4. Close Terminal and open it again.
5. To start the app, type this and press Enter:
   ```
   yt-to-mp3-gui
   ```

Leave Terminal open while you use the app. To quit, click on Terminal and press Ctrl+C.

## Use it
1. **Paste your links** into the big box, one per line.
2. **Choose where to save.** It starts on your Music folder. To change it, click **Browse…** to pick a folder. On a Mac, type the folder instead, such as `~/Music`.
3. Click **Download**.

Each song shows **Saved** when it's done. If one fails, it tells you why, and the rest carry on.

**Quality:** 192 kbps is fine for most people. 320 makes bigger files.

**Playlists:** normally you get only the video you linked to, even if the link came from a playlist. Tick **Download whole playlists** to get all of it. A link to the playlist's own page always downloads everything.

### Tip: save up songs in a bookmark folder
Bookmark songs as you find them, all in one folder. When you want the MP3s, right click the folder, choose **Copy**, and paste it into the app. It picks out the links by itself. This works in Firefox, shown here:

![Right clicking a bookmark folder and choosing Copy](img/copy-bookmark.png)

## If something goes wrong

**It used to work, and now every download fails.** YouTube changes things often, and the app has to keep up.
- **Windows and Linux:** download the latest version from the links above and use that instead.
- **Mac:** run `uv tool upgrade yt-mp3-dl` in Terminal.

**One video fails.** It has probably been removed, made private or blocked in your country. Check that it plays on YouTube.

**It says "Already in folder".** There's already an MP3 with that name in the folder, so it was skipped.

**Windows says it needs WebView2.** Install it from [Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/), then open the app again.

**Nothing happens on Linux.** Start it from a terminal as shown [above](#linux) to see the error. If it mentions FUSE, add `--appimage-extract-and-run` to the end of the command.

**Still stuck?** [Open an issue](https://github.com/techb/YT-MP3-DL/issues) and say what you did and what the app showed.

## Please only download what you're allowed to
That means your own videos, freely licensed ones, or ones you have permission for. You are responsible for following copyright law and YouTube's terms where you live. This project is not affiliated with or endorsed by YouTube or Google.

## More
- [Using it from the command line](docs/command-line.md)
- [Working on the code](docs/development.md)

**Why I made this:** I go down the YouTube music rabbit hole on occasion. When I do, I bookmark everything I like to a _new music_ folder and forget about it for 3 months. I wanted an easy way to grab the MP3s, so I hacked together a working script. This is the result so far, enjoy!

**Licence:** [MIT](LICENSE). The downloadable builds also contain other software, listed with its licences in the `THIRD_PARTY_LICENSES` file next to them. `SnaptoCursor.py` is adapted from a [matplotlib example](https://matplotlib.org/3.2.2/gallery/misc/cursor_demo_sgskip.html) and remains under the [matplotlib licence](https://matplotlib.org/stable/project/license.html).
