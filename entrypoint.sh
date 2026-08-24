#!/usr/bin/env bash
set -e

echo "=== Iniciando Sistema Intercátedras CURZAS ==="

# Esperar a que la base de datos esté lista
python3 - <<'EOF'
import os
import time
import socket

host = os.environ.get("DB_HOST", "db")
port = int(os.environ.get("DB_PORT", 3306))

print(f"Verificando conexión con la base de datos en {host}:{port}...")
max_retries = 30
for i in range(max_retries):
    try:
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.settimeout(2)
        sock.connect((host, port))
        sock.close()
        print("¡Conexión exitosa a la base de datos!")
        break
    except Exception as e:
        print(f"Esperando a MariaDB ({i+1}/{max_retries})...")
        time.sleep(2)
else:
    print("No se pudo conectar a la base de datos en el tiempo esperado.")
EOF

# Inicializar tablas y precarga de datos iniciales
echo "Inicializando esquema de base de datos y datos del CURZAS..."
python3 seed_data.py

echo "Iniciando servidor web Gunicorn en el puerto 5000..."
exec gunicorn --bind 0.0.0.0:5000 --workers 3 --threads 2 "wsgi:app"
