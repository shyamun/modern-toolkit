"""
YouTube / Instagram video & audio downloader, built on yt-dlp.

Two real-world gotchas this module works around:

1. Instagram almost always demands a logged-in session now, even for posts
   that look "public" in a browser - yt-dlp without cookies gets a
   "login required / rate-limit reached" error. Fix: pass browser cookies
   (`options["cookies_from_browser"]`, e.g. "chrome") or a cookies.txt file
   (`options["cookiefile"]`).

2. YouTube periodically starts returning HTTP 403 on the default player
   client while yt-dlp catches up. Fix: retry with a couple of alternate
   `player_client` values before giving up, and keep yt-dlp itself updated
   (`pip install -U yt-dlp`) since these breakages get patched upstream
   fast, often within a day or two.
"""
import os
from core.soffice import ffmpeg_available


class DownloadError(Exception):
    pass


# Order matters: android/ios tend to dodge 403s that hit the default 'web'
# client first; we still try 'web' last in case a given video only works there.
_YT_PLAYER_CLIENT_FALLBACKS = ["android", "ios", "tv", "web"]

_SUPPORTED_BROWSERS = ["chrome", "firefox", "edge", "brave", "opera", "vivaldi", "safari"]


def _sanitize_progress_hook(progress):
    def hook(d):
        if not progress:
            return
        status = d.get("status")
        if status == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate")
            downloaded = d.get("downloaded_bytes", 0)
            frac = (downloaded / total) if total else None
            speed = d.get("speed")
            speed_str = f" @ {speed / 1024 / 1024:.1f} MB/s" if speed else ""
            pct = f"{frac * 100:.0f}%" if frac is not None else "..."
            progress(f"Downloading {pct}{speed_str}", frac)
        elif status == "finished":
            progress("Download finished, post-processing...", 0.95)
    return hook


def probe_info(url):
    """Fetch title/duration/thumbnail without downloading, for a quick preview."""
    import yt_dlp
    ydl_opts = {"quiet": True, "no_warnings": True, "skip_download": True}
    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=False)
    if "entries" in info:  # playlist - use first entry for preview
        entries = [e for e in info["entries"] if e]
        info = entries[0] if entries else info
    return {
        "title": info.get("title", "Unknown"),
        "duration": info.get("duration"),
        "uploader": info.get("uploader"),
        "thumbnail": info.get("thumbnail"),
        "is_playlist": bool(info.get("_type") == "playlist"),
    }


def _is_youtube(url: str) -> bool:
    return "youtube.com" in url or "youtu.be" in url


def _build_base_opts(url, output_path, options, progress):
    mode = options.get("mode", "video")
    quality = options.get("quality", "best")
    has_ffmpeg = ffmpeg_available()

    ydl_opts = {
        "outtmpl": os.path.join(output_path, "%(title).150s.%(ext)s"),
        "progress_hooks": [_sanitize_progress_hook(progress)],
        "quiet": True,
        "no_warnings": True,
        "noplaylist": not options.get("allow_playlist", False),
        "restrictfilenames": False,
    }

    if mode == "audio":
        if not has_ffmpeg:
            raise DownloadError(
                "Audio extraction (MP3) needs ffmpeg, which isn't installed. "
                "Install ffmpeg and try again, or switch to Video mode."
            )
        ydl_opts["format"] = "bestaudio/best"
        ydl_opts["postprocessors"] = [{
            "key": "FFmpegExtractAudio",
            "preferredcodec": "mp3",
            "preferredquality": "192",
        }]
    else:
        if quality == "best":
            fmt = "bestvideo+bestaudio/best" if has_ffmpeg else "best"
        else:
            fmt = (
                f"bestvideo[height<={quality}]+bestaudio/best[height<={quality}]"
                if has_ffmpeg else f"best[height<={quality}]"
            )
        ydl_opts["format"] = fmt
        if has_ffmpeg:
            ydl_opts["merge_output_format"] = "mp4"

    browser = (options.get("cookies_from_browser") or "").strip().lower()
    if browser:
        if browser not in _SUPPORTED_BROWSERS:
            raise DownloadError(f"Unsupported browser '{browser}' for cookies.")
        ydl_opts["cookiesfrombrowser"] = (browser,)

    cookiefile = options.get("cookiefile")
    if cookiefile:
        ydl_opts["cookiefile"] = cookiefile

    return ydl_opts


def download_media(input_paths, output_path, options=None, progress=None):
    """
    `input_paths` is ignored (kept for signature symmetry with file
    converters) - the URL is passed via options["url"]. `output_path` is
    the destination directory.
    """
    import yt_dlp

    options = options or {}
    url = (options.get("url") or "").strip()
    if not url:
        raise DownloadError("Enter a video/post URL first.")

    out_dir = output_path
    os.makedirs(out_dir, exist_ok=True)

    base_opts = _build_base_opts(url, out_dir, options, progress)

    if progress:
        progress("Fetching info...", 0.02)

    # YouTube's 403s are usually player-client specific and transient, so we
    # retry across a few clients. Everything else (Instagram etc.) just gets
    # one attempt - retrying a different client won't fix a login wall.
    attempts = _YT_PLAYER_CLIENT_FALLBACKS if _is_youtube(url) else [None]

    last_exc = None
    info = None
    for client in attempts:
        attempt_opts = dict(base_opts)
        if client:
            attempt_opts["extractor_args"] = {"youtube": {"player_client": [client]}}
        try:
            with yt_dlp.YoutubeDL(attempt_opts) as ydl:
                info = ydl.extract_info(url, download=True)
            last_exc = None
            break
        except yt_dlp.utils.DownloadError as exc:
            last_exc = exc
            msg = str(exc)
            retriable = "403" in msg or "Forbidden" in msg
            if progress and client and retriable:
                progress(f"'{client}' client blocked (403) - trying another...", 0.05)
            if not retriable:
                break  # a different player_client won't fix a login wall etc.
            continue

    if last_exc:
        raise DownloadError(_friendly_error(str(last_exc))) from last_exc

    if progress:
        progress("Done", 1.0)

    title = info.get("title") if isinstance(info, dict) else None
    return {"title": title, "output_dir": out_dir}


def _friendly_error(msg: str) -> str:
    lower = msg.lower()
    if "login" in lower or "rate-limit" in lower or "private" in lower:
        return (
            "This content needs a logged-in session to fetch (very common on Instagram, "
            "and on age-restricted/private YouTube videos). Open the app's 'Login / cookies' "
            "option, pick the browser you're logged into that site with, and try again. "
            "(Fully close that browser first - some browsers lock their cookie database "
            "while running.)"
        )
    if "403" in msg or "forbidden" in lower:
        return (
            "YouTube returned 'Forbidden' for every player client this app tried. This usually "
            "means yt-dlp needs an update to catch up with a recent YouTube change: run "
            "'pip install -U yt-dlp' and try again. If it still fails, try the 'Login / cookies' "
            "option - some videos need a signed-in session."
        )
    if "unsupported url" in lower:
        return "That URL doesn't look like a supported YouTube/Instagram link."
    return f"Download failed: {msg}"
