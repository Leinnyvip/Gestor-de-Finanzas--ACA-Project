import psycopg
from psycopg import errors as pg_errors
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
    nombre_limpio = datos.nombre_usuario.strip()

    conn = obtener_conexion()
    try:
        with conn.cursor() as cursor:
            try:
                cursor.execute(
                    """
                    INSERT INTO configuracion_usuario (nombre_usuario, correo, password_hash)
                    VALUES (%s, %s, %s)
                    RETURNING id_config
                    """,
                    (nombre_limpio, correo, cifrar_password(datos.password)),
                )
                fila_id = cursor.fetchone()
                nuevo_id = (
                    fila_id["id_config"] if isinstance(fila_id, dict) else fila_id[0]
                )
            except (pg_errors.UniqueViolation, psycopg.IntegrityError):
                conn.rollback()
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail="Ya existe una cuenta con ese correo",
                )

            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                ("REGISTRO", f"Usuario registrado: {correo} (id {nuevo_id})"),
            )
            conn.commit()

            return {
                "mensaje": "Usuario registrado correctamente",
                "id_usuario": nuevo_id,
                "usuario": nombre_limpio,
                "correo": correo,
            }
    finally:
        conn.close()