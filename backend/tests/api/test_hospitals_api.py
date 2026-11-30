def search(client, **params):
    return client.get("/api/v1/hospitals", params=params)


def test_search_returns_demo_results_with_label(client):
    response = search(client, city="Surat", treatment="chemotherapy")

    assert response.status_code == 200
    body = response.json()
    assert [(h["name"], h["treatment_status"]) for h in body["items"]] == [("Surat Demo Cancer Centre", "verified")]
    item = body["items"][0]
    assert set(item) == {
        "id",
        "name",
        "address",
        "city",
        "district",
        "state",
        "phone",
        "ownership",
        "specialties",
        "pmjay_empanelled",
        "treatment_status",
        "source",
    }
    assert item["source"] == "demo"
    assert "hospitals.pmjay.gov.in" in body["data_label"] and "Ayushman Mitra" in body["data_label"]
    assert body["data_source"] == "demo"


def test_search_without_treatment_respects_limit(client):
    items = search(client, city="Ahmedabad", limit=2).json()["items"]

    assert len(items) == 2
    assert all(item["treatment_status"] is None for item in items)


def test_unknown_city_returns_no_items_but_keeps_the_label(client):
    body = search(client, city="Shillong").json()

    assert body["items"] == []
    assert body["data_label"]


def test_invalid_query_is_rejected(client):
    assert search(client).status_code == 422
    assert search(client, city="Surat", limit=0).status_code == 422
    assert search(client, city="Surat", limit=51).status_code == 422
