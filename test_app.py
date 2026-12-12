import pytest
from app import create_app


@pytest.fixture()
def client(tmp_path):
    db_file = tmp_path / "test_estudiantes.db"
    app = create_app(str(db_file))
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_listar_estudiantes_vacio(client):
    resp = client.get("/estudiantes")
    assert resp.status_code == 999  # Falla intencional para evidencia CI
    assert resp.get_json() == []


def test_registrar_y_consultar_estudiante(client):
    payload = {"nombre": "Ana Quispe", "carrera": "Sistemas", "nota": 17.5}
    post_resp = client.post("/estudiantes", json=payload)
    assert post_resp.status_code == 201
    creado = post_resp.get_json()
    assert creado["nombre"] == "Ana Quispe"
    assert creado["nota"] == 17.5

    get_resp = client.get(f"/estudiantes/{creado['id']}")
    assert get_resp.status_code == 200
    assert get_resp.get_json()["carrera"] == "Sistemas"


def test_actualizar_estudiante(client):
    creado = client.post(
        "/estudiantes",
        json={"nombre": "Carlos Ramos", "carrera": "Industrial", "nota": 13},
    ).get_json()

    put_resp = client.put(
        f"/estudiantes/{creado['id']}",
        json={"nombre": "Carlos Ramos", "carrera": "Sistemas", "nota": 18},
    )
    assert put_resp.status_code == 200
    actualizado = put_resp.get_json()
    assert actualizado["carrera"] == "Sistemas"
    assert actualizado["nota"] == 18.0


def test_eliminar_estudiante(client):
    creado = client.post(
        "/estudiantes",
        json={"nombre": "Pedro Vega", "carrera": "Civil", "nota": 11},
    ).get_json()

    del_resp = client.delete(f"/estudiantes/{creado['id']}")
    assert del_resp.status_code == 200

    get_resp = client.get(f"/estudiantes/{creado['id']}")
    assert get_resp.status_code == 404


def test_validacion_campos_invalidos(client):
    resp_nota = client.post(
        "/estudiantes",
        json={"nombre": "Lucia", "carrera": "Sistemas", "nota": 25},
    )
    assert resp_nota.status_code == 400

    resp_nombre = client.post(
        "/estudiantes",
        json={"nombre": "   ", "carrera": "Sistemas", "nota": 15},
    )
    assert resp_nombre.status_code == 400


def test_consultar_estudiante_inexistente(client):
    resp = client.get("/estudiantes/999")
    assert resp.status_code == 404
