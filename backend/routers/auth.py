import hmac
from fastapi import APIRouter, HTTPException
from database import obtener_conexion, cifrar_password
from models import LoginRequest

router = APIRouter(tags=["Autenticación"])


@router.post(
    "/api/login",
    responses={401: {"description": "Correo o contraseña incorrectos"}},
)
def iniciar_sesion(datos: LoginRequest):
    correo = datos.correo.strip().lower()
    conn = obtener_conexion()

    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id_config, nombre_usuario, correo, password_hash
                FROM configuracion_usuario
                WHERE LOWER(correo) = %s
                """,
                (correo,),
            )
            usuario = cursor.fetchone()

            hash_guardado = usuario["password_hash"] if usuario else ""
            pass_valida = hmac.compare_digest(
                cifrar_password(datos.password),
                hash_guardado,
            )

            if not (usuario and pass_valida):
                cursor.execute(
                    "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                    ("LOGIN_FALLIDO", f"Intento fallido con correo {correo}"),
                )
                conn.commit()
                raise HTTPException(
                    status_code=401,
                    detail="Correo o contraseña incorrectos",
                )

            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                (
                    "LOGIN",
                    f"Acceso exitoso: {usuario['correo']} (id {usuario['id_config']})",
                ),
            )
            conn.commit()

            return {
                "mensaje": "Acceso concedido",
                "id_usuario": usuario["id_config"],
                "usuario": usuario["nombre_usuario"],
                "correo": usuario["correo"],
            }
    finally:
        conn.close()