import os
from datetime import datetime
from flask import Flask
from app.config import config_by_name
from app.extensions import db, login_manager, csrf

def create_app(config_name=None):
    if config_name is None:
        config_name = os.environ.get("FLASK_ENV", "development")

    app = Flask(__name__)
    app.config.from_object(config_by_name.get(config_name, config_by_name["default"]))

    # Inicializar extensiones
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)

    # Context processors globales para plantillas Jinja2
    @app.context_processor
    def inject_global_vars():
        return {
            "current_year": datetime.utcnow().year,
            "now": datetime.utcnow(),
            "app_name": "Sistema Intercátedras CURZAS",
        }

    # Filtros personalizados de Jinja2
    @app.template_filter("fecha_ar")
    def fecha_ar_filter(value):
        if not value:
            return ""
        if isinstance(value, str):
            try:
                value = datetime.strptime(value, "%Y-%m-%d").date()
            except ValueError:
                return value
        return value.strftime("%d/%m/%Y")

    @app.template_filter("hora_ar")
    def hora_ar_filter(value):
        if not value:
            return ""
        return value.strftime("%H:%M")

    # Registrar blueprints
    from app.routes.auth import auth_bp
    from app.routes.public import public_bp
    from app.routes.profesor import profesor_bp
    from app.routes.organizador import organizador_bp
    from app.routes.admin import admin_bp

    app.register_blueprint(public_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(profesor_bp)
    app.register_blueprint(organizador_bp)
    app.register_blueprint(admin_bp)

    return app
