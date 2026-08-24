from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.routes.auth import role_required
from app.models.academico import Departamento, Carrera, PlanEstudio, Materia, PlanMateria
from app.models.calendario import PeriodoAcademico
from app.models.evaluacion import Cronograma, Evaluacion, HistorialCambio, TipoEvaluacion
from app.services.calendar_service import get_cronograma_matrix
from app.services.rule_engine import audit_full_cronograma, validate_evaluation_date, suggest_available_dates

organizador_bp = Blueprint("organizador", __name__, url_prefix="/organizador")

@organizador_bp.route("/dashboard")
@role_required("ORGANIZADOR", "ADMIN")
def dashboard():
    periodos = PeriodoAcademico.query.order_by(PeriodoAcademico.anio_lectivo.desc(), PeriodoAcademico.cuatrimestre.desc()).all()
    selected_periodo_id = request.args.get("periodo_id", type=int)

    periodo_actual = None
    if selected_periodo_id:
        periodo_actual = PeriodoAcademico.query.get(selected_periodo_id)
    if not periodo_actual and periodos:
        periodo_actual = periodos[0]

    # Filtrar departamentos según asignación del usuario
    if current_user.is_admin:
        deptos = Departamento.query.order_by(Departamento.nombre).all()
    elif current_user.departamento_id:
        deptos = Departamento.query.filter_by(id=current_user.departamento_id).all()
    else:
        deptos = Departamento.query.order_by(Departamento.nombre).all()

    # Obtener todos los cronogramas organizados por departamento y carrera
    deptos_data = []
    total_conflictos_global = 0

    if periodo_actual:
        for depto in deptos:
            carreras_data = []
            for carrera in depto.carreras:
                for plan in carrera.planes:
                    if not plan.activo:
                        continue
                    # Obtener años disponibles en este plan
                    anios = db.session.query(PlanMateria.anio_cursada).filter_by(plan_estudio_id=plan.id).distinct().all()
                    for (anio_num,) in sorted(anios):
                        cronograma = Cronograma.query.filter_by(
                            periodo_academico_id=periodo_actual.id,
                            plan_estudio_id=plan.id,
                            anio_cursada=anio_num
                        ).first()

                        if not cronograma:
                            cronograma = Cronograma(
                                periodo_academico_id=periodo_actual.id,
                                plan_estudio_id=plan.id,
                                anio_cursada=anio_num,
                                estado="BORRADOR"
                            )
                            db.session.add(cronograma)
                            db.session.commit()

                        conflictos_count = sum(1 for e in cronograma.evaluaciones if e.estado == "EN_CONFLICTO")
                        total_conflictos_global += conflictos_count

                        carreras_data.append({
                            "carrera": carrera,
                            "plan": plan,
                            "anio": anio_num,
                            "cronograma": cronograma,
                            "total_evals": len(cronograma.evaluaciones),
                            "conflictos": conflictos_count,
                        })

            deptos_data.append({
                "departamento": depto,
                "items": carreras_data,
            })

    return render_template(
        "organizador/dashboard.html",
        periodos=periodos,
        periodo_actual=periodo_actual,
        deptos_data=deptos_data,
        total_conflictos_global=total_conflictos_global,
    )


@organizador_bp.route("/cronograma/<int:cronograma_id>")
@role_required("ORGANIZADOR", "ADMIN")
def ver_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    matrix = get_cronograma_matrix(cronograma)
    evaluaciones = Evaluacion.query.filter_by(cronograma_id=cronograma.id).order_by(Evaluacion.fecha_evaluacion, Evaluacion.hora_inicio).all()
    tipos_evaluacion = TipoEvaluacion.query.all()

    return render_template(
        "organizador/matriz.html",
        cronograma=cronograma,
        matrix=matrix,
        evaluaciones=evaluaciones,
        tipos_evaluacion=tipos_evaluacion,
    )


@organizador_bp.route("/cronograma/<int:cronograma_id>/auditar", methods=["POST"])
@role_required("ORGANIZADOR", "ADMIN")
def auditar_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    conflictos = audit_full_cronograma(cronograma)

    if conflictos:
        flash(f"Auditoría finalizada: Se detectaron {len(conflictos)} conflictos con la Ordenanza 1111/25.", "warning")
    else:
        flash("Auditoría finalizada con éxito: Todas las evaluaciones cumplen plenamente con la Ordenanza 1111/25.", "success")

    return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))


@organizador_bp.route("/evaluacion/<int:evaluacion_id>/reasignar", methods=["POST"])
@role_required("ORGANIZADOR", "ADMIN")
def reasignar_evaluacion(evaluacion_id):
    evaluacion = Evaluacion.query.get_or_404(evaluacion_id)
    cronograma = evaluacion.cronograma

    fecha_nueva_str = request.form.get("fecha_nueva")
    motivo = request.form.get("motivo", "").strip() or "Ajuste de coordinación intercátedras"

    try:
        fecha_nueva = datetime.strptime(fecha_nueva_str, "%Y-%m-%d").date()
    except (ValueError, TypeError):
        flash("Formato de fecha inválido.", "danger")
        return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))

    fecha_anterior = evaluacion.fecha_evaluacion

    # Registrar historial de cambio
    historial = HistorialCambio(
        evaluacion_id=evaluacion.id,
        usuario_id=current_user.id,
        fecha_anterior=fecha_anterior,
        fecha_nueva=fecha_nueva,
        motivo=motivo
    )
    db.session.add(historial)

    evaluacion.fecha_evaluacion = fecha_nueva
    db.session.commit()

    # Reauditar cronograma para actualizar estados
    audit_full_cronograma(cronograma)

    flash(f"Evaluación de '{evaluacion.materia.nombre}' reasignada del {fecha_anterior.strftime('%d/%m/%Y')} al {fecha_nueva.strftime('%d/%m/%Y')}.", "success")
    return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))


@organizador_bp.route("/cronograma/<int:cronograma_id>/publicar", methods=["POST"])
@role_required("ORGANIZADOR", "ADMIN")
def publicar_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)

    # Validar que no existan conflictos bloqueantes antes de publicar
    conflictos = audit_full_cronograma(cronograma)
    if conflictos:
        flash(f"No se puede publicar el cronograma: Existen {len(conflictos)} conflictos pendientes según Ord. 1111/25.", "danger")
        return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))

    cronograma.estado = "PUBLICADO"
    cronograma.publicado_por_id = current_user.id
    cronograma.fecha_publicacion = datetime.utcnow()
    cronograma.observaciones = request.form.get("observaciones", "").strip()
    db.session.commit()

    flash("¡El cronograma ha sido APROBADO y PUBLICADO oficialmente para la comunidad universitaria!", "success")
    return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))


@organizador_bp.route("/cronograma/<int:cronograma_id>/despublicar", methods=["POST"])
@role_required("ORGANIZADOR", "ADMIN")
def despublicar_cronograma(cronograma_id):
    cronograma = Cronograma.query.get_or_404(cronograma_id)
    cronograma.estado = "EN_REVISION"
    db.session.commit()

    flash("El cronograma ha vuelto al estado 'EN REVISIÓN'.", "info")
    return redirect(url_for("organizador.ver_cronograma", cronograma_id=cronograma.id))
