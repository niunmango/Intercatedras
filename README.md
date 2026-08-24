# Sistema Web Intercátedras CURZAS (Ord. 1111/25 UNCo)

Sistema web institucional desarrollado para el **Centro Universitario Regional Zona Atlántica y Sur (CURZAS)** de la **Universidad Nacional del Comahue (UNCo)**. Su propósito es coordinar, validar y publicar cronogramas intercátedras de evaluaciones parciales y trabajos prácticos en estricto cumplimiento de la **Ordenanza Nº 1111/25** y la **Ordenanza Nº 0273/18**.

---

## 🎯 Reglas Principales de la Ordenanza Nº 1111/25

1. **No Superposición**: No pueden coincidir dos instancias evaluativas en la misma fecha para materias del mismo año y cuatrimestre.
2. **Intervalo Mínimo Obligatorio**: Mínimo de **48 horas** entre evaluaciones del mismo año (o **72 horas** para planes especiales con más de 3 materias por cuatrimestre según Art. 2).
3. **Límite Semanal**: Máximo de **2 evaluaciones por semana** (días hábiles) para asignaturas del mismo año académico.
4. **Respeto al Calendario Académico**: Bloqueo automático de fechas en días inhábiles, feriados nacionales, asuetos y domingos.
5. **Transparencia y Accesibilidad**: Publicación digital al inicio del cuatrimestre, portal público de consulta para estudiantes y exportación a **PDF oficial** y calendarios **iCalendar (.ics)**.

---

## 👥 Niveles de Usuarios y Accesos (RBAC)

- **Profesor (Docente de Cátedra)**: Carga y propone fechas para sus materias asignadas con validación y alertas de conflicto en tiempo real frente a otras materias del mismo año.
- **Organizador (Director de Departamento / Coordinador)**: Supervisa las carreras y planes del departamento, audita la matriz intercátedras, concilia superposiciones con los equipos de cátedra y aprueba/publica el cronograma oficial.
- **Administrador de Plataforma**: Administra la estructura institucional (Departamentos, Carreras, Planes, Asignaturas, Períodos lectivos, Feriados y Usuarios).
- **Portal Público / Estudiantes** (Sin Login): Consulta libre por carrera y año, visualización de la matriz de cursada y sincronización con Google Calendar / Apple Calendar.

---

## 🚀 Despliegue con Podman Compose

El proyecto incluye configuración completa para orquestarse mediante **Podman Compose** (o Docker Compose) con 2 contenedores:
1. `intercatedras_db`: Servidor **MariaDB 11.4 LTS** con volumen persistente de datos y healthcheck.
2. `intercatedras_web`: Aplicación **Flask + Gunicorn** con inicio automático y precarga de datos iniciales.

### 1. Iniciar los contenedores
```bash
podman-compose up -d --build
```
*(o con `docker-compose up -d --build`)*

### 2. Verificar estado de los contenedores
```bash
podman-compose ps
```

### 3. Acceso a la Aplicación
Abrir en el navegador:
👉 **http://localhost:5000**

---

## 🔑 Cuentas de Acceso Precargadas (Seed inicial)

| Rol | Correo Electrónico | Contraseña |
| :--- | :--- | :--- |
| **Administrador** | `admin@curzas.uncoma.edu.ar` | `Admin123!` |
| **Organizador (Dpto. Informática)** | `organizador.inf@curzas.uncoma.edu.ar` | `Org123!` |
| **Profesor (Algoritmos / POO)** | `profesor.algoritmos@curzas.uncoma.edu.ar` | `Prof123!` |
| **Profesor (Bases de Datos)** | `profesor.datos@curzas.uncoma.edu.ar` | `Prof123!` |
| **Profesor (Álgebra)** | `profesor.algebra@curzas.uncoma.edu.ar` | `Prof123!` |

---

## 💻 Ejecución Local (Desarrollo sin contenedores)

1. Crear y activar entorno virtual Python:
```bash
python3 -m venv venv
source venv/bin/activate
```

2. Instalar dependencias:
```bash
pip install -r requirements.txt
```

3. Precargar base de datos local (SQLite o MariaDB según `.env`):
```bash
USE_SQLITE=1 python3 seed_data.py
```

4. Iniciar servidor de desarrollo:
```bash
USE_SQLITE=1 python3 wsgi.py
```

5. Ejecutar suite de pruebas automatizadas:
```bash
pytest tests/ -v
```

---

## 📁 Estructura del Código

- `app/models/`: Modelos relacionales SQLAlchemy (Usuarios, Departamentos, Carreras, Planes, Materias, Períodos, Evaluaciones, Historial).
- `app/services/rule_engine.py`: Motor de validación exhaustiva de la Ordenanza 1111/25 y detector de solapamientos.
- `app/services/calendar_service.py`: Generador de matrices y cuadrículas de semanas y cátedras.
- `app/services/export_service.py`: Generador de calendarios `.ics` (iCalendar).
- `app/routes/`: Controladores con decoradores de seguridad por rol (`public`, `auth`, `profesor`, `organizador`, `admin`).
- `app/templates/`: Vistas Jinja2 estilizadas con **Tailwind CSS**.
- `compose.yaml` y `Containerfile`: Especificaciones de despliegue en Podman.
