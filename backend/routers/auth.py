from fastapi import APIRouter, HTTPException
from database import obtener_conexion, cifrar_password
from models import LoginRequest

router = APIRouter(tags=["Autenticación"])

@router.post("/api/login")
def iniciar_sesion(datos: LoginRequest):
    conn = obtener_conexion()
    usuario = conn.execute(
        "SELECT nombre_usuario, correo, password_hash FROM configuracion_usuario WHERE id_config = 1"
    ).fetchone()

    correo_valido = datos.correo.strip().lower() == usuario["correo"].lower()
    pass_valida = cifrar_password(datos.password) == usuario["password_hash"]

    if not (correo_valido and pass_valida):
        conn.execute(
            "INSERT INTO auditoria_logs (accion, detalle) VALUES (?, ?)",
            ("LOGIN_FALLIDO", f"Intento fallido con correo {datos.correo}")
        )
        conn.commit()
        conn.close()
        raise HTTPException(status_code=401, detail="Correo o contraseña incorrectos")
        

    conn.execute(
        "INSERT INTO auditoria_logs (accion, detalle) VALUES (?, ?)",
        ("LOGIN", f"Acceso exitoso: {usuario['correo']}")
    )
    conn.commit()
    conn.close()
    return {
        "mensaje": "Acceso concedido",
        "usuario": usuario["nombre_usuario"],
        "correo": usuario["correo"]
    }