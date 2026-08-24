from datetime import datetime, time
import icalendar
from app.models.evaluacion import Cronograma, Evaluacion

def generate_icalendar_for_cronograma(cronograma: Cronograma) -> bytes:
    """
    Genera un archivo .ics estándar para importar en Google Calendar, Apple Calendar u Outlook.
    """
    cal = icalendar.Calendar()
    cal.add("prodid", "-//CURZAS UNCo//Cronograma Intercatedras Ord 1111/25//ES")
    cal.add("version", "2.0")
    cal.add("x-wr-calname", f"Exámenes {cronograma.titulo}")
    cal.add("x-wr-timezone", "America/Argentina/Buenos_Aires")

    for ev in cronograma.evaluaciones:
        if ev.estado in ("APROBADA", "PROPUESTA"):
            event = icalendar.Event()
            event.add("summary", f"[{ev.materia.codigo}] {ev.tipo_evaluacion.nombre} - {ev.materia.nombre}")

            # Horarios
            h_ini = ev.hora_inicio or time(9, 0)
            h_fin = ev.hora_fin or time(12, 0)
            dt_start = datetime.combine(ev.fecha_evaluacion, h_ini)
            dt_end = datetime.combine(ev.fecha_evaluacion, h_fin)

            event.add("dtstart", dt_start)
            event.add("dtend", dt_end)
            event.add("dtstamp", datetime.utcnow())
            event.add("uid", f"eval-{ev.id}-intercatedras@curzas.uncoma.edu.ar")

            desc = f"Materia: {ev.materia.nombre}\nInstancia: {ev.tipo_evaluacion.nombre}\nModalidad: {ev.modalidad}"
            if ev.aula:
                desc += f"\nAula: {ev.aula}"
            if ev.observaciones:
                desc += f"\nObservaciones: {ev.observaciones}"
            desc += f"\nCronograma Oficial Ord. 1111/25 UNCo - CURZAS"

            event.add("description", desc)
            if ev.aula:
                event.add("location", f"CURZAS - {ev.aula}")
            else:
                event.add("location", "CURZAS UNCo")

            cal.add_component(event)

    return cal.to_ical()
