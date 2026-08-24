FROM docker.io/library/python:3.12-slim

# Evitar prompts y configurar Python
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

# Instalar dependencias del sistema necesarias
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Instalar dependencias Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copiar código fuente de la aplicación
COPY . .

# Dar permisos de ejecución al script de entrada
RUN chmod +x entrypoint.sh

# Exponer el puerto de la aplicación
EXPOSE 5000

# Punto de entrada
ENTRYPOINT ["./entrypoint.sh"]
