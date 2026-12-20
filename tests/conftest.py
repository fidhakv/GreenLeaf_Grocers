import pytest

from app import create_app
from app.extensions import db
from app.models import Product, User


@pytest.fixture
def app(tmp_path):
    database = tmp_path / "test.db"
    application = create_app(
        {
            "TESTING": True,
            "SECRET_KEY": "test-key",
            "SQLALCHEMY_DATABASE_URI": f"sqlite:///{database.as_posix()}",
        }
    )
    with application.app_context():
        db.drop_all()
        db.create_all()
        admin = User(username="admin", role="admin")
        admin.set_password("secret")
        cashier = User(username="cashier", role="cashier")
        cashier.set_password("secret")
        db.session.add_all([admin, cashier])
        db.session.commit()
    yield application
    with application.app_context():
        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()


@pytest.fixture
def product(app):
    with app.app_context():
        item = Product(
            name="Apples", category="Produce", unit_price=10,
            stock_qty=20, reorder_level=5,
        )
        db.session.add(item)
        db.session.commit()
        return item.product_id


def login(client, username="admin", password="secret"):
    return client.post(
        "/login", data={"username": username, "password": password},
        follow_redirects=True,
    )
