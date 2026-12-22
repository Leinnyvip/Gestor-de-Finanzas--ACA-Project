import { Component, Inject, OnInit, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { HttpErrorResponse } from '@angular/common/http';
import { AuthService } from '../../core/services/auth.service';
import { PdfReportService } from '../../core/services/pdf-report.service';
import {
  Categoria,
  FinanzasService,
  Movimiento as MovimientoApi,
  MovimientoCreate,
  TipoMovimiento,
} from '../../core/services/finanzas.service';
import { Movimiento } from '../../shared/models/finanzas.model';

interface CeldaCalendario {
  fecha: string | null; // YYYY-MM-DD
  diaNumero: number | null;
  cantidadMovimientos: number;
  balanceDia: number;
  tieneIngreso: boolean;
  tieneGasto: boolean;
  tieneAhorro: boolean;
}

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent implements OnInit {
  readonly categoriasBackend = signal<Categoria[]>([]);
  readonly cargando = signal(false);
  readonly guardando = signal(false);
  readonly errorMensaje = signal<string | null>(null);
  readonly resaltarDescripcion = signal(false);

  readonly tabActual = signal<'INICIO' | 'CALENDARIO' | 'HISTORIAL' | 'PERFIL'>('INICIO');
  readonly modalRegistroAbierto = signal<boolean>(false);

  readonly mesActual = signal<string>(this.obtenerMesHoy()); // YYYY-MM
  readonly diaSeleccionado = signal<string>(this.obtenerFechaHoy()); // YYYY-MM-DD
  readonly filtroTipo = signal<'TODOS' | TipoMovimiento>('TODOS');
  readonly tipoActual = signal<TipoMovimiento>('GASTO');

  readonly movimientos = signal<Movimiento[]>([]);

  readonly formulario = this.fb.nonNullable.group({
    fecha: [this.obtenerFechaHoy(), Validators.required],
    tipo: ['GASTO' as TipoMovimiento, Validators.required],
    id_categoria: [0, [Validators.required, Validators.min(1)]],
    monto: [0, [Validators.required, Validators.min(1)]],
    descripcion: ['', [Validators.required, Validators.minLength(3)]],
  });

  readonly nombreMesActual = computed(() => {
    const [anioStr, mesStr] = this.mesActual().split('-');
    const meses = [
      'Enero',
      'Febrero',
      'Marzo',
      'Abril',
      'Mayo',
      'Junio',
      'Julio',
      'Agosto',
      'Septiembre',
      'Octubre',
      'Noviembre',
      'Diciembre',
    ];
    return `${meses[Number(mesStr) - 1]} ${anioStr}`;
  });

  readonly categoriasDisponibles = computed<Categoria[]>(() => {
    const tipo = this.tipoActual();
    return this.categoriasBackend().filter((c) => c.tipo === tipo);
  });

  readonly movimientosDelMes = computed(() =>
    this.movimientos().filter((m) => m.fecha.startsWith(this.mesActual())),
  );

  readonly movimientosRecientes = computed(() =>
    this.movimientosDelMes().slice(0, 4),
  );

  readonly resumenMensual = computed(() => {
    const lista = this.movimientosDelMes();
    const ingresosTotales = lista
      .filter((m) => m.tipo === 'INGRESO')
      .reduce((acc, m) => acc + m.monto, 0);
    const gastosTotales = lista
      .filter((m) => m.tipo === 'GASTO')
      .reduce((acc, m) => acc + m.monto, 0);
    const ahorroTotal = lista
      .filter((m) => m.tipo === 'AHORRO')
      .reduce((acc, m) => acc + m.monto, 0);

    return {
      mes: this.mesActual(),
      ingresosTotales,
      gastosTotales,
      ahorroTotal,
      balance: ingresosTotales - gastosTotales - ahorroTotal,
    };
  });

  readonly movimientosDelDia = computed(() =>
    this.movimientos().filter((m) => m.fecha === this.diaSeleccionado()),
  );

  readonly resumenDelDia = computed(() => {
    const lista = this.movimientosDelDia();
    const ingresos = lista
      .filter((m) => m.tipo === 'INGRESO')
      .reduce((acc, m) => acc + m.monto, 0);
    const gastos = lista
      .filter((m) => m.tipo === 'GASTO')
      .reduce((acc, m) => acc + m.monto, 0);
    const ahorro = lista
      .filter((m) => m.tipo === 'AHORRO')
      .reduce((acc, m) => acc + m.monto, 0);

    return {
      fecha: this.diaSeleccionado(),
      totalRegistros: lista.length,
      ingresos,
      gastos,
      ahorro,
      balanceDia: ingresos - gastos - ahorro,
    };
  });

  readonly movimientosFiltradosMes = computed(() => {
    const tipo = this.filtroTipo();
    const lista = this.movimientosDelMes();
    return tipo === 'TODOS' ? lista : lista.filter((m) => m.tipo === tipo);
  });

  readonly celdasCalendario = computed<CeldaCalendario[]>(() => {
    const [anioStr, mesStr] = this.mesActual().split('-');
    const anio = Number(anioStr);
    const mesIndice = Number(mesStr) - 1;

    const primerDiaSemana = (new Date(anio, mesIndice, 1).getDay() + 6) % 7; // Lunes = 0
    const totalDiasMes = new Date(anio, mesIndice + 1, 0).getDate();
    const celdas: CeldaCalendario[] = [];

    for (let i = 0; i < primerDiaSemana; i++) {
      celdas.push({
        fecha: null,
        diaNumero: null,
        cantidadMovimientos: 0,
        balanceDia: 0,
        tieneIngreso: false,
        tieneGasto: false,
        tieneAhorro: false,
      });
    }

    for (let dia = 1; dia <= totalDiasMes; dia++) {
      const fechaStr = `${anioStr}-${mesStr}-${String(dia).padStart(2, '0')}`;
      const delDia = this.movimientos().filter((m) => m.fecha === fechaStr);
      const balanceDia = delDia.reduce((acc, m) => {
        if (m.tipo === 'INGRESO') return acc + m.monto;
        return acc - m.monto;
      }, 0);

      celdas.push({
        fecha: fechaStr,
        diaNumero: dia,
        cantidadMovimientos: delDia.length,
        balanceDia,
        tieneIngreso: delDia.some((m) => m.tipo === 'INGRESO'),
        tieneGasto: delDia.some((m) => m.tipo === 'GASTO'),
        tieneAhorro: delDia.some((m) => m.tipo === 'AHORRO'),
      });
    }

    return celdas;
  });

  constructor(
    private readonly fb: FormBuilder,
    public readonly authService: AuthService,
    private readonly pdfService: PdfReportService,
    @Inject(FinanzasService) private readonly finanzasService: FinanzasService,
  ) {
    this.formulario.controls.tipo.valueChanges.subscribe((nuevoTipo) => {
      this.tipoActual.set(nuevoTipo);
      this.sincronizarCategoriaPorDefecto(nuevoTipo);
    });

    this.formulario.controls.descripcion.valueChanges.subscribe((valor) => {
      if ((valor ?? '').trim().length >= 3) {
        this.resaltarDescripcion.set(false);
      }
    });
  }

  ngOnInit(): void {
    this.cargarDatosIniciales();
  }

  abrirModalRegistro(): void {
    this.modalRegistroAbierto.set(true);
  }

  cerrarModalRegistro(): void {
    this.modalRegistroAbierto.set(false);
  }

  limpiarMontoAlEnfocar(): void {
    const control = this.formulario.controls.monto;
    if (control.value === 0 || control.value === null) {
      control.setValue(null as unknown as number, { emitEvent: false });
    }
  }

  restaurarMontoSiVacio(): void {
    const control = this.formulario.controls.monto;
    if (
      control.value === null ||
      control.value === ('' as unknown as number) ||
      Number.isNaN(Number(control.value))
    ) {
      control.setValue(0);
    }
  }

  cargarDatosIniciales(): void {
    this.cargando.set(true);
    this.errorMensaje.set(null);

    this.finanzasService.obtenerCategorias().subscribe({
      next: (cats) => {
        this.categoriasBackend.set(cats);
        this.sincronizarCategoriaPorDefecto(this.tipoActual());
      },
      error: (err: HttpErrorResponse) => {
        this.errorMensaje.set(
          err.error?.detail || 'No se pudieron cargar las categorías.',
        );
      },
    });

    this.cargarMovimientos();
  }

  cargarMovimientos(): void {
    this.cargando.set(true);
    this.finanzasService.obtenerMovimientos().subscribe({
      next: (items) => {
        this.movimientos.set(items.map((item) => this.mapearMovimiento(item)));
        this.cargando.set(false);
      },
      error: (err: HttpErrorResponse) => {
        this.cargando.set(false);
        this.errorMensaje.set(
          err.error?.detail || 'No se pudieron cargar los movimientos.',
        );
      },
    });
  }

  cambiarMes(delta: number): void {
    const [anioStr, mesStr] = this.mesActual().split('-');
    const fecha = new Date(Number(anioStr), Number(mesStr) - 1 + delta, 1);
    const nuevoMes = `${fecha.getFullYear()}-${String(fecha.getMonth() + 1).padStart(2, '0')}`;
    this.mesActual.set(nuevoMes);
    this.seleccionarDia(`${nuevoMes}-01`);
  }

  seleccionarDia(fecha: string | null): void {
    if (!fecha) return;
    this.diaSeleccionado.set(fecha);
    this.formulario.patchValue({ fecha });
  }

  cambiarTipo(tipo: TipoMovimiento): void {
    this.tipoActual.set(tipo);
    this.formulario.patchValue({ tipo });
    this.sincronizarCategoriaPorDefecto(tipo);
  }

  registrarMovimiento(): void {
    this.errorMensaje.set(null);
    this.resaltarDescripcion.set(false);

    if (this.formulario.invalid) {
      this.formulario.markAllAsTouched();
      if (this.formulario.controls.descripcion.invalid) {
        this.resaltarDescripcion.set(true);
      }
      return;
    }

    const raw = this.formulario.getRawValue();
    const payload: MovimientoCreate = {
      id_categoria: Number(raw.id_categoria),
      descripcion: raw.descripcion.trim(),
      monto: Number(raw.monto),
      tipo: raw.tipo,
      fecha_movimiento: raw.fecha,
    };

    this.guardando.set(true);
    this.finanzasService.crearMovimiento(payload).subscribe({
      next: (creado) => {
        const normalizado = this.mapearMovimiento(creado);
        this.movimientos.update((actuales) => [normalizado, ...actuales]);
        this.diaSeleccionado.set(raw.fecha);
        this.formulario.patchValue({ monto: 0, descripcion: '' });
        this.guardando.set(false);
        this.cerrarModalRegistro();
      },
      error: (err: HttpErrorResponse) => {
        this.guardando.set(false);
        this.errorMensaje.set(
          err.error?.detail || 'No se pudo registrar el movimiento.',
        );
      },
    });
  }

  eliminarMovimiento(id: number): void {
    this.errorMensaje.set(null);
    this.finanzasService.eliminarMovimiento(id).subscribe({
      next: () => {
        this.movimientos.update((actuales) =>
          actuales.filter((m) => m.id !== id),
        );
      },
      error: (err: HttpErrorResponse) => {
        this.errorMensaje.set(
          err.error?.detail || 'No se pudo eliminar el movimiento.',
        );
      },
    });
  }

  descargarBalanceMensualPdf(): void {
    this.pdfService.generarBalanceMensual(
      this.resumenMensual(),
      this.movimientosDelMes(),
    );
  }

  private sincronizarCategoriaPorDefecto(tipo: TipoMovimiento): void {
    const lista = this.categoriasBackend().filter((c) => c.tipo === tipo);
    const actualId = this.formulario.controls.id_categoria.value;
    const existeEnLista = lista.some((c) => c.id_categoria === actualId);

    if (!existeEnLista) {
      this.formulario.controls.id_categoria.setValue(
        lista[0]?.id_categoria ?? 0,
      );
    }
  }

  private mapearMovimiento(item: MovimientoApi): Movimiento {
    return {
      id: item.id_movimiento,
      fecha: item.fecha_movimiento,
      tipo: item.tipo,
      categoria: item.categoria_nombre,
      monto: item.monto,
      descripcion: item.descripcion,
    };
  }

  private obtenerFechaHoy(): string {
    const hoy = new Date();
    return `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}-${String(
      hoy.getDate(),
    ).padStart(2, '0')}`;
  }

  private obtenerMesHoy(): string {
    return this.obtenerFechaHoy().slice(0, 7);
  }
}