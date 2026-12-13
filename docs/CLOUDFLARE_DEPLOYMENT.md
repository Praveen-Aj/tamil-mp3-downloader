# Cloudflare deployment

This guide deploys the project as two services: a static React frontend on Cloudflare Pages and a stateful FastAPI backend on a Python-capable host. See [`WEB_APPLICATION.md`](WEB_APPLICATION.md) for the application architecture and local development guide.

The application is now split into two deployable parts:

- `web/` is a static React/Vite application and can be hosted on Cloudflare Pages.
- The Python FastAPI service remains a stateful backend because it uses SQLite, a persistent downloads directory, background workers, provider scraping, audio streaming, and WebSockets. Run it on a Python-capable host or behind a Cloudflare Tunnel, then expose it at a stable HTTPS origin.

## Cloudflare Pages

Create a Pages project from this repository with:

- **Root directory:** `web`
- **Build command:** `npm run build`
- **Build output directory:** `dist`
- **Environment variable:** `VITE_API_URL=https://api.example.com/api`
- Set `VITE_HOSTED_MODE=true` and, if the API is public, set `VITE_API_KEY` to the same value as the API's `TAMIL_MP3_API_KEY`.

Recommended Pages settings:

| Setting | Value |
|---|---|
| Production branch | Your release branch, usually `main` |
| Root directory | `web` |
| Build command | `npm run build` |
| Build output directory | `dist` |
| Node version | 20 or newer |

Set the variables in Pages project settings, not in committed files. `VITE_*` values are public build-time configuration; do not place a secret with broader privileges than the API boundary requires in the frontend build.

The `web/public/_redirects` file preserves client-side routes and `_headers` adds baseline browser hardening. `wrangler.toml` is included for deployments using Wrangler:

```bash
cd web
npm ci
npm run build
npx wrangler pages deploy dist --project-name tamil-mp3-downloader-web
```

## FastAPI backend

Build and run the included container on a Python host:

```bash
docker build -t tamil-mp3-downloader-api .
docker run --rm -p 8000:8000 \
  -e CORS_ORIGINS=https://your-pages-domain.pages.dev \
  -e TAMIL_MP3_API_KEY=replace-with-a-secret \
  -v tamil-mp3-data:/app/data \
  tamil-mp3-downloader-api
```

The image sets `TAMIL_MP3_DATA_DIR=/app/data`, so the volume persists both the SQLite library at `/app/data/library.db` and downloads under `/app/data/downloads`. Override `TAMIL_MP3_DOWNLOAD_DIR` or `TAMIL_MP3_LIBRARY_DB` only when the host uses separate mounts. Do not copy the local Windows `config/settings.json` paths into a hosted environment.

The backend must be reachable over HTTPS so browser audio streaming and the WebSocket download queue work from a Pages site. Keep the backend process running behind a reverse proxy or managed container service; Cloudflare Pages does not run this Python process.

### Reverse proxy requirements

- Forward `Upgrade` and `Connection` headers for WebSockets.
- Preserve `/api/*` and `/ws/*` paths without rewriting them to the SPA.
- Allow streamed audio responses and artwork responses.
- Terminate TLS at the proxy or service so the Pages frontend can use `https://` and `wss://`.
- Restrict CORS to the exact Pages origin(s).

## Local development

Run the API on port 8000 and the frontend on port 3000. When `VITE_API_URL` is empty, Vite proxies REST and WebSocket traffic to `127.0.0.1:8000`.

```bash
python -m uvicorn api.app:app --reload --port 8000
cd web
npm run dev
```

For a hosted frontend, set `CORS_ORIGINS` on the API to a comma-separated list of exact allowed origins. Do not use `*` with credentialed CORS.

For a basic API boundary, set `TAMIL_MP3_API_KEY` on the backend. The browser client sends it as `X-API-Key` and adds it to artwork, audio, and WebSocket URLs where browser APIs cannot attach headers. For stronger user authentication and abuse controls, put the API behind Cloudflare Access or an identity-aware proxy and add rate limiting at the edge.

## Release checklist

1. Run `npm ci` and `npm run build` in `web/`.
2. Run the focused API tests from the repository root.
3. Set `VITE_API_URL`, `VITE_HOSTED_MODE=true`, and `VITE_API_KEY` in Pages.
4. Set `CORS_ORIGINS`, `TAMIL_MP3_API_KEY`, and persistent data-directory variables on the backend.
5. Confirm the backend health endpoint, REST API, artwork, audio streaming, and WebSocket upgrade through the public HTTPS origin.
6. Confirm `/songs`, `/movies/:id`, `/search`, and `/settings` survive a browser refresh.
7. Verify persistent database/download volumes before accepting downloads.
