"""API checks against a throwaway SQLite file. Run: python tests/test_crm.py"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

fd, path = tempfile.mkstemp(suffix=".db")
os.close(fd)
os.environ["PLAYCRATE_DB"] = path

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402


def main() -> None:
    with TestClient(app) as client:
        health = client.get("/api/health")
        assert health.status_code == 200, health.text
        assert health.json()["database"] == "sqlite"

        home = client.get("/")
        assert home.status_code == 200
        assert "Playcrate" in home.text

        desk = client.get("/api/dashboard")
        assert desk.status_code == 200, desk.text
        body = desk.json()
        assert body["clients"] == {"total": 8, "hot": 4, "warm": 2, "cold": 2}
        assert body["pipeline"]["open_value"] == 52800
        assert body["sales"]["revenue"] == 4836
        assert body["sales"]["count"] == 5
        assert len(body["hot_leads"]) == 4
        assert body["low_stock"][0]["sku"] == "DL-HSE"

        hot = client.get("/api/clients", params={"temperature": "hot"})
        assert hot.status_code == 200
        assert len(hot.json()) == 4

        found = client.get("/api/clients", params={"q": "Austin"})
        assert found.json()[0]["company"] == "Tiny Tots Boutique"

        board = client.get("/api/pipeline")
        assert board.status_code == 200
        stages = [bucket["stage"] for bucket in board.json()["stages"]]
        assert stages == ["lead", "qualified", "proposal", "negotiation", "won", "lost"]

        cold_board = client.get("/api/pipeline", params={"temperature": "cold"})
        cold_open = [bucket for bucket in cold_board.json()["stages"] if bucket["stage"] == "lead"][0]
        assert cold_open["count"] == 2

        created = client.post(
            "/api/clients",
            json={
                "name": "Ava Brooks",
                "company": "Marble Street Toys",
                "email": "ava@marblestreet.example",
                "phone": "(415) 555-0190",
                "city": "San Francisco",
                "client_type": "boutique",
                "temperature": "warm",
                "notes": "Met at the gift mart.",
            },
        )
        assert created.status_code == 201, created.text
        client_id = created.json()["id"]

        dup = client.post(
            "/api/clients",
            json={
                "name": "Ava Brooks",
                "company": "Marble Street Toys",
                "email": "ava@marblestreet.example",
                "phone": "(415) 555-0190",
                "city": "San Francisco",
                "client_type": "boutique",
            },
        )
        assert dup.status_code == 409

        heated = client.patch(f"/api/clients/{client_id}", json={"temperature": "hot"})
        assert heated.json()["temperature"] == "hot"

        deal = client.post(
            "/api/deals",
            json={
                "client_id": client_id,
                "title": "Spring wooden tester",
                "stage": "lead",
                "temperature": "warm",
                "value": 1200,
                "expected_close": "2027-03-02",
            },
        )
        assert deal.status_code == 201, deal.text
        deal_id = deal.json()["id"]

        moved = client.patch(f"/api/deals/{deal_id}", json={"stage": "qualified"})
        assert moved.json()["stage"] == "qualified"

        moss = client.get("/api/products", params={"q": "PL-DINO"}).json()[0]
        before = moss["stock"]
        order = client.post(
            "/api/sales",
            json={
                "client_id": client_id,
                "deal_id": deal_id,
                "status": "pending",
                "notes": "Two dinos for the window.",
                "items": [{"product_id": moss["id"], "quantity": 2}],
            },
        )
        assert order.status_code == 201, order.text
        assert order.json()["total"] == 48
        assert order.json()["order_number"].startswith("PC-")

        won = client.get(f"/api/deals/{deal_id}")
        assert won.json()["stage"] == "won"

        after = client.get(f"/api/products/{moss['id']}").json()["stock"]
        assert after == before - 2

        short = client.post(
            "/api/sales",
            json={
                "client_id": client_id,
                "items": [{"product_id": moss["id"], "quantity": 5000}],
            },
        )
        assert short.status_code == 400

        cancelled = client.patch(f"/api/sales/{order.json()['id']}", json={"status": "cancelled"})
        assert cancelled.status_code == 200
        restored = client.get(f"/api/products/{moss['id']}").json()["stock"]
        assert restored == before

        blocked = client.delete(f"/api/clients/{client_id}")
        assert blocked.status_code == 409

        removed_order = client.delete(f"/api/sales/{order.json()['id']}")
        assert removed_order.status_code == 204
        removed_deal = client.delete(f"/api/deals/{deal_id}")
        assert removed_deal.status_code == 204
        removed_client = client.delete(f"/api/clients/{client_id}")
        assert removed_client.status_code == 204

        detail = client.get("/api/clients/1")
        assert detail.status_code == 200
        assert detail.json()["company"] == "Tiny Tots Boutique"
        assert detail.json()["deals"]

    print("all passed")


if __name__ == "__main__":
    main()
