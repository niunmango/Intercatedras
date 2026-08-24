from datetime import datetime
from app.extensions import db

class TipoEvaluacion(db.Model):
    __tablename__ = "tipos_evaluacion"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(100), nullable=False, unique=True)
    codigo = db.Column(db.String(20), nullable=False, unique=True)  # PARCIAL_1, PARCIAL_2, RECUP_1, RECUP_2, TP_INTEGRADOR, etc.
    es_parcial_principal = db.Column(db.Boolean, default=True)

    def __repr__(self):
        return f"<TipoEvaluacion {self.codigo} - {self.nombre}>"


class Cronograma(db.Model):
    __tablename__ = "cronogramas"

    id = db.Column(db.Integer, primary_key=True)
    periodo_academico_id = db.Column(db.Integer, db.ForeignKey("periodos_academicos.id", ondelete="CASCADE"), nullable=False)
    plan_estudio_id = db.Column(db.Integer, db.ForeignKey("planes_estudio.id", ondelete="CASCADE"), nullable=False)
    anio_cursada = db.Column(db.Integer, nullable=False)  # 1 a 5
    estado = db.Column(
        db.String(30),
        default="BORRADOR",
        nullable=False,
    )  # BORRADOR, EN_REVISION, PUBLICADO, BLOQUEADO
    publicado_por_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    fecha_publicacion = db.Column(db.DateTime, nullable=True)
    observaciones = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relaciones
    periodo = db.relationship("PeriodoAcademico", back_populates="cronogramas")
    plan_estudio = db.relationship("PlanEstudio", back_populates="cronogramas")
    publicador = db.relationship("Usuario", foreign_keys=[publicado_por_id])
    evaluaciones = db.relationship("Evaluacion", back_populates="cronograma", cascade="all, delete-orphan")

    @property
    def titulo(self):
        return f"{self.plan_estudio.carrera.nombre} - {self.anio_cursada}º Año ({self.periodo.nombre_display})"

    def __repr__(self):
        return f"<Cronograma Plan:{self.plan_estudio_id} Año:{self.anio_cursada} ({self.estado})>"


class Evaluacion(db.Model):
    __tablename__ = "evaluaciones"

    id = db.Column(db.Integer, primary_key=True)
    cronograma_id = db.Column(db.Integer, db.ForeignKey("cronogramas.id", ondelete="CASCADE"), nullable=False)
    materia_id = db.Column(db.Integer, db.ForeignKey("materias.id", ondelete="CASCADE"), nullable=False)
    tipo_evaluacion_id = db.Column(db.Integer, db.ForeignKey("tipos_evaluacion.id"), nullable=False)
    fecha_evaluacion = db.Column(db.Date, nullable=False, index=True)
    hora_inicio = db.Column(db.Time, nullable=True)
    hora_fin = db.Column(db.Time, nullable=True)
    modalidad = db.Column(db.String(50), default="Presencial")  # Presencial, Virtual, Mixta
    aula = db.Column(db.String(100), nullable=True)
    observaciones = db.Column(db.Text, nullable=True)
    creado_por_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    estado = db.Column(
        db.String(30),
        default="PROPUESTA",
        nullable=False,
    )  # PROPUESTA, APROBADA, EN_CONFLICTO, OBSERVADA
    conflicto_detalle = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relaciones
    cronograma = db.relationship("Cronograma", back_populates="evaluaciones")
    materia = db.relationship("Materia", back_populates="evaluaciones")
    tipo_evaluacion = db.relationship("TipoEvaluacion")
    creador = db.relationship("Usuario", foreign_keys=[creado_por_id])
    historial = db.relationship("HistorialCambio", back_populates="evaluacion", cascade="all, delete-orphan", order_by="desc(HistorialCambio.timestamp)")

    def __repr__(self):
        return f"<Evaluacion {self.materia.nombre} - {self.tipo_evaluacion.nombre} ({self.fecha_evaluacion})>"


class HistorialCambio(db.Model):
    __tablename__ = "historial_cambios"

    id = db.Column(db.Integer, primary_key=True)
    evaluacion_id = db.Column(db.Integer, db.ForeignKey("evaluaciones.id", ondelete="CASCADE"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)
    fecha_anterior = db.Column(db.Date, nullable=True)
    fecha_nueva = db.Column(db.Date, nullable=False)
    motivo = db.Column(db.Text, nullable=False)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relaciones
    evaluacion = db.relationship("Evaluacion", back_populates="historial")
    usuario = db.relationship("Usuario")

    def __repr__(self):
        return f"<HistorialCambio Eval:{self.evaluacion_id} {self.fecha_anterior} -> {self.fecha_nueva}>"
