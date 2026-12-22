import os
import requests

BASE_URL = os.getenv("API_BASE_URL", "https://gestor-de-finanzas-aca-project.onrender.com")


class ApiClient:
    def __init__(self, base_url: str = BASE_URL):
        self.base_url = base_url.rstrip("/")
        self.token: str | None = None

    def _headers(self) -> dict:
        headers = {"Content-Type": "application/json"}
        if self.token:
            headers["Authorization"] = f"Bearer {self.token}"
        return headers

    def login(self, email: str, password: str) -> tuple[bool, dict | str]:
        """Intenta iniciar sesión y guarda el token si el backend devuelve uno."""
        try:
            resp = requests.post(
                f"{self.base_url}/api/login",
                json={"correo": email, "password": password},
                timeout=25,
            )
            if resp.status_code == 200:
                data = resp.json()
                self.token = data.get("access_token") or data.get("token")
                return True, data
            return False, f"Error ({resp.status_code}): {resp.text}"
        except requests.RequestException as exc:
            return False, f"No se pudo conectar con el backend: {exc}"

    def obtener_categorias(self, tipo: str | None = None) -> tuple[bool, list | str]:
        """Obtiene categorías desde GET /api/categorias."""
        params = {"tipo": tipo.upper()} if tipo else {}
        try:
            resp = requests.get(
                f"{self.base_url}/api/categorias",
                params=params,
                headers=self._headers(),
                timeout=25,
            )
            if resp.status_code == 200:
                return True, resp.json()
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
            resp = requests.get(
                f"{self.base_url}/api/movimientos",
                params=params,
                headers=self._headers(),
                timeout=25,
            )
            if resp.status_code == 200:
                return True, resp.json()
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
            resp = requests.post(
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