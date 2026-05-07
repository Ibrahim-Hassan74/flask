import os
import sqlite3
from functools import wraps

from flask import Flask, abort, redirect, render_template, request, url_for, session
from datetime import datetime, timedelta
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from flask_login import (
    current_user,
    login_required,
)
from werkzeug.security import check_password_hash, generate_password_hash
from flask_wtf.csrf import CSRFProtect


app = Flask(__name__)
csrf = CSRFProtect(app)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "super_secret_minishop_key")

app.config["SESSION_COOKIE_HTTPONLY"] = True
app.config["SESSION_COOKIE_SECURE"] = True
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

limiter = Limiter(app=app, key_func=get_remote_address, default_limits=["200 per day" , "50 per hour"])

def init_db():

    conn = sqlite3.connect("estorex.db")

    conn.executescript("""

    CREATE TABLE IF NOT EXISTS USERS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        username TEXT UNIQUE NOT NULL,
        password_hash TEXT NOT NULL,
        role TEXT DEFAULT 'user',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS PRODUCTS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        description TEXT,
        price REAL NOT NULL,
        stock INTEGER DEFAULT 0,
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS ORDERS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        user_id INTEGER NOT NULL,
        total_price REAL NOT NULL,
        status TEXT DEFAULT 'pending',
        created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,

        FOREIGN KEY (user_id)
        REFERENCES USERS(id)
        ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS ORDER_ITEMS (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        order_id INTEGER NOT NULL,
        product_id INTEGER NOT NULL,
        quantity INTEGER NOT NULL,
        price REAL NOT NULL,

        FOREIGN KEY (order_id)
        REFERENCES ORDERS(id)
        ON DELETE CASCADE,

        FOREIGN KEY (product_id)
        REFERENCES PRODUCTS(id)
        ON DELETE CASCADE
    );

    """)

    conn.commit()
    conn.close()
    
init_db()


# Automatically expire inactive user sessions after 30 minutes
app.permanent_session_lifetime = timedelta(minutes=30)

# Refresh session activity timer on every request
@app.before_request
def session_handler():
    session.permanent = True

def db_conn(): 
    conn = sqlite3.connect("estorex.db")
    conn.row_factory = sqlite3.Row
    return conn

@app.route("/register", methods=["GET", "POST"])
def register():
    if(request.method == "GET"):
        return render_template("register.html") 
    
    username = request.form["username"]
    password = request.form["password"]
    db = db_conn()
    user = db.execute("SELECT * FROM USERS WHERE username = ?", (username,)).fetchone()
    if user: 
        return render_template("register.html", error="Username already exists")
    db.execute("INSERT INTO USERS (username, password_hash) VALUES (?, ?)", (username, generate_password_hash(password)))
    db.commit()
    return redirect(url_for("login"))


def is_account_locked(user):
    if "locked_until" in session:
        locked_until = session["locked_until"]
        if locked_until > datetime.now():
            return True
        session.pop("locked_until", None)
        session.pop("failed_attempts", None)
    return False


@app.route("/login", methods=["GET", "POST"])
def login(): 
    if request.method == "GET":
        return render_template("login.html")
    username = request.form["username"]
    password = request.form["password"]
    db = db_conn()
    user = db.execute("SELECT * FROM USERS WHERE username = ?", (username,)).fetchone()
    if user is None:
        return render_template("login.html", error="Invalid username or password")
    
    if is_account_locked(user):
        return render_template("login.html", error="Account is locked. Please try again later.")
    
    if not check_password_hash(user["password_hash"], password): 
        failed_attempts = session.get("failed_attempts", 0) + 1
        session["failed_attempts"] = failed_attempts
        if failed_attempts >= 5:
            session["locked_until"] = datetime.now() + timedelta(minutes=15)
            return render_template("login.html", error="Account is locked due to too many failed login attempts. Please try again later.")
        return render_template("login.html", error="Invalid username or password")
    
    session.clear()
    session["user_id"] = user["id"]
    return redirect(url_for("welcome"))

@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if current_user.is_authenticated and current_user.role == "admin":
            return f(*args, **kwargs)
        abort(403)
    return decorated_function   

@app.route("/admin/dashboard")
@admin_required
@limiter.limit("5 per minute")
def admin_dashboard(): 
    return render_template("admin/dashboard.html")

@app.route("/profile/<user_id>")
@login_required
def profile(user_id):
    if user_id != session['user_id']:
        abort(403)
    db = db_conn()
    user = db.execute("SELECT * FROM USERS WHERE id = ?", (user_id,)).fetchone()
    if user is None:
        abort(404)
    return render_template("profile.html", user=user)

@app.route("/admin/orders/<order_id>")
@login_required
@admin_required
def orders(order_id):
    conn = db_conn()
    order = conn.execute("SELECT * FROM ORDERS WHERE id = ?", (order_id,)).fetchone()
    if order is None:
        abort(404)
    if order["user_id"] != session["user_id"] and not current_user.is_admin:
        abort(403)
    return render_template("order.html", order=order)

@app.errorhandler(403)
def forbidden(error):
    return render_template("403.html"), 403

@app.route("/search")
@login_required
@limiter.limit("10 per minute")
def search_products():

    search_term = request.args.get("q", "").strip()

    # Validate empty input
    if not search_term:
        return render_template(
            "search.html",
            error="Please enter a search term"
        )

    # Validate maximum length
    if len(search_term) > 100:
        return render_template(
            "search.html",
            error="Search term too long (max 100 characters)"
        )

    try:

        db = db_conn()

        # Parameterized query prevents SQL Injection
        products = db.execute(
            """
            SELECT * FROM PRODUCTS
            WHERE name LIKE ?
            """,
            (f"%{search_term}%",)
        ).fetchall()

        return render_template(
            "search.html",
            products=products,
            success=f'Found {len(products)} products matching "{search_term}"'
        )

    except sqlite3.Error:

        return render_template(
            "search.html",
            error="Sorry, search failed. Please try again."
        )