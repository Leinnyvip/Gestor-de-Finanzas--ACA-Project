import { Component, OnInit, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import {
  AbstractControl,
  FormBuilder,
  ReactiveFormsModule,
  ValidationErrors,
  Validators,
} from '@angular/forms';
import { ActivatedRoute, Router, RouterLink } from '@angular/router';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../../../core/services/auth.service';

function passwordsCoinciden(group: AbstractControl): ValidationErrors | null {
  const pass = group.get('new_password')?.value ?? '';
  const confirm = group.get('confirm_password')?.value ?? '';
  if (!confirm) {
    return null;
  }
  return pass === confirm ? null : { mismatch: true };
}

@Component({
  selector: 'app-reset-password',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, RouterLink],
  templateUrl: './reset-password.component.html',
  styleUrl: './reset-password.component.scss',
})
export class ResetPasswordComponent implements OnInit {
  readonly token = signal<string>('');
  readonly cargando = signal<boolean>(false);
  readonly enviado = signal<boolean>(false);
  readonly exitoMsg = signal<string | null>(null);
  readonly errorMsg = signal<string | null>(null);

  readonly form = this.fb.nonNullable.group(
    {
      new_password: ['', [Validators.required, Validators.minLength(8), Validators.maxLength(128)]],
      confirm_password: ['', [Validators.required]],
    },
    { validators: passwordsCoinciden }
  );

  constructor(
    private readonly fb: FormBuilder,
    private readonly route: ActivatedRoute,
    private readonly router: Router,
    private readonly authService: AuthService
  ) {}

  ngOnInit(): void {
    const tokenParam = this.route.snapshot.queryParamMap.get('token') ?? '';
    this.token.set(tokenParam.trim());
    if (!this.token()) {
      this.errorMsg.set('El enlace no contiene un token válido. Solicita uno nuevo.');
    }
  }

  esPasswordInvalida(): boolean {
    const control = this.form.controls.new_password;
    return control.invalid && (control.touched || this.enviado());
  }

  esConfirmacionInvalida(): boolean {
    const control = this.form.controls.confirm_password;
    const mismatch = this.form.hasError('mismatch');
    return (control.invalid || mismatch) && (control.touched || this.enviado());
  }

  onSubmit(): void {
    this.enviado.set(true);
    this.errorMsg.set(null);
    this.exitoMsg.set(null);

    if (!this.token()) {
      this.errorMsg.set('El enlace no contiene un token válido. Solicita uno nuevo.');
      return;
    }

    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }

    this.cargando.set(true);
    const { new_password } = this.form.getRawValue();

    this.authService
      .restablecerPassword({
        token: this.token(),
        new_password,
      })
      .subscribe({
        next: (res) => {
          this.cargando.set(false);
          this.exitoMsg.set(res.message || 'Contraseña actualizada correctamente');
          setTimeout(() => {
            this.router.navigate(['/login']);
          }, 1400);
        },
        error: (err: HttpErrorResponse) => {
          this.cargando.set(false);
          this.errorMsg.set(
            err.error?.detail || 'El enlace ha expirado, ya fue utilizado o es inválido'
          );
        },
      });
  }
}