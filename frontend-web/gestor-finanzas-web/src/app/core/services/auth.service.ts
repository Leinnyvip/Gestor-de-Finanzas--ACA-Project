import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, of, tap } from 'rxjs';

export interface LoginResponse {
  token: string;
  usuario: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly tokenKey = 'finanzas_token';
  private readonly userKey = 'finanzas_usuario';
  private readonly apiUrl = 'http://localhost:8080/api/auth';

  readonly estaAutenticado = signal<boolean>(this.tieneToken());
  readonly nombreUsuario = signal<string>(this.leerStorage(this.userKey) ?? 'Usuario');

  constructor(private readonly http: HttpClient, private readonly router: Router) {}

  login(correo: string, contrasena: string, usarDemo = false): Observable<LoginResponse> {
    if (usarDemo) {
      const mock: LoginResponse = {
        token: 'demo-jwt-token-valido',
        usuario: correo.split('@')[0] || 'Usuario Demo',
      };
      return of(mock).pipe(tap((res) => this.guardarSesion(res)));
    }

    return this.http.post<LoginResponse>(`${this.apiUrl}/login`, { correo, contrasena }).pipe(
      tap((res) => this.guardarSesion(res))
    );
  }

  logout(): void {
    this.eliminarStorage(this.tokenKey);
    this.eliminarStorage(this.userKey);
    this.estaAutenticado.set(false);
    this.router.navigate(['/login']);
  }

  obtenerToken(): string | null {
    return this.leerStorage(this.tokenKey);
  }

  private guardarSesion(respuesta: LoginResponse): void {
    this.escribirStorage(this.tokenKey, respuesta.token);
    this.escribirStorage(this.userKey, respuesta.usuario);
    this.nombreUsuario.set(respuesta.usuario);
    this.estaAutenticado.set(true);
  }

  private tieneToken(): boolean {
    return Boolean(this.leerStorage(this.tokenKey));
  }

  private leerStorage(clave: string): string | null {
    if (typeof localStorage === 'undefined') {
      return null;
    }
    return localStorage.getItem(clave);
  }

  private escribirStorage(clave: string, valor: string): void {
    if (typeof localStorage !== 'undefined') {
      localStorage.setItem(clave, valor);
    }
  }

  private eliminarStorage(clave: string): void {
    if (typeof localStorage !== 'undefined') {
      localStorage.removeItem(clave);
    }
  }
}