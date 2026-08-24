from datetime import date
from app.extensions import db
from app.models.evaluacion import Cronograma

def test_public_index_status(client):
    response = client.get("/")
    assert response.status_code == 200
    assert b"CURZAS" in response.data
    assert b"Cronograma Inter-c" in response.data


def test_public_view_cronograma(client, app):
    with app.app_context():
        crono = Cronograma.query.first()
        crono_id = crono.id
    response = client.get(f"/cronograma/{crono_id}")
    assert response.status_code == 200
    assert b"Matriz Visual" in response.data


def test_public_export_ics(client, app):
    with app.app_context():
        crono = Cronograma.query.first()
        crono_id = crono.id
    response = client.get(f"/cronograma/{crono_id}/export/ics")
    assert response.status_code == 200
    assert response.headers["Content-Type"].startswith("text/calendar")
    assert b"BEGIN:VCALENDAR" in response.data


def test_login_and_logout(client):
    # GET login
    res = client.get("/auth/login")
    assert res.status_code == 200
    assert b"Acceso al Sistema" in res.data

    # POST login correcto
    res_post = client.post("/auth/login", data={
        "email": "admin@test.com",
        "password": "pass123"
    }, follow_redirects=True)
    assert res_post.status_code == 200
    assert b"Bienvenido" in res_post.data

    # Logout
    res_out = client.get("/auth/logout", follow_redirects=True)
    assert res_out.status_code == 200
    assert b"cerrado" in res_out.data


def test_api_validar_fecha_endpoint(client, app):
    # Login as admin
    client.post("/auth/login", data={"email": "admin@test.com", "password": "pass123"})

    with app.app_context():
        crono = Cronograma.query.first()
        materia_id = crono.plan_estudio.materias_asociadas[0].materia_id
        crono_id = crono.id

    # Test date validation endpoint
    response = client.post("/profesor/api/validar-fecha", json={
        "cronograma_id": crono_id,
        "materia_id": materia_id,
        "fecha": "2026-04-15"
    })
    assert response.status_code == 200
    json_data = response.get_json()
    assert "is_valid" in json_data
    assert json_data["is_valid"] is True
