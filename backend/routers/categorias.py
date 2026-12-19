from typing import Annotated, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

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
        with conn.cursor() as cursor:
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
                    WHERE tipo = %s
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
        with conn.cursor() as cursor:
            nombre_limpio = categoria.nombre.strip()
            color_limpio = (categoria.color_hex or "#3B82F6").strip()

            cursor.execute(
                """
                INSERT INTO categorias (nombre, tipo, color_hex)
                VALUES (%s, %s, %s)
                RETURNING id_categoria
                """,
                (nombre_limpio, categoria.tipo, color_limpio),
            )
            fila_id = cursor.fetchone()
            nuevo_id = fila_id["id_categoria"] if isinstance(fila_id, dict) else fila_id[0]

            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                ("CREAR_CATEGORIA", f"Categoría '{nombre_limpio}' ({categoria.tipo}) creada"),
            )
            conn.commit()

            cursor.execute(
                """
                SELECT id_categoria, nombre, tipo, color_hex
                FROM categorias
                WHERE id_categoria = %s
                """,
                (nuevo_id,),
            )
            creada = cursor.fetchone()
            return dict(creada) if creada else None
    finally:
        conn.close()