from datetime import date, time
from app.extensions import db
from app.models.academico import Materia, PlanEstudio
from app.models.evaluacion import Cronograma, Evaluacion, TipoEvaluacion
from app.services.rule_engine import (
    validate_evaluation_date,
    is_working_day,
    audit_full_cronograma,
    suggest_available_dates,
)

def test_feriado_y_domingo_inhabiles(app):
    with app.app_context():
        crono = Cronograma.query.first()
        periodo = crono.periodo

        # 24/03/2026 es feriado nacional
        es_habil, motivo = is_working_day(date(2026, 3, 24), periodo)
        assert es_habil is False
        assert "Feriado" in motivo

        # 29/03/2026 es domingo
        es_habil_dom, motivo_dom = is_working_day(date(2026, 3, 29), periodo)
        assert es_habil_dom is False
        assert "domingos" in motivo_dom

        # 15/04/2026 es miércoles hábil
        es_habil_ok, _ = is_working_day(date(2026, 4, 15), periodo)
        assert es_habil_ok is True


def test_solapamiento_mismo_dia_rechazado(app):
    with app.app_context():
        crono = Cronograma.query.first()
        m1 = Materia.query.filter_by(codigo="INF-101").first()
        m2 = Materia.query.filter_by(codigo="INF-102").first()
        t1 = TipoEvaluacion.query.first()

        # Registrar primera evaluación el miércoles 15/04/2026
        ev1 = Evaluacion(
            cronograma_id=crono.id,
            materia_id=m1.id,
            tipo_evaluacion_id=t1.id,
            fecha_evaluacion=date(2026, 4, 15),
            estado="APROBADA"
        )
        db.session.add(ev1)
        db.session.commit()

        # Intentar registrar otra evaluación de otra materia del mismo año el mismo día
        res = validate_evaluation_date(crono, m2.id, date(2026, 4, 15))
        assert res.is_valid is False
        assert any("Superposición" in err for err in res.errors)


def test_intervalo_minimo_48h(app):
    with app.app_context():
        crono = Cronograma.query.first()
        m1 = Materia.query.filter_by(codigo="INF-101").first()
        m2 = Materia.query.filter_by(codigo="INF-102").first()
        t1 = TipoEvaluacion.query.first()

        # Examen el lunes 13/04/2026
        ev1 = Evaluacion(
            cronograma_id=crono.id,
            materia_id=m1.id,
            tipo_evaluacion_id=t1.id,
            fecha_evaluacion=date(2026, 4, 13),
            estado="APROBADA"
        )
        db.session.add(ev1)
        db.session.commit()

        # Martes 14/04/2026 (distancia de 1 día / 24h) -> debe fallar
        res_martes = validate_evaluation_date(crono, m2.id, date(2026, 4, 14))
        assert res_martes.is_valid is False
        assert any("intervalo mínimo" in err for err in res_martes.errors)

        # Miércoles 15/04/2026 (distancia de 2 días / 48h) -> debe ser válido
        res_miercoles = validate_evaluation_date(crono, m2.id, date(2026, 4, 15))
        assert res_miercoles.is_valid is True


def test_intervalo_72h_plan_especial(app):
    with app.app_context():
        # Crear cronograma con plan de 72h
        plan_72 = PlanEstudio.query.filter_by(codigo_plan="2024-ESP").first()
        crono = Cronograma.query.first()
        crono_72 = Cronograma(
            periodo_academico_id=crono.periodo_academico_id,
            plan_estudio_id=plan_72.id,
            anio_cursada=1,
            estado="BORRADOR"
        )
        db.session.add(crono_72)
        db.session.flush()

        m1 = Materia.query.filter_by(codigo="INF-101").first()
        m2 = Materia.query.filter_by(codigo="INF-102").first()
        t1 = TipoEvaluacion.query.first()

        # Examen el lunes 13/04/2026
        ev1 = Evaluacion(
            cronograma_id=crono_72.id,
            materia_id=m1.id,
            tipo_evaluacion_id=t1.id,
            fecha_evaluacion=date(2026, 4, 13),
            estado="APROBADA"
        )
        db.session.add(ev1)
        db.session.commit()

        # Miércoles 15/04/2026 (2 días diff): válido para 48h pero INVÁLIDO para 72h
        res_72 = validate_evaluation_date(crono_72, m2.id, date(2026, 4, 15))
        assert res_72.is_valid is False
        assert any("72h" in err for err in res_72.errors)

        # Jueves 16/04/2026 (3 días / 72h): VÁLIDO para 72h
        res_jueves = validate_evaluation_date(crono_72, m2.id, date(2026, 4, 16))
        assert res_jueves.is_valid is True


def test_limite_dos_evaluaciones_semanales(app):
    with app.app_context():
        crono = Cronograma.query.first()
        m1 = Materia.query.filter_by(codigo="INF-101").first()
        m2 = Materia.query.filter_by(codigo="INF-102").first()
        m3 = Materia.query.filter_by(codigo="INF-103").first()
        t1 = TipoEvaluacion.query.first()

        # Semana del 11 al 15 de Mayo de 2026:
        # Examen 1: Lunes 11/05/2026
        # Examen 2: Jueves 14/05/2026
        ev1 = Evaluacion(cronograma_id=crono.id, materia_id=m1.id, tipo_evaluacion_id=t1.id, fecha_evaluacion=date(2026, 5, 11), estado="APROBADA")
        ev2 = Evaluacion(cronograma_id=crono.id, materia_id=m2.id, tipo_evaluacion_id=t1.id, fecha_evaluacion=date(2026, 5, 14), estado="APROBADA")
        db.session.add_all([ev1, ev2])
        db.session.commit()

        # Intentar meter un 3er examen el Viernes 15/05/2026 en la misma semana
        res_3er = validate_evaluation_date(crono, m3.id, date(2026, 5, 15))
        assert res_3er.is_valid is False
        assert any("Límite semanal" in err for err in res_3er.errors)


def test_sugerencia_de_fechas_alternativas(app):
    with app.app_context():
        crono = Cronograma.query.first()
        m1 = Materia.query.filter_by(codigo="INF-101").first()
        m2 = Materia.query.filter_by(codigo="INF-102").first()
        t1 = TipoEvaluacion.query.first()

        # Examen el miércoles 20/05/2026
        ev1 = Evaluacion(cronograma_id=crono.id, materia_id=m1.id, tipo_evaluacion_id=t1.id, fecha_evaluacion=date(2026, 5, 20), estado="APROBADA")
        db.session.add(ev1)
        db.session.commit()

        # Consultar sugerencias para la fecha en conflicto (21/05/2026)
        sugs = suggest_available_dates(crono, m2.id, date(2026, 5, 21), window_days=7)
        assert len(sugs) > 0
        # Todas las sugerencias deben ser válidas
        for s in sugs:
            f = date.fromisoformat(s["fecha"])
            res = validate_evaluation_date(crono, m2.id, f)
            assert res.is_valid is True
