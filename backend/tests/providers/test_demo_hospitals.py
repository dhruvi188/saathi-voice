import json

import pytest

from app.core.config import Settings
from app.locales import merged_terms
from app.providers.hospitals import DEMO_DATA, build_hospitals
from app.providers.hospitals.demo import DemoHospitalDirectory


@pytest.fixture(scope="module")
def directory() -> DemoHospitalDirectory:
    return DemoHospitalDirectory(
        DEMO_DATA, treatment_terms=merged_terms("treatment_terms"), city_aliases=merged_terms("city_aliases")
    )


@pytest.mark.parametrize(
    "treatment, specialty",
    [
        ("Knee Replacement", "Orthopaedics"),
        ("knee operation", "Orthopaedics"),
        ("घुटने का ऑपरेशन", "Orthopaedics"),
        ("ઘૂંટણનું ઓપરેશન", "Orthopaedics"),
        ("heart bypass", "Cardiology"),
        ("angioplasty", "Cardiology"),
        ("हृदय की सर्जरी", "Cardiology"),
        ("cataract", "Ophthalmology"),
        ("dialysis", "Nephrology"),
        ("kidney stone", "Urology"),
        ("normal delivery", "Obstetrics"),
        ("chemotherapy", "Oncology"),
        ("કેન્સર", "Oncology"),
        ("hair transplant", None),
    ],
)
def test_treatment_words_map_to_a_specialty(directory, treatment, specialty):
    assert directory.match_specialty(treatment) == specialty


@pytest.mark.parametrize(
    "city, expected",
    [
        ("ahmedabad", "Ahmedabad"),
        ("Amdavad", "Ahmedabad"),
        ("Ahmedbad", "Ahmedabad"),
        ("અમદાવાદ", "Ahmedabad"),
        ("Baroda", "Vadodara"),
        ("वडोदरा", "Vadodara"),
        ("Rajkot, Gujarat", "Rajkot"),
        ("New Delhi", "Delhi"),
        ("Shillong", None),
    ],
)
def test_city_matching_is_fuzzy_and_multilingual(directory, city, expected):
    assert directory.match_city(city) == expected


def test_treatment_search_orders_by_status_and_excludes_other_specialties(directory):
    results = directory.search("Ahmedabad", "knee replacement", 10)

    assert [(r.name, r.treatment_status) for r in results] == [
        ("Sabarmati Demo Civil Hospital", "verified"),
        ("Kankaria Demo Multispeciality Hospital", "needs_confirmation"),
        ("Riverfront Demo Private Clinic", "unavailable"),
    ]
    assert all("Orthopaedics" in r.specialties and r.source == "demo" for r in results)


def test_unavailable_package_at_an_empanelled_hospital(directory):
    [result] = [r for r in directory.search("Rajkot", "ghutna", 10) if r.id == "demo-rjt-03"]

    assert result.pmjay_empanelled is True
    assert result.treatment_status == "unavailable"


def test_search_without_treatment_lists_the_city_with_empanelled_first(directory):
    results = directory.search("Ahmedabad", None, 10)

    assert len(results) == 5
    assert all(r.treatment_status is None for r in results)
    assert results[-1].pmjay_empanelled is False


def test_unknown_treatment_needs_confirmation(directory):
    results = directory.search("Surat", "hair transplant", 10)

    assert results and all(r.treatment_status == "needs_confirmation" for r in results)


def test_limit_and_unknown_city(directory):
    assert len(directory.search("Ahmedabad", None, 2)) == 2
    assert directory.search("Shillong", "knee", 10) == []


def test_demo_data_is_clearly_fictional():
    hospitals = json.loads(DEMO_DATA.read_text(encoding="utf-8"))["hospitals"]

    assert {"Ahmedabad", "Rajkot", "Surat", "Vadodara"} <= {h["city"] for h in hospitals}
    assert all("Demo" in h["name"] and "-0000-" in h["phone"] for h in hospitals)


def test_registry_builds_demo_and_rejects_unknown():
    assert isinstance(build_hospitals(Settings()), DemoHospitalDirectory)
    with pytest.raises(ValueError, match="HOSPITAL_DIRECTORY 'nhaapi'"):
        build_hospitals(Settings(hospital_directory="nhaapi"))


@pytest.mark.parametrize(
    "spelling",
    ["ডায়ালিসিস", "ডায়ালিসিস"],
    ids=["precomposed", "decomposed"],
)
def test_treatment_matches_however_the_keyboard_encodes_nukta_letters(directory, spelling):
    assert directory.match_specialty(spelling) == "Nephrology"


@pytest.mark.parametrize(
    "typed, city",
    [("சென்னையில்", "Chennai"), ("హైదరాబాద్‌లో", "Hyderabad"), ("ಬೆಂಗಳೂರಿನಲ್ಲಿ", "Bengaluru"), ("Kolkatay", "Kolkata")],
)
def test_city_with_a_case_suffix_still_matches(directory, typed, city):
    assert directory.match_city(typed) == city
