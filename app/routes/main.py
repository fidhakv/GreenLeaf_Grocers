from datetime import date, timedelta

from flask import Blueprint, redirect, render_template, url_for
from flask_login import current_user

from app.models import Product
from app.services.report_service import dashboard_metrics
from app.utils.decorators import roles_required

main_bp = Blueprint("main", __name__)


@main_bp.get("/")
@roles_required("admin", "cashier")
def dashboard():
    if current_user.role == "cashier":
        return redirect(url_for("billing.checkout"))
    today = date.today()
    metrics = dashboard_metrics(today, today)
    low_stock = (
        Product.query.filter(Product.stock_qty <= Product.reorder_level)
        .order_by(Product.stock_qty)
        .limit(8)
        .all()
    )
    expiry = (
        Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date >= today,
            Product.expiry_date <= today + timedelta(days=15),
        )
        .order_by(Product.expiry_date)
        .limit(8)
        .all()
    )
    return render_template(
        "dashboard.html", metrics=metrics, low_stock=low_stock, expiry=expiry,
        today=today,
    )
