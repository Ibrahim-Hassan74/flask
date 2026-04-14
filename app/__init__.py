from flask import Flask
from dotenv import load_dotenv

from .admin import admin_bp
from .auth import auth_bp
from .extensions import db, limiter, login_manager, migrate
from .seed import seed_users


def create_app():
    load_dotenv()

    app = Flask(__name__, template_folder="../templates")
    app.config.from_object("app.config.Config")

    db.init_app(app)
    migrate.init_app(app, db)
    login_manager.init_app(app)
    limiter.init_app(app)

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)

    with app.app_context():
        db.create_all()
        seed_users()

    return app
