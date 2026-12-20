from datetime import date, timedelta

from app.models import Product
from tests.conftest import login


def test_low_stock_is_shown_on_dashboard(client, app):
    with app.app_context():
        from app.extensions import db
        db.session.add(Product(
            name="Low item", category="Pantry", unit_price=2,
            stock_qty=1, reorder_level=5,
        ))
        db.session.commit()
    login(client)
    response = client.get("/")
    assert b"Low item" in response.data


def test_near_expiry_item_is_shown_on_dashboard(client, app):
    with app.app_context():
        from app.extensions import db
        db.session.add(Product(
            name="Expiring item", category="Dairy", unit_price=2,
            stock_qty=10, reorder_level=2, expiry_date=date.today() + timedelta(days=4),
        ))
        db.session.commit()
    login(client)
    response = client.get("/")
    assert b"Expiring item" in response.data


def test_admin_can_open_reports(client):
    login(client)
    response = client.get("/reports/")
    assert response.status_code == 200
    assert b"Sales &amp; inventory reports" in response.data
