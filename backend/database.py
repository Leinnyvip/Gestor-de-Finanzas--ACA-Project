import sqlite3
import hashlib
from pathlib import Path

DB_PATH = Path(__file__).parent / "finazas.db"

def cifrar_password(password: str) -> str:
    
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def obtener_conexion():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def crear_base_datos():
    conn = obtener_conexion()
    cursor = conn.cursor()

    cursor.executescript("""
    
    CREATE TABLE IF NOT EXISTS configuracion_usuario (
    id_config INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre_usuario TEXT NOT NULL,
    correo TEXT NOT NULL UNIQUE COLLATE NOCASE,
    password_hash TEXT NOT NULL,
    fecha_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

   
    CREATE TABLE IF NOT EXISTS categorias (
        id_categoria INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL,
        tipo TEXT NOT NULL CHECK (tipo IN ('INGRESO', 'GASTO', 'AHORRO')),
        color_hex TEXT DEFAULT '#3B82F6'
    );

    
    CREATE TABLE IF NOT EXISTS movimientos (
            id_movimiento INTEGER PRIMARY KEY AUTOINCREMENT,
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
    

    
    CREATE TABLE IF NOT EXISTS auditoria_logs (
        id_log INTEGER PRIMARY KEY AUTOINCREMENT,
        accion TEXT NOT NULL,
        detalle TEXT NOT NULL,
        fecha_evento TIMESTAMP DEFAULT CURRENT_TIMESTAMP
    );
    """)

    cursor.execute("SELECT COUNT(*) FROM configuracion_usuario")
    if cursor.fetchone()[0] == 0:
        
        cursor.execute(
            "INSERT INTO configuracion_usuario (id_config, nombre_usuario, correo, password_hash) VALUES (1, ?, ?, ?)",
            ("Pepito Perez", "pepito@cun.edu.co", cifrar_password("12345678"))
        )

        
        categorias = [
            ("Arriendo", "GASTO", "#EF4444"),
            ("Servicios", "GASTO", "#3B82F6"),
            ("Mercado", "GASTO", "#F59E0B"),
            ("Transporte", "GASTO", "#8B5CF6"),
            ("Salud", "GASTO", "#EC4899"),
            ("Nómina / Salario", "INGRESO", "#10B981"),
            ("Ingreso Extra", "INGRESO", "#34D399"),
            ("Ahorro Personal", "AHORRO", "#2563EB"),
        ]
        cursor.executemany(
            "INSERT INTO categorias (nombre, tipo, color_hex) VALUES (?, ?, ?)",
            categorias
        )

    conn.commit()
    conn.close()
    print(f"Base de datos lista en: {DB_PATH}")

if __name__ == "__main__":
    crear_base_datos()