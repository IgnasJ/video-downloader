# Video Downloader

A small Windows GUI tool to download videos by pasting a link. Built primarily for
[veed.io](https://www.veed.io) share links, with an optional **Full** mode that uses
[yt-dlp](https://github.com/yt-dlp/yt-dlp) for hundreds of other sites (YouTube, Vimeo, …).

---

## Quick start

1. Double-click **`Video Downloader.exe`**
2. Paste a video link (click **Paste** to grab it from the clipboard)
3. Pick a **Mode** (see below)
4. Click **Download** (or press <kbd>Enter</kbd>)

A progress bar fills as it downloads. When it finishes, it offers to open the folder.
By default files are saved to your **Desktop** — use **Change…** to pick another folder.

---

## Modes

| Mode | Handles | Notes |
|------|---------|-------|
| **Slim** *(default)* | veed.io links + direct video files (`.mp4`, `.webm`, `.mov`, `.m4v`, `.mkv`) | Fast. Uses only Python's standard library. |
| **Full** | Everything Slim does **plus** YouTube, Vimeo, and hundreds of other sites | Uses the bundled yt-dlp. |

If you paste a non-supported link while in **Slim** mode, the app tells you to switch
to **Full** — nothing breaks.

---

## Files

| File | Purpose |
|------|---------|
| `Video Downloader.exe` | **The app.** Standalone — no Python needed. Just double-click. |
| `Video Downloader.pyw` | The Python source. Keep only if you want to edit / rebuild. |
| `Download Video.bat` | Old launcher for the `.pyw` (not needed once you have the `.exe`). |
| `README.md` | This file. |

---

## Requirements

- **The `.exe`:** nothing — Python and all libraries are bundled inside it.
  The only real requirement is an **internet connection**.
- **Running from source (`.pyw`):** Python 3.8+ (uses the standard library only for
  Slim mode; `pip install yt-dlp` for Full mode).

---

## How it works

- **veed.io links** — the page doesn't expose a normal video tag, so the app fetches the
  page HTML, extracts the real CDN `.mp4` URL, and downloads it while sending a
  `Referer: https://www.veed.io/` header (the CDN returns **403** without it).
- **Direct links** — streamed straight to disk with a progress bar.
- **Full mode** — hands the link to yt-dlp, which resolves and downloads it.

Files name themselves from the page title where possible. veed.io titles are generic,
so those download as `veed_<id>.mp4` — rename as you like.

---

## Caveat: ffmpeg not included

The `.exe` does **not** bundle `ffmpeg`.

- veed.io and direct `.mp4` downloads → don't need it, work fine.
- Some **Full**-mode sites (e.g. high-resolution YouTube that delivers video and audio as
  separate streams) need ffmpeg to merge them. Without it, yt-dlp falls back to a single
  pre-combined stream — usually fine, but may cap the resolution.

To enable high-res merging, install ffmpeg and put it on your `PATH`
(e.g. `winget install Gyan.FFmpeg`), or ask for an `.exe` build with ffmpeg bundled.

---

## Building the `.exe` from source

Requires Python with `yt-dlp` and `pyinstaller` installed:

```powershell
pip install yt-dlp pyinstaller

pyinstaller --onefile --windowed --name "Video Downloader" `
  --collect-all yt_dlp `
  "Video Downloader.pyw"
```

The finished `Video Downloader.exe` lands in the `dist\` folder.

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| Double-clicking the `.exe` does nothing | First launch can take a few seconds while it unpacks. Wait, then check Task Manager. |
| "Slim mode only handles veed.io…" | Switch the **Mode** to **Full**. |
| veed.io download fails | The link may be private or expired. Open it in a browser first to confirm it plays. |
| Full-mode video has no/low audio or low resolution | Install **ffmpeg** (see caveat above). |
| Windows SmartScreen warning | The `.exe` is unsigned. Click **More info → Run anyway** if you trust it. |

---

## Notes

- This tool is for downloading content **you own or are permitted to download**. Respect
  each site's terms of service and copyright.
