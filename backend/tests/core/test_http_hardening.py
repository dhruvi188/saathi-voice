import logging

import pytest
from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from app.core.security import TOO_LARGE, BodySizeLimitMiddleware


def test_api_responses_carry_security_headers_and_no_store(client):
    headers = client.get("/api/v1/memory").headers

    assert headers["x-content-type-options"] == "nosniff"
    assert headers["x-frame-options"] == "DENY"
    assert headers["referrer-policy"] == "no-referrer"
    assert headers["cache-control"] == "no-store"


def test_non_api_responses_carry_security_headers_without_no_store(client):
    headers = client.get("/health").headers

    assert headers["x-content-type-options"] == "nosniff"
    assert "cache-control" not in headers


def test_request_id_is_echoed_when_well_formed(client):
    assert client.get("/health", headers={"X-Request-ID": "abc-123.x_y"}).headers["x-request-id"] == "abc-123.x_y"


@pytest.mark.parametrize("presented", [None, "has spaces", "x" * 65, "<script>"])
def test_request_id_is_generated_when_missing_or_malformed(client, presented):
    headers = {"X-Request-ID": presented} if presented else {}

    request_id = client.get("/health", headers=headers).headers["x-request-id"]

    assert len(request_id) == 32 and request_id != presented


def test_request_log_has_method_path_status_and_id_but_no_body_or_query(client, session_headers, caplog):
    caplog.set_level(logging.INFO, logger="saathi.request")

    client.post(
        "/api/v1/memory?city=Surat",
        json={"content": "Father has diabetes", "consent": True},
        headers={**session_headers, "X-Request-ID": "req-1"},
    )

    lines = [r.getMessage() for r in caplog.records if r.name == "saathi.request"]
    assert len(lines) == 1
    assert "method=POST path=/api/v1/memory status=200" in lines[0]
    assert "request_id=req-1" in lines[0]
    assert "diabetes" not in lines[0] and "Surat" not in lines[0]
    assert session_headers["Cookie"].split("=", 1)[1] not in lines[0]


def test_health_probes_are_not_logged_at_info(client, caplog):
    caplog.set_level(logging.INFO, logger="saathi.request")

    client.get("/health")
    client.get("/ready")

    assert [r for r in caplog.records if r.name == "saathi.request"] == []


def test_ready_checks_the_database(client):
    response = client.get("/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ready"}


def test_ready_reports_503_when_the_database_is_unreachable(client, monkeypatch, tmp_path):
    monkeypatch.setattr("app.main.engine", create_engine(f"sqlite:///{tmp_path / 'missing' / 'x.db'}"))

    response = client.get("/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


@pytest.fixture
def small_body_client() -> TestClient:
    app = FastAPI()
    app.add_middleware(BodySizeLimitMiddleware, max_bytes=10)

    @app.post("/echo")
    async def echo(request: Request) -> dict:
        return {"size": len(await request.body())}

    return TestClient(app)


def test_body_within_limit_is_accepted(small_body_client):
    assert small_body_client.post("/echo", content=b"x" * 10).json() == {"size": 10}


def test_declared_oversized_body_is_rejected_early(small_body_client):
    response = small_body_client.post("/echo", content=b"x" * 11)

    assert response.status_code == 413
    assert response.json() == {"detail": TOO_LARGE}


def test_streamed_oversized_body_is_rejected(small_body_client):
    response = small_body_client.post("/echo", content=iter([b"x" * 6, b"x" * 6]))

    assert response.status_code == 413
    assert response.json() == {"detail": TOO_LARGE}
