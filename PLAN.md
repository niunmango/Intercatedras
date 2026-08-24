# Plan de Implementación: Sistema Intercátedras CURZAS (Ord. 1111/25 UNCo)

## 1. Descripción del Proyecto y Contexto
El **Complejo Universitario Regional Zona Atlántica y Sur (CURZAS)** de la Universidad Nacional del Comahue (UNCo) requiere un sistema web integral para la planificación, validación, conciliación y publicación de los cronogramas de evaluaciones parciales y trabajos prácticos evaluativos de cada año y cuatrimestre para todas sus carreras y departamentos.

El sistema garantiza de forma automatizada y transparente el cumplimiento de la **Ordenanza Nº 1111/25** del Consejo Superior de la UNCo (en articulación con la Ord. Nº 0273/18), la cual establece:
1. **No superposición** de exámenes de materias de un mismo año y cuatrimestre.
2. **Intervalo mínimo de 48 horas** (o 72 horas en planes con más de 3 materias por cuatrimestre) entre instancias evaluativas consecutivas del mismo año.
3. **Límite de hasta 2 evaluaciones semanales** (días hábiles) para asignaturas del mismo año académico.
4. **Publicación y accesibilidad obligatoria** al inicio de cada cuatrimestre, con registro auditable y exportación a formatos físicos y digitales.

---

## 2. Arquitectura General del Sistema

```mermaid
graph TD
    subgraph Cliente ["Cliente Web (Navegador)"]
        UI_Profesor["Panel Profesor<br/>(Carga y simulación de fechas)"]
        UI_Organizador["Panel Organizador/Depto<br/>(Matriz de conflictos, conciliación y publicación)"]
        UI_Admin["Panel Admin Plataforma<br/>(Gestión de carreras, planes, usuarios y feriados)"]
        UI_Publico["Portal Público Estudiantil<br/>(Consulta de cronogramas, PDF, iCal)"]
    end

    subgraph Backend ["Contenedor App Flask (Python WSGI)"]
        Router["Controladores / Rutas (Blueprints)"]
        Auth["Módulo de Seguridad y RBAC (Flask-Login / Bcrypt)"]
        Engine["Motor de Reglas Ord. 1111/25<br/>(Detección de solapamientos, 48h/72h, max 2/sem)"]
        ORM["Capa de Modelos y Datos (SQLAlchemy)"]
        Exporter["Generador de Reportes (PDF / Excel / iCalendar)"]
    end

    subgraph Database ["Contenedor MariaDB (Podman)"]
        DB[(Base de Datos Relacional MariaDB)]
    end

    UI_Profesor --> Router
    UI_Organizador --> Router
    UI_Admin --> Router
    UI_Publico --> Router

    Router --> Auth
    Router --> Engine
    Router --> Exporter
    Router --> ORM
    ORM --> DB
```

---

## 3. Modelo de Roles y Permisos (RBAC)

El sistema contempla **3 niveles de usuarios autenticados** más el **acceso público de consulta**:

| Rol | Alcance / Responsabilidades | Funcionalidades Principales |
| :--- | :--- | :--- |
| **Administrador de Plataforma** | Toda la institución (CURZAS). | • Gestión de Departamentos, Carreras y Planes de Estudio.<br/>• Gestión de Cátedras/Materias y correlatividades.<br/>• Configuración del Calendario Académico (fechas límite de cuatrimestres, feriados, asuetos).<br/>• Administración de usuarios, asignación de roles y departamentos.<br/>• Configuración global del sistema (regla default 48h vs 72h por plan). |
| **Organizador (Dpto. / Coord. Académica)** | Su(s) Departamento(s) y Carreras asociadas. | • Apertura de períodos de presentación de cronogramas.<br/>• Tablero interactivo (Matriz Intercátedras y Calendario) para detectar conflictos.<br/>• Asistente de resolución de conflictos y reasignación de fechas.<br/>• Aprobación, bloqueo y Publicación Oficial del cronograma.<br/>• Registro de actas/observaciones de reuniones con equipos docentes.<br/>• Exportación institucional (PDF formal, Excel, web). |
| **Profesor (Docente de Cátedra)** | Sus asignaturas asignadas. | • Carga y edición de fechas propuestas de parciales, recuperatorios y entregas de TP.<br/>• Validación instantánea en tiempo real contra otras cátedras del mismo año antes de enviar.<br/>• Notificación de observaciones o conflictos detectados por el departamento.<br/>• Confirmación de fechas consensuadas. |
| **Estudiante / Público General** (Sin Login) | Acceso de solo lectura. | • Búsqueda de cronogramas oficiales por Carrera, Año y Cuatrimestre.<br/>• Vista de calendario mensual / semanal y tabla cronológica.<br/>• Descarga en PDF oficial y sincronización con calendarios personales (Google Calendar / Apple Calendar vía `.ics`). |

---

## 4. Motor de Reglas de Negocio (Ordenanza 1111/25)

El motor de reglas analiza cada propuesta de evaluación y emite estados: `VÁLIDO`, `ADVERTENCIA` o `BLOQUEANTE`.

```mermaid
flowchart TD
    Inicio([Docente o Coordinador propone fecha E]) --> R0{¿Es día hábil y no feriado?}
    R0 -- No --> ErrFeriado[❌ Error: Día no hábil o feriado institucional]
    R0 -- Sí --> R1{¿Existe otra evaluación el mismo día en el mismo Año/Plan?}
    R1 -- Sí --> ErrSolap[❌ Error: Superposición directa de evaluaciones]
    R1 -- No --> R2{¿Diferencia con evaluación previa y posterior >= 48h / 72h hábiles?}
    R2 -- No --> ErrIntervalo[❌ Error: No respeta intervalo mínimo de 48h/72h]
    R2 -- Sí --> R3{¿Cantidad de evaluaciones en la misma semana <= 2?}
    R3 -- No --> ErrSemana[❌ Error: Supera el límite de 2 evaluaciones semanales]
    R3 -- Sí --> Valido[✅ Válido: Cumple plenamente con Ord. 1111/25]
```

### Detalle de Reglas Técnicas:
1. **Regla de No Superposición Directa**: No se permite más de una evaluación en la misma fecha calendario para materias que pertenezcan al mismo año y cuatrimestre del mismo plan de estudios.
2. **Regla de Intervalo (48h / 72h)**:
   - Parámetro por defecto: **48 horas**.
   - Si el plan de estudios posee más de 3 materias por cuatrimestre y la unidad académica configuró la excepción (Art. 2 Ord. 1111/25), el intervalo exigido asciende a **72 horas**.
   - El cálculo de horas considera días hábiles lectivos según el calendario académico cargado.
3. **Regla de Límite Semanal (Máximo 2 evaluaciones)**:
   - Se agrupan las evaluaciones por semana lectiva (Lunes a Viernes/Sábado según Ord. 0273/18).
   - Si una materia intenta fijar una tercera evaluación en la misma semana para el mismo año de cursada, se genera un conflicto bloqueante.
4. **Manejo de Materias Compartidas (Inter-carreras)**:
   - Si una asignatura pertenece a más de una carrera (ej. *Álgebra* en Lic. en Sistemas y en Lic. en Administración), el validador verifica las restricciones para **cada una de las carreras y años** donde la materia tiene impacto.

---

## 5. Modelo de Datos Relacional (MariaDB)

```mermaid
erDiagram
    DEPARTAMENTO ||--o{ CARRERA : contiene
    CARRERA ||--o{ PLAN_ESTUDIO : tiene
    PLAN_ESTUDIO ||--o{ MATERIA : compone
    DEPARTAMENTO ||--o{ USUARIO : pertenece
    
    USUARIO ||--o{ USUARIO_ROL : tiene
    ROL ||--o{ USUARIO_ROL : asigna
    USUARIO ||--o{ CATEDRA_DOCENTE : asignado
    MATERIA ||--o{ CATEDRA_DOCENTE : dictada_por

    PERIODO_ACADEMICO ||--o{ CRONOGRAMA : define
    PLAN_ESTUDIO ||--o{ CRONOGRAMA : aplica
    CRONOGRAMA ||--o{ EVALUACION : contiene
    MATERIA ||--o{ EVALUACION : evalua
    TIPO_EVALUACION ||--o{ EVALUACION : categoriza
    USUARIO ||--o{ EVALUACION : registra

    PERIODO_ACADEMICO ||--o{ FERIADO_ASUETO : incluye
    CRONOGRAMA ||--o{ HISTORIAL_CAMBIOS : audita
```

### Estructura de Tablas Principales:
1. `usuarios`: `id`, `nombre`, `apellido`, `email`, `password_hash`, `departamento_id`, `is_active`, `created_at`.
2. `roles`: `id`, `nombre` (`ADMIN`, `ORGANIZADOR`, `PROFESOR`), `descripcion`.
3. `departamentos`: `id`, `nombre` (ej. Informática, Humanidades), `codigo`, `responsable_id`.
4. `carreras`: `id`, `departamento_id`, `nombre`, `codigo`.
5. `planes_estudio`: `id`, `carrera_id`, `codigo_plan` (ej. 2020), `intervalo_horas_min` (48 o 72), `activo`.
6. `materias`: `id`, `nombre`, `codigo`, `cuatrimestre` (1, 2, Anual), `anio_carrera` (1 a 5), `departamento_id`.
7. `plan_materia`: `id`, `plan_estudio_id`, `materia_id`, `anio_cursada`, `cuatrimestre_cursada`.
8. `periodos_academicos`: `id`, `anio_lectivo` (ej. 2026), `cuatrimestre` (1 o 2), `fecha_inicio_clases`, `fecha_fin_clases`, `fecha_limite_carga_docente`, `estado` (`CONFIGURACION`, `CARGA_DOCENTE`, `CONCILIACION`, `PUBLICADO`, `FINALIZADO`).
9. `feriados_asuetos`: `id`, `periodo_academico_id`, `fecha`, `descripcion`, `tipo` (`FERIADO_NACIONAL`, `ASUETO_UNCO`, `RECESO`).
10. `cronogramas`: `id`, `periodo_academico_id`, `carrera_id`, `plan_estudio_id`, `estado` (`BORRADOR`, `EN_REVISION`, `PUBLICADO`), `publicado_por_id`, `fecha_publicacion`.
11. `evaluaciones`: `id`, `cronograma_id`, `materia_id`, `tipo_evaluacion_id` (Parcial 1, Parcial 2, Recuperatorio, TP Integrador), `fecha_evaluacion`, `hora_inicio`, `hora_fin`, `modalidad`, `aula`, `observaciones`, `creado_por_id`, `estado` (`PROPUESTA`, `APROBADA`, `EN_CONFLICTO`).
12. `historial_cambios`: `id`, `evaluacion_id`, `usuario_id`, `fecha_anterior`, `fecha_nueva`, `motivo`, `timestamp`.

---

## 6. Stack Tecnológico y Componentes

1. **Backend**:
   - Python 3.12 / Flask.
   - **Flask-SQLAlchemy** con MariaDB Connector / PyMySQL.
   - **Flask-Login** & **Flask-Bcrypt** para autenticación y control de sesiones seguras.
   - **WTForms / Flask-WTF** para formularios con validación CSRF.
   - **WeasyPrint / ReportLab** para exportación de cronogramas a PDF oficial con membrete de UNCo/CURZAS.
   - **ics / icalendar** para exportación de eventos a calendarios digitales.
2. **Frontend**:
   - **Tailwind CSS** para un diseño moderno, institucional (paleta UNCo azul/celeste/blanco), responsivo y accesible.
   - **Lucide Icons** / SVG icons limpios.
   - **Alpine.js / Vanilla JS** para interactividad ágil en calendarios, filtros dinámicos, matrices y modales de resolución de conflictos.
   - **FullCalendar / Interactive Calendar Matrix** para visualización clara por año y cátedra.
3. **Base de Datos**:
   - **MariaDB 11.4 LTS**.
4. **Contenedores y Orquestación**:
   - **Podman** con `podman-compose` / `compose.yaml`.
   - Contenedor 1: `intercatedras-db` (MariaDB, volumen persistente de datos, healthcheck).
   - Contenedor 2: `intercatedras-web` (Gunicorn + Flask, entrada automatizada con migraciones de DB y precarga de datos iniciales/seed).

---

## 7. Estructura de Directorios del Proyecto

```
Intercatedras/
├── compose.yaml                    # Configuración Podman Compose (DB + Web)
├── Containerfile                   # Definición de contenedor para Flask Web App
├── .env.example                    # Variables de entorno de muestra
├── README.md                       # Documentación de uso, instalación y despliegue
├── PLAN.md                         # Este documento de arquitectura y planificación
├── requirements.txt                # Dependencias Python
├── seed_data.py                    # Script de inicialización de datos (carreras CURZAS, admin, etc.)
├── app/
│   ├── __init__.py                 # Factory app de Flask, extensiones y registro de blueprints
│   ├── config.py                   # Configuraciones (Dev, Prod, Test)
│   ├── models/                     # Modelos SQLAlchemy
│   │   ├── __init__.py
│   │   ├── usuario.py
│   │   ├── academico.py            # Departamento, Carrera, Plan, Materia
│   │   ├── calendario.py           # Periodo, Feriados
│   │   └── evaluacion.py           # Cronograma, Evaluacion, Historial
│   ├── services/                   # Lógica de Negocio
│   │   ├── __init__.py
│   │   ├── rule_engine.py          # Validador estricto de Ord. 1111/25
│   │   ├── calendar_service.py     # Generación de matrices y cálculo de días hábiles
│   │   └── export_service.py       # Generador de PDF institucional e iCalendar (.ics)
│   ├── routes/                     # Blueprints / Controladores
│   │   ├── __init__.py
│   │   ├── auth.py                 # Login, logout, perfil
│   │   ├── public.py               # Vista pública / estudiantil
│   │   ├── profesor.py             # Carga y gestión de cátedras
│   │   ├── organizador.py          # Conciliación, resolución de conflictos y publicación
│   │   └── admin.py                # CRUD de planes, usuarios, feriados y auditoría
│   ├── templates/                  # Vistas Jinja2 con Tailwind CSS
│   │   ├── base.html               # Layout institucional UNCo CURZAS
│   │   ├── public/                 # Vistas públicas de consulta y descarga
│   │   ├── auth/                   # Formularios de login
│   │   ├── profesor/               # Formularios de fechas, simulación en vivo
│   │   ├── organizador/            # Matriz intercátedras, calendario de conflictos
│   │   └── admin/                  # Paneles de gestión académica y usuarios
│   └── static/                     # Assets estáticos (CSS Tailwind, JS, logos UNCo)
│       ├── css/
│       ├── js/
│       └── img/
└── tests/                          # Suite de pruebas automatizadas
    ├── test_rule_engine.py         # Pruebas exhaustivas de las reglas 48h/72h y max 2/sem
    └── test_routes.py              # Pruebas de integración de endpoints
```

---

## 8. Plan de Implementación Fase por Fase

### Fase 1: Entorno de Contenedores y Configuración Base
- Crear `compose.yaml`, `Containerfile`, `requirements.txt`, `.env.example`.
- Configurar base de datos MariaDB con volumen persistente y usuario de aplicación.
- Configurar App Factory de Flask, extensiones (`SQLAlchemy`, `Flask-Login`, `Flask-WTF`).

### Fase 2: Modelos de Datos y Migraciones
- Implementar modelos en `app/models/` para Usuarios, Departamentos, Carreras, Planes de Estudio, Materias, Períodos, Feriados y Evaluaciones.
- Crear script `seed_data.py` con estructura real de departamentos y carreras del CURZAS (e.g. Dpto. Informática con Lic. en Sistemas de Información y Tecnicatura en Administración de Sistemas; Dpto. Administración; etc.) y usuarios de prueba para los 3 roles.

### Fase 3: Motor de Reglas (Ord. 1111/25) y Pruebas Unitarias
- Implementar `app/services/rule_engine.py`:
  - Detección de solapamiento exacto de fechas.
  - Verificación de intervalo mínimo de 48 horas (o 72 horas configurables).
  - Verificación de tope de 2 evaluaciones por semana hábil.
  - Manejo de feriados y asuetos.
- Desarrollar suite de tests unitarios (`pytest`) para validar todos los casos borde de la ordenanza.

### Fase 4: Controladores, Autenticación y RBAC
- Implementar rutas en `app/routes/auth.py` con control de sesiones y decoradores `@role_required`.
- Implementar panel de administración en `app/routes/admin.py` para gestión de entidades y feriados.

### Fase 5: Vistas de Docente y Organizador (UI con Tailwind CSS)
- **Panel Docente (`profesor.py`)**: Interfaz para que el docente seleccione su materia, cargue parciales/recuperatorios y vea inmediatamente alertas visuales en caso de conflicto con otras materias de su mismo año.
- **Panel Organizador (`organizador.py`)**: Tablero tipo matriz y calendario mensual/semanal con filtros por carrera/año. Visualización interactiva con semaforización (verde: OK, amarillo: advertencia, rojo: conflicto bloqueante). Herramienta de aprobación y publicación.

### Fase 6: Portal Público y Módulo de Exportación
- **Portal Público (`public.py`)**: Buscador ágil sin credenciales para estudiantes y comunidad educativa.
- **Exportador (`export_service.py`)**:
  - Generación de PDF oficial listo para imprimir y cartelera institucional.
  - Generación de feed `.ics` para sincronización con calendarios de Google / Outlook / celulares.

### Fase 7: Pruebas de Despliegue con Podman y Verificación
- Ejecutar despliegue completo con `podman compose up --build`.
- Verificar inicialización de base de datos, persistencia de datos, navegación en todos los roles y flujo completo de carga -> resolución de conflictos -> publicación.

---

## 9. Plan de Verificación y Testing

### Pruebas Automatizadas
1. **Tests del Motor de Reglas (`tests/test_rule_engine.py`)**:
   - `test_solapamiento_mismo_dia`: Dos materias del mismo año no pueden evaluar el mismo día.
   - `test_intervalo_48hs_valido`: Examen lunes y jueves (válido).
   - `test_intervalo_48hs_invalido`: Examen lunes y martes (inválido).
   - `test_intervalo_72hs_plan_especial`: Evaluación de planes con >3 materias.
   - `test_limite_dos_evaluaciones_semanales`: Intento de cargar 3 evaluaciones en la misma semana (inválido).
   - `test_feriados_y_dias_inhabiles`: Examen en día feriado o asueto (rechazado).
2. **Ejecución**:
   ```bash
   pytest tests/ -v
   ```

### Verificación Manual
1. **Despliegue Podman**:
   ```bash
   podman compose up -d --build
   podman compose ps
   ```
2. **Prueba de Flujo de Roles**:
   - Ingresar como `Admin`: Crear período 2026-1C, cargar feriados y asignar materias a docentes.
   - Ingresar como `Profesor A`: Cargar Parcial 1 de "Programación Orientada a Objetos" para el 15/04/2026.
   - Ingresar como `Profesor B`: Intentar cargar Parcial 1 de "Bases de Datos" (mismo año) para el 16/04/2026 -> verificar alerta instantánea de infracción de regla 48h.
   - Ingresar como `Organizador`: Observar el tablero de conflictos, reasignar fecha en consenso al 20/04/2026, aprobar y publicar el cronograma.
   - Ingresar como `Público/Estudiante`: Acceder al portal, filtrar por Licenciatura en Sistemas -> 2º Año -> 1º Cuatrimestre, verificar fechas publicadas y descargar el PDF y archivo `.ics`.
