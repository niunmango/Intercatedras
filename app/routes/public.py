from flask import Blueprint, render_template, request, Response, abort
from app.models.academico import Departamento, Carrera, PlanEstudio
from app.models.calendario import PeriodoAcademico
from app.models.evaluacion import Cronograma, Evaluacion
from app.services.calendar_service import get_cronograma_matrix
from app.services.export_service import generate_icalendar_for_cronograma

public_bp = Blueprint("public", __name__)

@public_bp.route("/")
def index():
    periodos = PeriodoAcademico.query.order_by(PeriodoAcademico.anio_lectivo.desc(), PeriodoAcademico.cuatrimestre.desc()).all()
    selected_periodo_id = request.args.get("periodo_id", type=int)

    periodo_actual = None
    if selected_periodo_id:
        periodo_actual = PeriodoAcademico.query.get(selected_periodo_id)
    if not periodo_actual and periodos:
        # Preferir el primer periodo publicado o el más reciente
        periodo_actual = next((p for p in periodos if p.estado == "PUBLICADO"), periodos[0])

    cronogramas_publicados = []
    departamentos = []
    if periodo_actual:
        cronogramas_publicados = Cronograma.query.filter_by(
            periodo_academico_id=periodo_actual.id,
            estado="PUBLICADO"
        ).join(PlanEstudio).join(Carrera).order_by(Carrera.nombre, Cronograma.anio_cursada).all()

        departamentos = Departamento.query.order_by(Departamento.nombre).all()

    return render_template(
        "public/index.html",
        periodos=periodos,
        periodo_actual=periodo_actual,
        cronogramas=cronogramas_publicados,
        departamentos=departamentos,
    )


@public_bp.route("/cronograma/<int:cronograma_id>")
def view_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    matrix_data = get_cronograma_matrix(cronograma)
    evaluaciones = Evaluacion.query.filter_by(
        cronograma_id=cronograma.id
    ).order_by(Evaluacion.fecha_evaluacion, Evaluacion.hora_inicio).all()

    return render_template(
        "public/cronograma.html",
        cronograma=cronograma,
        matrix=matrix_data,
        evaluaciones=evaluaciones,
    )


@public_bp.route("/cronograma/<int:cronograma_id>/export/ics")
def export_ics(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    ics_data = generate_icalendar_for_cronograma(cronograma)
    filename = f"cronograma_{cronograma.plan_estudio.carrera.codigo}_{cronograma.anio_cursada}anio.ics"
    return Response(
        ics_data,
        mimetype="text/calendar",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )


@public_bp.route("/cronograma/<int:cronograma_id>/imprimir")
def print_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    evaluaciones = Evaluacion.query.filter_by(
        cronograma_id=cronograma.id
    ).order_by(Evaluacion.fecha_evaluacion, Evaluacion.hora_inicio).all()

    return render_template(
        "public/imprimir.html",
        cronograma=cronograma,
        evaluaciones=evaluaciones,
    )
