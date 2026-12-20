import csv
import io
from datetime import date, timedelta

from flask import Blueprint, Response, flash, redirect, render_template, request, url_for

from app.models import Product
from app.services.report_service import dashboard_metrics, report_data
from app.utils.decorators import roles_required

reports_bp = Blueprint("reports", __name__)


def _date_arg(value, fallback):
    if not value:
        return fallback
    try:
        return date.fromisoformat(value)
    except ValueError:
        raise ValueError("Enter dates in YYYY-MM-DD format.")


@reports_bp.get("/")
@roles_required("admin")
def index():
    try:
        start = _date_arg(request.args.get("start"), date.today().replace(day=1))
        end = _date_arg(request.args.get("end"), date.today())
        if start > end:
            raise ValueError("Start date must be on or before end date.")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("reports.index"))
    view = request.args.get("view", "revenue")
    if view not in ("revenue", "quantity"):
        view = "revenue"
    data = report_data(start, end, view)
    metrics = dashboard_metrics(start, end)
    low_stock = (
        Product.query.filter(Product.stock_qty <= Product.reorder_level)
        .order_by(Product.stock_qty)
        .all()
    )
    expiry = (
        Product.query.filter(
            Product.expiry_date.isnot(None),
            Product.expiry_date >= date.today(),
            Product.expiry_date <= date.today() + timedelta(days=15),
        )
        .order_by(Product.expiry_date)
        .all()
    )
    return render_template(
        "reports.html", data=data, metrics=metrics, view=view,
        low_stock=low_stock, expiry=expiry,
    )


@reports_bp.get("/export.csv")
@roles_required("admin")
def export_csv():
    try:
        start = _date_arg(request.args.get("start"), date.today().replace(day=1))
        end = _date_arg(request.args.get("end"), date.today())
        if start > end:
            raise ValueError("Start date must be on or before end date.")
    except ValueError as exc:
        flash(str(exc), "danger")
        return redirect(url_for("reports.index"))
    data = report_data(start, end)
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["Report", "Label", "Value"])
    for group in ("daily", "monthly", "top_products", "categories"):
        for row in data[group]:
            writer.writerow([group, row["label"], row["value"]])
    return Response(
        output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=sales-report.csv"},
    )
