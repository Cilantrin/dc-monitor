# DC Monitor — Datacenter Infrastructure Observability

DC Monitor is a containerized, full-stack observability platform designed to ingest, process, and visualize real-time server telemetry. It implements a decoupled, event-driven architecture to ensure high throughput and low-latency data ingestion.

## System Architecture

The platform is orchestrated via Docker Compose, utilizing five specialized services:

*   **Core API (FastAPI)**: High-performance backend handling data ingestion, business logic for automated alerting, and aggregated summary generation.
*   **Persistent Storage (PostgreSQL 16)**: Reliable storage for server inventory, historical metrics, and alert audit trails.
*   **Caching Layer (Redis 7)**: Distributed cache used to offload expensive aggregation queries and reduce database pressure.
*   **Telemetry Simulator (Python)**: A realistic data generator that simulates heterogeneous server profiles with varied volatility and baseline load.
*   **Web Dashboard (Vanilla JS + Nginx)**: A lightweight, real-time visualization interface providing critical infrastructure insights.

## Data Flow & Pipeline

1.  **Ingestion**: The simulator or external agents POST metric snapshots to the API. 
2.  **Decoupling**: To minimize ingestion latency, the API persists the raw metric and immediately hands off the alerting logic to a **Background Task**.
3.  **Analysis**: The alerting engine evaluates metrics against configured thresholds, deduplicates events, and manages the alert lifecycle (Auto-Resolution).
4.  **Notification**: Critical events are pushed asynchronously to external sinks (e.g., Telegram Bot API).
5.  **Consumption**: The dashboard polls the API, which serves cached aggregated stats from Redis to ensure sub-second response times regardless of database size.

## Scaling Strategy

*   **Non-Blocking I/O**: Leveraging FastAPI's asynchronous capabilities and Python's `BackgroundTasks` ensures that the data ingestion pipeline is never blocked by expensive side effects like external API calls (Telegram) or complex SQL analysis.
*   **Read-Through Caching**: The `/summary` endpoint implements a 60-second TTL cache in Redis. This is critical for high-concurrency environments where multiple operators are monitoring the same cluster.
*   **Database Reliability**: Uses `psycopg2` (production-grade drivers) and SQLAlchemy's connection pooling to manage database resources efficiently under load.

## Quick Start

1.  **Configure Environment**:
    ```bash
    cp .env.example .env
    # Edit .env with your credentials
    ```
2.  **Deploy Stack**:
    ```bash
    docker-compose up --build
    ```
3.  **Access Dashboard**: Open `http://localhost:8080` in your browser.
4.  **API Documentation**: Explore the OpenAPI spec at `http://localhost:8000/docs`.

## Security

*   **Header-Based Authentication**: All ingestion and management endpoints require a valid `X-API-Key`.
*   **Fail-Fast Security**: The application implements module-level checks to ensure it cannot start without a valid security configuration, preventing accidental exposure in misconfigured environments.
