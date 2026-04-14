import os


class Config:
    SECRET_KEY = os.getenv("FLASK_SECRET_KEY", "super_secret_minishop_key")
    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL", "sqlite:///estorex.db")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    RATELIMIT_DEFAULT = "200 per day;50 per hour"
