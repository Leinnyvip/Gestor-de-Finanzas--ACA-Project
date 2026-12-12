import logging
import os
import smtplib
from datetime import datetime, timedelta, timezone
from email.mime.text import MIMEText

from dotenv import load_dotenv
from fastapi import APIRouter, BackgroundTasks
from jose import jwt
from pydantic import BaseModel, EmailStr

from database import obtener_conexion
from seguridad_tokens import ALGORITHM, SECRET_KEY, huella_password

load_dotenv()

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["Auth"])

FRONTEND_URL = os.getenv("FRONTEND_URL", "http://localhost:4200")
RESET_MINUTOS = 15


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


def enviar_correo_recuperacion(destinatario: str, enlace: str) -> None:
    try:
        remitente = os.getenv("EMAIL_REMITENTE")
        password_app = os.getenv("EMAIL_PASSWORD_APP")
        if not remitente or not password_app:
            raise ValueError("Faltan las credenciales de correo en el .env")

        cuerpo = (
            "Hola,\n\n"
            "Recibimos una solicitud para restablecer tu contraseña.\n"
            f"Haz clic en el siguiente enlace (válido por {RESET_MINUTOS} minutos):\n\n"
            f"{enlace}\n\n"
            "Si no fuiste tú, ignora este mensaje."
        )
        msg = MIMEText(cuerpo, _charset="utf-8")
        msg["Subject"] = "Recuperación de contraseña - Gestor de Finanzas"
        msg["From"] = remitente
        msg["To"] = destinatario

        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=15) as server:
            server.login(remitente, password_app)
            server.send_message(msg)
    except Exception:
        logger.exception("No se pudo enviar el correo de recuperación")


@router.post(
    "/forgot-password",
    summary="Solicitar recuperación de contraseña",
)
def forgot_password(data: ForgotPasswordRequest, background_tasks: BackgroundTasks):
    correo = data.email.strip().lower()

    conn = obtener_conexion()
    try:
        usuario = conn.execute(
            "SELECT correo, password_hash FROM configuracion_usuario WHERE LOWER(correo) = ?",
            (correo,),
        ).fetchone()

        if usuario:
            ahora = datetime.now(timezone.utc)
            payload = {
                "sub": usuario["correo"],
                "type": "reset",
                "pwd": huella_password(usuario["password_hash"]),
                "iat": ahora,
                "exp": ahora + timedelta(minutes=RESET_MINUTOS),
            }
            token = jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
            enlace = f"{FRONTEND_URL}/reset-password?token={token}"

            background_tasks.add_task(
                enviar_correo_recuperacion, usuario["correo"], enlace
            )

            conn.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (?, ?)",
                ("RECUPERACION_SOLICITADA", f"Solicitud para {usuario['correo']}"),
            )
            conn.commit()
    finally:
        conn.close()

    
    return {"message": "Si el correo existe, recibirás un enlace de recuperación."}