from functools import wraps

from flask import Blueprint, render_template
from flask_login import current_user

from .extensions import limiter, login_manager
from .models import User

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if current_user.role != "admin":
            return "Forbidden", 403
        return f(*args, **kwargs)

    return decorated_function


@admin_bp.route("")
@admin_bp.route("/")
@admin_required
@limiter.limit("5 per minute")
def admin_dashboard():
    return render_template("admin/dashboard.html")


@admin_bp.route("/users")
@admin_required
@limiter.limit("5 per minute")
def admin_users():
    users = User.query.all()
    return render_template("admin/users.html", users=users)


@admin_bp.route("/products")
@admin_required
@limiter.limit("5 per minute")
def admin_products():
    return render_template("admin/products.html")
