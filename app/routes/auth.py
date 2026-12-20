from urllib.parse import urlsplit

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_user, logout_user

from app.extensions import db
from app.models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        destination = (
            "billing.checkout"
            if current_user.role == "cashier"
            else "main.dashboard"
        )
        return redirect(url_for(destination))
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        user = db.session.execute(
            db.select(User).filter_by(username=username)
        ).scalar_one_or_none()
        if user and user.check_password(password):
            login_user(user)
            if user.role == "cashier":
                return redirect(url_for("billing.checkout"))
            next_url = request.args.get("next", "")
            parsed_next = urlsplit(next_url)
            if (
                parsed_next.scheme
                or parsed_next.netloc
                or not next_url.startswith("/")
                or next_url.startswith(("//", "/\\"))
            ):
                next_url = url_for("main.dashboard")
            return redirect(next_url)
        flash("Username or password is incorrect.", "danger")
    return render_template("login.html")


@auth_bp.post("/logout")
def logout():
    if current_user.is_authenticated:
        logout_user()
    return redirect(url_for("auth.login"))
