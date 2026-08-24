from app.extensions import db

class PeriodoAcademico(db.Model):
    __tablename__ = "periodos_academicos"

    id = db.Column(db.Integer, primary_key=True)
    anio_lectivo = db.Column(db.Integer, nullable=False)  # ej. 2026
    cuatrimestre = db.Column(db.Integer, nullable=False)  # 1 o 2
    fecha_inicio_clases = db.Column(db.Date, nullable=False)
    fecha_fin_clases = db.Column(db.Date, nullable=False)
    fecha_limite_carga_docente = db.Column(db.Date, nullable=True)
    estado = db.Column(
        db.String(30),
        default="CONFIGURACION",
        nullable=False,
    )  # CONFIGURACION, CARGA_DOCENTE, CONCILIACION, PUBLICADO, FINALIZADO

    # Relaciones
    feriados = db.relationship("FeriadoAsueto", back_populates="periodo", cascade="all, delete-orphan")
    cronogramas = db.relationship("Cronograma", back_populates="periodo", cascade="all, delete-orphan")

    @property
    def nombre_display(self):
        return f"{self.anio_lectivo} - {self.cuatrimestre}º Cuatrimestre"

    def __repr__(self):
        return f"<PeriodoAcademico {self.anio_lectivo}-{self.cuatrimestre}C ({self.estado})>"


class FeriadoAsueto(db.Model):
    __tablename__ = "feriados_asuetos"

    id = db.Column(db.Integer, primary_key=True)
    periodo_academico_id = db.Column(db.Integer, db.ForeignKey("periodos_academicos.id", ondelete="CASCADE"), nullable=False)
    fecha = db.Column(db.Date, nullable=False, index=True)
    descripcion = db.Column(db.String(200), nullable=False)
    tipo = db.Column(db.String(50), default="FERIADO_NACIONAL")  # FERIADO_NACIONAL, ASUETO_UNCO, RECESO

    # Relaciones
    periodo = db.relationship("PeriodoAcademico", back_populates="feriados")

    def __repr__(self):
        return f"<FeriadoAsueto {self.fecha} - {self.descripcion}>"
