# Samsung TV Manager — Hub Docker para Smart Homes y Control Remoto Visual

[English](README.md) | **Español**

[![Licencia: MIT](https://img.shields.io/badge/Licencia-MIT-blue.svg)](LICENSE)
[![Listo para Docker](https://img.shields.io/badge/Docker-Listo%20para%20Smart%20Home-2496ED?logo=docker&logoColor=white)](Dockerfile)
[![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi&logoColor=white)](backend/app/main.py)
[![React + TypeScript](https://img.shields.io/badge/Frontend-React%20%2B%20Vite%20%2B%20Tailwind-61DAFB?logo=react&logoColor=black)](frontend/src/App.tsx)

Aplicación web **autoalojada en Docker y 100% local** para descubrir, vincular y controlar múltiples televisores **Samsung Smart TV (Tizen)** en tu Smart Home — **sin nube y sin cuenta de SmartThings**.

Pensada para **Home Labs, servidores NAS (QNAP, Synology, Unraid, TrueNAS), Portainer, Proxmox y Raspberry Pi**, con una interfaz **PWA responsive** diseñada para sentirse nativa en teléfonos, tablets y escritorio.

![Samsung TV Manager — Media Hub y Control Remoto Visual en Escritorio](docs/screenshots/media-hub-desktop.png)

---

## Características principales

- **Descubrimiento multi-TV en LAN:** detección automática de televisores Samsung en tu subred doméstica mediante **SSDP/UPnP multicast** + sondeo acotado `/24` en el puerto `:8001`, además de alta manual por IP.
- **Vinculación oficial en pantalla:** conexión vía WebSocket seguro de Samsung (`wss://<IP_TV>:8002`) con el aviso oficial *"Permitir"* en el televisor, guardando el token de forma privada en SQLite local.
- **Media Hub Visual con íconos reales del TV:**
  - Extrae y cachea automáticamente los **íconos PNG oficiales 250×250 directamente desde tu televisor Samsung** (`ed.apps.icon`), con logotipos SVG vectoriales como respaldo.
  - Estado en tiempo real por aplicación (**En pantalla** / **En 2.º plano** / **Cerrada**) vía API REST `:8001`.
  - **Abrir**, **Cerrar**, **Favoritas** y **Limpiar segundo plano** en un solo toque.
- **Control Remoto Visual (Móvil PWA y Escritorio):**
  - Control táctil completo (Apagar con confirmación, HDMI/Fuente, Home, Atrás, Salir, D-Pad + OK, Volumen, Silenciar, Canales, controles multimedia y envío rápido de texto si el TV soporta teclado sincronizado).
  - Modo opcional de **teclado físico** en escritorio (flechas, Enter, Escape, `+/-`, `m`, `h`).
  - **Wake-on-LAN (WoL)** para despertar televisores Samsung compatibles en standby.
- **Desinstalación segura de apps WGT (Opcional vía SDB / Developer Mode):**
  - La imagen Docker `linux/amd64` incluye el binario oficial **Samsung Tizen SDB 4.2.36**.
  - Muestra el inventario real instalado, Package IDs de 10 caracteres, modal de vista previa con advertencia de irreversibilidad, confirmación obligatoria y verificación posterior automática en `applist` (bloqueando siempre paquetes del sistema como `org.tizen.*`).
- **Seguridad para redes Smart Home:**
  - Bloqueo opcional por **PIN** (`APP_PIN`) con cookie firmada `HttpOnly` + `SameSite=Strict` y límite contra intentos fallidos.
  - Restricción estricta a subredes IPv4 privadas, ejecución de subprocesos sin `shell=True` y cero secretos en Git.

---

## Capturas de pantalla

### PWA Responsive para Móvil (Media Hub y Control Remoto a Pantalla Completa)

| Media Hub Móvil | Control Remoto Visual Móvil |
| :---: | :---: |
| ![Media Hub Móvil](docs/screenshots/mobile-hub.png) | ![Control Remoto Móvil](docs/screenshots/mobile-remote.png) |

### Diagnóstico, Capacidades e Inventario de Aplicaciones

![Diagnóstico e Inventario de Aplicaciones](docs/screenshots/diagnostics-desktop.png)

---

## Inicio rápido con Docker (Smart Home / NAS)

### 1. Clonar y configurar

```bash
git clone https://github.com/jzaldumbide/samsung-tv-manager.git
cd samsung-tv-manager
cp .env.example .env
```

Edita `.env` para tu red doméstica:

```env
HOST=0.0.0.0
PORT=8765
LAN_SUBNET=192.168.1.0/24
CLIENT_NAME=SamsungTVManager
# PIN por defecto de ejemplo para acceso en LAN (se recomienda cambiarlo por uno propio):
APP_PIN=2026
SESSION_SECRET=reemplaza-con-openssl-rand-hex-32
```

### 2. Levantar con Docker Compose

```bash
docker compose up -d --build
```

Abre **`http://<IP_DE_TU_SERVIDOR>:8765`** desde tu celular, tablet o computador.
En iOS/Android, toca **Añadir a pantalla de inicio** para usarlo como control remoto a pantalla completa.

### Alternativa: comando directo `docker run` (QNAP / Synology / Portainer)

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

> **¿Por qué `network_mode: host`?**
> El descubrimiento multicast SSDP (`239.255.255.250:1900`) y los paquetes mágicos Wake-on-LAN necesitan acceso directo a la interfaz de red local. Si el puerto `8765` ya está ocupado en tu NAS, cambia `PORT=8865` (o cualquier puerto libre) en `.env`.

### Compilar para NAS x86_64 (QNAP / Synology / Unraid) desde Mac Apple Silicon

```bash
docker buildx build --platform linux/amd64 -t samsung-tv-manager:latest --load .
docker save samsung-tv-manager:latest | gzip > samsung-tv-manager-amd64.tar.gz
```

Transfiere `samsung-tv-manager-amd64.tar.gz` a tu NAS, cárgalo con `gunzip -c samsung-tv-manager-amd64.tar.gz | docker load` e inicia el contenedor.

---

## Opcional: Habilitar desinstalación de aplicaciones (Developer Mode / SDB)

Abrir apps, cerrar apps, ver estado en vivo, íconos reales del TV y el Control Remoto Visual funcionan en **cualquier** televisor Samsung Tizen **sin Developer Mode**.

Si además deseas **desinstalar paquetes WGT de terceros** desde la interfaz web:

1. En tu televisor Samsung, abre **Smart Hub > Apps**.
2. Teclea **`12345`** con el control físico para abrir el menú **Developer Mode**.
3. Activa **Developer Mode** y configura **Host PC IP** con la IP local de tu servidor Docker (por ejemplo, la IP de tu QNAP/NAS).
4. Reinicia el televisor (mantén pulsado Power hasta que reinicie).
5. Recarga Samsung TV Manager: los paquetes WGT elegibles de 10 caracteres habilitarán el botón rojo **Desinstalar** con vista previa y verificación posterior.

> Developer Mode de Samsung solo permite una única `Host PC IP` por televisor. Los componentes del sistema (`org.tizen.*`, `org.volt.*`, `com.samsung.*` y servicios internos) están protegidos automáticamente y no se pueden desinstalar desde la UI.

---

## Preguntas frecuentes — Modos del TV y requisitos

### ¿El televisor debe estar en modo TV o en el Smart Hub?
**No.** Solo necesita estar encendido y conectado a la misma red local (Wi-Fi o Ethernet):
- **Dentro de cualquier app de Samsung (YouTube, Plex, Netflix, Disney+, etc.):** funcionan normalmente el control remoto, el estado en vivo, cambiar de app y cerrar la app actual.
- **En una entrada HDMI (Fire TV Stick, Apple TV, consola, decodificador):** Volumen, Mute, Fuente/HDMI, Ajustes, Home y Apagar funcionan siempre. Al pulsar **Abrir** en una app de Samsung, el televisor salta automáticamente desde el HDMI hacia esa app. Las flechas y OK controlarán el dispositivo HDMI solo si **Anynet+ (HDMI-CEC)** está activado en ambos equipos.
- **En Standby (apagado):** las APIs de red se suspenden; usa el botón **Wake-on-LAN (WoL)** (si tu modelo lo soporta) o el control físico para encenderlo primero.

### ¿El televisor necesita Developer Mode activado?
**No.** La mayoría de las funciones trabajan de inmediato en cualquier Samsung Tizen tras aceptar una sola vez el aviso *"Permitir"* en pantalla:

| Funcionalidad | Modo Estándar (Sin Developer Mode) | Developer Mode (`12345` + SDB) |
|---|---|---|
| Descubrimiento multi-TV en LAN (SSDP + `:8001`) | Sí | Sí |
| Control Remoto Visual y envío de texto | Sí | Sí |
| Abrir / Cerrar apps y estado en vivo (`running`/`visible`) | Sí | Sí |
| Íconos reales 250×250 del TV y Favoritas | Sí | Sí |
| Wake-on-LAN (WoL) | Sí | Sí |
| Desinstalar apps WGT de terceros (`sdb uninstall`) | No | **Sí** |
| Inventario exacto de paquetes SDB (`applist`) | No | **Sí** |

---

## Arquitectura y seguridad

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| **Frontend** | React 18, Vite, TypeScript, Tailwind CSS v4 | Interfaz PWA responsive, modales nativos `<dialog>`, tema claro/oscuro por `color-scheme` |
| **Backend** | Python 3.12, FastAPI, `httpx`, `websockets`, SQLite | Descubrimiento multi-TV, REST `:8001`, WebSocket `:8002`, caché de íconos, SDB opcional `:26101` |
| **Contenedor** | Docker multi-stage (`node:22-alpine` → `python:3.12-slim`) | Usuario no-root `appuser`, volumen `/app/data`, `HEALTHCHECK` integrado, SDB oficial `4.2.36` (`amd64`) |

- **No expongas esta aplicación directamente a Internet**: mantenla dentro de tu LAN doméstica o VPN privada.
- Configura siempre `APP_PIN` + `SESSION_SECRET` al desplegar en `0.0.0.0`.
- Los tokens de vinculación y direcciones MAC de Wake-on-LAN permanecen únicamente en la base SQLite local y nunca se exponen en la API ni en exportaciones.

---

## Desarrollo local y pruebas automatizadas

```bash
# Backend
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
PYTHONPATH=. pytest -v
uvicorn app.main:app --host 127.0.0.1 --port 8765 --reload

# Frontend (en otra terminal)
cd frontend
npm install
npm run dev
```

---

## Licencia

Distribuido bajo la [Licencia MIT](LICENSE).
