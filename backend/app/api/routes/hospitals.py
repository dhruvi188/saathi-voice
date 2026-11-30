from dataclasses import asdict

from fastapi import APIRouter, Depends, Query

from app.api.deps import get_hospitals
from app.providers.hospitals.base import HospitalDirectory

router = APIRouter()


@router.get("")
def search_hospitals(
    city: str = Query(min_length=1, max_length=100),
    treatment: str | None = Query(default=None, max_length=200),
    limit: int = Query(default=10, ge=1, le=50),
    hospitals: HospitalDirectory = Depends(get_hospitals),
) -> dict:
    results = hospitals.search(city, treatment, limit)
    return {"items": [asdict(r) for r in results], "data_label": hospitals.data_label, "data_source": hospitals.name}
