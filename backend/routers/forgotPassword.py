import json
import logging
import os
import smtplib
import urllib.request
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


def _enviar_via_brevo(api_key: str, remitente: str, destinatario: str, cuerpo: str) -> None:
    payload = json.dumps(
        {
            "sender": {"name": "Gestor de Finanzas", "email": remitente},
            "to": [{"email": destinatario}],
            "subject": "Recuperación de contraseña - Gestor de Finanzas",
            "textContent": cuerpo,
        }
    ).encode("utf-8")

    req = urllib.request.Request(
        "https://api.brevo.com/v3/smtp/email",
        data=payload,
        headers={
            "accept": "application/json",
            "api-key": api_key,
            "content-type": "application/json",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        if resp.status not in (200, 201, 202):
            raise RuntimeError(f"Brevo respondió con estado HTTP {resp.status}")


def enviar_correo_recuperacion(destinatario: str, enlace: str) -> None:
    try:
        remitente = os.getenv("EMAIL_REMITENTE")
        if not remitente:
            raise ValueError("Falta EMAIL_REMITENTE en las variables de entorno")

        cuerpo = (
            "Hola,\n\n"
            "Recibimos una solicitud para restablecer tu contraseña.\n"
            f"Haz clic en el siguiente enlace (válido por {RESET_MINUTOS} minutos):\n\n"
            f"{enlace}\n\n"
            "Si no fuiste tú, ignora este mensaje."
        )

        brevo_api_key = os.getenv("BREVO_API_KEY")
        if brevo_api_key:
            _enviar_via_brevo(brevo_api_key, remitente, destinatario, cuerpo)
            return

        password_app = os.getenv("EMAIL_PASSWORD_APP")
        if not password_app:
            raise ValueError("Falta BREVO_API_KEY o EMAIL_PASSWORD_APP en el entorno")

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
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT correo, password_hash FROM configuracion_usuario WHERE LOWER(correo) = %s",
                (correo,),
            )
            usuario = cursor.fetchone()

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

                cursor.execute(
                    "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                    ("RECUPERACION_SOLICITADA", f"Solicitud para {usuario['correo']}"),
                )
                conn.commit()
    finally:
        conn.close()

    return {"message": "Si el correo existe, recibirás un enlace de recuperación."}