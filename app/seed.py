import os

from .extensions import db
from .models import User


def seed_users():
    _seed_user(
        username=os.getenv("ADMIN_USERNAME"),
        password=os.getenv("ADMIN_PASSWORD"),
        role="admin",
    )
    _seed_user(
        username=os.getenv("USER_USERNAME"),
        password=os.getenv("USER_PASSWORD"),
        role="user",
    )


def _seed_user(username, password, role):
    if not username or not password:
        return

    existing_user = User.query.filter_by(username=username).first()
    if existing_user:
        return

    user = User(username=username, role=role)
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
