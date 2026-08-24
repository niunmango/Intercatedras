from datetime import datetime
from flask import Blueprint, render_template, request, redirect, url_for, flash, abort
from flask_login import login_required, current_user
from app.extensions import db
from app.routes.auth import role_required
from app.models.usuario import Usuario, Rol
from app.models.academico import Departamento, Carrera, PlanEstudio, Materia, PlanMateria, CatedraDocente
from app.models.calendario import PeriodoAcademico, FeriadoAsueto
from app.models.evaluacion import Cronograma, Evaluacion, TipoEvaluacion

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")

@admin_bp.route("/dashboard")
@role_required("ADMIN")
def dashboard():
    stats = {
        "usuarios": Usuario.query.count(),
        "departamentos": Departamento.query.count(),
        "carreras": Carrera.query.count(),
        "materias": Materia.query.count(),
        "periodos": PeriodoAcademico.query.count(),
        "evaluaciones": Evaluacion.query.count(),
        "conflictos": Evaluacion.query.filter_by(estado="EN_CONFLICTO").count(),
    }
    ultimos_usuarios = Usuario.query.order_by(Usuario.created_at.desc()).limit(5).all()
    periodos = PeriodoAcademico.query.order_by(PeriodoAcademico.anio_lectivo.desc(), PeriodoAcademico.cuatrimestre.desc()).all()

    return render_template("admin/dashboard.html", stats=stats, ultimos_usuarios=ultimos_usuarios, periodos=periodos)


# --- PERÍODOS ACADÉMICOS Y FERIADOS ---
@admin_bp.route("/periodos", methods=["GET", "POST"])
@role_required("ADMIN")
def periodos():
    if request.method == "POST":
        anio = request.form.get("anio_lectivo", type=int)
        cuatrimestre = request.form.get("cuatrimestre", type=int)
        ini_str = request.form.get("fecha_inicio_clases")
        fin_str = request.form.get("fecha_fin_clases")
        limite_str = request.form.get("fecha_limite_carga_docente")
        estado = request.form.get("estado", "CONFIGURACION")

        try:
            ini = datetime.strptime(ini_str, "%Y-%m-%d").date()
            fin = datetime.strptime(fin_str, "%Y-%m-%d").date()
            limite = datetime.strptime(limite_str, "%Y-%m-%d").date() if limite_str else None

            p = PeriodoAcademico(
                anio_lectivo=anio,
                cuatrimestre=cuatrimestre,
                fecha_inicio_clases=ini,
                fecha_fin_clases=fin,
                fecha_limite_carga_docente=limite,
                estado=estado
            )
            db.session.add(p)
            db.session.commit()
            flash(f"Período Académico {anio}-{cuatrimestre}C creado correctamente.", "success")
        except Exception as e:
            flash(f"Error al crear período: {str(e)}", "danger")

        return redirect(url_for("admin.periodos"))

    periodos_list = PeriodoAcademico.query.order_by(PeriodoAcademico.anio_lectivo.desc(), PeriodoAcademico.cuatrimestre.desc()).all()
    return render_template("admin/periodos.html", periodos=periodos_list)


@admin_bp.route("/periodos/<int:periodo_id>/feriados", methods=["GET", "POST"])
@role_required("ADMIN")
def feriados(periodo_id):
    periodo = PeriodoAcademico.query.get_or_404(periodo_id)

    if request.method == "POST":
        fecha_str = request.form.get("fecha")
        descripcion = request.form.get("descripcion", "").strip()
        tipo = request.form.get("tipo", "FERIADO_NACIONAL")

        try:
            fecha_f = datetime.strptime(fecha_str, "%Y-%m-%d").date()
            feriado = FeriadoAsueto(
                periodo_academico_id=periodo.id,
                fecha=fecha_f,
                descripcion=descripcion,
                tipo=tipo
            )
            db.session.add(feriado)
            db.session.commit()
            flash("Feriado / Asueto registrado exitosamente.", "success")
        except Exception as e:
            flash(f"Error al registrar feriado: {str(e)}", "danger")

        return redirect(url_for("admin.feriados", periodo_id=periodo.id))

    feriados_list = FeriadoAsueto.query.filter_by(periodo_academico_id=periodo.id).order_by(FeriadoAsueto.fecha).all()
    return render_template("admin/feriados.html", periodo=periodo, feriados=feriados_list)


@admin_bp.route("/feriados/<int:feriado_id>/eliminar", methods=["POST"])
@role_required("ADMIN")
def eliminar_feriado(feriado_id):
    feriado = FeriadoAsueto.query.get_or_404(feriado_id)
    periodo_id = feriado.periodo_academico_id
    db.session.delete(feriado)
    db.session.commit()
    flash("Feriado eliminado.", "info")
    return redirect(url_for("admin.feriados", periodo_id=periodo_id))


# --- DEPARTAMENTOS Y CARRERAS ---
@admin_bp.route("/departamentos", methods=["GET", "POST"])
@role_required("ADMIN")
def departamentos():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        codigo = request.form.get("codigo", "").strip().upper()
        resp_id = request.form.get("responsable_id", type=int)

        if nombre and codigo:
            d = Departamento(nombre=nombre, codigo=codigo, responsable_id=resp_id if resp_id else None)
            db.session.add(d)
            db.session.commit()
            flash(f"Departamento '{nombre}' creado con éxito.", "success")
        else:
            flash("Nombre y código son requeridos.", "danger")

        return redirect(url_for("admin.departamentos"))

    deptos = Departamento.query.order_by(Departamento.nombre).all()
    usuarios = Usuario.query.filter(Usuario.is_active == True).all()
    return render_template("admin/departamentos.html", departamentos=deptos, usuarios=usuarios)


@admin_bp.route("/carreras", methods=["GET", "POST"])
@role_required("ADMIN")
def carreras():
    if request.method == "POST":
        depto_id = request.form.get("departamento_id", type=int)
        nombre = request.form.get("nombre", "").strip()
        codigo = request.form.get("codigo", "").strip().upper()

        if depto_id and nombre and codigo:
            c = Carrera(departamento_id=depto_id, nombre=nombre, codigo=codigo)
            db.session.add(c)
            db.session.commit()
            flash(f"Carrera '{nombre}' creada con éxito.", "success")
        else:
            flash("Complete todos los campos requeridos.", "danger")

        return redirect(url_for("admin.carreras"))

    carreras_list = Carrera.query.order_by(Carrera.nombre).all()
    deptos = Departamento.query.order_by(Departamento.nombre).all()
    return render_template("admin/carreras.html", carreras=carreras_list, departamentos=deptos)


@admin_bp.route("/planes", methods=["GET", "POST"])
@role_required("ADMIN")
def planes():
    if request.method == "POST":
        carrera_id = request.form.get("carrera_id", type=int)
        codigo_plan = request.form.get("codigo_plan", "").strip()
        intervalo = request.form.get("intervalo_horas_min", type=int) or 48

        if carrera_id and codigo_plan:
            p = PlanEstudio(carrera_id=carrera_id, codigo_plan=codigo_plan, intervalo_horas_min=intervalo, activo=True)
            db.session.add(p)
            db.session.commit()
            flash(f"Plan de Estudio '{codigo_plan}' creado con éxito.", "success")
        else:
            flash("Carrera y código de plan son requeridos.", "danger")

        return redirect(url_for("admin.planes"))

    planes_list = PlanEstudio.query.join(Carrera).order_by(Carrera.nombre, PlanEstudio.codigo_plan).all()
    carreras_list = Carrera.query.order_by(Carrera.nombre).all()
    return render_template("admin/planes.html", planes=planes_list, carreras=carreras_list)


# --- MATERIAS Y ASIGNACIONES ---
@admin_bp.route("/materias", methods=["GET", "POST"])
@role_required("ADMIN")
def materias():
    if request.method == "POST":
        depto_id = request.form.get("departamento_id", type=int)
        nombre = request.form.get("nombre", "").strip()
        codigo = request.form.get("codigo", "").strip().upper()
        plan_id = request.form.get("plan_id", type=int)
        anio = request.form.get("anio_cursada", type=int)
        cuatri = request.form.get("cuatrimestre_cursada", type=int)

        if depto_id and nombre and codigo:
            m = Materia(departamento_id=depto_id, nombre=nombre, codigo=codigo)
            db.session.add(m)
            db.session.flush()

            if plan_id and anio and cuatri is not None:
                pm = PlanMateria(plan_estudio_id=plan_id, materia_id=m.id, anio_cursada=anio, cuatrimestre_cursada=cuatri)
                db.session.add(pm)

            db.session.commit()
            flash(f"Materia '{nombre}' creada e integrada al plan con éxito.", "success")
        else:
            flash("Complete todos los campos requeridos.", "danger")

        return redirect(url_for("admin.materias"))

    materias_list = Materia.query.order_by(Materia.nombre).all()
    deptos = Departamento.query.order_by(Departamento.nombre).all()
    planes_list = PlanEstudio.query.filter_by(activo=True).all()
    return render_template("admin/materias.html", materias=materias_list, departamentos=deptos, planes=planes_list)


@admin_bp.route("/catedras", methods=["GET", "POST"])
@role_required("ADMIN")
def catedras():
    if request.method == "POST":
        materia_id = request.form.get("materia_id", type=int)
        usuario_id = request.form.get("usuario_id", type=int)
        cargo = request.form.get("cargo", "Profesor a cargo").strip()

        if materia_id and usuario_id:
            existe = CatedraDocente.query.filter_by(materia_id=materia_id, usuario_id=usuario_id).first()
            if not existe:
                c = CatedraDocente(materia_id=materia_id, usuario_id=usuario_id, cargo=cargo)
                db.session.add(c)
                db.session.commit()
                flash("Docente asignado a la cátedra con éxito.", "success")
            else:
                flash("El docente ya se encuentra asignado a esta cátedra.", "warning")
        return redirect(url_for("admin.catedras"))

    asignaciones = CatedraDocente.query.all()
    materias_list = Materia.query.order_by(Materia.nombre).all()
    docentes = Usuario.query.filter(Usuario.is_active == True).all()
    return render_template("admin/catedras.html", asignaciones=asignaciones, materias=materias_list, docentes=docentes)


# --- USUARIOS Y ROLES ---
@admin_bp.route("/usuarios", methods=["GET", "POST"])
@role_required("ADMIN")
def usuarios():
    if request.method == "POST":
        nombre = request.form.get("nombre", "").strip()
        apellido = request.form.get("apellido", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        depto_id = request.form.get("departamento_id", type=int)
        roles_selected = request.form.getlist("roles")

        if nombre and apellido and email and password:
            if Usuario.query.filter_by(email=email).first():
                flash("Ya existe un usuario con ese correo electrónico.", "danger")
            else:
                u = Usuario(nombre=nombre, apellido=apellido, email=email, departamento_id=depto_id if depto_id else None)
                u.set_password(password)
                for r_name in roles_selected:
                    rol = Rol.query.filter_by(nombre=r_name).first()
                    if rol:
                        u.roles.append(rol)
                db.session.add(u)
                db.session.commit()
                flash(f"Usuario '{u.nombre_completo}' creado exitosamente.", "success")
        else:
            flash("Todos los campos obligatorios deben completarse.", "danger")

        return redirect(url_for("admin.usuarios"))

    usuarios_list = Usuario.query.order_by(Usuario.apellido, Usuario.nombre).all()
    roles_list = Rol.query.all()
    deptos = Departamento.query.order_by(Departamento.nombre).all()
    return render_template("admin/usuarios.html", usuarios=usuarios_list, roles=roles_list, departamentos=deptos)
