from functools import wraps
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_user, logout_user, login_required, current_user
from app.extensions import db, login_manager
from app.models.usuario import Usuario

auth_bp = Blueprint("auth", __name__, url_prefix="/auth")

@login_manager.user_loader
def load_user(user_id):
    return Usuario.query.get(int(user_id))


def role_required(*role_names):
    """
    Decorador para restringir el acceso a usuarios que tengan al menos uno de los roles indicados.
    Los Administradores siempre tienen acceso universal.
    """
    def decorator(f):
        @wraps(f)
        @login_required
        def decorated_function(*args, **kwargs):
            if current_user.is_admin:
                return f(*args, **kwargs)
            if not any(current_user.has_role(r) for r in role_names):
                flash("No posee los permisos requeridos para acceder a este recurso.", "danger")
                return redirect(url_for("public.index"))
            return f(*args, **kwargs)
        return decorated_function
    return decorator


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        elif current_user.is_organizer:
            return redirect(url_for("organizador.dashboard"))
        else:
            return redirect(url_for("profesor.dashboard"))

    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        remember = bool(request.form.get("remember"))

        user = Usuario.query.filter_by(email=email).first()

        if user and user.is_active and user.check_password(password):
            login_user(user, remember=remember)
            flash(f"¡Bienvenido/a, {user.nombre}!", "success")
            next_page = request.args.get("next")
            if next_page and next_page.startswith("/"):
                return redirect(next_page)
            if user.is_admin:
                return redirect(url_for("admin.dashboard"))
            elif user.is_organizer:
                return redirect(url_for("organizador.dashboard"))
            else:
                return redirect(url_for("profesor.dashboard"))
        else:
            flash("Correo electrónico o contraseña incorrectos, o cuenta inactiva.", "danger")

    return render_template("auth/login.html")


@auth_bp.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Has cerrado sesión exitosamente.", "info")
    return redirect(url_for("public.index"))


@auth_bp.route("/perfil", methods=["GET", "POST"])
@login_required
def perfil():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        new_password = request.form.get("new_password", "").strip()

        if nombre and apellido:
            current_user.nombre = nombre
            current_user.apellido = apellido
            if new_password:
                if len(new_password) < 6:
                    flash("La contraseña debe tener al menos 6 caracteres.", "warning")
                    return render_template("auth/perfil.html")
                current_user.set_password(new_password)
            db.session.commit()
            flash("Perfil actualizado correctamente.", "success")
        else:
            flash("Nombre y apellido son obligatorios.", "danger")

    return render_template("auth/perfil.html")
