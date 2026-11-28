"""Run scheduled HTTP checks independently of the API process."""

import asyncio
import logging
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

from sqlalchemy import delete, select
from sqlalchemy.orm import Session, sessionmaker

from uptime.config import Settings
from uptime.domain.monitors.entities import Monitor
from uptime.infrastructure.database import create_session_factory
from uptime.infrastructure.models import CheckMinute, MonitorModel
from uptime.infrastructure.probe import check_url

CAPACITY = 16
RETENTION = timedelta(days=30)
logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class Job:
    monitor_id: str
    lease: str
    url: str
    started: datetime
    interval: int


def claim(factory: sessionmaker[Session], now: datetime, limit: int) -> list[Job]:
    """Reserve due checks without holding connections during HTTP requests."""
    jobs = []
    with factory.begin() as session:
        due = (
            select(MonitorModel)
            .where(MonitorModel.next_check <= now)
            .order_by(MonitorModel.next_check, MonitorModel.id)
            .limit(limit)
            .with_for_update(skip_locked=True)
        )
        for monitor in session.scalars(due):
            monitor.lease = str(uuid4())
            monitor.next_check = now + timedelta(seconds=30)
            interval = Monitor(
                monitor.url, monitor.interval_value, monitor.interval_unit
            ).interval_seconds
            jobs.append(Job(monitor.id, monitor.lease, monitor.url, now, interval))
    return jobs


def record(
    factory: sessionmaker[Session],
    job: Job,
    finished: datetime,
    status: int | None,
    error: str | None,
) -> None:
    """Commit the status and counters together if the reservation still belongs to this check."""
    with factory.begin() as session:
        monitor = session.scalar(
            select(MonitorModel)
            .where(MonitorModel.id == job.monitor_id, MonitorModel.lease == job.lease)
            .with_for_update()
        )
        if monitor is None:
            return
        monitor.lease = None
        elapsed = (finished - job.started).total_seconds()
        periods = max(1, int(elapsed // job.interval) + 1)
        monitor.next_check = job.started + timedelta(seconds=periods * job.interval)
        monitor.checked_at = finished
        monitor.http_status = status
        monitor.check_error = error
        minute = int(finished.timestamp()) // 60 * 60
        counters = session.get(CheckMinute, (monitor.id, minute))
        if counters is None:
            counters = CheckMinute(
                monitor_id=monitor.id, minute=minute, total=0, successful=0
            )
            session.add(counters)
        counters.total += 1
        counters.successful += int(status == 200)


def prune(factory: sessionmaker[Session], now: datetime) -> None:
    """Remove expired UTC minute buckets."""
    with factory.begin() as session:
        session.execute(
            delete(CheckMinute).where(
                CheckMinute.minute < int((now - RETENTION).timestamp())
            )
        )


async def run_job(factory: sessionmaker[Session], job: Job) -> None:
    """Check one destination and persist its result."""
    try:
        status, error = await check_url(job.url)
        await asyncio.to_thread(record, factory, job, datetime.now(UTC), status, error)
    except Exception:
        logger.exception("Unable to finish check for monitor %s", job.monitor_id)


async def run() -> None:
    """Poll the shared schedule and recover expired leases after interruptions."""
    factory = create_session_factory(Settings.from_environment().database_url)
    active = set()
    next_cleanup = 0.0
    while True:
        now = datetime.now(UTC)
        if time.monotonic() >= next_cleanup:
            await asyncio.to_thread(prune, factory, now)
            next_cleanup = time.monotonic() + 3600
        if len(active) < CAPACITY:
            for job in await asyncio.to_thread(
                claim, factory, now, CAPACITY - len(active)
            ):
                task = asyncio.create_task(run_job(factory, job))
                active.add(task)
                task.add_done_callback(active.discard)
        await asyncio.sleep(1)


if __name__ == "__main__":
    asyncio.run(run())
