import os
import sqlite3
from pathlib import Path
from flask import Flask, jsonify, request

DEFAULT_DB = Path(__file__).with_name("estudiantes.db")


def get_db_path() -> str:
    return os.environ.get("ESTUDIANTES_DB_PATH", str(DEFAULT_DB))


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(get_db_path())
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with get_connection() as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS estudiantes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                nombre TEXT NOT NULL,
                carrera TEXT NOT NULL,
                nota REAL NOT NULL
            )
            """
        )
        conn.commit()


def validar_datos(data: dict | None) -> tuple[bool, str | None]:
    if not isinstance(data, dict):
        return False, "El cuerpo de la solicitud debe ser un objeto JSON válido."

    nombre = data.get("nombre")
    carrera = data.get("carrera")
    nota = data.get("nota")

    if not isinstance(nombre, str) or not nombre.strip():
        return False, "El campo 'nombre' es obligatorio y debe ser una cadena no vacía."
    if not isinstance(carrera, str) or not carrera.strip():
        return False, "El campo 'carrera' es obligatorio y debe ser una cadena no vacía."
    if not isinstance(nota, (int, float)) or isinstance(nota, bool):
        return False, "El campo 'nota' es obligatorio y debe ser numérico."
    if nota < 0 or nota > 20:
        return False, "El campo 'nota' debe estar comprendido entre 0 y 20."

    return True, None


def create_app(db_path: str | None = None) -> Flask:
    if db_path is not None:
        os.environ["ESTUDIANTES_DB_PATH"] = db_path

    app = Flask(__name__)
    init_db()

    @app.get("/")
    def index():
        return jsonify({"estado": "activo", "servicio": "API REST de Estudiantes"}), 200

    @app.get("/estudiantes")
    def listar_estudiantes():
        with get_connection() as conn:
            filas = conn.execute(
                "SELECT id, nombre, carrera, nota FROM estudiantes ORDER BY id"
            ).fetchall()
        return jsonify([dict(fila) for fila in filas]), 200

    @app.get("/estudiantes/<int:estudiante_id>")
    def consultar_estudiante(estudiante_id: int):
        with get_connection() as conn:
            fila = conn.execute(
                "SELECT id, nombre, carrera, nota FROM estudiantes WHERE id = ?",
                (estudiante_id,),
            ).fetchone()
        if fila is None:
            return jsonify({"error": "Estudiante no encontrado."}), 404
        return jsonify(dict(fila)), 200

    @app.post("/estudiantes")
    def registrar_estudiante():
        data = request.get_json(silent=True)
        valido, error = validar_datos(data)
        if not valido:
            return jsonify({"error": error}), 400

        with get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO estudiantes (nombre, carrera, nota) VALUES (?, ?, ?)",
                (data["nombre"].strip(), data["carrera"].strip(), float(data["nota"])),
            )
            conn.commit()
            nuevo_id = cursor.lastrowid
            fila = conn.execute(
                "SELECT id, nombre, carrera, nota FROM estudiantes WHERE id = ?",
                (nuevo_id,),
            ).fetchone()
        return jsonify(dict(fila)), 201

    @app.put("/estudiantes/<int:estudiante_id>")
    def actualizar_estudiante(estudiante_id: int):
        data = request.get_json(silent=True)
        valido, error = validar_datos(data)
        if not valido:
            return jsonify({"error": error}), 400

        with get_connection() as conn:
            cursor = conn.execute(
                """
                UPDATE estudiantes
                SET nombre = ?, carrera = ?, nota = ?
                WHERE id = ?
                """,
                (
                    data["nombre"].strip(),
                    data["carrera"].strip(),
                    float(data["nota"]),
                    estudiante_id,
                ),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return jsonify({"error": "Estudiante no encontrado."}), 404
            fila = conn.execute(
                "SELECT id, nombre, carrera, nota FROM estudiantes WHERE id = ?",
                (estudiante_id,),
            ).fetchone()
        return jsonify(dict(fila)), 200

    @app.delete("/estudiantes/<int:estudiante_id>")
    def eliminar_estudiante(estudiante_id: int):
        with get_connection() as conn:
            cursor = conn.execute(
                "DELETE FROM estudiantes WHERE id = ?",
                (estudiante_id,),
            )
            conn.commit()
            if cursor.rowcount == 0:
                return jsonify({"error": "Estudiante no encontrado."}), 404
        return jsonify({"mensaje": f"Estudiante {estudiante_id} eliminado correctamente."}), 200

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8000, debug=False)
