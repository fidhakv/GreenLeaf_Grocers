import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from werkzeug.security import generate_password_hash

from app import create_app
from app.extensions import db
from app.models import Product, Sale, SaleItem, Supplier, User

random.seed(42)
CATEGORIES = {
    "Produce": ["Apples", "Bananas", "Tomatoes", "Potatoes", "Carrots", "Spinach", "Onions", "Oranges"],
    "Dairy": ["Milk", "Yogurt", "Cheddar", "Butter", "Cream", "Paneer"],
    "Bakery": ["Bread", "Bagels", "Croissants", "Muffins", "Pita"],
    "Beverages": ["Orange Juice", "Tea", "Coffee", "Mineral Water", "Lemonade"],
    "Pantry": ["Rice", "Lentils", "Pasta", "Olive Oil", "Flour", "Cereal", "Sugar", "Salt"],
    "Snacks": ["Granola Bar", "Crackers", "Chips", "Trail Mix", "Cookies"],
}


def seed():
    app = create_app()
    with app.app_context():
        if User.query.first():
            print("Database already contains users; no data was changed.")
            return

        admin = User(username="admin", role="admin")
        admin.set_password("admin123")
        cashier = User(username="cashier", role="cashier")
        cashier.set_password("cashier123")
        db.session.add_all([admin, cashier])

        suppliers = []
        for index in range(1, 7):
            supplier = Supplier(
                name=f"GreenLeaf Supplier {index}",
                phone=f"+91 90000 000{index}",
                email=f"supplier{index}@example.test",
            )
            suppliers.append(supplier)
        db.session.add_all(suppliers)
        db.session.flush()

        products = []
        for index in range(60):
            category = list(CATEGORIES)[index % len(CATEGORIES)]
            base = CATEGORIES[category][index % len(CATEGORIES[category])]
            product = Product(
                name=f"{base} {index // len(CATEGORIES[category]) + 1}",
                category=category,
                unit_price=Decimal(str(random.randint(20, 600))).quantize(Decimal("0.01")),
                stock_qty=random.randint(140, 320),
                reorder_level=random.randint(12, 35),
                expiry_date=date.today() + timedelta(days=random.randint(-5, 180))
                if category in ("Produce", "Dairy", "Bakery")
                else None,
                supplier=random.choice(suppliers),
            )
            products.append(product)
        db.session.add_all(products)
        db.session.flush()

        now = date.today()
        for _ in range(520):
            sale_day = now - timedelta(days=random.randint(0, 179))
            chosen = random.sample(products, random.randint(1, 4))
            sale = Sale(
                sale_date=sale_day,
                sale_time=time(random.randint(8, 20), random.randint(0, 59)),
                user=random.choice([admin, cashier]),
                subtotal=Decimal("0.00"),
                discount_percent=Decimal("0.00"),
                discount_amount=Decimal("0.00"),
                total_amount=Decimal("0.00"),
                created_at=datetime.combine(sale_day, time(12, 0)),
            )
            subtotal = Decimal("0.00")
            for product in chosen:
                quantity = random.randint(1, 3)
                sale.items.append(
                    SaleItem(product=product, quantity=quantity, price=product.unit_price)
                )
                product.stock_qty = max(0, product.stock_qty - quantity)
                subtotal += product.unit_price * quantity
            sale.subtotal = subtotal
            sale.total_amount = subtotal
            db.session.add(sale)
        db.session.commit()
        print("Seeded 2 users, 6 suppliers, 60 products, and 520 sales.")
        print("Admin: admin / admin123")
        print("Cashier: cashier / cashier123")


if __name__ == "__main__":
    seed()
