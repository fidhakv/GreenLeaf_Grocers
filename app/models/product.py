from sqlalchemy import CheckConstraint

from app.extensions import db


class Product(db.Model):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("unit_price > 0", name="positive_product_price"),
        CheckConstraint("stock_qty >= 0", name="nonnegative_product_stock"),
        CheckConstraint("reorder_level >= 0", name="nonnegative_reorder_level"),
    )

    product_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), nullable=False, index=True)
    category = db.Column(db.String(80), nullable=False, index=True)
    unit_price = db.Column(db.Numeric(10, 2), nullable=False)
    stock_qty = db.Column(db.Integer, nullable=False, default=0)
    reorder_level = db.Column(db.Integer, nullable=False, default=5)
    expiry_date = db.Column(db.Date)
    supplier_id = db.Column(db.Integer, db.ForeignKey("suppliers.supplier_id"))
    supplier = db.relationship("Supplier", back_populates="products")
    sale_items = db.relationship("SaleItem", back_populates="product")
