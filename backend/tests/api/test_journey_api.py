import fitz


def add(client, headers, title):
    return client.post("/api/v1/journey/tasks", json={"title": title}, headers=headers)


def tasks(client, headers) -> list[dict]:
    return client.get("/api/v1/journey/tasks", headers=headers).json()


def test_create_and_list_tasks(client, session_headers):
    response = add(client, session_headers, "  Carry Aadhaar card  ")

    assert response.status_code == 200
    task = response.json()
    assert task["title"] == "Carry Aadhaar card"
    assert task["status"] == "pending"
    assert task["source"] == "user"
    assert task["completed_at"] is None
    assert task["created_at"].endswith("+00:00")
    assert tasks(client, session_headers) == [task]


def test_marking_done_sets_and_reopening_clears_completed_at(client, session_headers):
    task_id = add(client, session_headers, "Visit Ayushman Mitra").json()["id"]

    done = client.patch(f"/api/v1/journey/tasks/{task_id}", json={"status": "done"}, headers=session_headers).json()
    reopened = client.patch(
        f"/api/v1/journey/tasks/{task_id}", json={"status": "pending", "title": "Visit desk"}, headers=session_headers
    ).json()

    assert done["status"] == "done" and done["completed_at"]
    assert reopened == {**reopened, "status": "pending", "completed_at": None, "title": "Visit desk"}


def test_delete_task(client, session_headers):
    task_id = add(client, session_headers, "Call 14555").json()["id"]

    response = client.delete(f"/api/v1/journey/tasks/{task_id}", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert tasks(client, session_headers) == []


def test_other_sessions_task_is_not_found(client, session_headers, make_session_headers):
    task_id = add(client, session_headers, "Carry Aadhaar card").json()["id"]
    stranger = make_session_headers()

    assert (
        client.patch(f"/api/v1/journey/tasks/{task_id}", json={"status": "done"}, headers=stranger).status_code == 404
    )
    assert client.delete(f"/api/v1/journey/tasks/{task_id}", headers=stranger).status_code == 404
    assert tasks(client, stranger) == []
    assert tasks(client, session_headers)[0]["status"] == "pending"


def test_invalid_task_payload_is_rejected(client, session_headers):
    task_id = add(client, session_headers, "Carry Aadhaar card").json()["id"]

    assert add(client, session_headers, "   ").status_code == 422
    assert add(client, session_headers, "x" * 201).status_code == 422
    assert (
        client.patch(f"/api/v1/journey/tasks/{task_id}", json={"status": "later"}, headers=session_headers).status_code
        == 422
    )


def pdf_bytes(text: str) -> bytes:
    document = fitz.open()
    document.new_page().insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def test_timeline_lists_every_kind_newest_first(client, session_headers, make_session_headers, fake_llm):
    conversation_id = client.post("/api/v1/conversations", json={}, headers=session_headers).json()["id"]
    fake_llm.tool_calls = [
        (
            "prepare_grievance",
            {
                "hospital_name": "Tapi Demo General Hospital",
                "issue_type": "asked_to_pay",
                "summary": "Asked for 5000 rupees.",
                "evidence_to_attach": [],
                "missing_details": [],
            },
        )
    ]
    client.post(
        f"/api/v1/conversations/{conversation_id}/messages",
        json={"message": "Hospital asked money"},
        headers=session_headers,
    )
    files = {"file": ("bill.pdf", pdf_bytes("Bill"), "application/pdf")}
    client.post("/api/v1/documents", files=files, headers=session_headers)
    task_id = add(client, session_headers, "Keep receipts").json()["id"]
    client.patch(f"/api/v1/journey/tasks/{task_id}", json={"status": "done"}, headers=session_headers)

    events = client.get("/api/v1/journey/timeline", headers=session_headers).json()

    assert [(e["kind"], e["title"]) for e in events] == [
        ("task_done", "Keep receipts"),
        ("task_added", "Keep receipts"),
        ("document", "bill.pdf"),
        ("grievance", "Tapi Demo General Hospital"),
        ("conversation", "Hospital asked money"),
    ]
    assert events == sorted(events, key=lambda e: e["at"], reverse=True)
    assert client.get("/api/v1/journey/timeline", headers=make_session_headers()).json() == []


def test_timeline_is_capped_at_fifty(client, session_headers):
    for i in range(30):
        client.post("/api/v1/conversations", json={}, headers=session_headers)
        add(client, session_headers, f"task {i}")

    events = client.get("/api/v1/journey/timeline", headers=session_headers).json()

    assert len(events) == 50
    assert events[0]["title"] == "task 29"
