import { Injectable } from '@angular/core';
import { HttpClient, HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AuthService } from './auth.service';

export type TipoMovimiento = 'INGRESO' | 'GASTO' | 'AHORRO';

export interface Categoria {
  id_categoria: number;
  nombre: string;
  tipo: TipoMovimiento;
  color_hex: string;
}

export interface CategoriaCreate {
  nombre: string;
  tipo: TipoMovimiento;
  color_hex?: string;
}

export interface Movimiento {
  id_movimiento: number;
  id_categoria: number;
  categoria_nombre: string;
  categoria_color: string;
  descripcion: string;
  monto: number;
  tipo: TipoMovimiento;
  fecha_movimiento: string;
  fecha_registro?: string;
}

export interface MovimientoCreate {
  id_usuario?: number;
  id_categoria: number;
  descripcion: string;
  monto: number;
  tipo: TipoMovimiento;
  fecha_movimiento: string;
}

export interface TotalesDashboard {
  total_ingresos: number;
  total_gastos: number;
  total_ahorros: number;
  cantidad_movimientos: number;
  balance: number;
}

export interface CategoriaResumen extends Categoria {
  total_monto: number;
  cantidad_movimientos: number;
}

export interface DashboardResumen {
  mes: string | null;
  totales: TotalesDashboard;
  por_categoria: CategoriaResumen[];
}

@Injectable({
  providedIn: 'root',
})
export class FinanzasService {
  private readonly baseUrl = environment.apiUrl;

  constructor(
    private readonly http: HttpClient,
    private readonly authService: AuthService,
  ) {}

  obtenerCategorias(tipo?: TipoMovimiento): Observable<Categoria[]> {
    let params = new HttpParams();
    if (tipo) {
      params = params.set('tipo', tipo);
    }
    return this.http.get<Categoria[]>(`${this.baseUrl}/api/categorias`, { params });
  }

  crearCategoria(payload: CategoriaCreate): Observable<Categoria> {
    return this.http.post<Categoria>(`${this.baseUrl}/api/categorias`, payload);
  }

  obtenerMovimientos(filtros?: { tipo?: TipoMovimiento; fecha?: string }): Observable<Movimiento[]> {
    let params = new HttpParams().set('id_usuario', this.authService.idUsuario());
    if (filtros?.tipo) {
      params = params.set('tipo', filtros.tipo);
    }
    if (filtros?.fecha) {
      params = params.set('fecha', filtros.fecha);
    }
    return this.http.get<Movimiento[]>(`${this.baseUrl}/api/movimientos`, { params });
  }

  crearMovimiento(payload: MovimientoCreate): Observable<Movimiento> {
    const body: MovimientoCreate = {
      ...payload,
      id_usuario: this.authService.idUsuario(),
    };
    return this.http.post<Movimiento>(`${this.baseUrl}/api/movimientos`, body);
  }

  eliminarMovimiento(idMovimiento: number): Observable<{ mensaje: string; id_movimiento: number }> {
    const params = new HttpParams().set('id_usuario', this.authService.idUsuario());
    return this.http.delete<{ mensaje: string; id_movimiento: number }>(
      `${this.baseUrl}/api/movimientos/${idMovimiento}`,
      { params }
    );
  }

  obtenerResumenDashboard(mes?: string): Observable<DashboardResumen> {
    let params = new HttpParams().set('id_usuario', this.authService.idUsuario());
    if (mes) {
      params = params.set('mes', mes);
    }
    return this.http.get<DashboardResumen>(`${this.baseUrl}/api/dashboard/resumen`, { params });
  }
}