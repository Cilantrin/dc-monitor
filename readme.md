# DC Monitor — Datacenter Health API

This is a containerized system that simulates, stores, and visualizes server metrics in real time.

## Architecture
Five containers running on an isolated Docker network:
* **API**: FastAPI endpoints for data management.
* **Database**: PostgreSQL 16 for persistent storage of metrics and alerts.
* **Cache**: Redis 7 to speed up heavy summary queries.
* **Simulator**: Python script generating continuous metric data.
* **Dashboard**: Nginx serving an interactive real-time UI.

## What's New
* **Hardware Specs**: The Server model now tracks `os`, `cpu_cores`, and `ram_gb` for better capacity planning.
* **Cluster Expanded**: Added `backup-01`, `monitor-01`, and `loadbalancer-01` with custom load profiles.
* **Smart Alerts**: The API prevents duplicate alerts and auto-resolves them when server metrics return to normal.
* **New Endpoints**:
  * `GET /servers/{id}/alerts`: Alert history per server with pagination.
  * `GET /metrics/compare`: Side-by-side metric comparison for multiple servers.
* **Redis Caching**: The `/summary` endpoint caches results for 60 seconds (TTL) to reduce database load.

## Config & Security
* **API Key**: All main endpoints are protected. You must include the `X-API-Key` header (default: `dc-monitor-secret-key`) or get a `401 Unauthorized`.
* **Telegram Alerts**: Provide `TELEGRAM_TOKEN` and `TELEGRAM_CHAT_ID` in your environment to receive critical alerts instantly.
* **Simulation Speed**: Modify `INTERVAL_SECONDS` in `docker-compose.yml` to adjust how often metrics are generated (e.g., 5s for high precision, 30s to save storage).

## Dashboard Upgrades
* **Theme & Layout**: Dark/Light mode and custom server ordering, both saved in `localStorage`.
* **Pro Visualizations**: Includes a stress Heatmap and a Radar Chart to instantly spot overloaded servers.
* **Live Alert Badge**: Persistent header counter for open critical alerts.

