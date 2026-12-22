import hmac

from fastapi import APIRouter, HTTPException
from jose import JWTError, jwt
from pydantic import BaseModel, Field

from database import obtener_conexion, cifrar_password
from seguridad_tokens import ALGORITHM, SECRET_KEY, huella_password

router = APIRouter(prefix="/api", tags=["Auth"])

ERROR_TOKEN = "El enlace ha expirado, ya fue utilizado o es inválido"


class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(..., min_length=8, max_length=128)


@router.post(
    "/reset-password",
    responses={400: {"description": "Token inválido, expirado o ya utilizado"}},
)
def reset_password(data: ResetPasswordRequest):
    try:
        payload = jwt.decode(
            data.token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
            options={"require_exp": True},
        )
    except JWTError:
        raise HTTPException(status_code=400, detail=ERROR_TOKEN)

    correo = payload.get("sub")
    huella_token = payload.get("pwd")

    if payload.get("type") != "reset" or not correo or not huella_token:
        raise HTTPException(status_code=400, detail=ERROR_TOKEN)

    conn = obtener_conexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_config, correo, password_hash "
                "FROM configuracion_usuario WHERE LOWER(correo) = %s",
                (correo.strip().lower(),),
            )
            usuario = cursor.fetchone()

            if not usuario or not hmac.compare_digest(
                huella_token, huella_password(usuario["password_hash"])
            ):
                raise HTTPException(status_code=400, detail=ERROR_TOKEN)

            cursor.execute(
                "UPDATE configuracion_usuario SET password_hash = %s WHERE id_config = %s",
                (cifrar_password(data.new_password), usuario["id_config"]),
            )
            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                ("PASSWORD_RESTABLECIDA", f"Contraseña restablecida: {usuario['correo']}"),
            )
            conn.commit()
    finally:
        conn.close()

    return {"message": "Contraseña actualizada correctamente"}