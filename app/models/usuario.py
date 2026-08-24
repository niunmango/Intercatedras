from datetime import datetime
import bcrypt
from flask_login import UserMixin
from app.extensions import db

usuario_roles = db.Table(
    "usuario_roles",
    db.Column("usuario_id", db.Integer, db.ForeignKey("usuarios.id", ondelete="CASCADE"), primary_key=True),
    db.Column("rol_id", db.Integer, db.ForeignKey("roles.id", ondelete="CASCADE"), primary_key=True),
)

class Rol(db.Model):
    __tablename__ = "roles"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(50), unique=True, nullable=False)  # ADMIN, ORGANIZADOR, PROFESOR
    descripcion = db.Column(db.String(255), nullable=True)

    def __repr__(self):
        return f"<Rol {self.nombre}>"


class Usuario(UserMixin, db.Model):
    __tablename__ = "usuarios"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False)
    apellido = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    departamento_id = db.Column(db.Integer, db.ForeignKey("departamentos.id", ondelete="SET NULL"), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relaciones
    roles = db.relationship("Rol", secondary=usuario_roles, lazy="joined", backref=db.backref("usuarios", lazy="dynamic"))
    departamento = db.relationship("Departamento", foreign_keys=[departamento_id], backref="usuarios")
    catedras = db.relationship("CatedraDocente", back_populates="docente", cascade="all, delete-orphan")

    def set_password(self, password: str):
        salt = bcrypt.gensalt()
        self.password_hash = bcrypt.hashpw(password.encode("utf-8"), salt).decode("utf-8")

    def check_password(self, password: str) -> bool:
        if not self.password_hash:
            return False
        return bcrypt.checkpw(password.encode("utf-8"), self.password_hash.encode("utf-8"))

    @property
    def nombre_completo(self):
        return f"{self.nombre} {self.apellido}"

    def has_role(self, role_name: str) -> bool:
        return any(r.nombre.upper() == role_name.upper() for r in self.roles)

    @property
    def is_admin(self) -> bool:
        return self.has_role("ADMIN")

    @property
    def is_organizer(self) -> bool:
        return self.has_role("ORGANIZADOR") or self.is_admin

    @property
    def is_professor(self) -> bool:
        return self.has_role("PROFESOR")

    def __repr__(self):
        return f"<Usuario {self.email} ({self.nombre_completo})>"
