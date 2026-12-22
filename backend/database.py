import hashlib
import os
from pathlib import Path
import psycopg
from psycopg.rows import dict_row
from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv()


def cifrar_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def obtener_conexion():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError(
            "No se encontró la variable de entorno DATABASE_URL. "
            "Configúrala en Render o en un archivo .env dentro de backend/."
        )
    # dict_row permite acceder a columnas por nombre (ej. fila["nombre"])
    return psycopg.connect(database_url, row_factory=dict_row)


def crear_base_datos() -> None:
    categorias = [
        ("Arriendo", "GASTO", "#EF4444"),
        ("Servicios", "GASTO", "#3B82F6"),
        ("Mercado", "GASTO", "#F59E0B"),
        ("Transporte", "GASTO", "#8B5CF6"),
        ("Diversion", "GASTO", "#F65C97"),
        ("Salud", "GASTO", "#EC4899"),
        ("Nómina / Salario", "INGRESO", "#10B981"),
        ("Ingreso Extra", "INGRESO", "#34D399"),
        ("Ahorro Personal", "AHORRO", "#2563EB"),
    ]

    with obtener_conexion() as conn:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS configuracion_usuario (
                    id_config SERIAL PRIMARY KEY,
                    nombre_usuario TEXT NOT NULL,
                    correo TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL,
                    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

            cursor.execute(
                """
                CREATE UNIQUE INDEX IF NOT EXISTS idx_configuracion_usuario_correo_lower
                    ON configuracion_usuario (LOWER(correo));
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS categorias (
                    id_categoria SERIAL PRIMARY KEY,
                    nombre TEXT NOT NULL,
                    tipo TEXT NOT NULL CHECK (tipo IN ('INGRESO', 'GASTO', 'AHORRO')),
                    color_hex TEXT DEFAULT '#3B82F6'
                );
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS movimientos (
                    id_movimiento SERIAL PRIMARY KEY,
                    id_usuario INTEGER NOT NULL,
                    id_categoria INTEGER NOT NULL,
                    descripcion TEXT NOT NULL,
                    monto REAL NOT NULL CHECK (monto > 0),
                    tipo TEXT NOT NULL CHECK (tipo IN ('INGRESO', 'GASTO', 'AHORRO')),
                    fecha_movimiento TEXT NOT NULL,
                    fecha_registro TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (id_usuario) REFERENCES configuracion_usuario(id_config) ON DELETE CASCADE,
                    FOREIGN KEY (id_categoria) REFERENCES categorias(id_categoria) ON DELETE RESTRICT
                );
                """
            )

            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS auditoria_logs (
                    id_log SERIAL PRIMARY KEY,
                    accion TEXT NOT NULL,
                    detalle TEXT NOT NULL,
                    fecha_evento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                );
                """
            )

            cursor.execute("SELECT COUNT(*) AS total FROM configuracion_usuario")
            if cursor.fetchone()["total"] == 0:
                cursor.execute(
                    """
                    INSERT INTO configuracion_usuario (id_config, nombre_usuario, correo, password_hash)
                    VALUES (1, %s, %s, %s)
                    ON CONFLICT (id_config) DO NOTHING
                    """,
                    ("Pepito Perez", "pepito@cun.edu.co", cifrar_password("12345678")),
                )

            cursor.execute("SELECT COUNT(*) AS total FROM categorias")
            if cursor.fetchone()["total"] == 0:
                cursor.executemany(
                    "INSERT INTO categorias (nombre, tipo, color_hex) VALUES (%s, %s, %s)",
                    categorias,
                )

        conn.commit()
    print("Base de datos PostgreSQL verificada/lista correctamente.")


if __name__ == "__main__":
    crear_base_datos()