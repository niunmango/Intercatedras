import os
from datetime import date, time
from app import create_app
from app.extensions import db
from app.models.usuario import Usuario, Rol
from app.models.academico import Departamento, Carrera, PlanEstudio, Materia, PlanMateria, CatedraDocente
from app.models.calendario import PeriodoAcademico, FeriadoAsueto
from app.models.evaluacion import TipoEvaluacion, Cronograma, Evaluacion

def seed():
    app = create_app()
    with app.app_context():
        print("Creando tablas en la base de datos...")
        db.create_all()

        print("Insertando roles...")
        roles = {
            "ADMIN": "Administrador de Plataforma CURZAS",
            "ORGANIZADOR": "Organizador / Director de Departamento",
            "PROFESOR": "Docente / Equipo de Cátedra",
        }
        roles_obj = {}
        for r_name, r_desc in roles.items():
            rol = Rol.query.filter_by(nombre=r_name).first()
            if not rol:
                rol = Rol(nombre=r_name, descripcion=r_desc)
                db.session.add(rol)
            roles_obj[r_name] = rol
        db.session.commit()

        print("Insertando tipos de evaluación...")
        tipos = [
            ("1º Parcial", "PARCIAL_1", True),
            ("2º Parcial", "PARCIAL_2", True),
            ("3º Parcial", "PARCIAL_3", True),
            ("1º Recuperatorio", "RECUP_1", False),
            ("2º Recuperatorio", "RECUP_2", False),
            ("Recuperatorio Extraordinario", "RECUP_EXTRA", False),
            ("Trabajo Práctico Evaluativo / Integrador", "TP_INTEGRADOR", True),
        ]
        tipos_obj = {}
        for nom, cod, princ in tipos:
            tipo = TipoEvaluacion.query.filter_by(codigo=cod).first()
            if not tipo:
                tipo = TipoEvaluacion(nombre=nom, codigo=cod, es_parcial_principal=princ)
                db.session.add(tipo)
            tipos_obj[cod] = tipo
        db.session.commit()

        print("Insertando departamentos CURZAS...")
        deptos_data = [
            ("DEPTO-INF", "Departamento de Informática"),
            ("DEPTO-ADM", "Departamento de Administración y Economía"),
            ("DEPTO-PSICO", "Departamento de Psicopedagogía"),
            ("DEPTO-POL", "Departamento de Ciencias Políticas y Gobierno"),
        ]
        deptos_obj = {}
        for cod, nom in deptos_data:
            d = Departamento.query.filter_by(codigo=cod).first()
            if not d:
                d = Departamento(codigo=cod, nombre=nom)
                db.session.add(d)
            deptos_obj[cod] = d
        db.session.commit()

        print("Insertando usuarios del sistema...")
        # 1. Admin
        admin = Usuario.query.filter_by(email="admin@curzas.uncoma.edu.ar").first()
        if not admin:
            admin = Usuario(
                nombre="Administrador",
                apellido="CURZAS",
                email="admin@curzas.uncoma.edu.ar",
                departamento_id=deptos_obj["DEPTO-INF"].id,
            )
            admin.set_password("Admin123!")
            admin.roles.append(roles_obj["ADMIN"])
            admin.roles.append(roles_obj["ORGANIZADOR"])
            admin.roles.append(roles_obj["PROFESOR"])
            db.session.add(admin)

        # 2. Organizador Informática
        org_inf = Usuario.query.filter_by(email="organizador.inf@curzas.uncoma.edu.ar").first()
        if not org_inf:
            org_inf = Usuario(
                nombre="Coordinador",
                apellido="Informática",
                email="organizador.inf@curzas.uncoma.edu.ar",
                departamento_id=deptos_obj["DEPTO-INF"].id,
            )
            org_inf.set_password("Org123!")
            org_inf.roles.append(roles_obj["ORGANIZADOR"])
            db.session.add(org_inf)

        # 3. Profesores
        prof1 = Usuario.query.filter_by(email="profesor.algoritmos@curzas.uncoma.edu.ar").first()
        if not prof1:
            prof1 = Usuario(
                nombre="Martín",
                apellido="González",
                email="profesor.algoritmos@curzas.uncoma.edu.ar",
                departamento_id=deptos_obj["DEPTO-INF"].id,
            )
            prof1.set_password("Prof123!")
            prof1.roles.append(roles_obj["PROFESOR"])
            db.session.add(prof1)

        prof2 = Usuario.query.filter_by(email="profesor.datos@curzas.uncoma.edu.ar").first()
        if not prof2:
            prof2 = Usuario(
                nombre="Laura",
                apellido="Martínez",
                email="profesor.datos@curzas.uncoma.edu.ar",
                departamento_id=deptos_obj["DEPTO-INF"].id,
            )
            prof2.set_password("Prof123!")
            prof2.roles.append(roles_obj["PROFESOR"])
            db.session.add(prof2)

        prof3 = Usuario.query.filter_by(email="profesor.algebra@curzas.uncoma.edu.ar").first()
        if not prof3:
            prof3 = Usuario(
                nombre="Carlos",
                apellido="Sánchez",
                email="profesor.algebra@curzas.uncoma.edu.ar",
                departamento_id=deptos_obj["DEPTO-INF"].id,
            )
            prof3.set_password("Prof123!")
            prof3.roles.append(roles_obj["PROFESOR"])
            db.session.add(prof3)

        db.session.commit()

        # Asignar responsable de departamento
        deptos_obj["DEPTO-INF"].responsable_id = org_inf.id
        db.session.commit()

        print("Insertando carreras y planes de estudio...")
        carreras_data = [
            ("LSI", "Licenciatura en Sistemas de Información", "DEPTO-INF", "2020", 48),
            ("TUASL", "Tecnicatura Universitaria en Administración de Sistemas y Software Libre", "DEPTO-INF", "2021", 48),
            ("LAP", "Licenciatura en Administración Pública", "DEPTO-ADM", "2019", 48),
        ]
        planes_obj = {}
        for cod_car, nom_car, cod_dep, cod_plan, intervalo in carreras_data:
            car = Carrera.query.filter_by(codigo=cod_car).first()
            if not car:
                car = Carrera(codigo=cod_car, nombre=nom_car, departamento_id=deptos_obj[cod_dep].id)
                db.session.add(car)
                db.session.flush()

            plan = PlanEstudio.query.filter_by(carrera_id=car.id, codigo_plan=cod_plan).first()
            if not plan:
                plan = PlanEstudio(carrera_id=car.id, codigo_plan=cod_plan, intervalo_horas_min=intervalo, activo=True)
                db.session.add(plan)
                db.session.flush()
            planes_obj[cod_car] = plan
        db.session.commit()

        print("Insertando materias y asignaciones...")
        materias_data = [
            # LSI / TUASL 1er Año - 1C
            ("INF-101", "Elementos de Álgebra y Geometría", "DEPTO-INF", "LSI", 1, 1, prof3),
            ("INF-102", "Algoritmos y Resolución de Problemas", "DEPTO-INF", "LSI", 1, 1, prof1),
            ("INF-103", "Introducción a la Computación", "DEPTO-INF", "LSI", 1, 1, prof2),
            # LSI 2do Año - 1C
            ("INF-201", "Programación Orientada a Objetos", "DEPTO-INF", "LSI", 2, 1, prof1),
            ("INF-202", "Estructuras de Datos y Algoritmos", "DEPTO-INF", "LSI", 2, 1, prof2),
            ("INF-203", "Análisis y Diseño de Sistemas", "DEPTO-INF", "LSI", 2, 1, prof3),
            # LAP 1er Año - 1C
            ("ADM-101", "Introducción a la Administración Pública", "DEPTO-ADM", "LAP", 1, 1, prof1),
            ("ADM-102", "Ciencia Política I", "DEPTO-ADM", "LAP", 1, 1, prof2),
        ]
        materias_obj = {}
        for cod_mat, nom_mat, cod_dep, cod_car, anio, cuatri, prof in materias_data:
            mat = Materia.query.filter_by(codigo=cod_mat).first()
            if not mat:
                mat = Materia(codigo=cod_mat, nombre=nom_mat, departamento_id=deptos_obj[cod_dep].id)
                db.session.add(mat)
                db.session.flush()

            # PlanMateria
            pm = PlanMateria.query.filter_by(plan_estudio_id=planes_obj[cod_car].id, materia_id=mat.id).first()
            if not pm:
                pm = PlanMateria(plan_estudio_id=planes_obj[cod_car].id, materia_id=mat.id, anio_cursada=anio, cuatrimestre_cursada=cuatri)
                db.session.add(pm)

            # Cátedra Docente
            cd = CatedraDocente.query.filter_by(materia_id=mat.id, usuario_id=prof.id).first()
            if not cd:
                cd = CatedraDocente(materia_id=mat.id, usuario_id=prof.id, cargo="Profesor Titular")
                db.session.add(cd)

            materias_obj[cod_mat] = mat
        db.session.commit()

        print("Insertando período académico 2026 - 1º Cuatrimestre y feriados...")
        periodo = PeriodoAcademico.query.filter_by(anio_lectivo=2026, cuatrimestre=1).first()
        if not periodo:
            periodo = PeriodoAcademico(
                anio_lectivo=2026,
                cuatrimestre=1,
                fecha_inicio_clases=date(2026, 3, 16),
                fecha_fin_clases=date(2026, 7, 3),
                fecha_limite_carga_docente=date(2026, 3, 31),
                estado="PUBLICADO"
            )
            db.session.add(periodo)
            db.session.flush()

            # Feriados 2026
            feriados_list = [
                (date(2026, 3, 24), "Día Nacional de la Memoria por la Verdad y la Justicia", "FERIADO_NACIONAL"),
                (date(2026, 4, 2), "Día del Veterano y de los Caídos en Malvinas", "FERIADO_NACIONAL"),
                (date(2026, 4, 3), "Viernes Santo", "FERIADO_NACIONAL"),
                (date(2026, 5, 1), "Día del Trabajador", "FERIADO_NACIONAL"),
                (date(2026, 5, 25), "Día de la Revolución de Mayo", "FERIADO_NACIONAL"),
                (date(2026, 6, 17), "Paso a la Inmortalidad del Gral. Martín Güemes", "FERIADO_NACIONAL"),
                (date(2026, 6, 20), "Paso a la Inmortalidad del Gral. Manuel Belgrano", "FERIADO_NACIONAL"),
            ]
            for f_date, f_desc, f_tipo in feriados_list:
                fa = FeriadoAsueto(periodo_academico_id=periodo.id, fecha=f_date, descripcion=f_desc, tipo=f_tipo)
                db.session.add(fa)
        db.session.commit()

        print("Creando cronogramas y evaluaciones de ejemplo...")
        # Cronograma LSI 1er año
        crono_lsi_1 = Cronograma.query.filter_by(
            periodo_academico_id=periodo.id,
            plan_estudio_id=planes_obj["LSI"].id,
            anio_cursada=1
        ).first()

        if not crono_lsi_1:
            crono_lsi_1 = Cronograma(
                periodo_academico_id=periodo.id,
                plan_estudio_id=planes_obj["LSI"].id,
                anio_cursada=1,
                estado="PUBLICADO",
                publicado_por_id=org_inf.id,
                fecha_publicacion=date(2026, 3, 10),
                observaciones="Cronograma aprobado en consenso por las cátedras de 1º Año."
            )
            db.session.add(crono_lsi_1)
            db.session.flush()

            # Evaluaciones perfectamente espaciadas (>48h y máx 2/semana)
            # Semana 8:
            # - Miércoles 06/05/2026: INF-101 (Álgebra) - 1º Parcial
            # - Viernes 08/05/2026: INF-102 (Algoritmos) - 1º Parcial (48h diff)
            evals_lsi = [
                (crono_lsi_1.id, materias_obj["INF-101"].id, tipos_obj["PARCIAL_1"].id, date(2026, 5, 6), time(9, 0), time(12, 0), "Presencial", "Aula 1", prof3.id),
                (crono_lsi_1.id, materias_obj["INF-102"].id, tipos_obj["PARCIAL_1"].id, date(2026, 5, 8), time(14, 0), time(17, 0), "Presencial", "Laboratorio 2", prof1.id),
                (crono_lsi_1.id, materias_obj["INF-103"].id, tipos_obj["PARCIAL_1"].id, date(2026, 5, 13), time(9, 0), time(12, 0), "Presencial", "Aula 3", prof2.id),
                (crono_lsi_1.id, materias_obj["INF-101"].id, tipos_obj["PARCIAL_2"].id, date(2026, 6, 10), time(9, 0), time(12, 0), "Presencial", "Aula 1", prof3.id),
                (crono_lsi_1.id, materias_obj["INF-102"].id, tipos_obj["PARCIAL_2"].id, date(2026, 6, 12), time(14, 0), time(17, 0), "Presencial", "Laboratorio 2", prof1.id),
                (crono_lsi_1.id, materias_obj["INF-103"].id, tipos_obj["PARCIAL_2"].id, date(2026, 6, 15), time(9, 0), time(12, 0), "Presencial", "Aula 3", prof2.id),
                (crono_lsi_1.id, materias_obj["INF-101"].id, tipos_obj["RECUP_1"].id, date(2026, 6, 24), time(9, 0), time(12, 0), "Presencial", "Aula 1", prof3.id),
                (crono_lsi_1.id, materias_obj["INF-102"].id, tipos_obj["RECUP_1"].id, date(2026, 6, 26), time(14, 0), time(17, 0), "Presencial", "Laboratorio 2", prof1.id),
            ]

            for cid, mid, tid, f_eval, h_ini, h_fin, mod, aula, uid in evals_lsi:
                ev = Evaluacion(
                    cronograma_id=cid,
                    materia_id=mid,
                    tipo_evaluacion_id=tid,
                    fecha_evaluacion=f_eval,
                    hora_inicio=h_ini,
                    hora_fin=h_fin,
                    modalidad=mod,
                    aula=aula,
                    creado_por_id=uid,
                    estado="APROBADA"
                )
                db.session.add(ev)

        db.session.commit()
        print("¡Base de datos y datos iniciales inicializados con éxito!")

if __name__ == "__main__":
    seed()
