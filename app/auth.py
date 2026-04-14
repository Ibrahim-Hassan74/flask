from flask import Blueprint, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from .extensions import limiter
from .models import User

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
@limiter.limit("5 per minute")
def index():
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for("auth.welcome"))

    error = None
    if request.method == "POST":
        username = request.form.get("username")
        password = request.form.get("password")

        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for("auth.welcome"))

        error = "Invalid credentials. Please try again."

    return render_template(
        "login.html",
        error=error,
        username=request.form.get("username", ""),
    )


@auth_bp.route("/welcome")
@login_required
@limiter.limit("5 per minute")
def welcome():
    return render_template("welcome.html", username=current_user.username)


@auth_bp.route("/logout")
@login_required
@limiter.limit("5 per minute")
def logout():
    logout_user()
    return redirect(url_for("auth.login"))
