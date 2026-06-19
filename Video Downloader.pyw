#!/usr/bin/env python3
"""
Video Downloader - paste a link, click Download.

Handles:
  * veed.io view/embed links  (scrapes the page for the real .mp4, sends Referer)
  * direct media links        (.mp4 / .webm / .mov / .m4v / .mkv)
  * anything yt-dlp supports   (YouTube, Vimeo, etc.) as a fallback, if installed
"""

import os
import re
import threading
import urllib.request
import urllib.parse
import subprocess
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/126.0 Safari/537.36")
DESKTOP = os.path.join(os.path.expanduser("~"), "Desktop")


# ------------------------------------------------------------------ helpers --
def _open(url, referer=None):
    headers = {"User-Agent": UA, "Accept": "*/*"}
    if referer:
        headers["Referer"] = referer
        headers["Origin"] = referer.rstrip("/")
    req = urllib.request.Request(url, headers=headers)
    return urllib.request.urlopen(req, timeout=60)


def fetch_text(url, referer=None):
    with _open(url, referer) as r:
        return r.read().decode("utf-8", "replace")


def sanitize(name, fallback="video"):
    name = re.sub(r'[\\/:*?"<>|]+', " ", name or "").strip()
    name = re.sub(r"\s+", " ", name)
    return (name or fallback)[:120].strip()


def unique_path(path):
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 2
    while os.path.exists(f"{base} ({i}){ext}"):
        i += 1
    return f"{base} ({i}){ext}"


# --------------------------------------------------------------- extractors --
def extract_veed(page_url, log):
    m = re.search(r"veed\.io/(?:view|embed)/([0-9a-f-]{36})", page_url)
    vid = m.group(1) if m else None
    view_url = f"https://www.veed.io/view/{vid}" if vid else page_url
    log(f"Reading veed.io page...")
    html = fetch_text(view_url, referer="https://www.veed.io/")

    mp4s = list(dict.fromkeys(re.findall(r'https://[^\s"\'<>\\]+?\.mp4', html)))
    if not mp4s:
        raise RuntimeError("Could not find a video file on this veed.io page.")
    best = next((u for u in mp4s if "render" in u or "cdn-user" in u), mp4s[0])

    title = None
    mt = (re.search(r'property="og:title"\s+content="([^"]+)"', html)
          or re.search(r"<title>(.*?)</title>", html, re.S))
    if mt:
        title = re.sub(r"\s*[|\-–]\s*VEED.*$", "", mt.group(1), flags=re.I).strip()
    fname = sanitize(title or (f"veed_{vid}" if vid else "veed_video"))
    return best, fname


def download_stream(url, dest, referer, progress, cancel):
    tmp = dest + ".part"
    try:
        with _open(url, referer) as r:
            total = int(r.headers.get("Content-Length", 0))
            done = 0
            with open(tmp, "wb") as f:
                while True:
                    if cancel():
                        raise RuntimeError("Cancelled.")
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    f.write(chunk)
                    done += len(chunk)
                    progress(done, total)
        os.replace(tmp, dest)
    except Exception:
        if os.path.exists(tmp):
            try:
                os.remove(tmp)
            except OSError:
                pass
        raise
    return dest


def download_ytdlp(url, outdir, log, progress):
    try:
        import yt_dlp
    except ImportError:
        raise RuntimeError(
            "This link isn't a direct video and yt-dlp isn't installed.\n"
            "Install it with:  pip install yt-dlp")
    holder = {}

    def hook(d):
        if d.get("status") == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            progress(d.get("downloaded_bytes", 0), total)
        elif d.get("status") == "finished":
            holder["file"] = d.get("filename")

    opts = {
        "outtmpl": os.path.join(outdir, "%(title)s.%(ext)s"),
        "noplaylist": True, "quiet": True, "no_warnings": True,
        "progress_hooks": [hook],
    }
    log("Using yt-dlp...")
    with yt_dlp.YoutubeDL(opts) as ydl:
        ydl.download([url])
    return holder.get("file", outdir)


def do_download(url, outdir, log, progress, cancel, mode):
    url = url.strip()
    if not url:
        raise RuntimeError("Please paste a link first.")
    if not re.match(r"https?://", url, re.I):
        raise RuntimeError("That doesn't look like a web link (must start with http).")

    # veed.io and direct file links work in BOTH modes (stdlib only).
    if "veed.io" in url:
        media_url, fname = extract_veed(url, log)
        dest = unique_path(os.path.join(outdir, fname + ".mp4"))
        log("Downloading...")
        download_stream(media_url, dest, "https://www.veed.io/", progress, cancel)
        return dest

    path = urllib.parse.urlparse(url).path.lower()
    if path.endswith((".mp4", ".webm", ".mov", ".m4v", ".mkv")):
        fname = sanitize(os.path.basename(path), "video")
        dest = unique_path(os.path.join(outdir, fname))
        log("Downloading direct file...")
        download_stream(url, dest, None, progress, cancel)
        return dest

    # Anything else needs yt-dlp -> only allowed in Full mode.
    if mode != "full":
        raise RuntimeError(
            "Slim (veed.io) mode only handles veed.io links and direct video files.\n"
            "Switch the mode to 'Full (yt-dlp)' for this link.")
    return download_ytdlp(url, outdir, log, progress)


# --------------------------------------------------------------------- GUI ---
class App:
    def __init__(self, root):
        self.root = root
        self.outdir = DESKTOP
        self.cancel_flag = False

        root.title("Video Downloader")
        root.geometry("580x470")
        root.minsize(500, 430)

        pad = {"padx": 12, "pady": 6}
        frm = ttk.Frame(root)
        frm.pack(fill="both", expand=True)
        frm.columnconfigure(0, weight=1)

        ttk.Label(frm, text="Paste a video link, then click Download",
                  font=("Segoe UI", 11, "bold")).grid(row=0, column=0, sticky="w", **pad)

        row = ttk.Frame(frm)
        row.grid(row=1, column=0, sticky="ew", padx=12)
        row.columnconfigure(0, weight=1)
        self.url_var = tk.StringVar()
        self.entry = ttk.Entry(row, textvariable=self.url_var, font=("Segoe UI", 10))
        self.entry.grid(row=0, column=0, sticky="ew", ipady=4)
        self.entry.focus()
        ttk.Button(row, text="Paste", command=self.paste).grid(row=0, column=1, padx=(6, 0))
        ttk.Button(row, text="Clear", command=lambda: self.url_var.set("")).grid(row=0, column=2, padx=(6, 0))

        modef = ttk.LabelFrame(frm, text="Mode")
        modef.grid(row=2, column=0, sticky="ew", padx=12, pady=(4, 2))
        self.mode_var = tk.StringVar(value="slim")
        ttk.Radiobutton(modef, text="Slim  -  veed.io + direct video links (fast)",
                        variable=self.mode_var, value="slim").grid(row=0, column=0, sticky="w", padx=8, pady=2)
        ttk.Radiobutton(modef, text="Full  -  also YouTube / Vimeo / etc. (yt-dlp)",
                        variable=self.mode_var, value="full").grid(row=1, column=0, sticky="w", padx=8, pady=2)

        folder = ttk.Frame(frm)
        folder.grid(row=3, column=0, sticky="ew", **pad)
        folder.columnconfigure(0, weight=1)
        self.folder_var = tk.StringVar(value=f"Save to:  {self.outdir}")
        ttk.Label(folder, textvariable=self.folder_var).grid(row=0, column=0, sticky="w")
        ttk.Button(folder, text="Change...", command=self.change_folder).grid(row=0, column=1)

        btns = ttk.Frame(frm)
        btns.grid(row=4, column=0, sticky="ew", padx=12, pady=(2, 6))
        self.btn_dl = ttk.Button(btns, text="Download", command=self.start)
        self.btn_dl.pack(side="left")
        self.btn_cancel = ttk.Button(btns, text="Cancel", command=self.cancel, state="disabled")
        self.btn_cancel.pack(side="left", padx=(8, 0))

        self.bar = ttk.Progressbar(frm, mode="determinate", maximum=100)
        self.bar.grid(row=5, column=0, sticky="ew", padx=12, pady=(2, 2))
        self.pct = tk.StringVar(value="")
        ttk.Label(frm, textvariable=self.pct).grid(row=6, column=0, sticky="w", padx=12)

        frm.rowconfigure(7, weight=1)
        box = ttk.Frame(frm)
        box.grid(row=7, column=0, sticky="nsew", padx=12, pady=(4, 12))
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.txt = tk.Text(box, height=8, state="disabled", wrap="word",
                           font=("Consolas", 9), background="#f5f5f5", relief="flat")
        self.txt.grid(row=0, column=0, sticky="nsew")
        sb = ttk.Scrollbar(box, command=self.txt.yview)
        sb.grid(row=0, column=1, sticky="ns")
        self.txt.configure(yscrollcommand=sb.set)

        root.bind("<Return>", lambda e: self.start())

    # ---- thread-safe UI updates ----
    def log(self, msg):
        self.root.after(0, self._log, msg)

    def _log(self, msg):
        self.txt.configure(state="normal")
        self.txt.insert("end", msg + "\n")
        self.txt.see("end")
        self.txt.configure(state="disabled")

    def progress(self, done, total):
        self.root.after(0, self._progress, done, total)

    def _progress(self, done, total):
        mb = done / 1048576
        if total:
            pct = done * 100 / total
            self.bar.configure(mode="determinate")
            self.bar["value"] = pct
            self.pct.set(f"{pct:5.1f}%    {mb:.1f} / {total/1048576:.1f} MB")
        else:
            self.pct.set(f"{mb:.1f} MB")

    # ---- actions ----
    def paste(self):
        try:
            self.url_var.set(self.root.clipboard_get().strip())
        except tk.TclError:
            pass

    def change_folder(self):
        d = filedialog.askdirectory(initialdir=self.outdir)
        if d:
            self.outdir = d
            self.folder_var.set(f"Save to:  {d}")

    def cancel(self):
        self.cancel_flag = True
        self.log("Cancelling...")

    def start(self):
        url = self.url_var.get().strip()
        if not url:
            messagebox.showwarning("No link", "Paste a video link first.")
            return
        if str(self.btn_dl["state"]) == "disabled":
            return
        self.cancel_flag = False
        self.btn_dl.configure(state="disabled")
        self.btn_cancel.configure(state="normal")
        self.bar["value"] = 0
        self.pct.set("")
        self.txt.configure(state="normal")
        self.txt.delete("1.0", "end")
        self.txt.configure(state="disabled")
        threading.Thread(target=self._worker, args=(url,), daemon=True).start()

    def _worker(self, url):
        try:
            dest = do_download(url, self.outdir, self.log, self.progress,
                               lambda: self.cancel_flag, self.mode_var.get())
            self.log(f"\nDone! Saved to:\n{dest}")
            self.root.after(0, self._finish_ok, dest)
        except Exception as e:
            self.log(f"\nERROR: {e}")
            self.root.after(0, self._finish_err, str(e))

    def _reset_buttons(self):
        self.btn_dl.configure(state="normal")
        self.btn_cancel.configure(state="disabled")

    def _finish_ok(self, dest):
        self._reset_buttons()
        if messagebox.askyesno("Done", f"Saved:\n{dest}\n\nOpen the folder?"):
            try:
                subprocess.run(["explorer", "/select,", os.path.normpath(dest)])
            except Exception:
                os.startfile(os.path.dirname(dest))

    def _finish_err(self, msg):
        self._reset_buttons()
        self.pct.set("")
        messagebox.showerror("Download failed", msg)


if __name__ == "__main__":
    root = tk.Tk()
    try:
        ttk.Style().theme_use("vista")
    except tk.TclError:
        pass
    App(root)
    root.mainloop()
