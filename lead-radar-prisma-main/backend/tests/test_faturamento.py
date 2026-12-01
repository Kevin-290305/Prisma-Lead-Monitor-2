# Faturamento (revenue) feature: webhook valor parsing, ganhoEm transitions, /api/faturamento endpoint
import os
import uuid
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import pytest
import requests

BASE_URL = os.environ.get("REACT_APP_BACKEND_URL").rstrip("/")
SECRET = "KZAfBIX08OiBnJEu3M7nBTCOjg2VaYsH"
USER = "ke29032005@gmail.com"
PASS = "DrkGV6dHp_yVng"
CREATED = []


@pytest.fixture(scope="module")
def jwt_h():
    r = requests.post(f"{BASE_URL}/api/auth/login", json={"usuario": USER, "senha": PASS})
    if r.status_code != 200:
        pytest.skip("login failed")
    return {"Authorization": f"Bearer {r.json()['token']}"}


@pytest.fixture(scope="module", autouse=True)
def cleanup():
    yield
    for bid in CREATED:
        requests.post(f"{BASE_URL}/api/webhook/datacrazy", json={"event": "deleted", "businessId": bid},
                      headers={"x-webhook-secret": SECRET})


def hook(payload):
    r = requests.post(f"{BASE_URL}/api/webhook/datacrazy", json=payload, headers={"x-webhook-secret": SECRET})
    assert r.status_code == 200, r.text
    return r.json()


def fat(h, dias=30):
    r = requests.get(f"{BASE_URL}/api/faturamento?dias={dias}", headers=h)
    assert r.status_code == 200, r.text
    return r.json()


def new_id():
    bid = f"TEST_fat_{uuid.uuid4().hex[:8]}"
    CREATED.append(bid)
    return bid


class TestFaturamentoEndpoint:
    def test_requires_jwt(self):
        assert requests.get(f"{BASE_URL}/api/faturamento?dias=7").status_code == 401

    @pytest.mark.parametrize("dias", [7, 30, 90])
    def test_serie_shape(self, jwt_h, dias):
        d = fat(jwt_h, dias)
        assert d["dias"] == dias
        assert len(d["serie"]) == dias
        today = datetime.now(ZoneInfo("America/Sao_Paulo")).date()
        assert d["serie"][-1]["data"] == today.isoformat()
        assert d["serie"][0]["data"] == (today - timedelta(days=dias - 1)).isoformat()
        for k in ("totalFaturado", "negociosGanhos", "ticketMedio", "emNegociacao"):
            assert k in d
        assert abs(sum(p["valor"] for p in d["serie"]) - d["totalFaturado"]) < 0.01
        if d["negociosGanhos"]:
            assert abs(d["ticketMedio"] - round(d["totalFaturado"] / d["negociosGanhos"], 2)) < 0.01

    @pytest.mark.parametrize("dias", [0, 91, "abc"])
    def test_invalid_dias_422(self, jwt_h, dias):
        assert requests.get(f"{BASE_URL}/api/faturamento?dias={dias}", headers=jwt_h).status_code == 422


class TestValorEGanho:
    def test_new_in_process_br_string_counts_open(self, jwt_h):
        before = fat(jwt_h)
        bid = new_id()
        hook({"event": "business.created", "businessId": bid, "status": "in_process", "total": "1.500,00",
              "stage": {"id": "s1", "name": "Novo"}, "lead": {"name": "TEST_fat"}})
        after = fat(jwt_h)
        assert round(after["emNegociacao"] - before["emNegociacao"], 2) == 1500.0
        assert after["totalFaturado"] == before["totalFaturado"]

    def test_transition_won_then_back(self, jwt_h):
        bid = new_id()
        hook({"event": "business.created", "businessId": bid, "status": "in_process", "business": {"total": 700},
              "stage": {"id": "s1", "name": "Novo"}})
        before = fat(jwt_h)
        hook({"event": "business.updated", "businessId": bid, "status": "won"})
        won = fat(jwt_h)
        assert round(won["totalFaturado"] - before["totalFaturado"], 2) == 700.0
        assert won["negociosGanhos"] - before["negociosGanhos"] == 1
        assert round(before["emNegociacao"] - won["emNegociacao"], 2) == 700.0
        assert won["serie"][-1]["valor"] - before["serie"][-1]["valor"] == pytest.approx(700.0)
        # repeat won must not double count / move ganhoEm
        hook({"event": "business.updated", "businessId": bid, "status": "won"})
        assert fat(jwt_h)["negociosGanhos"] == won["negociosGanhos"]
        hook({"event": "business.updated", "businessId": bid, "status": "in_process"})
        back = fat(jwt_h)
        assert back["totalFaturado"] == before["totalFaturado"]
        assert back["negociosGanhos"] == before["negociosGanhos"]
        hook({"event": "business.updated", "businessId": bid, "status": "won"})
        hook({"event": "business.updated", "businessId": bid, "status": "lost"})
        lost = fat(jwt_h)
        assert lost["totalFaturado"] == before["totalFaturado"]
        assert round(before["emNegociacao"] - lost["emNegociacao"], 2) == 700.0

    def test_new_created_won(self, jwt_h):
        before = fat(jwt_h, 7)
        bid = new_id()
        hook({"event": "business.created", "businessId": bid, "status": "won", "value": "R$ 2.000,50"})
        after = fat(jwt_h, 7)
        assert round(after["totalFaturado"] - before["totalFaturado"], 2) == 2000.5
        assert after["negociosGanhos"] - before["negociosGanhos"] == 1

    @pytest.mark.parametrize("campo,valor,esperado", [
        ("valor", 300, 300.0), ("amount", "450.75", 450.75), ("value", 99.9, 99.9),
    ])
    def test_value_fields(self, jwt_h, campo, valor, esperado):
        before = fat(jwt_h)
        bid = new_id()
        hook({"event": "business.created", "businessId": bid, "status": "in_process", campo: valor,
              "stage": {"id": "s1", "name": "Novo"}})
        after = fat(jwt_h)
        assert round(after["emNegociacao"] - before["emNegociacao"], 2) == esperado

    def test_update_valor(self, jwt_h):
        bid = new_id()
        hook({"event": "business.created", "businessId": bid, "status": "in_process", "total": 100,
              "stage": {"id": "s1", "name": "Novo"}})
        before = fat(jwt_h)
        hook({"event": "business.updated", "businessId": bid, "total": "250,00"})
        after = fat(jwt_h)
        assert round(after["emNegociacao"] - before["emNegociacao"], 2) == 150.0
