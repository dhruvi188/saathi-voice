import difflib
import unicodedata
import json
from pathlib import Path

from app.core.text import normalize_text
from app.providers.hospitals.base import HospitalResult, TreatmentStatus

STATUS_ORDER: dict[TreatmentStatus | None, int] = {"verified": 0, "needs_confirmation": 1, "unavailable": 2, None: 3}
CITY_MATCH_CUTOFF = 0.8
MIN_CITY_PREFIX = 4
GENERAL_SPECIALTIES = {"General Medicine", "General Surgery"}


class DemoHospitalDirectory:
    name = "demo"
    data_label = (
        "Demo data for trying Saathi, not a real hospital list. Confirm the hospital and the treatment on "
        "hospitals.pmjay.gov.in or with the hospital's Ayushman Mitra before you go."
    )

    def __init__(self, path: Path, treatment_terms: dict[str, list[str]], city_aliases: dict[str, list[str]]):
        self._hospitals: list[dict] = json.loads(path.read_text(encoding="utf-8"))["hospitals"]
        specialties = {specialty for hospital in self._hospitals for specialty in hospital["specialties"]}
        cities = {hospital["city"] for hospital in self._hospitals}
        self._specialty_words: dict[str, list[str]] = {
            specialty: [normalize_text(word) for word in [specialty, *treatment_terms.get(specialty, [])]]
            for specialty in sorted(specialties)
        }
        self._city_names: dict[str, str] = {
            normalize_text(name): city for city in sorted(cities) for name in [city, *city_aliases.get(city, [])]
        }
        self._city_stems: dict[str, str] = {
            stem: city
            for name, city in self._city_names.items()
            for stem in {name, _without_final_marks(name)}
            if len(stem) >= MIN_CITY_PREFIX
        }

    def search(self, city: str, treatment: str | None, limit: int) -> list[HospitalResult]:
        canonical_city = self.match_city(city)
        if canonical_city is None:
            return []
        in_city = [h for h in self._hospitals if h["city"] == canonical_city]
        treatment = (treatment or "").strip()
        if not treatment:
            results = [self._result(h, None) for h in in_city]
        else:
            specialty = self.match_specialty(treatment)
            if specialty is None:
                results = [self._result(h, "needs_confirmation") for h in in_city]
            else:
                results = [
                    self._result(h, self._status(h, specialty)) for h in in_city if specialty in h["specialties"]
                ]
        results.sort(key=lambda r: (STATUS_ORDER[r.treatment_status], not r.pmjay_empanelled, r.name))
        return results[:limit]

    def match_city(self, city: str) -> str | None:
        text = normalize_text(city)
        for candidate in [text, *text.replace(",", " ").split()]:
            if candidate in self._city_names:
                return self._city_names[candidate]
            stems = [stem for stem in self._city_stems if candidate.startswith(stem)]
            if stems:
                return self._city_stems[max(stems, key=len)]
            close = difflib.get_close_matches(candidate, self._city_names, n=1, cutoff=CITY_MATCH_CUTOFF)
            if close:
                return self._city_names[close[0]]
        return None

    def match_specialty(self, treatment: str) -> str | None:
        text = normalize_text(treatment)
        matches = [
            (specialty in GENERAL_SPECIALTIES, -len(word), specialty)
            for specialty, words in self._specialty_words.items()
            for word in words
            if word in text
        ]
        return min(matches)[2] if matches else None

    @staticmethod
    def _status(hospital: dict, specialty: str) -> TreatmentStatus:
        if not hospital["pmjay_empanelled"]:
            return "unavailable"
        return hospital["packages"].get(specialty, "needs_confirmation")

    @staticmethod
    def _result(hospital: dict, status: TreatmentStatus | None) -> HospitalResult:
        return HospitalResult(
            id=hospital["id"],
            name=hospital["name"],
            address=hospital["address"],
            city=hospital["city"],
            district=hospital["district"],
            state=hospital["state"],
            phone=hospital["phone"],
            ownership=hospital["ownership"],
            specialties=list(hospital["specialties"]),
            pmjay_empanelled=hospital["pmjay_empanelled"],
            treatment_status=status,
            source="demo",
        )


def _without_final_marks(word: str) -> str:
    end = len(word)
    while end and unicodedata.category(word[end - 1]) in ("Mn", "Mc"):
        end -= 1
    return word[:end]
