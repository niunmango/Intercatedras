import os
import socket
from pathlib import Path
from dotenv import load_dotenv

basedir = Path(__file__).resolve().parent.parent
load_dotenv(basedir / ".env")

def resolve_db_host(host, port=3306):
    if not host or host in ("localhost", "127.0.0.1"):
        return host
    try:
        socket.gethostbyname(host)
        return host
    except Exception:
        for fallback in ["host.containers.internal", "10.89.1.1", "10.88.0.1", "127.0.0.1"]:
            try:
                s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                s.settimeout(1)
                s.connect((fallback, int(port)))
                s.close()
                return fallback
            except Exception:
                pass
    return host

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "curzas-intercatedras-secret-key-2026")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    WTF_CSRF_ENABLED = True

    # Base de datos
    DB_USER = os.environ.get("DB_USER", "intercatedras_user")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "intercatedras_pass")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_NAME = os.environ.get("DB_NAME", "intercatedras_db")
    DB_HOST = resolve_db_host(os.environ.get("DB_HOST", "db"), DB_PORT)

    DATABASE_URL = os.environ.get("DATABASE_URL")
    if DATABASE_URL:
        SQLALCHEMY_DATABASE_URI = DATABASE_URL
    elif os.environ.get("USE_SQLITE", "0") == "1":
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{basedir / 'intercatedras.db'}"
    else:
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}?charset=utf8mb4"
        )


class DevelopmentConfig(Config):
    DEBUG = True


class ProductionConfig(Config):
    DEBUG = False


class TestingConfig(Config):
    TESTING = True
    WTF_CSRF_ENABLED = False
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
    "default": DevelopmentConfig,
}
