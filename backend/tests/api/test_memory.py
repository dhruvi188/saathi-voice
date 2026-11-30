def save(client, headers, content, consent=True):
    return client.post("/api/v1/memory", json={"content": content, "consent": consent}, headers=headers)


def listed(client, headers) -> list[str]:
    return [row["content"] for row in client.get("/api/v1/memory", headers=headers).json()]


def test_save_without_consent_is_rejected(client, session_headers):
    response = save(client, session_headers, "Father is 72", consent=False)

    assert response.status_code == 400
    assert listed(client, session_headers) == []


def test_saved_memories_are_listed_in_order(client, session_headers):
    first = save(client, session_headers, "Father is 72")
    save(client, session_headers, "Lives in Surat")

    assert first.status_code == 200
    assert first.json()["saved"] is True
    assert listed(client, session_headers) == ["Father is 72", "Lives in Surat"]


def test_delete_one_memory(client, session_headers):
    memory_id = save(client, session_headers, "Father is 72").json()["id"]
    save(client, session_headers, "Lives in Surat")

    response = client.delete(f"/api/v1/memory/{memory_id}", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert listed(client, session_headers) == ["Lives in Surat"]


def test_delete_all_memories(client, session_headers):
    save(client, session_headers, "Father is 72")
    save(client, session_headers, "Lives in Surat")

    response = client.delete("/api/v1/memory/all", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert listed(client, session_headers) == []


def test_sessions_are_isolated(client, make_session_headers):
    alice, bob = make_session_headers(), make_session_headers()
    alice_memory = save(client, alice, "Alice detail").json()["id"]
    save(client, bob, "Bob detail")

    assert listed(client, alice) == ["Alice detail"]
    assert listed(client, bob) == ["Bob detail"]
    assert client.delete(f"/api/v1/memory/{alice_memory}", headers=bob).status_code == 404
    client.delete("/api/v1/memory/all", headers=bob)
    assert listed(client, alice) == ["Alice detail"]


def test_delete_unknown_memory_is_not_found(client, session_headers):
    assert client.delete("/api/v1/memory/9999", headers=session_headers).status_code == 404
