export type TipoMovimiento = 'INGRESO' | 'GASTO' | 'AHORRO';

export interface Movimiento {
  id?: string | number;
  fecha: string; // Formato YYYY-MM-DD para evitar desfases de zona horaria
  tipo: TipoMovimiento;
  categoria: string;
  monto: number;
  descripcion: string;
}

export interface ResumenMes {
  mes: string; // Formato YYYY-MM
  ingresosTotales: number;
  gastosTotales: number;
  ahorroTotal: number;
  balance: number;
}