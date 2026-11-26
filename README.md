<p align="center">
  <img src="assets/rztube_logo.svg" alt="RZTube logo" width="112">
</p>

<h1 align="center">RZTube Web</h1>

<p align="center">
  <strong>YouTube Clone • Flask + HTML5 • No libVLC • No API Key</strong>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green.svg" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/python-3.8%2B-blue.svg" alt="Python 3.8+">
  <img src="https://img.shields.io/badge/framework-Flask-black.svg" alt="Flask">
  <img src="https://img.shields.io/badge/engine-yt--dl-red.svg" alt="yt-dlp">
  <img src="https://img.shields.io/badge/API%20Key-None-brightgreen.svg" alt="No API key">
  <a href="https://github.com/Rg100152/rztube"><img src="https://img.shields.io/github/stars/Rg100152/rztube?style=social" alt="GitHub stars"></a>
</p>

<p align="center">
  <img src="assets/rztube_banner.svg" alt="RZTube Web banner" width="100%">
</p>

**RZTube Web — YouTube Clone ke saath, bina libVLC aur bina API key.**

RZTube ab ek fast, ultra-lightweight **Flask + HTML5** web application hai.
Ye seedha browser me chalti hai — koi Tkinter, koi python-vlc, koi system
media library nahin chahiye. Search aur format inspection `yt-dlp` se hoti hai
(metadata-only), aur playback browser ke built-in player se.

> **Policy:** RZTube `yt-dlp` ko sirf `extract_flat=True` aur
> `skip_download=True` ke saath use karti hai. Ye online video/audio **download
> nahi** karti aur DRM/access controls ko bypass nahi karti.

---

## Features

- **YouTube-style dark UI** — top search bar, left navigation sidebar, responsive
  thumbnail grid, theater watch view.
- **Live search, no API key** — `ytsearchN:` via yt-dlp (`extract_flat=True`).
- **Format & Quality Inspector** — video ke neeche collapsible table:
  MP4 / WEBM / 3GP / M4A, resolutions, codecs aur file sizes.
- **Local Videos** — `~/Videos` se `.mp4`, `.3gp`, `.mkv`, `.webm`, `.avi`
  browser me HTML5 `<video>` se (HTTP Range seeking ke saath).
- **Watch History** — browser session me last 20 videos.
- **15-minute in-memory TTL cache** — pages doosri baar turant load hote hain.
- **Auto free port** — agar 5000 busy hai to 5001, 5002 ... automatically.
- **Zero heavy dependencies** — sirf `flask` aur `yt-dlp`.

---

## Screenshots

<p align="center"><strong>Home / Search — responsive thumbnail grid</strong></p>
<p align="center">
  <img src="assets/screenshot-home.png" alt="RZTube Web home screen" width="880">
</p>

<p align="center"><strong>Watch view — theater player + Format &amp; Quality Inspector</strong></p>
<p align="center">
  <img src="assets/screenshot-watch.png" alt="RZTube Web watch screen with format inspector" width="880">
</p>

---

## Setup (sirf 2 commands)

```bash
pip install flask yt-dlp
python3 app.py
```

Phir browser me kholein:

```
http://127.0.0.1:5000
```

Agar 5000 busy hai, to terminal me actual URL print hoga (jaise `5001`).

### Pop!_OS / Ubuntu par recommended (PEP 668 se bachne ke liye)

```bash
sudo apt install python3-venv
python3 -m venv .venv
source .venv/bin/activate
pip install flask yt-dlp
python3 app.py
```

---

## Same-network access (phone / doosra laptop)

App ab `0.0.0.0` par bind hoti hai. Startup me do URLs print hote hain:

```text
This device : http://127.0.0.1:5000
Same network: http://192.168.1.23:5000
```

**Steps:**

1. Dono devices **same Wi-Fi / LAN** se connected hone chahiye.
2. Agar firewall on hai to port allow karein (Pop!_OS / Ubuntu):

   ```bash
   sudo ufw allow 5000:5010/tcp
   ```

3. Dusre device ke browser me **Same network** wala URL kholein.

History (session cookie) ko restart ke baad bhi stable rakhne ke liye:

```bash
RZTUBE_SECRET="koi-lamba-random-string" python3 app.py
```

> **Security note:** ye server sirf local network ke liye hai; isme login nahi
> hai. Ise internet par expose na karein aur public Wi-Fi par chalane se bachein.

---

## Project structure

```
RZTube/
├── app.py             # Flask backend, yt-dlp metadata engine, local streaming
├── requirements.txt   # flask, yt-dlp
├── DESIGN.md          # Web Architecture SDD
├── LICENSE            # MIT License (Copyright 2026 Raj Gautam)
├── README.md          # Ye file
├── templates/
│   └── index.html     # Poori dark YouTube-style UI (inline CSS + Jinja)
└── assets/
    ├── rztube_logo.svg
    ├── rztube_banner.svg
    ├── screenshot-home.png
    └── screenshot-watch.png
```

---

## Routes

| Route | Kaam |
| --- | --- |
| `/` | Home / Trending feed |
| `/search?q=...` | Live YouTube search |
| `/category/tech`, `/category/music` | Category feeds |
| `/watch?v=<id>` | Watch page + format inspector + related videos |
| `/watch?local=<file>` | Local video HTML5 player |
| `/local` | Local videos grid |
| `/history` | Watch history |
| `/local-video/<file>` | Range-enabled local file stream |
| `/api/status` | Health/check JSON |

---

## Environment variables

| Variable | Default | Purpose |
| --- | --- | --- |
| `RZTUBE_VIDEOS_DIR` | `~/Videos` | Local video folder change karein |
| `RZTUBE_SECRET` | random | Flask session secret (history ke liye) |

---

## Troubleshooting

- **"Search failed: JavaScript runtime"** — recent YouTube changes ke liye
  Node.js ya Deno install karein aur `pip install -U yt-dlp` chalayein.
- **Local videos nahi dikhte** — folder check karein:
  `mkdir -p ~/Videos` ya `RZTUBE_VIDEOS_DIR=/path python3 app.py`.
- **Port busy** — app khud free port pick karta hai; terminal me printed URL use karein.
- **Embedded video blocked** — kuch networks `youtube-nocookie.com` block
  karti hain; browser/network settings check karein.

---

## License & Credits

MIT License — Copyright © 2026 **Raj Gautam (Open Source Lover)**.
Repository: <https://github.com/Rg100152/rztube>

RZTube independent open-source project hai aur YouTube/Google se affiliated
nahin hai. Har user ko content creators ke rights aur site terms ka samman
karna chahiye.
