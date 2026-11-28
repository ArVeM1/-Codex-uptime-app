"""Application services for monitor configurations."""

from datetime import UTC, datetime

from sqlalchemy import Select, delete, select
from sqlalchemy.orm import Session

from uptime.domain.monitors.entities import IntervalUnit, Monitor
from uptime.infrastructure.models import CheckMinute, MonitorModel, User


class UnknownUserError(ValueError):
    """Raised when an access token refers to a deleted user."""


class MonitorNotFoundError(ValueError):
    """Raised when a monitor is not owned by the current user."""


class MonitorService:
    """Coordinate monitor use cases without exposing persistence to API routes."""

    def __init__(self, session: Session) -> None:
        self.session = session

    def list_for_user(self, user_id: str, limit: int, offset: int) -> list[MonitorModel]:
        """Return one user's monitors in stable creation order."""
        query: Select[tuple[MonitorModel]] = (
            select(MonitorModel)
            .where(MonitorModel.user_id == user_id)
            .order_by(MonitorModel.created_at, MonitorModel.id)
            .limit(limit)
            .offset(offset)
        )
        return list(self.session.scalars(query).all())

    def create(self, user_id: str, url: str, interval_value: int, interval_unit: IntervalUnit) -> MonitorModel:
        """Validate ownership and persist a monitor configuration."""
        if self.session.get(User, user_id) is None:
            raise UnknownUserError
        monitor = Monitor(url=url, interval_value=interval_value, interval_unit=interval_unit)
        model = MonitorModel(
            user_id=user_id,
            url=monitor.url,
            interval_value=monitor.interval_value,
            interval_unit=monitor.interval_unit,
        )
        self.session.add(model)
        self.session.commit()
        self.session.refresh(model)
        return model

    def _get_owned(self, user_id: str, monitor_id: str) -> MonitorModel:
        model = self.session.scalar(select(MonitorModel).where(MonitorModel.id == monitor_id, MonitorModel.user_id == user_id).with_for_update())
        if model is None:
            raise MonitorNotFoundError
        return model

    def update(self, user_id: str, monitor_id: str, url: str, interval_value: int, interval_unit: IntervalUnit) -> MonitorModel:
        """Replace an owned monitor's configuration."""
        model = self._get_owned(user_id, monitor_id)
        monitor = Monitor(url=url, interval_value=interval_value, interval_unit=interval_unit)
        if model.url != monitor.url:
            self.session.execute(delete(CheckMinute).where(CheckMinute.monitor_id == monitor_id))
        model.next_check = datetime.now(UTC)
        model.lease = None
        model.checked_at = None
        model.http_status = None
        model.check_error = None
        model.url = monitor.url
        model.interval_value = monitor.interval_value
        model.interval_unit = monitor.interval_unit
        self.session.commit()
        self.session.refresh(model)
        return model

    def delete(self, user_id: str, monitor_id: str) -> None:
        """Delete an owned monitor."""
        model = self._get_owned(user_id, monitor_id)
        self.session.execute(delete(CheckMinute).where(CheckMinute.monitor_id == monitor_id))
        self.session.delete(model)
        self.session.commit()
