from sqlalchemy.exc import OperationalError

from app.database import get_db
from app.main import app


def make_transfer(client, amount=100, customer_id=1, recipient_id=1):
    return client.post(
        "/transfers",
        json={"customerId": customer_id, "recipientId": recipient_id, "amount": amount},
    )


def test_health_ok(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_errors_when_database_is_down(client):
    class BrokenSession:
        def execute(self, *args, **kwargs):
            raise OperationalError("SELECT 1", {}, Exception("database down"))

        def close(self):
            pass

    def broken_db():
        yield BrokenSession()

    app.dependency_overrides[get_db] = broken_db
    response = client.get("/health")
    assert response.status_code == 503


def test_create_transfer_calculates_fee_and_total(client):
    response = make_transfer(client, amount=100)
    assert response.status_code == 201
    body = response.json()
    assert body["amount"] == "100.00"
    assert body["fee"] == "3.00"
    assert body["total"] == "103.00"
    assert body["status"] == "PENDING"


def test_create_transfer_applies_minimum_fee(client):
    body = make_transfer(client, amount=50).json()
    assert body["fee"] == "2.00"
    assert body["total"] == "52.00"


def test_amount_below_minimum_is_rejected(client):
    response = make_transfer(client, amount=9.99)
    assert response.status_code == 400
    assert "between 10 and 1000" in response.json()["detail"]


def test_amount_above_maximum_is_rejected(client):
    assert make_transfer(client, amount=1000.01).status_code == 400


def test_amount_boundaries_are_allowed(client):
    assert make_transfer(client, amount=10).status_code == 201
    assert make_transfer(client, amount=1000).status_code == 201


def test_missing_or_wrong_type_fields_are_rejected(client):
    response = client.post("/transfers", json={"customerId": 1, "amount": "abc"})
    assert response.status_code == 400


def test_unknown_customer_is_rejected(client):
    assert make_transfer(client, customer_id=999).status_code == 400


def test_recipient_of_another_customer_is_rejected(client):
    # Recipient 2 belongs to customer 2, not customer 1
    response = make_transfer(client, customer_id=1, recipient_id=2)
    assert response.status_code == 400


def test_get_transfer(client):
    transfer_id = make_transfer(client).json()["id"]
    response = client.get(f"/transfers/{transfer_id}")
    assert response.status_code == 200
    assert response.json()["id"] == transfer_id


def test_get_missing_transfer_returns_404(client):
    assert client.get("/transfers/12345").status_code == 404


def test_cancel_pending_transfer(client):
    transfer_id = make_transfer(client).json()["id"]
    response = client.patch(f"/transfers/{transfer_id}/cancel")
    assert response.status_code == 200
    assert response.json()["status"] == "CANCELLED"


def test_cancelling_twice_returns_409(client):
    transfer_id = make_transfer(client).json()["id"]
    client.patch(f"/transfers/{transfer_id}/cancel")
    assert client.patch(f"/transfers/{transfer_id}/cancel").status_code == 409


def test_cancel_missing_transfer_returns_404(client):
    assert client.patch("/transfers/12345/cancel").status_code == 404


def test_list_is_newest_first_and_filters_by_status(client):
    first = make_transfer(client, amount=20).json()["id"]
    second = make_transfer(client, amount=30).json()["id"]
    client.patch(f"/transfers/{first}/cancel")

    all_transfers = client.get("/customers/1/transfers").json()
    assert [t["id"] for t in all_transfers] == [second, first]

    pending = client.get("/customers/1/transfers?status=PENDING").json()
    assert [t["id"] for t in pending] == [second]


def test_list_rejects_invalid_status_and_unknown_customer(client):
    assert client.get("/customers/1/transfers?status=BANANA").status_code == 400
    assert client.get("/customers/999/transfers").status_code == 404