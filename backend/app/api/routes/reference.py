from fastapi import APIRouter

from app.locales import language_packs

router = APIRouter()


@router.get("/benefits")
def benefits():
    return {
        "items": [
            {
                "title": "PM-JAY general coverage",
                "description": "Eligible families may receive up to ₹5 lakh per family per year for covered secondary and tertiary hospitalisation, subject to scheme rules.",
                "source_label": "General scheme information",
                "verification": "official_source_required",
            }
        ]
    }


@router.get("/languages")
def languages() -> list[dict]:
    return [
        {"code": pack.code, "name": pack.name, "native_name": pack.native_name, "bcp47": pack.bcp47}
        for pack in language_packs().values()
    ]
