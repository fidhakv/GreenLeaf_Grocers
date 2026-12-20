import csv
import io

from flask import (
    Blueprint, Response, flash, redirect, render_template, request, url_for
)
from sqlalchemy import or_

from app.extensions import db
from app.models import Product, Supplier
from app.utils.decorators import roles_required
from app.utils.validators import parse_expiry, parse_nonnegative_int, parse_price

products_bp = Blueprint("products", __name__)


def _product_from_form(product):
    name = request.form.get("name", "").strip()
    category = request.form.get("category", "").strip()
    if not name or not category:
        raise ValueError("Product name and category are required.")
    product.name = name
    product.category = category
    product.unit_price = parse_price(request.form.get("unit_price"))
    product.stock_qty = parse_nonnegative_int(
        request.form.get("stock_qty"), "Stock quantity"
    )
    product.reorder_level = parse_nonnegative_int(
        request.form.get("reorder_level"), "Reorder level"
    )
    product.expiry_date = parse_expiry(request.form.get("expiry_date"))
    supplier_id = request.form.get("supplier_id") or None
    if supplier_id:
        try:
            product.supplier_id = int(supplier_id)
        except ValueError:
            raise ValueError("Select a valid supplier.")
        if not db.session.get(Supplier, product.supplier_id):
            raise ValueError("Selected supplier does not exist.")
    else:
        product.supplier_id = None


@products_bp.get("/")
@roles_required("admin")
def index():
    search = request.args.get("q", "").strip()
    category = request.args.get("category", "").strip()
    query = Product.query
    if search:
        query = query.filter(
            or_(Product.name.ilike(f"%{search}%"), Product.category.ilike(f"%{search}%"))
        )
    if category:
        query = query.filter_by(category=category)
    products = query.order_by(Product.name).all()
    categories = [row[0] for row in db.session.query(Product.category).distinct().all()]
    return render_template(
        "products.html", products=products, categories=categories,
        search=search, selected_category=category,
    )


@products_bp.route("/new", methods=["GET", "POST"])
@roles_required("admin")
def create():
    product = Product()
    if request.method == "POST":
        try:
            _product_from_form(product)
            db.session.add(product)
            db.session.commit()
            flash("Product created.", "success")
            return redirect(url_for("products.index"))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    return render_template(
        "product_form.html", product=product, suppliers=Supplier.query.order_by(Supplier.name).all()
    )


@products_bp.route("/<int:product_id>/edit", methods=["GET", "POST"])
@roles_required("admin")
def edit(product_id):
    product = db.get_or_404(Product, product_id)
    if request.method == "POST":
        try:
            _product_from_form(product)
            db.session.commit()
            flash("Product updated.", "success")
            return redirect(url_for("products.index"))
        except ValueError as exc:
            db.session.rollback()
            flash(str(exc), "danger")
    return render_template(
        "product_form.html", product=product, suppliers=Supplier.query.order_by(Supplier.name).all()
    )


@products_bp.post("/<int:product_id>/delete")
@roles_required("admin")
def delete(product_id):
    product = db.get_or_404(Product, product_id)
    if product.sale_items:
        flash("A product with sales history cannot be deleted.", "warning")
    else:
        db.session.delete(product)
        db.session.commit()
        flash("Product deleted.", "success")
    return redirect(url_for("products.index"))


@products_bp.route("/import", methods=["GET", "POST"])
@roles_required("admin")
def import_csv():
    if request.method == "POST":
        upload = request.files.get("file")
        if not upload or not upload.filename.lower().endswith(".csv"):
            flash("Choose a CSV file to import.", "danger")
            return redirect(url_for("products.import_csv"))
        try:
            text = io.TextIOWrapper(upload.stream, encoding="utf-8-sig", newline="")
            reader = csv.DictReader(text)
            required = {"name", "category", "unit_price", "stock_qty", "reorder_level"}
            if not reader.fieldnames or not required.issubset(set(reader.fieldnames)):
                raise ValueError("CSV needs columns: " + ", ".join(sorted(required)))
            count = 0
            for row in reader:
                product = Product()
                product.name = (row.get("name") or "").strip()
                product.category = (row.get("category") or "").strip()
                if not product.name or not product.category:
                    raise ValueError("Every row needs a product name and category.")
                product.unit_price = parse_price(row["unit_price"])
                product.stock_qty = parse_nonnegative_int(row["stock_qty"], "Stock quantity")
                product.reorder_level = parse_nonnegative_int(
                    row["reorder_level"], "Reorder level"
                )
                product.expiry_date = parse_expiry(row.get("expiry_date", ""))
                db.session.add(product)
                count += 1
            if not count:
                raise ValueError("The CSV contains no product rows.")
            db.session.commit()
            flash(f"Imported {count} products.", "success")
            return redirect(url_for("products.index"))
        except (ValueError, UnicodeDecodeError, csv.Error) as exc:
            db.session.rollback()
            flash(f"Import failed: {exc}", "danger")
    return render_template("product_import.html")


@products_bp.get("/export.csv")
@roles_required("admin")
def export_csv():
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        ["product_id", "name", "category", "unit_price", "stock_qty",
         "reorder_level", "expiry_date", "supplier"]
    )
    for product in Product.query.order_by(Product.name):
        writer.writerow(
            [product.product_id, product.name, product.category, product.unit_price,
             product.stock_qty, product.reorder_level, product.expiry_date or "",
             product.supplier.name if product.supplier else ""]
        )
    return Response(
        output.getvalue(), mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=products.csv"},
    )
