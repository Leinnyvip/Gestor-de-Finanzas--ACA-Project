import sqlite3

from fastapi import APIRouter, HTTPException, status

from database import obtener_conexion, cifrar_password
from models import RegistroRequest, RegistroResponse

router = APIRouter(prefix="/api", tags=["Autenticación"])


@router.post(
    "/registro",
    response_model=RegistroResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar usuario nuevo",
    responses={409: {"description": "El correo ya está registrado"}},
)
def registrar_usuario(datos: RegistroRequest):
    correo = datos.correo.strip().lower()

    conn = obtener_conexion()
    try:
        try:
            cursor = conn.execute(
                """
                INSERT INTO configuracion_usuario (nombre_usuario, correo, password_hash)
                VALUES (?, ?, ?)
                """,
                (datos.nombre_usuario, correo, cifrar_password(datos.password)),
            )
        except sqlite3.IntegrityError:
            conn.rollback()
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="Ya existe una cuenta con ese correo",
            )

        nuevo_id = cursor.lastrowid
        conn.execute(
            "INSERT INTO auditoria_logs (accion, detalle) VALUES (?, ?)",
            ("REGISTRO", f"Usuario registrado: {correo} (id {nuevo_id})"),
        )
        conn.commit()

        return {
            "mensaje": "Usuario registrado correctamente",
            "id_usuario": nuevo_id,
            "usuario": datos.nombre_usuario,
            "correo": correo,
        }
    finally:
        conn.close()