"""
backend/routers/dashboard.py
-----------------------------
GET /api/dashboard/stats — aggregate statistics for the dashboard page.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends

from backend.dependencies import get_db
from backend.models import DashboardStats, SeverityBreakdown
from src.pothole_system.storage.database import PotholeDatabase

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard/stats", response_model=DashboardStats)
def dashboard_stats(db: PotholeDatabase = Depends(get_db)) -> DashboardStats:
    summary = db.count_summary()
    all_records = db.get_all_records()

    low = sum(1 for r in all_records if r.get("severity_category") == "LOW")
    medium = sum(1 for r in all_records if r.get("severity_category") == "MEDIUM")
    high = sum(1 for r in all_records if r.get("severity_category") == "HIGH")
    no_detections = sum(1 for r in all_records if not r.get("severity_category"))

    model_pred = sum(1 for r in all_records if r.get("source_type") == "model_prediction")
    ground_truth = sum(1 for r in all_records if r.get("source_type") == "ground_truth_annotation")

    return DashboardStats(
        total_records=summary.get("total", 0),
        geolocated_valid=summary.get("geolocated_valid", 0),
        missing_gps=summary.get("missing_gps", 0),
        invalid_gps=summary.get("invalid_gps", 0),
        severity_breakdown=SeverityBreakdown(
            LOW=low,
            MEDIUM=medium,
            HIGH=high,
            NO_DETECTIONS=no_detections,
        ),
        model_prediction_count=model_pred,
        ground_truth_count=ground_truth,
    )


@router.get("/dashboard/ward-leaderboard")
def get_ward_leaderboard(db: PotholeDatabase = Depends(get_db)) -> dict:
    with db._get_connection() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
        ward_expr = "COALESCE(NULLIF(TRIM(ward_name), ''), 'Unassigned')" if "ward_name" in cols else "'Unassigned'"
        rows = conn.execute(
            f"""
            SELECT
                {ward_expr} AS ward,
                COUNT(*) AS total,
                SUM(CASE WHEN COALESCE(maintenance_status, 'PENDING') = 'COMPLETED' THEN 1 ELSE 0 END) AS completed,
                SUM(CASE WHEN COALESCE(maintenance_status, 'PENDING') = 'PENDING' AND severity_category = 'HIGH' THEN 1 ELSE 0 END) AS high_pending
            FROM pothole_records
            GROUP BY {ward_expr}
            ORDER BY total DESC
            LIMIT 10;
            """
        ).fetchall()

    items = []
    for r in rows:
        total = r["total"] or 0
        completed = r["completed"] or 0
        high_pending = r["high_pending"] or 0
        # Health score: base 100, penalized by open rate and high-severity backlog
        open_ratio = (total - completed) / total if total > 0 else 0
        score = max(0, min(100, round(100 - (open_ratio * 60) - (high_pending * 8))))
        items.append({
            "ward": r["ward"],
            "total": total,
            "completed": completed,
            "high_pending": high_pending,
            "health_score": score,
        })
    items.sort(key=lambda x: x["health_score"], reverse=True)
    return {"wards": items}


@router.get("/dashboard/forecast")
def get_deterioration_forecast(db: PotholeDatabase = Depends(get_db)) -> dict:
    import datetime
    now = datetime.datetime.now(datetime.timezone.utc)
    recent_cutoff = (now - datetime.timedelta(days=7)).isoformat()

    with db._get_connection() as conn:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(pothole_records);").fetchall()}
        ward_expr = "COALESCE(NULLIF(TRIM(ward_name), ''), 'General Corridor')" if "ward_name" in cols else "'General Corridor'"
        rows = conn.execute(
            f"""
            SELECT
                {ward_expr} AS corridor,
                COUNT(*) AS total,
                SUM(CASE WHEN created_at >= ? THEN 1 ELSE 0 END) AS recent_7d,
                SUM(CASE WHEN severity_category = 'HIGH' THEN 1 ELSE 0 END) AS high_count
            FROM pothole_records
            GROUP BY {ward_expr}
            ORDER BY recent_7d DESC, high_count DESC
            LIMIT 6;
            """,
            (recent_cutoff,),
        ).fetchall()

    forecasts = []
    for r in rows:
        total = r["total"] or 0
        recent = r["recent_7d"] or 0
        high = r["high_count"] or 0
        growth_rate = round((recent / total) * 100, 1) if total > 0 else 0.0
        risk = "CRITICAL" if (high >= 3 or growth_rate >= 50) else ("ELEVATED" if (high >= 1 or recent >= 2) else "STABLE")
        action = "Preventive Resurfacing Recommended" if risk == "CRITICAL" else ("Targeted Patching" if risk == "ELEVATED" else "Routine Monitoring")
        forecasts.append({
            "corridor": r["corridor"],
            "total": total,
            "recent_7d": recent,
            "high_count": high,
            "growth_rate_pct": growth_rate,
            "risk_level": risk,
            "recommended_action": action,
        })
    return {"forecasts": forecasts}
