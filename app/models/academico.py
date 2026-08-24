from app.extensions import db

class Departamento(db.Model):
    __tablename__ = "departamentos"

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False, unique=True)
    codigo = db.Column(db.String(20), nullable=False, unique=True)
    responsable_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="SET NULL"), nullable=True)

    # Relaciones
    carreras = db.relationship("Carrera", back_populates="departamento", cascade="all, delete-orphan")
    materias = db.relationship("Materia", back_populates="departamento", cascade="all, delete-orphan")
    responsable = db.relationship("Usuario", foreign_keys=[responsable_id])

    def __repr__(self):
        return f"<Departamento {self.codigo} - {self.nombre}>"


class Carrera(db.Model):
    __tablename__ = "carreras"

    id = db.Column(db.Integer, primary_key=True)
    departamento_id = db.Column(db.Integer, db.ForeignKey("departamentos.id", ondelete="CASCADE"), nullable=False)
    nombre = db.Column(db.String(200), nullable=False)
    codigo = db.Column(db.String(20), nullable=False, unique=True)

    # Relaciones
    departamento = db.relationship("Departamento", back_populates="carreras")
    planes = db.relationship("PlanEstudio", back_populates="carrera", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<Carrera {self.codigo} - {self.nombre}>"


class PlanEstudio(db.Model):
    __tablename__ = "planes_estudio"

    id = db.Column(db.Integer, primary_key=True)
    carrera_id = db.Column(db.Integer, db.ForeignKey("carreras.id", ondelete="CASCADE"), nullable=False)
    codigo_plan = db.Column(db.String(50), nullable=False)  # ej. "2020", "Ord. 045/2021"
    intervalo_horas_min = db.Column(db.Integer, default=48, nullable=False)  # 48 o 72 según Art. 2 Ord 1111/25
    activo = db.Column(db.Boolean, default=True, nullable=False)

    # Relaciones
    carrera = db.relationship("Carrera", back_populates="planes")
    materias_asociadas = db.relationship("PlanMateria", back_populates="plan_estudio", cascade="all, delete-orphan")
    cronogramas = db.relationship("Cronograma", back_populates="plan_estudio", cascade="all, delete-orphan")

    @property
    def nombre_completo(self):
        return f"{self.carrera.nombre} (Plan {self.codigo_plan})"

    def __repr__(self):
        return f"<PlanEstudio {self.carrera.codigo} - {self.codigo_plan}>"


class Materia(db.Model):
    __tablename__ = "materias"

    id = db.Column(db.Integer, primary_key=True)
    departamento_id = db.Column(db.Integer, db.ForeignKey("departamentos.id", ondelete="CASCADE"), nullable=False)
    nombre = db.Column(db.String(200), nullable=False)
    codigo = db.Column(db.String(30), nullable=False, unique=True)

    # Relaciones
    departamento = db.relationship("Departamento", back_populates="materias")
    planes_asociados = db.relationship("PlanMateria", back_populates="materia", cascade="all, delete-orphan")
    docentes = db.relationship("CatedraDocente", back_populates="materia", cascade="all, delete-orphan")
    evaluaciones = db.relationship("Evaluacion", back_populates="materia")

    def __repr__(self):
        return f"<Materia {self.codigo} - {self.nombre}>"


class PlanMateria(db.Model):
    __tablename__ = "plan_materia"

    id = db.Column(db.Integer, primary_key=True)
    plan_estudio_id = db.Column(db.Integer, db.ForeignKey("planes_estudio.id", ondelete="CASCADE"), nullable=False)
    materia_id = db.Column(db.Integer, db.ForeignKey("materias.id", ondelete="CASCADE"), nullable=False)
    anio_cursada = db.Column(db.Integer, nullable=False)  # 1 a 5
    cuatrimestre_cursada = db.Column(db.Integer, nullable=False)  # 1, 2 o 0 (Anual)

    # Relaciones
    plan_estudio = db.relationship("PlanEstudio", back_populates="materias_asociadas")
    materia = db.relationship("Materia", back_populates="planes_asociados")

    def __repr__(self):
        return f"<PlanMateria Plan:{self.plan_estudio_id} Mat:{self.materia_id} ({self.anio_cursada}º Año - {self.cuatrimestre_cursada}C)>"


class CatedraDocente(db.Model):
    __tablename__ = "catedras_docentes"

    id = db.Column(db.Integer, primary_key=True)
    materia_id = db.Column(db.Integer, db.ForeignKey("materias.id", ondelete="CASCADE"), nullable=False)
    usuario_id = db.Column(db.Integer, db.ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False)
    cargo = db.Column(db.String(100), default="Profesor a cargo")

    # Relaciones
    materia = db.relationship("Materia", back_populates="docentes")
    docente = db.relationship("Usuario", back_populates="catedras")

    def __repr__(self):
        return f"<CatedraDocente {self.docente.nombre_completo} -> {self.materia.nombre}>"
