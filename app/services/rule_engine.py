from datetime import date, datetime, timedelta
from typing import List, Dict, Optional, Tuple
from app.extensions import db
from app.models.academico import PlanEstudio, Materia, PlanMateria
from app.models.calendario import PeriodoAcademico, FeriadoAsueto
from app.models.evaluacion import Cronograma, Evaluacion, TipoEvaluacion


class ValidationResult:
    def __init__(self, is_valid: bool = True):
        self.is_valid = is_valid
        self.errors: List[str] = []
        self.warnings: List[str] = []
        self.conflicting_evaluations: List[Dict] = []

    def add_error(self, message: str, conflict_eval: Optional[Dict] = None):
        self.is_valid = False
        self.errors.append(message)
        if conflict_eval:
            self.conflicting_evaluations.append(conflict_eval)

    def add_warning(self, message: str):
        self.warnings.append(message)

    def to_dict(self) -> Dict:
        return {
            "is_valid": self.is_valid,
            "errors": self.errors,
            "warnings": self.warnings,
            "conflicts": self.conflicting_evaluations,
        }


def is_working_day(target_date: date, periodo: PeriodoAcademico, include_saturday: bool = False) -> Tuple[bool, Optional[str]]:
    """
    Verifica si una fecha es día hábil lectivo según Ord. 0273/18 y el calendario de feriados.
    """
    # Domingo nunca es hábil
    if target_date.weekday() == 6:
        return False, "Los domingos son días no laborables."

    if not include_saturday and target_date.weekday() == 5:
        return False, "Los sábados no están habilitados como días de cursado regular salvo disposición expresa."

    # Fuera del período de clases
    if target_date < periodo.fecha_inicio_clases or target_date > periodo.fecha_fin_clases:
        return False, f"La fecha está fuera del período lectivo ({periodo.fecha_inicio_clases.strftime('%d/%m/%Y')} al {periodo.fecha_fin_clases.strftime('%d/%m/%Y')})."

    # Verificar feriados y asuetos
    feriado = FeriadoAsueto.query.filter_by(
        periodo_academico_id=periodo.id,
        fecha=target_date
    ).first()

    if feriado:
        return False, f"Feriado / Asueto institucional: {feriado.descripcion} ({feriado.tipo})."

    return True, None


def validate_evaluation_date(
    cronograma: Cronograma,
    materia_id: int,
    proposed_date: date,
    current_eval_id: Optional[int] = None,
    hora_inicio: Optional[any] = None,
) -> ValidationResult:
    """
    Valida exhaustivamente una fecha de evaluación frente a la Ordenanza 1111/25 UNCo.
    Reglas:
    1. Debe ser día hábil lectivo dentro del período.
    2. No superposición de fechas en materias del mismo año y cuatrimestre.
    3. Intervalo mínimo de 48h (o 72h según plan) entre evaluaciones del mismo año.
    4. Máximo 2 evaluaciones en la misma semana (días hábiles).
    """
    result = ValidationResult()
    periodo = cronograma.periodo
    plan = cronograma.plan_estudio
    intervalo_min_horas = plan.intervalo_horas_min or 48

    # 1. Regla de Día Hábil
    es_habil, motivo_inhabil = is_working_day(proposed_date, periodo)
    if not es_habil:
        result.add_error(f"Fecha no válida: {motivo_inhabil}")
        return result

    # Obtener todas las evaluaciones existentes en el mismo cronograma (mismo año y período)
    evaluaciones_query = Evaluacion.query.filter(
        Evaluacion.cronograma_id == cronograma.id,
    )
    if current_eval_id:
        evaluaciones_query = evaluaciones_query.filter(Evaluacion.id != current_eval_id)

    otras_evaluaciones = evaluaciones_query.all()

    # Variables para control semanal
    eval_iso_year, eval_iso_week, _ = proposed_date.isocalendar()
    evaluaciones_en_semana = 0

    dias_minimos_separacion = 2 if intervalo_min_horas == 48 else 3

    for o_eval in otras_evaluaciones:
        o_date = o_eval.fecha_evaluacion
        o_mat_nombre = o_eval.materia.nombre
        o_tipo = o_eval.tipo_evaluacion.nombre

        # Contar evaluaciones en la misma semana calendario
        o_iso_year, o_iso_week, _ = o_date.isocalendar()
        if o_iso_year == eval_iso_year and o_iso_week == eval_iso_week:
            evaluaciones_en_semana += 1

        # 2. Regla de No Superposición Directa (Mismo día)
        if o_date == proposed_date:
            result.add_error(
                f"Superposición directa de exámenes: Ya existe una evaluación de '{o_mat_nombre}' ({o_tipo}) programada el mismo día {proposed_date.strftime('%d/%m/%Y')}.",
                conflict_eval={
                    "eval_id": o_eval.id,
                    "materia": o_mat_nombre,
                    "tipo": o_tipo,
                    "fecha": o_date.isoformat(),
                    "tipo_conflicto": "SUPERPOSICION_MISMO_DIA",
                }
            )

        # 3. Regla de Intervalo Mínimo (48h / 72h)
        diff_dias = abs((proposed_date - o_date).days)
        if 0 < diff_dias < dias_minimos_separacion:
            result.add_error(
                f"Infracción de intervalo mínimo ({intervalo_min_horas}h): La fecha dista sólo {diff_dias} día(s) de la evaluación de '{o_mat_nombre}' ({o_tipo}) fechada el {o_date.strftime('%d/%m/%Y')}.",
                conflict_eval={
                    "eval_id": o_eval.id,
                    "materia": o_mat_nombre,
                    "tipo": o_tipo,
                    "fecha": o_date.isoformat(),
                    "tipo_conflicto": "INTERVALO_INSUFICIENTE",
                }
            )

    # 4. Regla de Límite Semanal (Máximo 2 evaluaciones en la misma semana)
    if evaluaciones_en_semana >= 2:
        result.add_error(
            f"Límite semanal excedido (Ord. 1111/25 Art. 6): Ya existen {evaluaciones_en_semana} evaluaciones programadas en la semana del {proposed_date.strftime('%d/%m/%Y')}. El límite máximo es de 2 evaluaciones semanales para el mismo año.",
            conflict_eval={
                "tipo_conflicto": "LIMITE_SEMANAL_EXCEDIDO",
                "semana": eval_iso_week,
                "cantidad": evaluaciones_en_semana,
            }
        )

    return result


def audit_full_cronograma(cronograma: Cronograma) -> List[Dict]:
    """
    Audita todas las evaluaciones del cronograma y actualiza su estado de conflicto.
    Retorna la lista de conflictos detectados.
    """
    evaluaciones = Evaluacion.query.filter_by(cronograma_id=cronograma.id).order_by(Evaluacion.fecha_evaluacion).all()
    todos_los_conflictos = []

    for ev in evaluaciones:
        val_res = validate_evaluation_date(
            cronograma=cronograma,
            materia_id=ev.materia_id,
            proposed_date=ev.fecha_evaluacion,
            current_eval_id=ev.id,
        )

        if not val_res.is_valid:
            ev.estado = "EN_CONFLICTO"
            ev.conflicto_detalle = " | ".join(val_res.errors)
            todos_los_conflictos.append({
                "evaluacion_id": ev.id,
                "materia": ev.materia.nombre,
                "tipo": ev.tipo_evaluacion.nombre,
                "fecha": ev.fecha_evaluacion.strftime("%d/%m/%Y"),
                "errores": val_res.errors,
            })
        else:
            if ev.estado == "EN_CONFLICTO":
                ev.estado = "PROPUESTA"
            ev.conflicto_detalle = None

    db.session.commit()
    return todos_los_conflictos


def suggest_available_dates(
    cronograma: Cronograma,
    materia_id: int,
    target_date: date,
    window_days: int = 14
) -> List[Dict]:
    """
    Busca fechas alternativas hábiles libres de conflicto en una ventana de +/- window_days días.
    """
    sugerencias = []
    periodo = cronograma.periodo

    start = max(periodo.fecha_inicio_clases, target_date - timedelta(days=window_days))
    end = min(periodo.fecha_fin_clases, target_date + timedelta(days=window_days))

    current = start
    while current <= end:
        if current != target_date:
            res = validate_evaluation_date(
                cronograma=cronograma,
                materia_id=materia_id,
                proposed_date=current,
            )
            if res.is_valid:
                sugerencias.append({
                    "fecha": current.isoformat(),
                    "fecha_formateada": current.strftime("%d/%m/%Y (%A)"),
                    "dias_diferencia": (current - target_date).days,
                })
        current += timedelta(days=1)

    sugerencias.sort(key=lambda x: abs(x["dias_diferencia"]))
    return sugerencias[:5]
