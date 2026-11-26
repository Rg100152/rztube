# Software Design Document (SDD) — RZTube Web

**Project Name:** RZTube Web — YouTube Clone & Multi-Format Media Hub
**Version:** 2.0.0
**Author:** Raj Gautam (Open Source Lover)
**Repository:** <https://github.com/Rg100152/rztube>
**Target Platform:** Linux (Pop!_OS / Ubuntu, 4 GB RAM), Windows, macOS — any modern browser
**License:** MIT License

---

## 1. Introduction

### 1.1 Purpose

RZTube Web RZTube ka browser-based avatar hai. Tkinter aur python-vlc ko hata
kar ismein **Flask** backend aur **vanilla HTML/CSS/JavaScript** frontend use
kiya gaya hai. Isse libVLC jaise system libraries ki zarurat khatam hoti hai aur
app kisi bhi browser me seedha chalti hai.

### 1.2 Scope & Compliance

- **Keyless search & inspection:** `yt-dlp` with `extract_flat=True` for search
  and `skip_download=True` for format inspection. No Google API key.
- **Browser playback:** YouTube titles `youtube-nocookie.com` embed me; local
  files HTML5 `<video>` se.
- **Zero unauthorized downloads:** online media bytes kabhi disk par save nahi
  hote; DRM circumvention nahi hota.
- **Low footprint:** single Flask process, in-memory TTL cache, no database,
  no GPU animations.

---

## 2. System Architecture

```text
+--------------------------- Browser ---------------------------+
|  Header (Search)  |  Sidebar  |  Grid / Theater + Inspector   |
+----------------------------+-----------------------------------+
                             | HTTP
                             v
+----------------------------------------------------------------+
|                     Flask (app.py)                             |
|  Routes  |  Jinja template  |  TTL Cache  |  Session history   |
+-------+---------------------+----------------+------------------+
        |                     |                |
        v                     v                v
+----------------+   +-------------------+   +-------------------+
| yt-dlp engine  |   | Local file stream |   | ~/Videos scanner  |
| extract_flat   |   | (Range 206)       |   | .mp4/.3gp/.mkv    |
| skip_download  |   | HTML5 <video>     |   | .webm/.avi        |
+----------------+   +-------------------+   +-------------------+
```

### 2.1 Modules

| File | Responsibility |
| --- | --- |
| `app.py` | Flask routes, yt-dlp helpers, cache, local streaming, history |
| `templates/index.html` | Complete UI (inline CSS, Jinja macros, no build step) |
| `assets/` | SVG logo, SVG banner and real browser screenshots used in README |
| `requirements.txt` | `flask`, `yt-dlp` |
| `DESIGN.md`, `README.md`, `LICENSE` | Documentation and license |

---

## 3. Workflow

1. **Startup:** `python3 app.py` → `find_free_port(5000)` → Flask dev server
   bound to `0.0.0.0` so devices on the same LAN can connect; local and LAN
   URLs are printed with auto-detected LAN IP.
2. **Search:** browser `/search?q=...` → `search_youtube()` →
   `ytsearchN:<query>` with `extract_flat=True` → cached 15 min → grid.
3. **Watch:** `/watch?v=<id>` → `inspect_video()` (`skip_download=True`) →
   format table + nocookie embed + related results.
4. **Local video:** `/local` scans `~/Videos`; `/local-video/<file>` streams
   with HTTP Range so seeking works in HTML5 player.
5. **History:** every watch adds an entry to a Flask session cookie (max 20).

---

## 4. Routes

| Route | Method | Description |
| --- | --- | --- |
| `/` | GET | Home / Trending feed |
| `/category/<slug>` | GET | Feed for `tech` or `music` |
| `/search?q=` | GET | Keyless live search |
| `/watch?v=<id>` | GET | YouTube watch + inspector |
| `/watch?local=<file>` | GET | Local HTML5 watch |
| `/local` | GET | Local files grid |
| `/history` | GET | Watch history |
| `/local-video/<file>` | GET | Range-enabled file stream |
| `/api/status` | GET | JSON health + cache stats |

---

## 5. UI Design Specification

### 5.1 Color Palette

| Role | Hex |
| --- | --- |
| Background | `#0f0f0f` |
| Header / Sidebar | `#181818` |
| Search bar / Pills | `#272727` |
| RZTube Accent | `#ff0033` |
| Text | `#f1f1f1` |
| Muted text | `#aaaaaa` |
| Borders | `#303030` |

### 5.2 Layout Wireframe

```text
+-----------------------------------------------------------------------------+
| ▶ RZTUBE   [      Search (no API key)       🔍 ]   Raj Gautam · GitHub ↗   |
+------------------+----------------------------------------------------------+
| 🏠 Home/Trending |  TRENDING                                                |
| 🔥 Tech & Coding |  [thumb] [thumb] [thumb] [thumb]                         |
| 🎵 Music         |  [thumb] [thumb] [thumb] [thumb]                         |
| 📁 Local Videos  |  [thumb] [thumb] [thumb] [thumb]                         |
| 🕒 History       |                                                          |
+------------------+----------------------------------------------------------+
```

Watch view:

```text
+----------------------------------+--------------------------------+
|  16:9 iframe / HTML5 <video>     |  UP NEXT                       |
|  Title • Channel • Duration      |  [thumb] Title                 |
|  ▼ Format & Quality Inspector    |  [thumb] Title                 |
|    Quality | Type | Size ...     |  [thumb] Title                 |
+----------------------------------+--------------------------------+
```

**Rules:** flat colors, zero animations/transitions, `loading="lazy"` on
thumbnails, responsive `auto-fill minmax(230px, 1fr)` grid, sidebar hidden
below 900 px.

---

## 6. Caching & Performance

- `CACHE` dict with `(timestamp, value)` entries, keyed by query / video ID.
- TTL 15 minutes; old entries pruned when cache exceeds 200 items.
- Thread-safe with `threading.Lock`, safe for Flask's threaded dev server.
- `extract_flat=True` avoids per-format probing for feed/search pages.
- `send_file(..., conditional=True)` and manual `206` responses for seeking.

---

## 7. Security & Privacy

- Local file paths are sanitized with `os.path.basename` and verified with
  `os.path.commonpath` against `~/Videos` (no path traversal).
- Session-based history only; no analytics, no account, no telemetry.
- Server binds to `0.0.0.0` for LAN access only; it has no authentication and
  must not be exposed to the public internet.
- Only the user-submitted search term and watched video ID reach yt-dlp.
- Online media is never written to disk by the application.

---

## 8. Verification Checklist

- [x] Flask server starts on free port from 5000.
- [x] Keyless search via `ytsearchN:` + `extract_flat=True`.
- [x] Format inspector uses `skip_download=True`.
- [x] 15-minute TTL cache with bounded memory.
- [x] Local `.mp4/.3gp/.mkv/.webm/.avi` streaming with HTTP Range.
- [x] Watch history via Flask session.
- [x] Dark YouTube-style responsive UI with lazy thumbnails.
- [x] No libVLC / Tkinter dependency remains.

---

© 2026 Raj Gautam (Open Source Lover) — MIT License.
