from app.extensions import db


class Supplier(db.Model):
    __tablename__ = "suppliers"

    supplier_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(120), unique=True, nullable=False)
    phone = db.Column(db.String(40))
    email = db.Column(db.String(120))
    products = db.relationship("Product", back_populates="supplier")
