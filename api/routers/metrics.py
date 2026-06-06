import json
import logging
import os
from datetime import datetime, timedelta
from typing import List

import redis
import telegram
from database import SessionLocal, get_db
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from models import Alert, AlertSeverity, AlertStatus, Metric, Server
from schemas import MetricCreate, MetricOut, MetricSummary
from sqlalchemy import func
from sqlalchemy.orm import Session

logger = logging.getLogger("api.metrics")
cache = redis.from_url(os.environ.get("REDIS_URL", "redis://redis:6379/0"))

router = APIRouter(prefix="/servers/{server_id}/metrics", tags=["Metrics"])

# Thresholds based on industry standards
THRESHOLDS = {
    "cpu_usage": {"warning": 80.0, "critical": 95.0},
    "memory_usage": {"warning": 85.0, "critical": 95.0},
    "disk_usage": {"warning": 75.0, "critical": 90.0},
    "temperature": {"warning": 75.0, "critical": 90.0},
}


def _auto_generate_alerts(server_id: int, metric_id: int):
    """
    Background task to analyze metrics and generate/resolve alerts.
    Uses a fresh database session for thread-safety.
    """
    with SessionLocal() as db:
        server = db.query(Server).filter(Server.id == server_id).first()
        metric = db.query(Metric).filter(Metric.id == metric_id).first()

        if not server or not metric:
            return

        checks = {
            "cpu_usage": metric.cpu_usage,
            "memory_usage": metric.memory_usage,
            "disk_usage": metric.disk_usage,
            "temperature": metric.temperature,
        }

        for metric_name, value in checks.items():
            limits = THRESHOLDS[metric_name]
            severity = None
            threshold = None

            if value >= limits["critical"]:
                severity = AlertSeverity.critical
                threshold = limits["critical"]
            elif value >= limits["warning"]:
                severity = AlertSeverity.warning
                threshold = limits["warning"]

            if severity:
                existing = (
                    db.query(Alert)
                    .filter(
                        Alert.server_id == server.id,
                        Alert.metric == metric_name,
                        Alert.status == AlertStatus.open,
                    )
                    .first()
                )
                if not existing:
                    alert = Alert(
                        server_id=server.id,
                        severity=severity,
                        metric=metric_name,
                        message=(
                            f"{server.hostname}: "
                            f"{metric_name.replace('_', ' ').title()} "
                            f"is {value:.1f} (threshold: {threshold})"
                        ),
                        value=value,
                        threshold=threshold,
                    )
                    db.add(alert)
                    db.commit()

                    if severity == AlertSeverity.critical:
                        telegram.send_alert(
                            severity=severity.value,
                            hostname=server.hostname,
                            metric=metric_name,
                            value=value,
                            threshold=threshold,
                        )
            else:
                open_alert = (
                    db.query(Alert)
                    .filter(
                        Alert.server_id == server.id,
                        Alert.metric == metric_name,
                        Alert.status == AlertStatus.open,
                    )
                    .first()
                )

                if open_alert:
                    open_alert.status = AlertStatus.resolved
                    open_alert.resolved_at = datetime.utcnow()
                    db.commit()

                    logger.info(
                        f"[auto-resolve] {server.hostname}: {metric_name} "
                        f"back to normal ({value:.1f}). "
                        f"Alert #{open_alert.id} resolved."
                    )


@router.post(
    "/",
    response_model=MetricOut,
    status_code=201,
    summary="Record a new metric snapshot",
)
def record_metric(
    server_id: int,
    payload: MetricCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found.")

    metric = Metric(server_id=server_id, **payload.model_dump())
    db.add(metric)
    db.commit()
    db.refresh(metric)

    background_tasks.add_task(_auto_generate_alerts, server.id, metric.id)
    return metric


@router.get("/", response_model=List[MetricOut], summary="List metrics for a server")
def list_metrics(
    server_id: int,
    hours: int = Query(default=1, ge=1, le=168),
    limit: int = Query(default=100, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found.")

    since = datetime.utcnow() - timedelta(hours=hours)

    metrics = (
        db.query(Metric)
        .filter(Metric.server_id == server_id, Metric.recorded_at >= since)
        .order_by(Metric.recorded_at.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return metrics


@router.get("/latest", response_model=MetricOut, summary="Get latest metric snapshot")
def latest_metric(server_id: int, db: Session = Depends(get_db)):
    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found.")

    metric = (
        db.query(Metric)
        .filter(Metric.server_id == server_id)
        .order_by(Metric.recorded_at.desc())
        .first()
    )
    if not metric:
        raise HTTPException(status_code=404, detail="No metrics recorded yet.")
    return metric


@router.get("/summary", response_model=MetricSummary, summary="Aggregated stats")
def metric_summary(
    server_id: int,
    hours: int = Query(default=24, ge=1, le=168),
    db: Session = Depends(get_db),
):
    cache_key = f"summary:{server_id}:{hours}"
    try:
        cached = cache.get(cache_key)
        if cached:
            return MetricSummary(**json.loads(cached))
    except Exception:
        pass

    server = db.query(Server).filter(Server.id == server_id).first()
    if not server:
        raise HTTPException(status_code=404, detail="Server not found.")

    since = datetime.utcnow() - timedelta(hours=hours)

    result = (
        db.query(
            func.avg(Metric.cpu_usage).label("avg_cpu"),
            func.avg(Metric.memory_usage).label("avg_memory"),
            func.avg(Metric.disk_usage).label("avg_disk"),
            func.avg(Metric.temperature).label("avg_temperature"),
            func.max(Metric.cpu_usage).label("max_cpu"),
            func.max(Metric.temperature).label("max_temperature"),
            func.count(Metric.id).label("sample_count"),
        )
        .filter(Metric.server_id == server_id, Metric.recorded_at >= since)
        .first()
    )

    if not result or result.sample_count == 0:
        raise HTTPException(
            status_code=404, detail="No metrics in the requested window."
        )

    summary = MetricSummary(
        server_id=server_id,
        hostname=server.hostname,
        avg_cpu=round(result.avg_cpu, 2),
        avg_memory=round(result.avg_memory, 2),
        avg_disk=round(result.avg_disk, 2),
        avg_temperature=round(result.avg_temperature, 2),
        max_cpu=round(result.max_cpu, 2),
        max_temperature=round(result.max_temperature, 2),
        sample_count=result.sample_count,
    )

    try:
        cache.setex(cache_key, 60, json.dumps(summary.model_dump()))
    except Exception:
        pass

    return summary
