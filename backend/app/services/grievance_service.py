import json

from sqlalchemy.orm import Session

from app.core.clock import iso, utcnow
from app.models import Grievance

ISSUE_TYPES = ("denied_treatment", "asked_to_pay", "missing_documents", "poor_care", "other")
WHERE_TO_SUBMIT = (
    {"channel": "Helpline", "detail": "Call 14555"},
    {"channel": "Online", "detail": "cgrms.pmjay.gov.in"},
)
MAX_GRIEVANCES = 100


def create_grievance(
    db: Session,
    session_id: str,
    conversation_id: str | None,
    hospital_name: str,
    issue_type: str,
    summary: str,
    patient_name: str | None,
    incident_date: str | None,
    amount_charged: int | None,
    evidence_to_attach: list[str],
    missing_details: list[str],
) -> Grievance:
    grievance = Grievance(
        session_id=session_id,
        conversation_id=conversation_id,
        hospital_name=hospital_name,
        issue_type=issue_type,
        summary=summary,
        patient_name=patient_name,
        incident_date=incident_date,
        amount_charged=amount_charged,
        evidence_to_attach=json.dumps(evidence_to_attach, ensure_ascii=False),
        missing_details=json.dumps(missing_details, ensure_ascii=False),
        created_at=utcnow(),
    )
    db.add(grievance)
    db.flush()
    return grievance


def list_grievances(db: Session, session_id: str) -> list[Grievance]:
    return (
        db.query(Grievance).filter_by(session_id=session_id).order_by(Grievance.id.desc()).limit(MAX_GRIEVANCES).all()
    )


def grievance_dict(grievance: Grievance) -> dict:
    return {
        "id": grievance.id,
        "hospital_name": grievance.hospital_name,
        "patient_name": grievance.patient_name,
        "incident_date": grievance.incident_date,
        "issue_type": grievance.issue_type,
        "amount_charged": grievance.amount_charged,
        "summary": grievance.summary,
        "evidence_to_attach": json.loads(grievance.evidence_to_attach),
        "missing_details": json.loads(grievance.missing_details),
        "where_to_submit": [dict(channel) for channel in WHERE_TO_SUBMIT],
        "created_at": iso(grievance.created_at),
    }
