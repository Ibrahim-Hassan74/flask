from flask import Flask, render_template, request, redirect, url_for, session
import os
from dotenv import load_dotenv
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager, UserMixin, login_user, logout_user, login_required, current_user
from functools import wraps
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

app = Flask(__name__)
load_dotenv()
app.secret_key = os.getenv('FLASK_SECRET_KEY', 'super_secret_minishop_key')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///estorex.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Initialize extensions
db = SQLAlchemy(app)
migrate = Migrate(app, db)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if not current_user.is_authenticated:
            return login_manager.unauthorized()
        if current_user.role != 'admin':
            return "Forbidden", 403
        return f(*args, **kwargs)
    return decorated_function

limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["200 per day", "50 per hour"]
)


class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='user')

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

@login_manager.user_loader
@limiter.limit("5 per minute")
def load_user(user_id):
    return User.query.get(int(user_id))

# Admin seeding
def seed_admin():
    admin_username = os.getenv('ADMIN_USERNAME')
    admin_password = os.getenv('ADMIN_PASSWORD')
    if not admin_username or not admin_password:
        return
    existing = User.query.filter_by(username=admin_username).first()
    if not existing:
        admin_user = User(username=admin_username, role='admin')
        admin_user.set_password(admin_password)
        db.session.add(admin_user)
        db.session.commit()
    user_username = os.getenv('USER_USERNAME')
    user_password = os.getenv('USER_PASSWORD')
    if not user_username or not user_password:
        return
    existing_user = User.query.filter_by(username=user_username).first()
    if not existing_user:
        test_user = User(username=user_username, role='user')
        test_user.set_password(user_password)
        db.session.add(test_user)
        db.session.commit()


# Ensure tables exist and admin is seeded
with app.app_context():
    db.create_all()
    seed_admin()
@app.route('/')
@limiter.limit("5 per minute")
def index():
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
@limiter.limit("5 per minute")
def login():
    if current_user.is_authenticated:
        return redirect(url_for('welcome'))
        
    error = None
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        user = User.query.filter_by(username=username).first()
        if user and user.check_password(password):
            login_user(user)
            return redirect(url_for('welcome'))
        else:
            error = 'Invalid credentials. Please try again.'
            
    return render_template('login.html', error=error, username=request.form.get('username', ''))

@app.route('/welcome')
@login_required
@limiter.limit("5 per minute")
def welcome():
    return render_template('welcome.html', username=current_user.username)

@app.route('/logout')
@login_required
@limiter.limit("5 per minute")
def logout():
    logout_user()
    return redirect(url_for('login'))

# Admin routes
@app.route('/admin')
@admin_required
@limiter.limit("5 per minute")
def admin_dashboard():
    return render_template('admin/dashboard.html')

@app.route('/admin/users')
@admin_required
@limiter.limit("5 per minute")
def admin_users():
    users = User.query.all()
    return render_template('admin/users.html', users=users)

@app.route('/admin/products')
@admin_required
@limiter.limit("5 per minute")
def admin_products():
    return render_template('admin/products.html')
if __name__ == '__main__':
    app.run(debug=True)
