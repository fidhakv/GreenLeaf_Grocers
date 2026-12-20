from datetime import date, datetime
from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

from app.extensions import db
from app.models import Product, Sale, SaleItem

CENT = Decimal("0.01")


def create_sale(user, line_items, discount_percent=0):
    if not line_items:
        raise ValueError("Add at least one product to the bill.")

    try:
        discount = Decimal(str(discount_percent))
    except (InvalidOperation, TypeError, ValueError) as exc:
        raise ValueError("Discount must be a number from 0 to 100.") from exc
    if not discount.is_finite() or discount < 0 or discount > 100:
        raise ValueError("Discount must be between 0 and 100.")

    quantities = {}
    for product_id, quantity in line_items:
        try:
            product_id, quantity = int(product_id), int(quantity)
        except (TypeError, ValueError):
            raise ValueError("Product and quantity must be valid whole numbers.")
        if quantity <= 0:
            raise ValueError("Every quantity must be greater than zero.")
        quantities[product_id] = quantities.get(product_id, 0) + quantity

    products = {
        product.product_id: product
        for product in Product.query.filter(Product.product_id.in_(quantities)).all()
    }
    if len(products) != len(quantities):
        raise ValueError("One or more selected products could not be found.")
    for product_id, quantity in quantities.items():
        if products[product_id].stock_qty < quantity:
            raise ValueError(
                f"Not enough stock for {products[product_id].name} "
                f"(available: {products[product_id].stock_qty})."
            )

    subtotal = sum(
        (Decimal(products[product_id].unit_price) * quantity
         for product_id, quantity in quantities.items()),
        Decimal("0.00"),
    ).quantize(CENT, rounding=ROUND_HALF_UP)
    discount_amount = (subtotal * discount / Decimal("100")).quantize(
        CENT, rounding=ROUND_HALF_UP
    )
    total = subtotal - discount_amount
    now = datetime.now()

    sale = Sale(
        sale_date=date.today(),
        sale_time=now.time().replace(microsecond=0),
        user=user,
        subtotal=subtotal,
        discount_percent=discount,
        discount_amount=discount_amount,
        total_amount=total,
    )
    for product_id, quantity in quantities.items():
        product = products[product_id]
        product.stock_qty -= quantity
        sale.items.append(
            SaleItem(product=product, quantity=quantity, price=product.unit_price)
        )

    db.session.add(sale)
    db.session.commit()
    return sale
