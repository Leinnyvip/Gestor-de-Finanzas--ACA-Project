from typing import Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field
from typing import Annotated, Optional

from database import obtener_conexion

router = APIRouter(prefix="/api/categorias", tags=["Categorias"])


class CategoriaCreate(BaseModel):
    nombre: str = Field(..., min_length=2, max_length=50)
    tipo: str = Field(..., pattern="^(INGRESO|GASTO|AHORRO)$")
    color_hex: Optional[str] = "#3B82F6"


@router.get("")
def listar_categorias(tipo: Annotated[Optional[str], Query()] = None):
    conn = obtener_conexion()
    try:
        cursor = conn.cursor()
        if tipo:
            tipo_upper = tipo.upper()
            if tipo_upper not in ("INGRESO", "GASTO", "AHORRO"):
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="El tipo debe ser INGRESO, GASTO o AHORRO",
                )
            cursor.execute(
                """
                SELECT id_categoria, nombre, tipo, color_hex
                FROM categorias
                WHERE tipo = ?
                ORDER BY nombre ASC
                """,
                (tipo_upper,),
            )
        else:
            cursor.execute(
                """
                SELECT id_categoria, nombre, tipo, color_hex
                FROM categorias
                ORDER BY tipo ASC, nombre ASC
                """
            )
        filas = [dict(row) for row in cursor.fetchall()]
        return filas
    finally:
        conn.close()


@router.post("", status_code=status.HTTP_201_CREATED)
def crear_categoria(categoria: CategoriaCreate):
    conn = obtener_conexion()
    try:
        cursor = conn.cursor()
        nombre_limpio = categoria.nombre.strip()
        color_limpio = (categoria.color_hex or "#3B82F6").strip()

        cursor.execute(
            """
            INSERT INTO categorias (nombre, tipo, color_hex)
            VALUES (?, ?, ?)
            """,
            (nombre_limpio, categoria.tipo, color_limpio),
        )
        nuevo_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO auditoria_logs (accion, detalle) VALUES (?, ?)",
            ("CREAR_CATEGORIA", f"Categoría '{nombre_limpio}' ({categoria.tipo}) creada"),
        )
        conn.commit()

        cursor.execute(
            """
            SELECT id_categoria, nombre, tipo, color_hex
            FROM categorias
            WHERE id_categoria = ?
            """,
            (nuevo_id,),
        )
        return dict(cursor.fetchone())
    finally:
        conn.close()