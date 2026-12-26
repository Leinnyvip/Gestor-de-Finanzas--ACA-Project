import base64
import json
import os
import requests

BASE_URL = os.getenv(
    "API_BASE_URL",
    "https://gestor-de-finanzas-aca-project.onrender.com",
)


class ApiClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None
        self.id_usuario: int | None = None
        self.usuario_nombre: str = ""
        self.session = requests.Session()

    def _headers(self) -> dict:
        headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "Pragma": "no-cache",
        }
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def logout(self) -> None:
        self.token = None
        self.id_usuario = None
        self.usuario_nombre = ""
        if hasattr(self, "session") and self.session is not None:
            self.session.cookies.clear()

    @staticmethod
    def _decodificar_jwt_payload(token: str | None) -> dict:
        if not token or token.count(".") != 2:
            return {}
        try:
            parte = token.split(".")[1]
            parte += "=" * (-len(parte) % 4)
            raw = base64.urlsafe_b64decode(parte.encode("utf-8"))
            data = json.loads(raw.decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}

    def _extraer_usuario(
        self, data: dict, fallback_email: str, token: str | None = None
    ) -> tuple[int | None, str]:
        candidatos = [data]
        for clave in ("usuario", "user", "data"):
            interno = data.get(clave)
            if isinstance(interno, dict):
                candidatos.append(interno)
        jwt_data = self._decodificar_jwt_payload(token)
        if jwt_data:
            candidatos.append(jwt_data)

        user_id = None
        nombre = ""

        for obj in candidatos:
            if user_id is None:
                for k in ("id_usuario", "user_id", "usuario_id", "sub", "id"):
                    val = obj.get(k)
                    if val is not None:
                        try:
                            user_id = int(val)
                            break
                        except (TypeError, ValueError):
                            pass
            if not nombre:
                for k in ("nombre", "name", "usuario_nombre", "correo", "email"):
                    val = obj.get(k)
                    if isinstance(val, str) and val.strip():
                        nombre = val.strip()
                        break

        return user_id, (nombre or fallback_email)

    def login(self, email: str, password: str) -> tuple[bool, dict | str]:
        self.logout()
        try:
            resp = self.session.post(
                f"{self.base_url}/api/login",
                json={"correo": email, "password": password},
                headers={"Content-Type": "application/json", "Cache-Control": "no-cache"},
                timeout=25,
            )
            if resp.status_code == 200:
                data = resp.json() if resp.content else {}
                if not isinstance(data, dict):
                    return False, "Respuesta de login inválida."

                token = data.get("access_token") or data.get("token")
                user_id, nombre = self._extraer_usuario(data, email, token=token)

                if not token and user_id is None:
                    return False, "El backend no devolvió sesión válida."

                self.token = token
                self.id_usuario = user_id
                self.usuario_nombre = nombre
                return True, data

            return False, f"Error ({resp.status_code}): {resp.text}"
        except requests.RequestException as exc:
            return False, f"No se pudo conectar con el backend: {exc}"

    def obtener_categorias(self, tipo: str | None = None) -> tuple[bool, list | str]:
        params = {"tipo": tipo.upper()} if tipo else {}
        try:
            resp = self.session.get(
                f"{self.base_url}/api/categorias",
                params=params,
                headers=self._headers(),
                timeout=25,
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    for clave in ("categorias", "categories", "data", "items"):
                        if isinstance(data.get(clave), list):
                            return True, data[clave]
                return True, data
            return False, f"Error ({resp.status_code}): {resp.text}"
        except requests.RequestException as exc:
            return False, f"Error de conexión: {exc}"

    def listar_movimientos(
        self,
        id_usuario: int,
        tipo: str | None = None,
        fecha: str | None = None,
    ) -> tuple[bool, list | str]:
        params: dict[str, object] = {"id_usuario": id_usuario}
        if tipo:
            params["tipo"] = tipo.upper()
        if fecha:
            params["fecha"] = fecha

        try:
            resp = self.session.get(
                f"{self.base_url}/api/movimientos",
                params=params,
                headers=self._headers(),
                timeout=25,
            )
            if resp.status_code == 200:
                data = resp.json()
                if isinstance(data, dict):
                    for clave in ("movimientos", "data", "items"):
                        if isinstance(data.get(clave), list):
                            return True, data[clave]
                return True, data
            return False, f"Error ({resp.status_code}): {resp.text}"
        except requests.RequestException as exc:
            return False, f"Error de conexión: {exc}"

    def crear_movimiento(
        self,
        id_usuario: int,
        id_categoria: int,
        descripcion: str,
        monto: float,
        tipo: str,
        fecha_movimiento: str,
    ) -> tuple[bool, dict | str]:
        payload = {
            "id_usuario": id_usuario,
            "id_categoria": id_categoria,
            "descripcion": descripcion,
            "monto": monto,
            "tipo": tipo.upper(),
            "fecha_movimiento": fecha_movimiento,
        }
        try:
            resp = self.session.post(
                f"{self.base_url}/api/movimientos",
                json=payload,
                headers=self._headers(),
                timeout=25,
            )
            if resp.status_code in (200, 201):
                return True, resp.json()
            return False, f"Error ({resp.status_code}): {resp.text}"
        except requests.RequestException as exc:
            return False, f"Error de conexión: {exc}"