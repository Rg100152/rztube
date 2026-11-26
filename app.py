"""
RZTube Web - Fast, keyless YouTube-style web player
===================================================

Flask + yt-dlp + vanilla HTML/CSS/JS.  No libVLC, no Tkinter, no API key.
yt-dlp is used for metadata only (extract_flat / skip_download); no online
media is ever downloaded by this application.

Author : Raj Gautam (Open Source Lover)
License: MIT
"""

from __future__ import annotations

import mimetypes
import os
import re
import secrets
import socket
import threading
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from urllib.parse import unquote

from flask import (
    Flask,
    Response,
    abort,
    jsonify,
    render_template,
    request,
    send_file,
    session,
)
from yt_dlp import YoutubeDL

app = Flask(__name__)
app.secret_key = os.environ.get("RZTUBE_SECRET") or secrets.token_hex(24)

# ---------------------------------------------------------------------------
# Configuration + tiny TTL cache (keeps everything in RAM, no database)
# ---------------------------------------------------------------------------
CACHE_TTL = 15 * 60  # 15 minutes
CACHE: Dict[str, Tuple[float, object]] = {}
CACHE_LOCK = threading.Lock()

LOCAL_DIR = os.path.expanduser(
    os.environ.get("RZTUBE_VIDEOS_DIR", "~/Videos"))
VIDEO_EXTENSIONS = (".mp4", ".3gp", ".mkv", ".webm", ".avi")
REPO_URL = "https://github.com/Rg100152/rztube"

CATEGORY_QUERIES = {
    "home": "trending popular videos",
    "tech": "python programming tech tutorial",
    "music": "official music video",
}


def cache_get(key: str) -> Optional[object]:
    with CACHE_LOCK:
        item = CACHE.get(key)
    if item and time.time() - item[0] < CACHE_TTL:
        return item[1]
    return None


def cache_set(key: str, value: object) -> None:
    with CACHE_LOCK:
        CACHE[key] = (time.time(), value)
        # Keep memory bounded on long-running servers.
        if len(CACHE) > 200:
            now = time.time()
            for old_key in [k for k, v in CACHE.items()
                            if now - v[0] > CACHE_TTL][:100]:
                CACHE.pop(old_key, None)


def human_size(num: Optional[int]) -> str:
    if not num:
        return "—"
    size = float(num)
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            return f"{int(size)} {unit}" if unit == "B" else f"{size:.1f} {unit}"
        size /= 1024
    return f"{size:.1f} GB"


def human_count(num: Optional[int]) -> str:
    if not num:
        return ""
    if num >= 1_000_000:
        return f"{num / 1_000_000:.1f}M views"
    if num >= 1_000:
        return f"{num / 1_000:.1f}K views"
    return f"{num} views"


# ---------------------------------------------------------------------------
# yt-dlp helpers - metadata only, never downloads online media
# ---------------------------------------------------------------------------
def _flat_options(limit: int) -> dict:
    return {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,          # policy: no online downloads
        "extract_flat": True,           # titles/IDs only, very fast
        "noplaylist": True,
        "playlistend": limit,
        "socket_timeout": 15,
    }


def _inspect_options() -> dict:
    return {
        "quiet": True,
        "no_warnings": True,
        "skip_download": True,          # policy: no online downloads
        "noplaylist": True,
        "socket_timeout": 15,
    }


def search_youtube(query: str, limit: int = 20) -> List[dict]:
    """Fast keyless search via yt-dlp's ytsearchN: prefix."""
    query = query.strip()
    if not query:
        return []
    key = f"search:{query.lower()}:{limit}"
    cached = cache_get(key)
    if cached is not None:
        return cached  # type: ignore[return-value]

    results: List[dict] = []
    with YoutubeDL(_flat_options(limit)) as ydl:
        info = ydl.extract_info(f"ytsearch{limit}:{query}", download=False)

    for entry in (info or {}).get("entries") or []:
        if not entry:
            continue
        video_id = entry.get("id") or ""
        if not video_id:
            continue
        results.append({
            "id": video_id,
            "title": entry.get("title") or video_id,
            "channel": entry.get("channel") or entry.get("uploader") or "",
            "duration": entry.get("duration"),
            "views": human_count(entry.get("view_count")),
            "thumbnail": entry.get("thumbnail") or
                         f"https://i.ytimg.com/vi/{video_id}/mqdefault.jpg",
        })
        if len(results) >= limit:
            break

    cache_set(key, results)
    return results


def inspect_video(video_id: str) -> dict:
    """Inspect available stream formats for a video (metadata only)."""
    key = f"inspect:{video_id}"
    cached = cache_get(key)
    if cached is not None:
        return cached  # type: ignore[return-value]

    url = f"https://www.youtube.com/watch?v={video_id}"
    with YoutubeDL(_inspect_options()) as ydl:
        info = ydl.extract_info(url, download=False)

    formats: List[dict] = []
    seen = set()
    for raw in (info or {}).get("formats") or []:
        stream_url = raw.get("url")
        if not stream_url or stream_url in seen:
            continue
        seen.add(stream_url)

        height = raw.get("height")
        vcodec = (raw.get("vcodec") or "none").lower()
        acodec = (raw.get("acodec") or "none").lower()
        ext = (raw.get("ext") or "").lower()
        size = raw.get("filesize") or raw.get("filesize_approx")

        if vcodec == "none" and acodec != "none":
            label = "Audio"
        elif ext == "3gp":
            label = "3GP"
        elif height:
            label = f"{height}p"
        else:
            label = ext.upper() or "Stream"

        formats.append({
            "id": str(raw.get("format_id", "")),
            "label": label,
            "ext": ext.upper(),
            "resolution": f"{raw.get('width') or '?'}×{height or '?'}",
            "size": human_size(size),
            "vcodec": vcodec,
            "acodec": acodec,
            "url": stream_url,
        })
        if len(formats) >= 60:
            break

    formats.sort(
        key=lambda f: (0 if f["label"].startswith("Audio") else 1,
                       int(re.sub(r"\D", "", f["label"]) or 0)),
        reverse=True)
    meta = {
        "id": video_id,
        "title": (info or {}).get("title") or video_id,
        "channel": (info or {}).get("channel") or
                   (info or {}).get("uploader") or "",
        "duration": (info or {}).get("duration"),
        "formats": formats,
    }
    cache_set(key, meta)
    return meta


def safe_search(query: str, limit: int = 20) -> Tuple[List[dict], str]:
    try:
        return search_youtube(query, limit), ""
    except Exception as exc:
        return [], f"Search failed: {str(exc)[:200]}"


def safe_inspect(video_id: str) -> Tuple[dict, str]:
    try:
        return inspect_video(video_id), ""
    except Exception as exc:
        message = str(exc).lower()
        if "javascript" in message or "deno" in message or " js" in message:
            hint = "YouTube needs a JS runtime: install Node.js or Deno, then update yt-dlp."
        else:
            hint = f"Format inspection failed: {str(exc)[:200]}"
        return {"id": video_id, "title": video_id, "channel": "",
                "duration": None, "formats": []}, hint


# ---------------------------------------------------------------------------
# Local video helpers
# ---------------------------------------------------------------------------
def list_local_videos() -> List[dict]:
    folder = Path(LOCAL_DIR)
    if not folder.is_dir():
        return []
    try:
        files = [p for p in folder.iterdir()
                 if p.is_file() and p.suffix.lower() in VIDEO_EXTENSIONS]
    except OSError:
        return []
    files.sort(key=lambda p: p.name.lower())
    return [{
        "id": "",
        "title": p.name,
        "channel": "Local file",
        "duration": None,
        "views": human_size(p.stat().st_size),
        "thumbnail": "",
        "local": p.name,
    } for p in files]


def add_history(video: dict) -> None:
    history = session.get("history", [])
    entry = {
        "id": video.get("id", ""),
        "title": video.get("title", ""),
        "local": video.get("local", ""),
    }
    history = [h for h in history
               if not (h.get("id") == entry["id"] and
                       h.get("local") == entry["local"])]
    history.insert(0, entry)
    session["history"] = history[:20]


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------
@app.context_processor
def inject_globals() -> dict:
    return {"repo_url": REPO_URL, "author": "Raj Gautam"}


@app.route("/")
def home() -> str:
    videos, notice = safe_search(CATEGORY_QUERIES["home"], 24)
    return render_template("index.html", view="home", videos=videos,
                           title="RZTube Home", query="", active="home",
                           notice=notice)


@app.route("/category/<slug>")
def category(slug: str) -> str:
    query = CATEGORY_QUERIES.get(slug)
    if query is None:
        abort(404)
    if slug == "tech":
        query = "python programming tech tutorial"
    videos, notice = safe_search(query, 24)
    return render_template("index.html", view="home", videos=videos,
                           title=slug.title(), query="", active=slug,
                           notice=notice)


@app.route("/search")
def search_page() -> str:
    query = request.args.get("q", "").strip()
    videos, notice = safe_search(query, 24) if query else ([], "")
    return render_template("index.html", view="home", videos=videos,
                           title=f"Search: {query}" if query else "Search",
                           query=query, active="", notice=notice)


@app.route("/local")
def local_page() -> str:
    videos = list_local_videos()
    notice = "" if videos else f"No supported videos found in {LOCAL_DIR}"
    return render_template("index.html", view="home", videos=videos,
                           title="Local Videos", query="", active="local",
                           notice=notice)


@app.route("/history")
def history_page() -> str:
    history = session.get("history", [])
    return render_template("index.html", view="home", videos=history,
                           title="Watch History", query="", active="history",
                           notice="" if history else "No watch history yet.")


@app.route("/watch")
def watch() -> str:
    video_id = request.args.get("v", "").strip()
    local_name = request.args.get("local", "").strip()

    if local_name:
        safe_name = os.path.basename(unquote(local_name))
        path = os.path.join(LOCAL_DIR, safe_name)
        if not os.path.isfile(path):
            abort(404)
        video = {"id": "", "title": safe_name, "channel": "Local file",
                 "local": safe_name}
        add_history(video)
        return render_template(
            "index.html", view="watch", video=video,
            meta={"title": safe_name, "channel": "Local file",
                  "duration": None, "formats": []},
            related=list_local_videos(), notice="", active="local")

    if not re.fullmatch(r"[A-Za-z0-9_-]{11}", video_id):
        abort(400)

    meta, notice = safe_inspect(video_id)
    query = meta["title"][:70]
    related, related_notice = safe_search(query, 8)
    add_history({"id": video_id, "title": meta["title"], "local": ""})
    return render_template(
        "index.html", view="watch", video={"id": video_id},
        meta=meta, related=related,
        notice=notice or related_notice, active="")


@app.route("/api/status")
def api_status() -> Response:
    return jsonify({
        "status": "ok",
        "app": "RZTube Web",
        "author": "Raj Gautam",
        "repo": REPO_URL,
        "cache_entries": len(CACHE),
        "local_dir": LOCAL_DIR,
        "local_videos": len(list_local_videos()),
    })


@app.route("/local-video/<path:filename>")
def local_video(filename: str) -> Response:
    """Stream a local file with HTTP Range support (browser seeking)."""
    name = os.path.basename(unquote(filename))
    path = os.path.realpath(os.path.join(LOCAL_DIR, name))
    root = os.path.realpath(LOCAL_DIR)
    if os.path.commonpath([path, root]) != root or not os.path.isfile(path):
        abort(404)

    size = os.path.getsize(path)
    mimetype = mimetypes.guess_type(path)[0] or "application/octet-stream"
    range_header = request.headers.get("Range", "")
    match = re.match(r"bytes=(\d+)-(\d*)", range_header)
    if match:
        start = int(match.group(1))
        end = int(match.group(2)) if match.group(2) else size - 1
        end = min(end, size - 1)
        if start > end or start >= size:
            abort(416)
        with open(path, "rb") as handle:
            handle.seek(start)
            data = handle.read(end - start + 1)
        response = Response(data, status=206, mimetype=mimetype)
        response.headers["Content-Range"] = f"bytes {start}-{end}/{size}"
        response.headers["Accept-Ranges"] = "bytes"
        response.headers["Content-Length"] = str(len(data))
        return response

    return send_file(path, mimetype=mimetype, conditional=True)


def find_free_port(start: int = 5000, attempts: int = 100) -> int:
    """Pick a free port so 'Address already in use' never stops the app."""
    for port in range(start, start + attempts):
        probe = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        try:
            probe.bind(("0.0.0.0", port))
            return port
        except OSError:
            continue
        finally:
            probe.close()
    return start


def get_lan_ip() -> str:
    """Best-effort detection of this machine's LAN IP address."""
    probe = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # No packets are actually sent; this only picks the outgoing interface.
        probe.connect(("8.8.8.8", 80))
        return probe.getsockname()[0]
    except OSError:
        pass
    finally:
        probe.close()
    try:
        return socket.gethostbyname(socket.gethostname())
    except OSError:
        return "127.0.0.1"


def main() -> None:
    port = find_free_port()
    lan_ip = get_lan_ip()
    print("\n  RZTube Web by Raj Gautam")
    print(f"  This device : http://127.0.0.1:{port}")
    print(f"  Same network: http://{lan_ip}:{port}")
    print("  (Devices must be on the same Wi-Fi/LAN. No internet exposure.)\n")
    # 0.0.0.0 makes the app reachable from other devices on the same network.
    app.run(host="0.0.0.0", port=port, debug=False, threaded=True)


if __name__ == "__main__":
    main()
