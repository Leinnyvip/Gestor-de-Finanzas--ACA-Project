from typing import Annotated, Optional
from fastapi import APIRouter, HTTPException, Query, status

from database import obtener_conexion

router = APIRouter(prefix="/api/dashboard", tags=["Dashboard"])


@router.get("/resumen")
def obtener_resumen(
    mes: Annotated[
    Optional[str],
    Query(
        pattern=r"^\d{4}-\d{2}$",
        description="Filtro opcional por mes en formato YYYY-MM",
    ),
] = None
):
    conn = obtener_conexion()
    try:
        cursor = conn.cursor()

        where_sql = ""
        params: list[str] = []
        if mes:
            where_sql = "WHERE strftime('%Y-%m', fecha_movimiento) = ?"
            params.append(mes)

        cursor.execute(
            f"""
            SELECT
                COALESCE(SUM(CASE WHEN tipo = 'INGRESO' THEN monto ELSE 0 END), 0) AS total_ingresos,
                COALESCE(SUM(CASE WHEN tipo = 'GASTO' THEN monto ELSE 0 END), 0) AS total_gastos,
                COALESCE(SUM(CASE WHEN tipo = 'AHORRO' THEN monto ELSE 0 END), 0) AS total_ahorros,
                COUNT(*) AS cantidad_movimientos
            FROM movimientos
            {where_sql}
            """,
            params,
        )
        totales = dict(cursor.fetchone())
        totales["balance"] = totales["total_ingresos"] - totales["total_gastos"]

        where_cat_sql = ""
        cat_params: list[str] = []
        if mes:
            where_cat_sql = "AND strftime('%Y-%m', m.fecha_movimiento) = ?"
            cat_params.append(mes)

        cursor.execute(
            f"""
            SELECT
                c.id_categoria,
                c.nombre,
                c.tipo,
                c.color_hex,
                COALESCE(SUM(m.monto), 0) AS total_monto,
                COUNT(m.id_movimiento) AS cantidad_movimientos
            FROM categorias c
            LEFT JOIN movimientos m
                ON c.id_categoria = m.id_categoria
                {where_cat_sql}
            GROUP BY c.id_categoria, c.nombre, c.tipo, c.color_hex
            ORDER BY c.tipo ASC, total_monto DESC, c.nombre ASC
            """,
            cat_params,
        )
        por_categoria = [dict(row) for row in cursor.fetchall()]

        return {
            "mes": mes,
            "totales": totales,
            "por_categoria": por_categoria,
        }
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error al generar el resumen del dashboard: {exc}",
        )
    finally:
        conn.close()