# Development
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

## Releasing
1. `uv lock --upgrade-package yt-dlp`
2. `uv version --bump minor`
3. Commit, then tag it with the same version and push the tag, for example `git tag v0.3.0 && git push origin v0.3.0`

GitHub Actions builds and tests the app on Windows and Linux, then publishes the release. To try a build without publishing, start the Release workflow by hand.
