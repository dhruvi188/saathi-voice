from pathlib import Path

import fitz

from app.core.config import get_settings


def pdf_bytes(text: str) -> bytes:
    document = fitz.open()
    document.new_page().insert_text((72, 72), text)
    data = document.tobytes()
    document.close()
    return data


def populate(client, headers, fake_llm) -> dict:
    conversation_id = client.post("/api/v1/conversations", json={}, headers=headers).json()["id"]
    fake_llm.tool_calls = [
        (
            "prepare_grievance",
            {
                "hospital_name": "Tapi Demo General Hospital",
                "issue_type": "denied_treatment",
                "summary": "Refused admission.",
                "evidence_to_attach": [],
                "missing_details": [],
            },
        )
    ]
    client.post(f"/api/v1/conversations/{conversation_id}/messages", json={"message": "help"}, headers=headers)
    fake_llm.tool_calls = []
    client.post("/api/v1/memory", json={"content": "Father is 72", "consent": True}, headers=headers)
    client.post("/api/v1/journey/tasks", json={"title": "Carry Aadhaar"}, headers=headers)
    files = {"file": ("bill.pdf", pdf_bytes("Bill 5000"), "application/pdf")}
    document = client.post("/api/v1/documents", files=files, headers=headers).json()
    return {"conversation_id": conversation_id, "document": document}


def test_export_returns_everything_for_this_session_only(client, session_headers, make_session_headers, fake_llm):
    created = populate(client, session_headers, fake_llm)

    export = client.get("/api/v1/me/export", headers=session_headers).json()

    [conversation] = export["conversations"]
    assert conversation["id"] == created["conversation_id"]
    assert [m["role"] for m in conversation["messages"]] == ["user", "assistant"]
    assert conversation["messages"][1]["cards"][0]["type"] == "grievance_draft"
    assert [m["content"] for m in export["memories"]] == ["Father is 72"]
    assert [t["title"] for t in export["tasks"]] == ["Carry Aadhaar"]
    assert [d["extracted_text"] for d in export["documents"]] == ["Bill 5000"]
    assert [g["hospital_name"] for g in export["grievances"]] == ["Tapi Demo General Hospital"]
    empty = client.get("/api/v1/me/export", headers=make_session_headers()).json()
    assert empty == {"conversations": [], "memories": [], "tasks": [], "documents": [], "grievances": []}


def test_delete_me_removes_rows_and_files_but_not_other_sessions(
    client, session_headers, make_session_headers, fake_llm
):
    other = make_session_headers()
    mine = populate(client, session_headers, fake_llm)
    theirs = populate(client, other, fake_llm)
    my_file = next(Path(p) for p in _stored_files() if mine["document"]["id"] in p.name)

    response = client.delete("/api/v1/me", headers=session_headers)

    assert response.json() == {"deleted": True}
    assert not my_file.exists()
    export = client.get("/api/v1/me/export", headers=session_headers).json()
    assert export == {"conversations": [], "memories": [], "tasks": [], "documents": [], "grievances": []}
    their_export = client.get("/api/v1/me/export", headers=other).json()
    assert [c["id"] for c in their_export["conversations"]] == [theirs["conversation_id"]]
    assert len(their_export["documents"]) == 1
    assert any(theirs["document"]["id"] in p.name for p in _stored_files())


def _stored_files() -> list[Path]:
    return list(get_settings().storage_dir.iterdir())
