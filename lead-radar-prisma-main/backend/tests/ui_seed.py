# Helper: seed/cleanup TEST_UI_ leads for UI test via webhook. usage: python ui_seed.py seed|clean
import os
import sys
from datetime import datetime, timedelta, timezone

import requests
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

BASE = [l.split("=", 1)[1].strip() for l in open("/app/frontend/.env") if l.startswith("REACT_APP_BACKEND_URL=")][0]
H = {"x-webhook-secret": os.getenv("WEBHOOK_SECRET", "test-webhook-secret")}
IDS = ["TEST_UI_c1", "TEST_UI_c2", "TEST_UI_n1", "TEST_UI_a1"]
old = (datetime.now(timezone.utc) - timedelta(hours=3)).isoformat()


def post(p):
    r = requests.post(f"{BASE}/api/webhook/datacrazy", json=p, headers=H, timeout=20)
    print(r.status_code, r.text[:150])


if sys.argv[1] == "seed":
    post([
        {"event": "created", "businessId": "TEST_UI_c1", "stage": {"name": "Novo Lead"}, "createdAt": old,
         "lead": {"name": "TEST Ana", "phone": "5511900000001"}, "attendant": {"name": "TEST_Carlos"}},
        {"event": "created", "businessId": "TEST_UI_c2", "stage": {"name": "Novo Lead"}, "createdAt": old,
         "lead": {"name": "TEST Bruno", "phone": "5511900000002"}, "attendant": {"name": "TEST_Maria"}},
        {"event": "created", "businessId": "TEST_UI_n1", "stage": {"name": "Novo Lead"},
         "lead": {"name": "TEST Novo"}, "attendant": {"name": "TEST_Carlos"}},
        {"event": "created", "businessId": "TEST_UI_a1", "stage": {"name": "Novo Lead"}, "createdAt": old,
         "lead": {"name": "TEST Avanco"}},
    ])
    post({"event": "moved", "businessId": "TEST_UI_a1", "stage": {"name": "Proposta"}})
else:
    for i in IDS:
        post({"event": "deleted", "businessId": i})
