from app.models import Product
from tests.conftest import login


def test_admin_can_create_product(client):
    login(client)
    response = client.post(
        "/products/new",
        data={
            "name": "Milk", "category": "Dairy", "unit_price": "3.25",
            "stock_qty": "12", "reorder_level": "4", "expiry_date": "",
            "supplier_id": "",
        },
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Milk" in response.data


def test_negative_stock_is_rejected(client, app):
    login(client)
    response = client.post(
        "/products/new",
        data={
            "name": "Milk", "category": "Dairy", "unit_price": "3.25",
            "stock_qty": "-1", "reorder_level": "4", "expiry_date": "",
            "supplier_id": "",
        },
        follow_redirects=True,
    )
    assert b"Stock quantity cannot be negative." in response.data
    with app.app_context():
        assert Product.query.filter_by(name="Milk").count() == 0


def test_invalid_expiry_date_is_rejected(client):
    login(client)
    response = client.post(
        "/products/new",
        data={
            "name": "Milk", "category": "Dairy", "unit_price": "3.25",
            "stock_qty": "10", "reorder_level": "4", "expiry_date": "not-a-date",
            "supplier_id": "",
        },
        follow_redirects=True,
    )
    assert b"Expiry date must be a valid date." in response.data
