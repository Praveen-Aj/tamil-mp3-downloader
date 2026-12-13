# TamilMV Downloader

A modern, library-centric desktop application for acquiring, organizing, and managing music collections via Universal URLs (Spotify, YouTube, Regional sources) with canonical deduplication and automatic tagging.

> [!CAUTION]
> **LEGAL & USAGE DISCLAIMER**  
> This project is an open-source **Audio Library Management & Acquisition System** developed for personal archival, educational, and backup purposes. Users are solely responsible for ensuring that all content acquired complies with applicable copyright laws, licensing terms, and third-party platform agreements. The authors do not host, distribute, or condone the infringement of copyrighted material.

## Current Status

- **Architecture:** Stateful FastAPI backend plus React/Vite web client
- **Local Runtime:** `launch_app.bat` for the desktop launcher, or the web development workflow below
- **Cloud Runtime:** Cloudflare Pages for the frontend and a Python-capable service for the API

## Key Features

- **Filesystem as Single Source of Truth:** A song is marked as downloaded if and only if a real, valid audio file exists on disk. No synthetic or fabricated metrics.
- **Universal Music URL Import:** Paste links from Spotify (playlists, albums, tracks), YouTube, YouTube Music, Tamil regional sources, or direct audio streams into the centerpiece Add Music view.
- **Dedicated Downloaded Songs View:** Browse your offline collection, play audio, open folder in Windows Explorer, or perform dual-mode deletion (Delete from Disk vs. Remove from Library).
- **Automatic Fallback & Bounded Retry:** Automatically tries alternative providers if the primary source fails (HTTP 404/unavailable) with exponential backoff on transient errors.
- **Interactive Playlist Results UI:** Review analyzed playlists with track selection checkboxes, status filter dropdowns, and batch one-click downloading.
- **Full Desktop Download Manager:** Live aggregate queue progress, transfer speeds, ETA timers, and file explorer actions.
- **Audio Provider Abstraction & Matching:** Uses `TrackMatcher` to find and score the closest matching audio stream across multiple providers with fuzzy title and duration similarity.
- **Automatic ID3v2.3 Tagging:** Embeds Title, Artist, Album, Year, Track Number, and Cover Artwork directly into downloaded audio files.
- **Modern Dark Design System:** Curated obsidian/navy aesthetic with semantic indicators, categorized navigation, and live notification badge pills.

## Desktop quick start

```bash
git clone https://github.com/Praveen-Aj/tamil-mp3-downloader.git
cd tamil-mp3-downloader
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

To run the legacy desktop UI, double-click `launch_app.bat` or run `python main.py`.

For the web application on Windows, use the desktop shortcut `TamilMV Downloader.lnk` when it is installed. It starts the local backend and opens the browser when the API is healthy. The web app is served at `http://127.0.0.1:8765` by the desktop launcher.

## Web application quick start

Install the Python dependencies and start the API:

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python -m uvicorn api.app:app --reload --port 8000
```

In a second terminal, start the React client:

```powershell
cd web
npm ci
npm run dev
```

Open `http://localhost:3000`. With no `VITE_API_URL`, Vite proxies API and WebSocket traffic to `http://127.0.0.1:8000`.

## Web deployment

The React web client lives in [`web/`](web/) and is ready for Cloudflare Pages. Cloudflare hosts the static frontend; the FastAPI downloader runs as a separate Python service because it needs persistent SQLite/filesystem storage, background download workers, audio streaming, and WebSockets. See [`docs/WEB_APPLICATION.md`](docs/WEB_APPLICATION.md) for the architecture and [`docs/CLOUDFLARE_DEPLOYMENT.md`](docs/CLOUDFLARE_DEPLOYMENT.md) for deployment.

## Testing

Run the multi-tier test suite (fast, deterministic, uses local HTTP audio streams):

```bash
pytest -v
```

Run opt-in live network tests (requires active internet connection):

```bash
pytest -m live -v
```

## Documentation

- **Architecture Blueprint:** `docs/architecture.md`
- **Web application guide:** `docs/WEB_APPLICATION.md`
- **Cloudflare deployment:** `docs/CLOUDFLARE_DEPLOYMENT.md`
- Build/download guide: `docs/DOWNLOAD.md`
- Contribution guide: `docs/CONTRIBUTING.md`

## License

MIT. See `LICENSE`.
