"""Интеграционные тесты API (подтверждают корректность сценариев для отчёта/Postman)."""

import pytest
from fastapi.testclient import TestClient


def test_health_without_key(client: TestClient) -> None:
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_missing_api_key_401(client: TestClient) -> None:
    r = client.get("/api/v1/categories")
    assert r.status_code == 401


def test_category_crud_and_delete_blocked(client: TestClient, headers: dict[str, str]) -> None:
    r = client.post("/api/v1/categories", json={"name": "Электроника", "description": "Тест"}, headers=headers)
    assert r.status_code == 201
    cid = r.json()["id"]

    r = client.get("/api/v1/categories", headers=headers)
    assert r.status_code == 200
    assert len(r.json()) == 1

    r = client.get(f"/api/v1/categories/{cid}", headers=headers)
    assert r.status_code == 200
    assert r.json()["name"] == "Электроника"

    r = client.put(f"/api/v1/categories/{cid}", json={"name": "Электроника 2"}, headers=headers)
    assert r.status_code == 200
    assert r.json()["name"] == "Электроника 2"

    # товар мешает удалению категории
    pr = client.post(
        "/api/v1/products",
        json={
            "sku": "SKU-1",
            "name": "Мышь",
            "price": "10.50",
            "quantity": 3,
            "category_id": cid,
        },
        headers=headers,
    )
    pid = pr.json()["id"]
    r = client.delete(f"/api/v1/categories/{cid}", headers=headers)
    assert r.status_code == 400

    client.delete(f"/api/v1/products/{pid}", headers=headers)
    r = client.delete(f"/api/v1/categories/{cid}", headers=headers)
    assert r.status_code == 200


def test_product_stock_logic(client: TestClient, headers: dict[str, str]) -> None:
    cat = client.post("/api/v1/categories", json={"name": "Прочее"}, headers=headers)
    cid = cat.json()["id"]
    p = client.post(
        "/api/v1/products",
        json={
            "sku": "X-100",
            "name": "Кабель",
            "price": "5.00",
            "quantity": 10,
            "category_id": cid,
        },
        headers=headers,
    )
    pid = p.json()["id"]

    r = client.post(
        f"/api/v1/products/{pid}/stock-adjustment",
        json={"delta": -4},
        headers=headers,
    )
    assert r.status_code == 200
    body = r.json()
    assert body["quantity_before"] == 10
    assert body["quantity_after"] == 6

    r = client.post(
        f"/api/v1/products/{pid}/stock-adjustment",
        json={"delta": -10},
        headers=headers,
    )
    assert r.status_code == 400


def test_validation_400(client: TestClient, headers: dict[str, str]) -> None:
    r = client.post("/api/v1/categories", json={"name": "   "}, headers=headers)
    assert r.status_code == 400


def test_not_found_404(client: TestClient, headers: dict[str, str]) -> None:
    r = client.get("/api/v1/products/9999", headers=headers)
    assert r.status_code == 404
