from datetime import date, timedelta
from decimal import Decimal

import pandas as pd
from sqlalchemy import func

from app.extensions import db
from app.models import Product, Sale, SaleItem


def dashboard_metrics(start_date=None, end_date=None):
    query = Sale.query
    if start_date:
        query = query.filter(Sale.sale_date >= start_date)
    if end_date:
        query = query.filter(Sale.sale_date <= end_date)
    sales = query.all()
    revenue = sum((Decimal(s.total_amount) for s in sales), Decimal("0.00"))
    bills = len(sales)
    low_stock = Product.query.filter(Product.stock_qty <= Product.reorder_level).count()
    net_line_revenue = (
        SaleItem.quantity * SaleItem.price * (100 - Sale.discount_percent) / 100
    )
    category_query = (
        db.session.query(Product.category, func.sum(net_line_revenue))
        .join(SaleItem, SaleItem.product_id == Product.product_id)
        .join(Sale, Sale.sale_id == SaleItem.sale_id)
    )
    if start_date:
        category_query = category_query.filter(Sale.sale_date >= start_date)
    if end_date:
        category_query = category_query.filter(Sale.sale_date <= end_date)
    category_sales = category_query.group_by(Product.category).all()
    top_category, category_revenue = (None, Decimal("0.00"))
    if category_sales:
        top_category, amount = max(category_sales, key=lambda row: row[1] or 0)
        category_revenue = Decimal(str(amount or 0))
    category_share = (
        float(category_revenue / revenue * 100) if revenue else 0
    )
    return {
        "revenue": revenue,
        "bills": bills,
        "average_bill": (revenue / bills if bills else Decimal("0.00")),
        "low_stock": low_stock,
        "top_category": top_category or "—",
        "top_category_share": category_share,
    }


def report_data(start_date=None, end_date=None, view="revenue"):
    start_date = start_date or date.today() - timedelta(days=29)
    end_date = end_date or date.today()
    rows = (
        db.session.query(
            Sale.sale_date,
            SaleItem.product_id,
            Product.name,
            Product.category,
            SaleItem.quantity,
            SaleItem.price,
            Sale.discount_percent,
        )
        .join(SaleItem, SaleItem.sale_id == Sale.sale_id)
        .join(Product, Product.product_id == SaleItem.product_id)
        .filter(Sale.sale_date >= start_date, Sale.sale_date <= end_date)
        .all()
    )
    frame = pd.DataFrame(
        rows,
        columns=[
            "date", "product_id", "product", "category", "quantity", "price",
            "discount_percent",
        ],
    )
    if frame.empty:
        return {
            "start_date": start_date,
            "end_date": end_date,
            "daily": [],
            "monthly": [],
            "top_products": [],
            "categories": [],
            "slow_moving": slow_moving_products(end_date),
        }

    frame["revenue"] = (
        frame["quantity"] * frame["price"].astype(float)
        * (1 - frame["discount_percent"].astype(float) / 100)
    )
    value_column = "revenue" if view == "revenue" else "quantity"
    daily = (
        frame.groupby("date")[value_column].sum().sort_index().reset_index()
    )
    daily_rows = [
        {"label": str(row.date), "value": round(float(row[value_column]), 2)}
        for _, row in daily.iterrows()
    ]
    monthly = frame.assign(month=frame["date"].map(lambda day: day.strftime("%Y-%m")))
    monthly = monthly.groupby("month")["revenue"].sum().sort_index()
    top = (
        frame.groupby("product")[value_column]
        .sum()
        .sort_values(ascending=False)
        .head(10)
    )
    category = frame.groupby("category")["revenue"].sum().sort_values(ascending=False)
    return {
        "start_date": start_date,
        "end_date": end_date,
        "daily": daily_rows,
        "monthly": [
            {"label": str(label), "value": round(float(value), 2)}
            for label, value in monthly.items()
        ],
        "top_products": [
            {"label": str(label), "value": round(float(value), 2)}
            for label, value in top.items()
        ],
        "categories": [
            {"label": str(label), "value": round(float(value), 2)}
            for label, value in category.items()
        ],
        "slow_moving": slow_moving_products(end_date),
    }


def slow_moving_products(as_of=None):
    as_of = as_of or date.today()
    cutoff = as_of - timedelta(days=30)
    last_sold = (
        db.session.query(
            SaleItem.product_id, func.max(Sale.sale_date).label("last_sold")
        )
        .join(Sale, Sale.sale_id == SaleItem.sale_id)
        .group_by(SaleItem.product_id)
        .subquery()
    )
    rows = (
        db.session.query(Product, last_sold.c.last_sold)
        .outerjoin(last_sold, Product.product_id == last_sold.c.product_id)
        .filter(
            Product.stock_qty > 0,
            (last_sold.c.last_sold.is_(None)) | (last_sold.c.last_sold <= cutoff),
        )
        .order_by(Product.name)
        .all()
    )
    return [
        {
            "name": product.name,
            "category": product.category,
            "stock": product.stock_qty,
            "last_sold": last_sold_date,
        }
        for product, last_sold_date in rows
    ]
