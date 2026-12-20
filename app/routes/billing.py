import io

from flask import (
    Blueprint, abort, flash, redirect, render_template, request, send_file, url_for
)
from flask_login import current_user
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.models import Product, Sale
from app.services.billing_service import create_sale
from app.utils.decorators import roles_required

billing_bp = Blueprint("billing", __name__)


@billing_bp.route("/", methods=["GET", "POST"])
@roles_required("admin", "cashier")
def checkout():
    if request.method == "POST":
        product_ids = request.form.getlist("product_id")
        quantities = request.form.getlist("quantity")
        try:
            if len(product_ids) != len(quantities):
                raise ValueError("Each selected product needs a quantity.")
            sale = create_sale(
                current_user, list(zip(product_ids, quantities)),
                request.form.get("discount_percent", "0"),
            )
            flash(f"Bill #{sale.sale_id} completed.", "success")
            return redirect(url_for("billing.receipt", sale_id=sale.sale_id))
        except ValueError as exc:
            flash(str(exc), "danger")
    products = Product.query.filter(Product.stock_qty > 0).order_by(Product.name).all()
    return render_template("billing.html", products=products)


@billing_bp.get("/<int:sale_id>")
@roles_required("admin", "cashier")
def receipt(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    if current_user.role != "admin" and sale.user_id != current_user.id:
        abort(403)
    return render_template("receipt.html", sale=sale)


@billing_bp.get("/<int:sale_id>/pdf")
@roles_required("admin", "cashier")
def receipt_pdf(sale_id):
    sale = Sale.query.get_or_404(sale_id)
    if current_user.role != "admin" and sale.user_id != current_user.id:
        abort(403)
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    pdf.setTitle(f"GreenLeaf bill {sale.sale_id}")
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(50, 790, "GreenLeaf Grocers")
    pdf.setFont("Helvetica", 11)
    pdf.drawString(50, 765, f"Bill #{sale.sale_id}  |  {sale.sale_date} {sale.sale_time}")
    pdf.drawString(50, 748, f"Cashier: {sale.user.username}")
    y = 710
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(50, y, "Product")
    pdf.drawString(340, y, "Qty")
    pdf.drawString(390, y, "Unit price")
    pdf.drawString(490, y, "Amount")
    y -= 18
    pdf.setFont("Helvetica", 10)
    for item in sale.items:
        pdf.drawString(50, y, item.product.name[:42])
        pdf.drawRightString(370, y, str(item.quantity))
        pdf.drawRightString(460, y, f"Rs. {item.price:.2f}")
        pdf.drawRightString(550, y, f"Rs. {item.price * item.quantity:.2f}")
        y -= 18
        if y < 100:
            pdf.showPage()
            y = 790
    y -= 10
    pdf.drawRightString(550, y, f"Subtotal: Rs. {sale.subtotal:.2f}")
    y -= 18
    pdf.drawRightString(
        550, y, f"Discount ({sale.discount_percent}%): Rs. {sale.discount_amount:.2f}"
    )
    y -= 20
    pdf.setFont("Helvetica-Bold", 12)
    pdf.drawRightString(550, y, f"Total: Rs. {sale.total_amount:.2f}")
    pdf.save()
    buffer.seek(0)
    return send_file(
        buffer, as_attachment=True, download_name=f"bill-{sale.sale_id}.pdf",
        mimetype="application/pdf",
    )
