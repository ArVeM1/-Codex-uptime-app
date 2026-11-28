"""Monitor configuration endpoints."""

from datetime import UTC, datetime
from typing import Literal

from sqlalchemy import func, select
from pydantic import BaseModel

from fastapi import APIRouter, HTTPException, Query, Response, status

from uptime.api.dependencies import CurrentUserId, SessionDep
from uptime.api.schemas import MonitorCreateRequest, MonitorResponse
from uptime.application.monitors import MonitorNotFoundError, MonitorService, UnknownUserError
from uptime.infrastructure.models import CheckMinute, MonitorModel

router = APIRouter(prefix="/api/v1/monitors", tags=["monitors"])


@router.get("", response_model=list[MonitorResponse])
@router.get("/", response_model=list[MonitorResponse], include_in_schema=False)
def list_monitors(
    user_id: CurrentUserId,
    session: SessionDep,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[MonitorModel]:
    """Return the authenticated user's paginated monitor list."""
    return MonitorService(session).list_for_user(user_id, limit, offset)


@router.post("", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED)
@router.post("/", response_model=MonitorResponse, status_code=status.HTTP_201_CREATED, include_in_schema=False)
def create_monitor(payload: MonitorCreateRequest, user_id: CurrentUserId, session: SessionDep) -> MonitorModel:
    """Create a monitor owned by the authenticated user."""
    try:
        return MonitorService(session).create(user_id, str(payload.url), payload.interval_value, payload.interval_unit)
    except UnknownUserError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Unknown user") from exc


@router.put("/{monitor_id}", response_model=MonitorResponse)
def update_monitor(monitor_id: str, payload: MonitorCreateRequest, user_id: CurrentUserId, session: SessionDep) -> MonitorModel:
    """Replace the configuration of an owned monitor."""
    try:
        return MonitorService(session).update(user_id, monitor_id, str(payload.url), payload.interval_value, payload.interval_unit)
    except MonitorNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found") from exc


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_monitor(monitor_id: str, user_id: CurrentUserId, session: SessionDep) -> Response:
    """Delete an owned monitor."""
    try:
        MonitorService(session).delete(user_id, monitor_id)
    except MonitorNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Monitor not found") from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


class Bucket(BaseModel):
    start: int
    total: int
    successful: int


class History(BaseModel):
    start: int
    end: int
    step: int
    series: dict[str, list[Bucket]]


@router.get("/history")
def history(
    user_id: CurrentUserId, session: SessionDep, period: Literal["hour", "day", "month"] = "hour",
    limit: int = Query(default=50, ge=1, le=100), offset: int = Query(default=0, ge=0),
) -> History:
    """Return sparse UTC buckets for the same page of owned monitors as the list endpoint."""
    step, duration = {"hour": (60, 3600), "day": (900, 86400), "month": (21600, 2592000)}[period]
    now = int(datetime.now(UTC).timestamp())
    end = now - now % step + step
    start = (now - duration) // step * step
    owned = select(MonitorModel.id).where(MonitorModel.user_id == user_id).order_by(
        MonitorModel.created_at, MonitorModel.id
    ).limit(limit).offset(offset)
    bucket = CheckMinute.minute - CheckMinute.minute % step
    query = select(CheckMinute.monitor_id, bucket, func.sum(CheckMinute.total), func.sum(CheckMinute.successful)).where(
        CheckMinute.monitor_id.in_(owned), CheckMinute.minute >= (now - duration) // 60 * 60,
        CheckMinute.minute >= now - 2592000, CheckMinute.minute <= now,
    ).group_by(CheckMinute.monitor_id, bucket).order_by(bucket)
    series: dict[str, list[Bucket]] = {}
    for monitor_id, timestamp, total, successful in session.execute(query):
        series.setdefault(monitor_id, []).append(Bucket(start=timestamp, total=total, successful=successful))
    return History(start=start, end=end, step=step, series=series)
