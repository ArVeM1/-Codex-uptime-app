def registration_payload(email: str = "user@example.com") -> dict[str, str]:
    return {"email": email, "name": "Amir", "password": "secure-password"}


def auth_headers(client, email: str = "user@example.com") -> dict[str, str]:
    response = client.post("/api/v1/auth/register", json=registration_payload(email))
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


def test_monitor_can_be_created_and_listed_for_authenticated_user(client) -> None:
    headers = auth_headers(client)
    created = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 7, "interval_unit": "seconds"}, headers=headers)

    assert created.status_code == 201
    assert created.json()["url"] == "https://example.com/"
    assert created.json()["interval_value"] == 7
    assert created.json()["interval_unit"] == "seconds"
    assert client.get("/api/v1/monitors", headers=headers).json() == [created.json()]


def test_monitor_frequency_supports_minutes_and_hours(client) -> None:
    headers = auth_headers(client)
    for value, unit in [(1, "minutes"), (2, "hours")]:
        response = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": value, "interval_unit": unit}, headers=headers)
        assert response.status_code == 201
        assert response.json()["interval_unit"] == unit

    too_long = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 8761, "interval_unit": "hours"}, headers=headers)
    assert too_long.status_code == 422


def test_monitors_require_authentication_and_validate_frequency(client) -> None:
    assert client.get("/api/v1/monitors").status_code == 401
    headers = auth_headers(client)
    invalid_unit = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 1, "interval_unit": "days"}, headers=headers)
    invalid_value = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 0, "interval_unit": "minutes"}, headers=headers)
    assert invalid_unit.status_code == 422
    assert invalid_value.status_code == 422


def test_monitor_rejects_local_urls(client) -> None:
    headers = auth_headers(client)
    for url in ("http://localhost", "http://127.0.0.1", "http://192.168.1.10", "https://service.local"):
        response = client.post("/api/v1/monitors", json={"url": url, "interval_value": 1, "interval_unit": "minutes"}, headers=headers)
        assert response.status_code == 422


def test_monitors_are_isolated_between_users(client) -> None:
    first_headers = auth_headers(client, "first@example.com")
    second_headers = auth_headers(client, "second@example.com")
    client.post("/api/v1/monitors/", json={"url": "https://first.example", "interval_value": 1, "interval_unit": "minutes"}, headers=first_headers)

    assert client.get("/api/v1/monitors", headers=second_headers).json() == []
    assert client.post("/api/v1/monitors/", json={"url": "https://second.example", "interval_value": 1, "interval_unit": "minutes"}, headers=second_headers).status_code == 201


def test_monitor_update_and_delete(client) -> None:
    headers = auth_headers(client)
    created = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 1, "interval_unit": "minutes"}, headers=headers).json()
    path = f"/api/v1/monitors/{created['id']}"
    updated = client.put(path, json={"url": "https://updated.example", "interval_value": 2, "interval_unit": "hours"}, headers=headers)
    assert updated.status_code == 200
    assert updated.json() == {"id": created["id"], "url": "https://updated.example/", "interval_value": 2, "interval_unit": "hours"}
    assert client.get("/api/v1/monitors", headers=headers).json() == [updated.json()]
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get("/api/v1/monitors", headers=headers).json() == []
    assert client.delete(path, headers=headers).status_code == 404


def test_monitor_mutations_enforce_ownership_and_validation(client) -> None:
    owner = auth_headers(client, "owner@example.com")
    other = auth_headers(client, "other@example.com")
    created = client.post("/api/v1/monitors", json={"url": "https://example.com", "interval_value": 1, "interval_unit": "minutes"}, headers=owner).json()
    path = f"/api/v1/monitors/{created['id']}"
    valid = {"url": "https://changed.example", "interval_value": 2, "interval_unit": "hours"}
    assert client.put(path, json=valid).status_code == 401
    assert client.delete(path).status_code == 401
    assert client.put(path, json=valid, headers=other).status_code == 404
    assert client.delete(path, headers=other).status_code == 404
    assert client.put(path, json={**valid, "url": "http://localhost"}, headers=owner).status_code == 422
    assert client.put(path, json={**valid, "interval_value": 8761}, headers=owner).status_code == 422
    assert client.get("/api/v1/monitors", headers=owner).json() == [created]
