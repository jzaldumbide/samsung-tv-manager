# Samsung TV Manager — Docker Smart Home Hub & Visual Remote

**English** | [Español](README.es.md)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Docker Ready](https://img.shields.io/badge/Docker-Smart%20Home%20Ready-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](backend/app/main.py)
[![React + TypeScript](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20Tailwind-61DAFB?logo=react&logoColor=black)](frontend/src/App.tsx)

A **self-hosted, 100% local Docker web application** to discover, pair, and control multiple **Samsung Smart TVs (Tizen)** across your Smart Home — with **no cloud dependencies and no SmartThings account required**.

Designed for **Home Labs, NAS devices (QNAP, Synology, Unraid, TrueNAS), Portainer, Proxmox, and Raspberry Pi**, with a responsive **PWA interface** that feels native on phones, tablets, and desktops.

![Samsung TV Manager — Desktop Media Hub & Visual Remote](docs/screenshots/media-hub-desktop.png)

---

## Features

- **Multi-TV LAN Discovery:** Automatic Samsung TV detection on your private home subnet using **SSDP/UPnP multicast** + bounded `/24` HTTP `:8001` probing, plus manual IP entry.
- **Official On-Screen Pairing:** Connects via Samsung's native WebSocket API (`wss://<TV_IP>:8002`) with the standard TV *"Allow"* approval prompt and stores the pairing token privately in local SQLite.
- **Visual Media Hub with Real TV Icons:**
  - Automatically extracts and caches **official 250×250 PNG app icons directly from your Samsung TV** (`ed.apps.icon`), with crisp custom SVG brand fallbacks.
  - Real-time app status (**On Screen** / **Background** / **Closed**) via Samsung REST API `:8001`.
  - One-click **Open**, **Close**, **Favorites**, and **Clean Background Apps**.
- **Visual Remote Control (Desktop & Mobile PWA):**
  - Full tactile remote (Power with confirmation, HDMI/Source, Home, Back, Exit, D-Pad + OK, Volume, Mute, Channels, Media playback, and live remote text input when supported by the TV).
  - Optional **physical keyboard navigation** on desktop (Arrow keys, Enter, Escape, `+/-`, `m`, `h`).
  - **Wake-on-LAN (WoL)** support to wake compatible Samsung TVs from standby.
- **Safe WGT App Uninstallation (Optional SDB / Developer Mode):**
  - Official Samsung Tizen **SDB 4.2.36** (`linux/amd64`) is bundled in the Docker image.
  - Shows authoritative installed app inventory, 10-character WGT Package IDs, irreversible-action preview modal, mandatory confirmation, and automatic post-uninstall verification against `applist` (strictly blocking system packages like `org.tizen.*`).
- **Smart Home LAN Security:**
  - Optional **PIN access lock** (`APP_PIN`) with signed `HttpOnly` + `SameSite=Strict` cookies and brute-force rate limiting.
  - Private IPv4-only network guards, no `shell=True` subprocess execution, and zero secrets committed to Git.

---

## Screenshots

### Mobile Responsive PWA (Media Hub & Full-Screen Remote)

| Mobile Media Hub | Mobile Visual Remote |
| :---: | :---: |
| ![Mobile Media Hub](docs/screenshots/mobile-hub.png) | ![Mobile Visual Remote](docs/screenshots/mobile-remote.png) |

### Diagnostics, Capabilities & App Inventory

![Diagnostics & App Inventory](docs/screenshots/diagnostics-desktop.png)

---

## Quick Start with Docker (Smart Home / NAS)

### 1. Clone and configure

```bash
git clone https://github.com/jzaldumbide/samsung-tv-manager.git
cd samsung-tv-manager
cp .env.example .env
```

Edit `.env` for your home network:

```env
HOST=0.0.0.0
PORT=8765
LAN_SUBNET=192.168.1.0/24
CLIENT_NAME=SamsungTVManager
# Default example PIN for LAN access (strongly recommended to change it to your own PIN):
APP_PIN=2026
SESSION_SECRET=replace-with-openssl-rand-hex-32
```

### 2. Run with Docker Compose

```bash
docker compose up -d --build
```

Open **`http://<YOUR_SERVER_IP>:8765`** from your phone, tablet, or computer.
On iOS/Android, tap **Add to Home Screen** to use it as a full-screen Smart Home remote app.

### Alternative: Single `docker run` command (QNAP / Synology / Portainer)

```bash
docker build -t samsung-tv-manager:latest .
docker run -d \
  --name samsung-tv-manager \
  --restart unless-stopped \
  --network host \
  --env-file .env \
  -v $(pwd)/data:/app/data \
  samsung-tv-manager:latest
```

> **Why `network_mode: host`?**
> SSDP multicast discovery (`239.255.255.250:1900`) and Wake-on-LAN UDP broadcasts require direct access to the host LAN interface. If port `8765` is already used on your NAS, simply set `PORT=8865` (or any free port) in `.env`.

### Building for x86_64 NAS (QNAP / Synology / Unraid) from Apple Silicon Mac

```bash
docker buildx build --platform linux/amd64 -t samsung-tv-manager:latest --load .
docker save samsung-tv-manager:latest | gzip > samsung-tv-manager-amd64.tar.gz
```

Transfer `samsung-tv-manager-amd64.tar.gz` to your NAS, load it with `gunzip -c samsung-tv-manager-amd64.tar.gz | docker load`, and start the container.

---

## Optional: Enabling App Uninstallation (Samsung Developer Mode / SDB)

Opening apps, closing apps, live status, real TV icons, and the Visual Remote Control work on **any** Samsung Tizen TV **without Developer Mode**.

If you also want to **uninstall third-party WGT apps** directly from the web interface:

1. On your Samsung TV, open **Smart Hub > Apps**.
2. Press **`12345`** on your physical remote to open the **Developer Mode** dialog.
3. Turn **Developer Mode ON** and set **Host PC IP** to the LAN IP of your Docker host (e.g., your QNAP/NAS IP).
4. Reboot the TV (hold Power until it restarts).
5. Refresh Samsung TV Manager — eligible 10-character WGT packages will unlock the red **Uninstall** button with full preview and post-verification.

> Samsung Developer Mode only allows one `Host PC IP` per TV. Core system components (`org.tizen.*`, `org.volt.*`, `com.samsung.*`, and background services) are automatically protected and cannot be uninstalled from the UI.

---

## FAQ — TV Modes & Requirements

### Does the TV need to be in TV mode or on the Smart Hub?
**No.** The TV only needs to be powered on and connected to the same local network (Wi-Fi or Ethernet):
- **Inside any Samsung app (YouTube, Plex, Netflix, Disney+, etc.):** all controls, live status, app switching, and closing work normally.
- **On an HDMI input (Fire TV Stick, Apple TV, game console, set-top box):** Volume, Mute, Source/HDMI, Settings, Home, and Power work directly. Clicking **Open** on a Samsung app automatically switches the TV from HDMI to that Tizen app. Arrow/OK keys control external HDMI devices only if **Anynet+ (HDMI-CEC)** is enabled on both devices.
- **In Standby (powered off):** Samsung network APIs sleep; use **Wake-on-LAN (WoL)** (if supported by your TV model) or the physical remote to turn it on first.

### Does the TV need Developer Mode enabled?
**No.** Most features work out of the box on any Samsung Tizen Smart TV after approving the one-time on-screen pairing prompt:

| Capability | Standard Mode (No Developer Mode) | Developer Mode (`12345` + SDB) |
|---|---|---|
| Multi-TV LAN discovery (SSDP + `:8001`) | Yes | Yes |
| Visual Remote Control & live text input | Yes | Yes |
| Open / Close apps & live status (`running`/`visible`) | Yes | Yes |
| Real 250×250 TV app icons & Favorites | Yes | Yes |
| Wake-on-LAN (WoL) | Yes | Yes |
| Uninstall third-party WGT apps (`sdb uninstall`) | No | **Yes** |
| Authoritative SDB package inventory (`applist`) | No | **Yes** |

---

## Architecture & Security

| Layer | Technology | Responsibility |
|---|---|---|
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS v4 | Responsive PWA UI, native `<dialog>` confirmations, `color-scheme` dark/light mode |
| **Backend** | Python 3.12, FastAPI, `httpx`, `websockets`, SQLite | Multi-TV discovery, REST `:8001`, WebSocket `:8002`, TV icon cache, optional SDB `:26101` |
| **Container** | Multi-stage Docker (`node:22-alpine` → `python:3.12-slim`) | Non-root `appuser`, persistent `/app/data`, built-in `HEALTHCHECK`, official SDB `4.2.36` (`amd64`) |

- **Never expose this app to the public Internet** — keep it strictly inside your home LAN / VPN.
- Always configure `APP_PIN` + `SESSION_SECRET` when binding to `0.0.0.0`.
- Pairing tokens and Wake-on-LAN MAC addresses remain strictly in the local SQLite database and are never returned by API endpoints or inventory exports.

---

## Local Development & Automated Tests

```bash
# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest -v
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload

# Frontend (in another terminal)
cd frontend
npm install
npm run dev
```

---

## License

Released under the [MIT License](LICENSE).
