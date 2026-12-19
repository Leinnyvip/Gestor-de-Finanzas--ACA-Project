from typing import Annotated, Optional
from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel, Field

from database import obtener_conexion

router = APIRouter(prefix="/api/movimientos", tags=["Movimientos"])


class MovimientoCreate(BaseModel):
    id_usuario: int = Field(..., gt=0)
    id_categoria: int
    descripcion: str = Field(..., min_length=2, max_length=120)
    monto: float = Field(..., gt=0)
    tipo: str = Field(..., pattern="^(INGRESO|GASTO|AHORRO)$")
    fecha_movimiento: str = Field(..., pattern=r"^\d{4}-\d{2}-\d{2}$")


@router.get("")
def listar_movimientos(
    id_usuario: Annotated[int, Query(gt=0)],
    tipo: Annotated[Optional[str], Query()] = None,
    fecha: Annotated[Optional[str], Query()] = None,
):
    conn = obtener_conexion()
    try:
        with conn.cursor() as cursor:
            condiciones = ["m.id_usuario = %s"]
            parametros: list[object] = [id_usuario]

            if tipo:
                tipo_upper = tipo.upper()
                if tipo_upper not in ("INGRESO", "GASTO", "AHORRO"):
                    raise HTTPException(
                        status_code=status.HTTP_400_BAD_REQUEST,
                        detail="El tipo debe ser INGRESO, GASTO o AHORRO",
                    )
                condiciones.append("m.tipo = %s")
                parametros.append(tipo_upper)

            if fecha:
                condiciones.append("m.fecha_movimiento = %s")
                parametros.append(fecha)

            where_sql = f"WHERE {' AND '.join(condiciones)}"

            cursor.execute(
                f"""
                SELECT
                    m.id_movimiento,
                    m.id_usuario,
                    m.id_categoria,
                    c.nombre AS categoria_nombre,
                    c.color_hex AS categoria_color,
                    m.descripcion,
                    m.monto,
                    m.tipo,
                    m.fecha_movimiento,
                    m.fecha_registro
                FROM movimientos m
                INNER JOIN categorias c ON m.id_categoria = c.id_categoria
                {where_sql}
                ORDER BY m.fecha_movimiento DESC, m.id_movimiento DESC
                """,
                parametros,
            )
            return [dict(row) for row in cursor.fetchall()]
    finally:
        conn.close()


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"description": "La categoría no corresponde al tipo de movimiento"},
        404: {"description": "Usuario o categoría no encontrados"},
    },
)
def crear_movimiento(movimiento: MovimientoCreate):
    conn = obtener_conexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                "SELECT id_config FROM configuracion_usuario WHERE id_config = %s",
                (movimiento.id_usuario,),
            )
            if not cursor.fetchone():
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="El usuario indicado no existe",
                )

            cursor.execute(
                "SELECT id_categoria, nombre, tipo FROM categorias WHERE id_categoria = %s",
                (movimiento.id_categoria,),
            )
            categoria = cursor.fetchone()
            if not categoria:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="La categoría indicada no existe",
                )

            if categoria["tipo"] != movimiento.tipo:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail=f"La categoría '{categoria['nombre']}' es de tipo {categoria['tipo']}, no {movimiento.tipo}",
                )

            descripcion_limpia = movimiento.descripcion.strip()
            cursor.execute(
                """
                INSERT INTO movimientos (id_usuario, id_categoria, descripcion, monto, tipo, fecha_movimiento)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_movimiento
                """,
                (
                    movimiento.id_usuario,
                    movimiento.id_categoria,
                    descripcion_limpia,
                    movimiento.monto,
                    movimiento.tipo,
                    movimiento.fecha_movimiento,
                ),
            )
            fila_id = cursor.fetchone()
            nuevo_id = fila_id["id_movimiento"] if isinstance(fila_id, dict) else fila_id[0]

            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                (
                    "CREAR_MOVIMIENTO",
                    f"Usuario #{movimiento.id_usuario}: {movimiento.tipo} de {movimiento.monto} en '{categoria['nombre']}' ({movimiento.fecha_movimiento})",
                ),
            )
            conn.commit()

            cursor.execute(
                """
                SELECT
                    m.id_movimiento,
                    m.id_usuario,
                    m.id_categoria,
                    c.nombre AS categoria_nombre,
                    c.color_hex AS categoria_color,
                    m.descripcion,
                    m.monto,
                    m.tipo,
                    m.fecha_movimiento,
                    m.fecha_registro
                FROM movimientos m
                INNER JOIN categorias c ON m.id_categoria = c.id_categoria
                WHERE m.id_movimiento = %s
                """,
                (nuevo_id,),
            )
            creado = cursor.fetchone()
            return dict(creado) if creado else None
    finally:
        conn.close()


@router.delete(
    "/{id_movimiento}",
    responses={404: {"description": "Movimiento no encontrado para este usuario"}},
)
def eliminar_movimiento(
    id_movimiento: int,
    id_usuario: Annotated[int, Query(gt=0)],
):
    conn = obtener_conexion()
    try:
        with conn.cursor() as cursor:
            cursor.execute(
                """
                SELECT id_movimiento, descripcion, monto, tipo
                FROM movimientos
                WHERE id_movimiento = %s AND id_usuario = %s
                """,
                (id_movimiento, id_usuario),
            )
            movimiento = cursor.fetchone()
            if not movimiento:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND,
                    detail="Movimiento no encontrado",
                )

            cursor.execute(
                "DELETE FROM movimientos WHERE id_movimiento = %s AND id_usuario = %s",
                (id_movimiento, id_usuario),
            )
            cursor.execute(
                "INSERT INTO auditoria_logs (accion, detalle) VALUES (%s, %s)",
                (
                    "ELIMINAR_MOVIMIENTO",
                    f"Usuario #{id_usuario} eliminó {movimiento['tipo']} #{id_movimiento} por {movimiento['monto']}",
                ),
            )
            conn.commit()
            return {"mensaje": "Movimiento eliminado correctamente", "id_movimiento": id_movimiento}
    finally:
        conn.close()