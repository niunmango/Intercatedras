import pytest
from datetime import date, time
from app import create_app
from app.extensions import db
from app.models.usuario import Usuario, Rol
from app.models.academico import Departamento, Carrera, PlanEstudio, Materia, PlanMateria, CatedraDocente
from app.models.calendario import PeriodoAcademico, FeriadoAsueto
from app.models.evaluacion import TipoEvaluacion, Cronograma, Evaluacion

@pytest.fixture
def app():
    app = create_app("testing")
    with app.app_context():
        db.create_all()

        # Roles
        r_admin = Rol(nombre="ADMIN", descripcion="Admin")
        r_org = Rol(nombre="ORGANIZADOR", descripcion="Organizador")
        r_prof = Rol(nombre="PROFESOR", descripcion="Profesor")
        db.session.add_all([r_admin, r_org, r_prof])

        # Tipos evaluacion
        t_p1 = TipoEvaluacion(nombre="1º Parcial", codigo="PARCIAL_1")
        t_p2 = TipoEvaluacion(nombre="2º Parcial", codigo="PARCIAL_2")
        t_rec1 = TipoEvaluacion(nombre="1º Recuperatorio", codigo="RECUP_1")
        db.session.add_all([t_p1, t_p2, t_rec1])

        # Depto & Carrera & Plan
        depto = Departamento(codigo="DEPTO-INF", nombre="Departamento de Informática")
        db.session.add(depto)
        db.session.flush()

        carrera = Carrera(codigo="LSI", nombre="Licenciatura en Sistemas de Información", departamento_id=depto.id)
        db.session.add(carrera)
        db.session.flush()

        plan_48 = PlanEstudio(carrera_id=carrera.id, codigo_plan="2020", intervalo_horas_min=48, activo=True)
        plan_72 = PlanEstudio(carrera_id=carrera.id, codigo_plan="2024-ESP", intervalo_horas_min=72, activo=True)
        db.session.add_all([plan_48, plan_72])
        db.session.flush()

        # Materias
        m1 = Materia(codigo="INF-101", nombre="Álgebra", departamento_id=depto.id)
        m2 = Materia(codigo="INF-102", nombre="Algoritmos", departamento_id=depto.id)
        m3 = Materia(codigo="INF-103", nombre="Arquitectura", departamento_id=depto.id)
        db.session.add_all([m1, m2, m3])
        db.session.flush()

        # PlanMateria
        pm1 = PlanMateria(plan_estudio_id=plan_48.id, materia_id=m1.id, anio_cursada=1, cuatrimestre_cursada=1)
        pm2 = PlanMateria(plan_estudio_id=plan_48.id, materia_id=m2.id, anio_cursada=1, cuatrimestre_cursada=1)
        pm3 = PlanMateria(plan_estudio_id=plan_48.id, materia_id=m3.id, anio_cursada=1, cuatrimestre_cursada=1)
        db.session.add_all([pm1, pm2, pm3])

        # Período Académico (2026-1C: 16 de marzo al 3 de julio de 2026)
        periodo = PeriodoAcademico(
            anio_lectivo=2026,
            cuatrimestre=1,
            fecha_inicio_clases=date(2026, 3, 16),
            fecha_fin_clases=date(2026, 7, 3),
            estado="PUBLICADO"
        )
        db.session.add(periodo)
        db.session.flush()

        # Feriado: 24 de marzo de 2026 (Martes)
        feriado = FeriadoAsueto(
            periodo_academico_id=periodo.id,
            fecha=date(2026, 3, 24),
            descripcion="Día Nacional de la Memoria",
            tipo="FERIADO_NACIONAL"
        )
        db.session.add(feriado)

        # Usuarios
        u_admin = Usuario(nombre="Admin", apellido="User", email="admin@test.com")
        u_admin.set_password("pass123")
        u_admin.roles.append(r_admin)

        u_prof = Usuario(nombre="Docente", apellido="User", email="docente@test.com")
        u_prof.set_password("pass123")
        u_prof.roles.append(r_prof)

        db.session.add_all([u_admin, u_prof])
        db.session.flush()

        # Cátedra
        cd = CatedraDocente(materia_id=m1.id, usuario_id=u_prof.id, cargo="Titular")
        db.session.add(cd)

        # Cronograma base
        crono = Cronograma(
            periodo_academico_id=periodo.id,
            plan_estudio_id=plan_48.id,
            anio_cursada=1,
            estado="PUBLICADO"
        )
        db.session.add(crono)

        db.session.commit()
        yield app

        db.session.remove()
        db.drop_all()


@pytest.fixture
def client(app):
    return app.test_client()
