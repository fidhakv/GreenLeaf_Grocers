from decimal import Decimal

import pytest

from app.extensions import db
from app.models import Product, Sale, User
from app.services.billing_service import create_sale
from tests.conftest import login


def test_bill_deducts_stock_and_applies_discount(app, product):
    with app.app_context():
        user = User.query.filter_by(username="cashier").one()
        item = db.session.get(Product, product)
        sale = create_sale(user, [(item.product_id, 2)], "10")
        assert item.stock_qty == 18
        assert sale.subtotal == Decimal("20.00")
        assert sale.discount_amount == Decimal("2.00")
        assert sale.total_amount == Decimal("18.00")


def test_insufficient_stock_does_not_create_sale(app, product):
    with app.app_context():
        user = User.query.filter_by(username="cashier").one()
        with pytest.raises(ValueError, match="Not enough stock"):
            create_sale(user, [(product, 21)])
        assert Sale.query.count() == 0
        assert db.session.get(Product, product).stock_qty == 20


def test_negative_quantity_is_rejected(app, product):
    with app.app_context():
        user = User.query.filter_by(username="cashier").one()
        with pytest.raises(ValueError, match="greater than zero"):
            create_sale(user, [(product, -2)])


def test_discount_over_100_is_rejected(app, product):
    with app.app_context():
        user = User.query.filter_by(username="cashier").one()
        with pytest.raises(ValueError, match="between 0 and 100"):
            create_sale(user, [(product, 1)], "100.01")


def test_cashier_can_submit_bill(client, product):
    login(client, "cashier")
    response = client.post(
        "/billing/",
        data={"product_id": str(product), "quantity": "2", "discount_percent": "0"},
        follow_redirects=True,
    )
    assert response.status_code == 200
    assert b"Bill #1" in response.data
