from tests.conftest import login


def test_valid_login_opens_dashboard(client):
    response = login(client)
    assert response.status_code == 200
    assert b"Store dashboard" in response.data


def test_invalid_login_is_rejected(client):
    response = client.post(
        "/login", data={"username": "admin", "password": "wrong"},
        follow_redirects=True,
    )
    assert b"Username or password is incorrect." in response.data


def test_cashier_cannot_open_admin_products(client):
    login(client, "cashier")
    response = client.get("/products/")
    assert response.status_code == 403


def test_cashier_is_redirected_to_billing_from_dashboard(client):
    login(client, "cashier")
    response = client.get("/")
    assert response.status_code == 302
    assert response.headers["Location"].endswith("/billing/")
