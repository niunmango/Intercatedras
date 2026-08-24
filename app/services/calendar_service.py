from datetime import date, timedelta
from typing import Dict, List, Any
from app.models.academico import PlanEstudio, Materia, PlanMateria
from app.models.calendario import PeriodoAcademico, FeriadoAsueto
from app.models.evaluacion import Cronograma, Evaluacion

def get_cronograma_matrix(cronograma: Cronograma) -> Dict[str, Any]:
    """
    Construye la estructura de datos matricial para renderizar la tabla/calendario intercátedras.
    Columnas: Semanas y Días hábiles del cuatrimestre.
    Filas: Materias del año de cursada.
    Celdas: Evaluaciones programadas con sus estados y conflictos.
    """
    periodo = cronograma.periodo
    plan = cronograma.plan_estudio

    # Materias del año
    plan_materias = PlanMateria.query.filter_by(
        plan_estudio_id=plan.id,
        anio_cursada=cronograma.anio_cursada
    ).all()
    # Filtrar por cuatrimestre si corresponde
    materias = []
    for pm in plan_materias:
        if pm.cuatrimestre_cursada in (periodo.cuatrimestre, 0):  # 0 es anual
            materias.append(pm.materia)

    # Feriados indexados por fecha
    feriados = {
        f.fecha: f
        for f in FeriadoAsueto.query.filter_by(periodo_academico_id=periodo.id).all()
    }

    # Evaluaciones existentes agrupadas por (materia_id, fecha)
    evaluaciones = Evaluacion.query.filter_by(cronograma_id=cronograma.id).all()
    eval_dict = {}
    for ev in evaluaciones:
        k = (ev.materia_id, ev.fecha_evaluacion)
        if k not in eval_dict:
            eval_dict[k] = []
        eval_dict[k].append(ev)

    # Generar lista de semanas lectivas
    start_date = periodo.fecha_inicio_clases
    end_date = periodo.fecha_fin_clases

    # Ajustar start_date al lunes de esa semana
    cur_monday = start_date - timedelta(days=start_date.weekday())
    semanas = []
    week_num = 1

    while cur_monday <= end_date:
        dias_semana = []
        for d in range(5):  # Lunes a Viernes (0 a 4)
            dia_actual = cur_monday + timedelta(days=d)
            es_en_periodo = start_date <= dia_actual <= end_date
            feriado_info = feriados.get(dia_actual)

            dias_semana.append({
                "fecha": dia_actual,
                "fecha_str": dia_actual.strftime("%d/%m"),
                "fecha_iso": dia_actual.isoformat(),
                "dia_semana_nombre": ["Lun", "Mar", "Mié", "Jue", "Vie"][d],
                "en_periodo": es_en_periodo,
                "es_feriado": feriado_info is not None,
                "feriado_descripcion": feriado_info.descripcion if feriado_info else None,
            })

        semanas.append({
            "numero": week_num,
            "inicio": cur_monday,
            "fin": cur_monday + timedelta(days=4),
            "dias": dias_semana,
        })
        cur_monday += timedelta(days=7)
        week_num += 1

    return {
        "cronograma": cronograma,
        "periodo": periodo,
        "plan": plan,
        "materias": materias,
        "semanas": semanas,
        "evaluaciones_map": eval_dict,
        "total_evaluaciones": len(evaluaciones),
        "total_conflictos": sum(1 for e in evaluaciones if e.estado == "EN_CONFLICTO"),
    }
