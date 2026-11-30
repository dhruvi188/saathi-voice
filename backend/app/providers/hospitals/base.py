from dataclasses import dataclass
from typing import Literal, Protocol

TreatmentStatus = Literal["verified", "unavailable", "needs_confirmation"]


@dataclass(frozen=True)
class HospitalResult:
    id: str
    name: str
    address: str
    city: str
    district: str
    state: str
    phone: str
    ownership: Literal["public", "private"]
    specialties: list[str]
    pmjay_empanelled: bool
    treatment_status: TreatmentStatus | None
    source: str


class HospitalDirectory(Protocol):
    name: str
    data_label: str

    def search(self, city: str, treatment: str | None, limit: int) -> list[HospitalResult]: ...
