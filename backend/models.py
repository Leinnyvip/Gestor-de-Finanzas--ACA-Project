from typing import Optional
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class LoginRequest(BaseModel):
    correo: str
    password: str = Field(..., min_length=6)


class CategoriaCreate(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=50)
    tipo: str = Field(..., pattern="^(INGRESO|GASTO|AHORRO)$")
    color_hex: Optional[str] = "#3B82F6"


class MovimientoCreate(BaseModel):
    id_usuario: int = Field(..., gt=0)
    id_categoria: int = Field(..., gt=0)
    descripcion: str = Field(..., min_length=2, max_length=120)
    monto: float = Field(..., gt=0)
    tipo: str = Field(..., pattern="^(INGRESO|GASTO|AHORRO)$")
    fecha_movimiento: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


class RegistroRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    nombre_usuario: str = Field(..., min_length=2, max_length=60)
    correo: EmailStr
    password: str = Field(..., min_length=6, max_length=128)


class RegistroResponse(BaseModel):
    mensaje: str
    id_usuario: int
    usuario: str
    correo: str