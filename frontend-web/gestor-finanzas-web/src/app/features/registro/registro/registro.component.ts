import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-registro',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './registro.component.html',
  styleUrl: './registro.component.scss',
})
export class RegistroComponent {
  readonly cargando = signal<boolean>(false);
  readonly enviado = signal<boolean>(false);
  readonly errorMsg = signal<string | null>(null);
  readonly exitoMsg = signal<string | null>(null);

  readonly form = this.fb.nonNullable.group({
    nombre_usuario: ['', [Validators.required, Validators.minLength(2)]],
    correo: ['', [Validators.required, Validators.email]],
    password: ['', [Validators.required, Validators.minLength(8), Validators.maxLength(128)]],
  });

  constructor(
    private readonly fb: FormBuilder,
    private readonly authService: AuthService,
    private readonly router: Router
  ) {}

  esInvalido(campo: 'nombre_usuario' | 'correo' | 'password'): boolean {
    const control = this.form.controls[campo];
    return control.invalid && (control.touched || this.enviado());
  }

  onSubmit(): void {
    this.enviado.set(true);
    this.errorMsg.set(null);
    this.exitoMsg.set(null);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.cargando.set(true);

    this.authService.registrar(this.form.getRawValue()).subscribe({
      next: (res) => {
        this.cargando.set(false);
        this.exitoMsg.set(res.mensaje || 'Usuario registrado correctamente');
        setTimeout(() => {
          this.router.navigate(['/login']);
        }, 1200);
      },
      error: (err: HttpErrorResponse) => {
        this.cargando.set(false);
        if (err.status === 409) {
          this.errorMsg.set(err.error?.detail || 'Ya existe una cuenta con ese correo');
          return;
        }
        this.errorMsg.set(
          err.error?.detail || 'No se pudo completar el registro. Intenta nuevamente.'
        );
      },
    });
  }
}