from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, Optional

from fastapi import FastAPI, HTTPException

from .agents.orchestrator import SchedulerOrchestrator
from .core.config import settings
from .core.database import init_db
from .integrations.calendar_manager import CalendarManager, InMemoryCalendarProvider
from .models.user_profile import (
    ConnectCalendarRequest,
    FeedbackRequest,
    UserInteraction,
    UserProfile,
)
from .services.recommendation_engine import RecommendationEngine
from .services.user_profile_service import UserProfileService
from .services.user_profile_pg_service import PostgresUserProfileService


app = FastAPI(title=settings.app_name, version="0.1.0")


# Initialize services (Phase 1: simple singletons)
profile_service = UserProfileService()  # default to in-memory; switch on startup if DB ready
calendar_manager = CalendarManager()
calendar_manager.add_provider("local", InMemoryCalendarProvider())
reco_engine = RecommendationEngine(profile_service, calendar_manager)
orchestrator = SchedulerOrchestrator()


@app.on_event("startup")
async def _startup() -> None:
    # Attempt DB connection check on startup and create tables if configured
    db_status = await init_db()
    if db_status.get("connected"):
        # In development, auto-create tables for convenience; use Alembic elsewhere
        if settings.environment == "development" or settings.debug:
            from .core.database import create_all

            await create_all()
        # Switch to Postgres-backed service when DB is available
        global profile_service
        profile_service = PostgresUserProfileService()


@app.get("/")
async def root() -> Dict[str, Any]:
    return {"name": settings.app_name, "env": settings.environment}


@app.post("/users/profile")
async def create_user_profile(profile_data: UserProfile) -> Dict[str, Any]:
    profile = await profile_service.upsert_profile(profile_data)
    return {"status": "ok", "profile": profile}


@app.get("/users/{user_id}/recommendations")
async def get_daily_recommendations(user_id: str, date: Optional[str] = None) -> Dict[str, Any]:
    try:
        target = datetime.fromisoformat(date) if date else datetime.now()
    except Exception as e:  # pragma: no cover - input parsing
        raise HTTPException(status_code=400, detail=f"Invalid date: {e}")
    recs = await reco_engine.generate_daily_recommendations(user_id, target)
    return {"user_id": user_id, "date": target.date().isoformat(), "recommendations": recs}


@app.post("/users/{user_id}/calendars/connect")
async def connect_calendar(user_id: str, payload: ConnectCalendarRequest) -> Dict[str, Any]:
    # Phase 1: record connection by ensuring a provider exists
    if payload.calendar_type not in ("google", "outlook", "apple", "local"):
        raise HTTPException(status_code=400, detail="Unsupported calendar_type")
    # In a real flow: perform OAuth and persist tokens. Here we just acknowledge.
    if payload.calendar_type == "local" and "local" not in calendar_manager.providers:
        calendar_manager.add_provider("local", InMemoryCalendarProvider())
    return {"status": "connected", "provider": payload.calendar_type, "user_id": user_id}


@app.get("/users/{user_id}/schedule")
async def get_schedule(user_id: str, days_ahead: int = 7) -> Dict[str, Any]:
    events = await calendar_manager.get_unified_schedule(user_id, days_ahead)
    # Serialize datetimes
    for e in events:
        if isinstance(e.get("start"), datetime):
            e["start"] = e["start"].isoformat()
        if isinstance(e.get("end"), datetime):
            e["end"] = e["end"].isoformat()
    return {"user_id": user_id, "events": events}


@app.post("/users/{user_id}/feedback")
async def provide_feedback(user_id: str, feedback_data: FeedbackRequest) -> Dict[str, Any]:
    await profile_service.apply_feedback(user_id, feedback_data.feedback)
    return {"status": "ok"}


@app.get("/users/{user_id}/plan")
async def plan_day(user_id: str, date: Optional[str] = None) -> Dict[str, Any]:
    target = datetime.fromisoformat(date) if date else datetime.now()
    result = orchestrator.plan_day(user_id, target.date().isoformat())
    return result


@app.get("/health/db")
async def health_db() -> Dict[str, Any]:
    return await init_db()
