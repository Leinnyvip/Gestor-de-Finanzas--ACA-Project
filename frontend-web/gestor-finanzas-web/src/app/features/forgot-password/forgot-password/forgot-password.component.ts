import { Component, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-forgot-password',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './forgot-password.component.html',
  styleUrl: './forgot-password.component.scss',
})
export class ForgotPasswordComponent {
  readonly cargando = signal<boolean>(false);
  readonly enviado = signal<boolean>(false);
  readonly mensaje = signal<string | null>(null);
  readonly errorMsg = signal<string | null>(null);

  readonly form = this.fb.nonNullable.group({
    email: ['', [Validators.required, Validators.email]],
  });

  constructor(
    private readonly fb: FormBuilder,
    private readonly authService: AuthService
  ) {}

  esEmailInvalido(): boolean {
    const control = this.form.controls.email;
    return control.invalid && (control.touched || this.enviado());
  }

  onSubmit(): void {
    this.enviado.set(true);
    this.mensaje.set(null);
    this.errorMsg.set(null);

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.cargando.set(true);
    const { email } = this.form.getRawValue();

    this.authService.solicitarRecuperacion(email).subscribe({
      next: (res) => {
        this.cargando.set(false);
        this.mensaje.set(
          res.message || 'Si el correo existe, recibirás un enlace de recuperación.'
        );
      },
      error: (err: HttpErrorResponse) => {
        this.cargando.set(false);
        this.errorMsg.set(
          err.error?.detail || 'No se pudo procesar la solicitud. Intenta nuevamente.'
        );
      },
    });
  }
}