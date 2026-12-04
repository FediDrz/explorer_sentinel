# explorer_sentinel
**Explorer Sentinel — Autonomous Survival & Mission Intelligence Platform**

Developed during Nuit de l'Info 2026, Explorer Sentinel is a digital assistance platform designed to improve the safety, autonomy and decision-making of explorers operating in extreme environments.

The platform integrates three interconnected interfaces:
- **Explorer Sentinel:** A mobile-first PWA for survival assistance, mission planning and emergency alerts.
- **Star Command:** A real-time remote monitoring and emergency management dashboard.
- **Simulation Lab:** An interactive virtual IoT environment powered by Node-RED, simulating environmental conditions, physiological measurements and emergency scenarios.

The system combines real-time telemetry, MQTT communication, an intelligent rule-based risk engine and offline capabilities, without requiring physical IoT devices.

**Tech Stack:** React, FastAPI, Python, PostgreSQL, Node-RED, Mosquitto MQTT, WebSockets, Nginx and Docker Compose.

*Monitor. Predict. Protect.*
# Explorer Sentinel
Nuit de l'Info — functional software prototype, simulated expedition data only.

## Windows quick start
1. Install Docker Desktop for Windows and enable its WSL 2 backend. Start Docker Desktop and wait until the engine is running. Internet access is needed for the first image/package download.
2. Extract this ZIP into a normal local directory. Open PowerShell in the extracted `explorer-sentinel` directory.
3. Run `docker compose up --build -d`. Inspect with `docker compose ps` and `docker compose logs -f api simulator`.
4. Open http://localhost:5173/explorer , http://localhost:5173/command and http://localhost:5173/simulator in separate browser windows. Use F12 then Ctrl+Shift+M in the explorer window for mobile device mode. Windows snap shortcuts can place windows side by side.
5. Node-RED editor: http://localhost:1880 . API docs: http://localhost:8000/docs . No Expo, emulator, separate Node.js or Python install required when using Docker.

## Demo
- Wait until live data appears; open Simulation Lab and select Extreme heatwave. Over roughly 16 seconds the generated conditions deteriorate; the API creates incidents and pushes state to both interfaces.
- Acknowledge an incident at headquarters; try manual SOS and checklist changes on explorer.
- Select Water shortage, Explorer unresponsive, Equipment failure, Dangerous animal or Multiple failures.
- Select Communication blackout to simulate loss of field telemetry; headquarters retains last known readings. Return to Normal expedition to restore.
- Separately use Explorer's Test local offline mode button, create SOS and checklist changes, then restore link. Pending actions are queued and retried. To test actual offline caching, first load the production page online and wait for service worker installation, then use DevTools Network Offline. Reload, then restore connectivity. Actual browser storage behavior varies.

## Architecture
React/Vite SPA → Nginx → FastAPI REST and WebSocket → PostgreSQL. Node-RED receives scenario commands via MQTT and generates telemetry every two seconds via Mosquitto. API validates telemetry, calculates deterministic risks, stores history and pushes snapshots every second. Frontend uses localStorage for cached snapshot and outbox; a service worker caches app assets. Local risk logic uses last known measurements, never claims they are fresh. Map is an illustrative route schematic, not real navigation. No physical hardware or paid API needed.

## Scope and safety
Local demo only: no authentication or internet-facing deployment hardening. Broker anonymous access is limited to internal Compose network, and exposed ports bind to localhost. No real medical diagnosis, rescue dispatch, satellite communication, robot control, continuous background monitoring, or real weather data. No guaranteed offline alert delivery. JWT/RBAC, IndexedDB, actual geospatial map, true background sensing, predictive AI and full automatic responsiveness escalation are future work. Risk rules are illustrative. Incident resolution while triggering conditions persist can create another incident. Demo account/DB credentials are not production secrets.

## Troubleshooting
- Docker not running: start Docker Desktop; `docker version` should show client and server.
- Ports in use: change host-side ports in compose.yaml, keeping container-side ports unchanged.
- No telemetry: `docker compose logs --tail=100 api simulator mqtt`; confirm API health http://localhost:8000/api/health reports MQTT true.
- Stop: `docker compose down` (retains DB). Reset all data: `docker compose down -v` (deletes DB). Rebuild: `docker compose up --build -d`.
- For phone testing, localhost on the phone is the phone itself. The demo binds to PC localhost intentionally; exposing to LAN and configuring trusted HTTPS require additional setup and security review.

## Validation
Run risk tests locally with Python: `cd backend; python -m unittest test_risk`. The archive includes source, not prebuilt images. Docker integration must be verified on a machine with Docker Engine and registry access.
