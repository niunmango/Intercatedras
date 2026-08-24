from datetime import datetime, time
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.routes.auth import role_required
from app.models.academico import Materia, PlanMateria, CatedraDocente
from app.models.calendario import PeriodoAcademico
from app.models.evaluacion import Cronograma, Evaluacion, TipoEvaluacion, HistorialCambio
from app.services.rule_engine import validate_evaluation_date, suggest_available_dates

profesor_bp = Blueprint("profesor", __name__, url_prefix="/profesor")

@profesor_bp.route("/dashboard")
@role_required("PROFESOR", "ORGANIZADOR", "ADMIN")
def dashboard():
    periodos = PeriodoAcademico.query.order_by(PeriodoAcademico.anio_lectivo.desc(), PeriodoAcademico.cuatrimestre.desc()).all()
    periodo_activo = PeriodoAcademico.query.filter(
        PeriodoAcademico.estado.in_(["CARGA_DOCENTE", "CONCILIACION", "CONFIGURACION", "PUBLICADO"])
    ).order_by(PeriodoAcademico.id.desc()).first()

    # Si es profesor, buscar sus cátedras asignadas
    catedras = CatedraDocente.query.filter_by(usuario_id=current_user.id).all()
    materias_asignadas = [c.materia for c in catedras]

    # Si es admin u organizador y no tiene cátedras directas, mostrar materias de su departamento
    if not materias_asignadas and (current_user.is_admin or current_user.is_organizer):
        if current_user.is_admin:
            materias_asignadas = Materia.query.order_by(Materia.nombre).limit(10).all()
        elif current_user.departamento_id:
            materias_asignadas = Materia.query.filter_by(departamento_id=current_user.departamento_id).order_by(Materia.nombre).all()

    return render_template(
        "profesor/dashboard.html",
        periodos=periodos,
        periodo_activo=periodo_activo,
        materias=materias_asignadas,
    )


@profesor_bp.route("/materia/<int:materia_id>/periodo/<int:periodo_id>")
@role_required("PROFESOR", "ORGANIZADOR", "ADMIN")
def materia_evaluaciones(materia_id, periodo_id):
    materia = Materia.query.get_or_404(materia_id)
    periodo = PeriodoAcademico.query.get_or_404(periodo_id)

    # Verificar asignación (a menos que sea admin u organizador)
    if not (current_user.is_admin or current_user.is_organizer):
        es_docente = CatedraDocente.query.filter_by(materia_id=materia.id, usuario_id=current_user.id).first()
        if not es_docente:
            flash("No tiene permisos para gestionar esta asignatura.", "danger")
            return redirect(url_for("profesor.dashboard"))

    # Buscar planes asociados a la materia
    planes_materia = PlanMateria.query.filter_by(materia_id=materia.id).all()
    tipos_evaluacion = TipoEvaluacion.query.order_by(TipoEvaluacion.id).all()

    # Obtener o crear los cronogramas correspondientes a los planes donde está la materia
    cronogramas_info = []
    for pm in planes_materia:
        # Verificar coincidencia de cuatrimestre
        if pm.cuatrimestre_cursada not in (periodo.cuatrimestre, 0):
            continue

        cronograma = Cronograma.query.filter_by(
            periodo_academico_id=periodo.id,
            plan_estudio_id=pm.plan_estudio_id,
            anio_cursada=pm.anio_cursada,
        ).first()

        if not cronograma:
            cronograma = Cronograma(
                periodo_academico_id=periodo.id,
                plan_estudio_id=pm.plan_estudio_id,
                anio_cursada=pm.anio_cursada,
                estado="BORRADOR"
            )
            db.session.add(cronograma)
            db.session.commit()

        evals = Evaluacion.query.filter_by(
            cronograma_id=cronograma.id,
            materia_id=materia.id
        ).order_by(Evaluacion.fecha_evaluacion).all()

        cronogramas_info.append({
            "plan_materia": pm,
            "cronograma": cronograma,
            "evaluaciones": evals,
        })

    return render_template(
        "profesor/materia_evaluaciones.html",
        materia=materia,
        periodo=periodo,
        tipos_evaluacion=tipos_evaluacion,
        cronogramas_info=cronogramas_info,
    )


@profesor_bp.route("/evaluacion/nueva", methods=["POST"])
@role_required("PROFESOR", "ORGANIZADOR", "ADMIN")
def nueva_evaluacion():
    cronograma_id = request.form.get("cronograma_id", type=int)
    materia_id = request.form.get("materia_id", type=int)
    tipo_evaluacion_id = request.form.get("tipo_evaluacion_id", type=int)
    fecha_str = request.form.get("fecha_evaluacion")
    hora_inicio_str = request.form.get("hora_inicio")
    hora_fin_str = request.form.get("hora_fin")
    modalidad = request.form.get("modalidad", "Presencial")
    aula = request.form.get("aula", "").strip()
    observaciones = request.form.get("observaciones", "").strip()

    cronograma = Cronograma.query.get_or_404(cronograma_id)
    materia = Materia.query.get_or_404(materia_id)

    try:
        fecha_eval = datetime.strptime(fecha_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        flash("Formato de fecha inválido.", "danger")
        return redirect(url_for("profesor.materia_evaluaciones", materia_id=materia_id, periodo_id=cronograma.periodo_academico_id))

    hora_inicio = None
    if hora_inicio_str:
        try:
            hora_inicio = datetime.strptime(hora_inicio_str, "%H:%M").time()
        except ValueError:
            pass

    hora_fin = None
    if hora_fin_str:
        try:
            hora_fin = datetime.strptime(hora_fin_str, "%H:%M").time()
        except ValueError:
            pass

    # Validar reglas de Ordenanza 1111/25
    val_result = validate_evaluation_date(
        cronograma=cronograma,
        materia_id=materia_id,
        proposed_date=fecha_eval,
    )

    estado_eval = "PROPUESTA" if val_result.is_valid else "EN_CONFLICTO"
    detalle_conflicto = " | ".join(val_result.errors) if not val_result.is_valid else None

    evaluacion = Evaluacion(
        cronograma_id=cronograma.id,
        materia_id=materia_id,
        tipo_evaluacion_id=tipo_evaluacion_id,
        fecha_evaluacion=fecha_eval,
        hora_inicio=hora_inicio,
        hora_fin=hora_fin,
        modalidad=modalidad,
        aula=aula,
        observaciones=observaciones,
        creado_por_id=current_user.id,
        estado=estado_eval,
        conflicto_detalle=detalle_conflicto,
    )
    db.session.add(evaluacion)
    db.session.commit()

    if val_result.is_valid:
        flash(f"Evaluación programada con éxito para el {fecha_eval.strftime('%d/%m/%Y')}.", "success")
    else:
        flash(f"Evaluación guardada pero con ADVERTENCIAS DE CONFLICTO frente a la Ord. 1111/25: {detalle_conflicto}", "warning")

    return redirect(url_for("profesor.materia_evaluaciones", materia_id=materia_id, periodo_id=cronograma.periodo_academico_id))


@profesor_bp.route("/evaluacion/<int:evaluacion_id>/eliminar", methods=["POST"])
@role_required("PROFESOR", "ORGANIZADOR", "ADMIN")
def eliminar_evaluacion(evaluacion_id):
    evaluacion = Evaluacion.query.get_or_404(evaluacion_id)
    materia_id = evaluacion.materia_id
    periodo_id = evaluacion.cronograma.periodo_academico_id

    # Si el cronograma ya fue publicado y bloqueado, sólo admin u organizador pueden modificar
    if evaluacion.cronograma.estado == "PUBLICADO" and not (current_user.is_admin or current_user.is_organizer):
        flash("El cronograma oficial ya fue publicado. Contacte al coordinador del departamento para solicitar modificaciones.", "danger")
        return redirect(url_for("profesor.materia_evaluaciones", materia_id=materia_id, periodo_id=periodo_id))

    db.session.delete(evaluacion)
    db.session.commit()
    flash("Evaluación eliminada correctamente.", "info")
    return redirect(url_for("profesor.materia_evaluaciones", materia_id=materia_id, periodo_id=periodo_id))


@profesor_bp.route("/api/validar-fecha", methods=["POST"])
@role_required("PROFESOR", "ORGANIZADOR", "ADMIN")
def api_validar_fecha():
    data = request.get_json() or {}
    cronograma_id = data.get("cronograma_id")
    materia_id = data.get("materia_id")
    fecha_str = data.get("fecha")
    current_eval_id = data.get("evaluacion_id")

    if not cronograma_id or not fecha_str or not materia_id:
        return jsonify({"is_valid": False, "errors": ["Parámetros incompletos."]}), 400

    cronograma = Cronograma.query.get(cronograma_id)
    if not cronograma:
        return jsonify({"is_valid": False, "errors": ["Cronograma no encontrado."]}), 404

    try:
        fecha_obj = datetime.strptime(fecha_str, "%Y-%m-%d").date()
    except ValueError:
        return jsonify({"is_valid": False, "errors": ["Formato de fecha inválido (debe ser YYYY-MM-DD)."]}), 400

    res = validate_evaluation_date(
        cronograma=cronograma,
        materia_id=int(materia_id),
        proposed_date=fecha_obj,
        current_eval_id=int(current_eval_id) if current_eval_id else None
    )

    sugerencias = []
    if not res.is_valid:
        sugerencias = suggest_available_dates(cronograma, int(materia_id), fecha_obj)

    return jsonify({
        "is_valid": res.is_valid,
        "errors": res.errors,
        "warnings": res.warnings,
        "conflicts": res.conflicting_evaluations,
        "sugerencias": sugerencias,
    })
