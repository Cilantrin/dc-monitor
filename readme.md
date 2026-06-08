# DC Monitor — Datacenter Infrastructure Observability

DC Monitor is a containerized, full-stack observability platform designed to ingest, process, and visualize real-time server telemetry. It implements a decoupled, event-driven architecture to ensure high throughput and low-latency data ingestion.

## System Architecture

The platform is orchestrated via Docker Compose, utilizing five specialized services:

*   **Core API (FastAPI)**: High-performance backend handling data ingestion, business logic for automated alerting, and aggregated summary generation.
*   **Persistent Storage (PostgreSQL 16)**: Reliable storage for server inventory, historical metrics, and alert audit trails.
*   **Caching Layer (Redis 7)**: Distributed cache used to offload expensive aggregation queries and reduce database pressure.
*   **Telemetry Simulator (Python)**: A realistic data generator that simulates heterogeneous server profiles with varied volatility and baseline load.
*   **Web Dashboard (Vanilla JS + Nginx)**: A lightweight, real-time visualization interface providing critical infrastructure insights.

## Project Structure

```text
.
├── api/                # FastAPI Backend
│   ├── routers/        # API Endpoints (Servers, Metrics, Alerts, Compare)
│   ├── main.py         # Application Entrypoint & Database Seeding
│   ├── models.py       # SQLAlchemy ORM Models
│   └── schemas.py      # Pydantic Validation Schemas
├── dashboard/          # Frontend Web Interface (HTML/CSS/JS)
├── simulator/          # Telemetry Data Generator (Python)
├── docker-compose.yml  # Multi-container Orchestration
└── .github/workflows/  # CI/CD Pipelines
```

## Data Flow & Pipeline

1.  **Ingestion**: The simulator or external agents POST metric snapshots to the API. 
2.  **Decoupling**: To minimize ingestion latency, the API persists the raw metric and immediately hands off the alerting logic to a **Background Task**.
3.  **Analysis**: The alerting engine evaluates metrics against configured thresholds, deduplicates events, and manages the alert lifecycle (Auto-Resolution).
4.  **Notification**: Critical events are pushed asynchronously to external sinks (e.g., Telegram Bot API).
5.  **Consumption**: The dashboard polls the API, which serves cached aggregated stats from Redis to ensure sub-second response times regardless of database size.

## Quick Start

### 1. Configure Environment
Create a `.env` file based on the provided example:
```bash
cp .env.example .env
```

| Variable | Description | Default |
| :--- | :--- | :--- |
| `DATABASE_URL` | SQLAlchemy connection string | `postgresql://...` |
| `API_KEY` | Secret key for `X-API-Key` header | `your-secure-key` |
| `TELEGRAM_TOKEN` | Bot token for notifications | Optional |
| `TELEGRAM_CHAT_ID` | Target chat ID for alerts | Optional |
| `INTERVAL_SECONDS` | Simulator data generation frequency | `10` |

### 2. Deploy Stack
```bash
docker-compose up --build
```
The API will automatically seed the database with sample servers (web, database, storage, etc.) on first start.

### 3. Access Services
*   **Dashboard**: [http://localhost:8080](http://localhost:8080)
*   **API Specs**: [http://localhost:8000/docs](http://localhost:8000/docs)
*   **Health Check**: [http://localhost:8000/health](http://localhost:8000/health)

## API Overview

| Router | Functionality |
| :--- | :--- |
| `/servers` | Manage infrastructure inventory and server metadata. |
| `/metrics` | Ingest and retrieve telemetry (CPU, RAM, Disk, Temperature). |
| `/alerts` | Query active/historical alerts and update resolution status. |
| `/compare` | Comparative analysis between server clusters or timeframes. |

## Scaling Strategy

*   **Non-Blocking I/O**: Leveraging FastAPI's asynchronous capabilities and Python's `BackgroundTasks` ensures that the data ingestion pipeline is never blocked by expensive side effects like external API calls (Telegram) or complex SQL analysis.
*   **Read-Through Caching**: Implementing TTL-based caching in Redis for expensive aggregation endpoints.
*   **Database Reliability**: Uses production-grade drivers (`psycopg2`) and SQLAlchemy's connection pooling to manage resources efficiently under load.

## Security

*   **Header-Based Authentication**: Sensitive endpoints require a valid `X-API-Key`.
*   **Environment Validation**: The application performs module-level checks to ensure it cannot start without a valid security configuration.

## License

This project is licensed under the MIT License - see the LICENSE file for details.
