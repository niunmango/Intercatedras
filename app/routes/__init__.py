from app.routes.auth import auth_bp
from app.routes.public import public_bp
from app.routes.profesor import profesor_bp
from app.routes.organizador import organizador_bp
from app.routes.admin import admin_bp

__all__ = [
    "auth_bp",
    "public_bp",
    "profesor_bp",
    "organizador_bp",
    "admin_bp",
]
