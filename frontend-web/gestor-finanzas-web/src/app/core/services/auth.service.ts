import { Injectable, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { Observable, tap } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface LoginResponse {
  mensaje: string;
  id_usuario: number;
  usuario: string;
  correo: string;
}

export interface RegistroPayload {
  nombre_usuario: string;
  correo: string;
  password: string;
}

export interface RegistroResponse {
  mensaje: string;
  id_usuario: number;
  usuario: string;
  correo: string;
}

export interface MensajeResponse {
  message: string;
}

export interface ResetPasswordPayload {
  token: string;
  new_password: string;
}

@Injectable({ providedIn: 'root' })
export class AuthService {
  private readonly idKey = 'finanzas_id_usuario';
  private readonly userKey = 'finanzas_usuario';
  private readonly correoKey = 'finanzas_correo';
  private readonly apiUrl = `${environment.apiUrl}/api`;

  readonly estaAutenticado = signal<boolean>(this.tieneSesion());
  readonly idUsuario = signal<number>(Number(this.leerStorage(this.idKey) ?? 0));
  readonly nombreUsuario = signal<string>(this.leerStorage(this.userKey) ?? 'Usuario');
  readonly correoUsuario = signal<string>(this.leerStorage(this.correoKey) ?? '');

  constructor(private readonly http: HttpClient, private readonly router: Router) {}

  login(correo: string, password: string): Observable<LoginResponse> {
    const payload = {
      correo: correo.trim(),
      password,
    };

    return this.http.post<LoginResponse>(`${this.apiUrl}/login`, payload).pipe(
      tap((res) => this.guardarSesion(res))
    );
  }

  registrar(datos: RegistroPayload): Observable<RegistroResponse> {
    const payload: RegistroPayload = {
      nombre_usuario: datos.nombre_usuario.trim(),
      correo: datos.correo.trim().toLowerCase(),
      password: datos.password,
    };

    return this.http.post<RegistroResponse>(`${this.apiUrl}/registro`, payload);
  }

  solicitarRecuperacion(email: string): Observable<MensajeResponse> {
    return this.http.post<MensajeResponse>(`${this.apiUrl}/forgot-password`, {
      email: email.trim().toLowerCase(),
    });
  }

  restablecerPassword(datos: ResetPasswordPayload): Observable<MensajeResponse> {
    return this.http.post<MensajeResponse>(`${this.apiUrl}/reset-password`, {
      token: datos.token.trim(),
      new_password: datos.new_password,
    });
  }

  logout(): void {
    this.eliminarStorage(this.idKey);
    this.eliminarStorage(this.userKey);
    this.eliminarStorage(this.correoKey);
    this.estaAutenticado.set(false);
    this.idUsuario.set(0);
    this.nombreUsuario.set('Usuario');
    this.correoUsuario.set('');
    this.router.navigate(['/login']);
  }

  private guardarSesion(respuesta: LoginResponse): void {
    this.escribirStorage(this.idKey, String(respuesta.id_usuario));
    this.escribirStorage(this.userKey, respuesta.usuario);
    this.escribirStorage(this.correoKey, respuesta.correo);
    this.idUsuario.set(respuesta.id_usuario);
    this.nombreUsuario.set(respuesta.usuario);
    this.correoUsuario.set(respuesta.correo);
    this.estaAutenticado.set(true);
  }

  private tieneSesion(): boolean {
    return Boolean(this.leerStorage(this.userKey));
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