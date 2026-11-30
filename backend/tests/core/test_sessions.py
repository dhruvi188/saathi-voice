from fastapi import FastAPI, Request
from fastapi.testclient import TestClient

from app.core.security import SESSION_COOKIE, SessionCookieMiddleware, is_valid_session_id


def cookie_parts(set_cookie: str) -> tuple[str, str, set[str]]:
    pair, *attributes = [part.strip() for part in set_cookie.split(";")]
    name, value = pair.split("=", 1)
    return name, value, {attribute.lower() for attribute in attributes}


def saved(client, headers=None) -> list[str]:
    return [row["content"] for row in client.get("/api/v1/memory", headers=headers).json()]


def save(client, content, headers=None):
    return client.post("/api/v1/memory", json={"content": content, "consent": True}, headers=headers)


def test_api_response_without_cookie_issues_an_httponly_lax_session_cookie(client):
    response = client.get("/api/v1/memory")

    name, value, attributes = cookie_parts(response.headers["set-cookie"])
    assert name == SESSION_COOKIE
    assert is_valid_session_id(value)
    assert {"httponly", "samesite=lax", "path=/api"} <= attributes
    assert "secure" not in attributes
    assert any(attribute.startswith("max-age=") for attribute in attributes)


def test_secure_flag_is_set_when_configured():
    app = FastAPI()
    app.add_middleware(SessionCookieMiddleware, secure=True)

    @app.get("/api/v1/whoami")
    def whoami(request: Request) -> dict:
        return {"session": request.state.session_id}

    response = TestClient(app).get("/api/v1/whoami")

    _, value, attributes = cookie_parts(response.headers["set-cookie"])
    assert "secure" in attributes
    assert response.json() == {"session": value}


def test_valid_cookie_is_kept_and_not_reissued(client, session_headers):
    save(client, "Father is 72", session_headers)

    response = client.get("/api/v1/memory", headers=session_headers)

    assert "set-cookie" not in response.headers
    assert [row["content"] for row in response.json()] == ["Father is 72"]


def test_issued_cookie_identifies_the_browser_on_later_requests(client):
    save(client, "Lives in Surat")

    assert saved(client) == ["Lives in Surat"]


def test_invalid_cookie_is_replaced_with_a_new_session(client, session_headers):
    save(client, "Father is 72", session_headers)
    tampered = {"Cookie": f"{SESSION_COOKIE}={session_headers['Cookie'].split('=', 1)[1][:-1]}!"}

    response = client.get("/api/v1/memory", headers=tampered)

    _, value, _ = cookie_parts(response.headers["set-cookie"])
    assert is_valid_session_id(value)
    assert value not in session_headers["Cookie"]
    assert response.json() == []


def test_sessions_cannot_see_each_others_data(client, make_session_headers):
    alice, bob = make_session_headers(), make_session_headers()
    save(client, "Alice detail", alice)

    assert saved(client, bob) == []
    assert saved(client, alice) == ["Alice detail"]
    assert saved(TestClient(client.app)) == []


def test_non_api_paths_do_not_issue_a_cookie(client):
    assert "set-cookie" not in client.get("/health").headers
