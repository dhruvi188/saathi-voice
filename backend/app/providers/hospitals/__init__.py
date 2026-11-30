from collections.abc import Callable
from pathlib import Path

from app.core.config import Settings
from app.locales import merged_terms
from app.providers.hospitals.base import HospitalDirectory
from app.providers.hospitals.demo import DemoHospitalDirectory

DEMO_DATA = Path(__file__).resolve().parents[2] / "data" / "demo_hospitals.json"

PROVIDERS: dict[str, Callable[[Settings], HospitalDirectory]] = {
    "demo": lambda s: DemoHospitalDirectory(
        DEMO_DATA, treatment_terms=merged_terms("treatment_terms"), city_aliases=merged_terms("city_aliases")
    ),
}


def build_hospitals(settings: Settings) -> HospitalDirectory:
    if settings.hospital_directory not in PROVIDERS:
        raise ValueError(
            f"Unknown HOSPITAL_DIRECTORY '{settings.hospital_directory}'. Choose one of: {', '.join(PROVIDERS)}"
        )
    return PROVIDERS[settings.hospital_directory](settings)
