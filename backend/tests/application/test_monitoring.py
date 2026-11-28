"""Integration coverage for scheduling, result ownership, and historical aggregation."""

import asyncio
import socket
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock

import pytest

from uptime.infrastructure import probe
from uptime.infrastructure.models import CheckMinute, MonitorModel
from uptime.worker import claim, prune, record


def test_history_across_edits_restarts_and_retention(client):
    factory = client.app.state.session_factory
    payload = {
        "url": "https://example.com",
        "interval_unit": "seconds",
        "interval_value": 1,
    }

    def headers(email):
        result = client.post(
            "/api/v1/auth/register",
            json={"email": email, "name": "Test", "password": "test-password"},
        )
        return {"Authorization": "Bearer " + result.json()["access_token"]}

    owner = headers("owner@example.org")
    other = headers("other@example.org")
    base = "/api/v1/monitors"
    mid = client.post(base, json=payload, headers=owner).json()["id"]
    path = f"{base}/{mid}"
    start = datetime.now(UTC).replace(second=0, microsecond=0) - timedelta(minutes=2)
    # Freeze the initial due time to exercise historical minute boundaries.

    with factory.begin() as session:
        session.get(MonitorModel, mid).next_check = start
    (abandoned,) = claim(factory, start, 1)
    assert not claim(factory, start, 1)
    for second, code in [(58, 200), (59, 503), (60, 200)]:
        now = start + timedelta(seconds=second)
        (job,) = claim(factory, now, 1)
        record(factory, abandoned, now, 500, None)
        record(factory, job, now, code, None)
        record(factory, job, now, code, None)
    history = base + "/history"
    series = client.get(history, headers=owner).json()["series"][mid]
    assert [(b["successful"], b["total"]) for b in series] == [(1, 2), (1, 1)]
    assert client.get(history, headers=other).json()["series"] == {}
    assert client.get(base, headers=owner).json()[0]["http_status"] == 200
    client.put(path, headers=owner, json={**payload, "interval_value": 5})
    assert client.get(history, headers=owner).json()["series"][mid] == series
    (job,) = claim(factory, datetime.now(UTC), 1)
    client.put(path, headers=owner, json={**payload, "url": "https://other.example"})
    record(factory, job, datetime.now(UTC), 500, None)
    assert client.get(history, headers=owner).json()["series"] == {}
    with factory.begin() as session:
        session.add(CheckMinute(monitor_id=mid, minute=0, total=1, successful=0))
    prune(factory, datetime.now(UTC))
    with factory() as session:
        assert session.get(CheckMinute, (mid, 0)) is None


@pytest.mark.parametrize("status", [200, 204, 301, 503])
def test_probe_connects_to_validated_address_and_preserves_authority(
    monkeypatch, status
):
    @asynccontextmanager
    async def stream(self, method, url, *, headers, extensions):
        assert method == "GET" and str(url) == "https://8.8.8.8:8443/check?q=1"
        assert headers["Host"] == "example.com:8443"
        assert extensions["sni_hostname"] == "example.com"
        yield probe.httpx.Response(status)

    async def run():
        resolve = AsyncMock(return_value=[(0, 0, 0, "", ("8.8.8.8", 8443))])
        monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
        monkeypatch.setattr(probe.httpx.AsyncClient, "stream", stream)
        return await probe.check_url("https://example.com:8443/check?q=1")

    assert asyncio.run(run()) == (status, None)


@pytest.mark.parametrize(
    ("answer", "error"),
    [("127.0.0.1", "address"), (socket.gaierror(), "dns"), (TimeoutError(), "timeout")],
)
def test_probe_handles_resolution_failure_and_private_addresses(
    monkeypatch, answer, error
):
    async def run():
        resolve = (
            AsyncMock(side_effect=answer)
            if isinstance(answer, Exception)
            else AsyncMock(return_value=[(0, 0, 0, "", (answer, 443))])
        )
        monkeypatch.setattr(asyncio.get_running_loop(), "getaddrinfo", resolve)
        return await probe.check_url("https://example.com")

    assert asyncio.run(run()) == (None, error)
