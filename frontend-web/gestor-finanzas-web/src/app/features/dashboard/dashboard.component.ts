import { Component, computed, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, ReactiveFormsModule, Validators } from '@angular/forms';
import { AuthService } from '../../core/services/auth.service';
import { PdfReportService } from '../../core/services/pdf-report.service';
import { Movimiento, TipoMovimiento } from '../../shared/models/finanzas.model';

interface CeldaCalendario {
  fecha: string | null; // YYYY-MM-DD
  diaNumero: number | null;
  cantidadMovimientos: number;
  balanceDia: number;
}

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.scss',
})
export class DashboardComponent {
  readonly categoriasIngreso = ['Salario', 'Freelance', 'Ventas', 'Otros ingresos'];
  readonly categoriasGasto = ['Arriendo', 'Servicios', 'Mercado', 'Transporte', 'Salud'];
  readonly categoriasAhorro = ['Emergencias', 'Meta mensual', 'Inversión'];

  readonly mesActual = signal<string>(this.obtenerMesHoy()); // YYYY-MM
  readonly diaSeleccionado = signal<string>(this.obtenerFechaHoy()); // YYYY-MM-DD
  readonly filtroTipo = signal<'TODOS' | TipoMovimiento>('TODOS');
  readonly tipoActual = signal<TipoMovimiento>('GASTO');

  readonly movimientos = signal<Movimiento[]>([
    {
      id: 1,
      fecha: this.obtenerFechaHoy(),
      tipo: 'INGRESO',
      categoria: 'Salario',
      monto: 3500000,
      descripcion: 'Pago mensual',
    },
    {
      id: 2,
      fecha: this.obtenerFechaHoy(),
      tipo: 'GASTO',
      categoria: 'Arriendo',
      monto: 1200000,
      descripcion: 'Arriendo apartamento',
    },
  ]);

  readonly formulario = this.fb.nonNullable.group({
    fecha: [this.obtenerFechaHoy(), Validators.required],
    tipo: ['GASTO' as TipoMovimiento, Validators.required],
    categoria: ['Arriendo', Validators.required],
    monto: [0, [Validators.required, Validators.min(1)]],
    descripcion: ['', [Validators.required, Validators.minLength(3)]],
  });

  readonly categoriasDisponibles = computed<string[]>(() => {
    const tipo = this.tipoActual();
    if (tipo === 'INGRESO') return this.categoriasIngreso;
    if (tipo === 'GASTO') return this.categoriasGasto;
    return this.categoriasAhorro;
  });

  readonly movimientosDelMes = computed(() =>
    this.movimientos().filter((m) => m.fecha.startsWith(this.mesActual()))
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
    this.movimientos().filter((m) => m.fecha === this.diaSeleccionado())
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
      celdas.push({ fecha: null, diaNumero: null, cantidadMovimientos: 0, balanceDia: 0 });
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
      });
    }

    return celdas;
  });

  constructor(
  private readonly fb: FormBuilder,
  public readonly authService: AuthService,
  private readonly pdfService: PdfReportService
) {
  this.formulario.controls.tipo.valueChanges.subscribe((nuevoTipo) => {
    this.tipoActual.set(nuevoTipo);
    const lista =
      nuevoTipo === 'INGRESO'
        ? this.categoriasIngreso
        : nuevoTipo === 'GASTO'
        ? this.categoriasGasto
        : this.categoriasAhorro;

    const categoriaActual = this.formulario.controls.categoria.value;
    if (!lista.includes(categoriaActual)) {
      this.formulario.controls.categoria.setValue(lista[0]);
    }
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
    const lista =
      tipo === 'INGRESO'
        ? this.categoriasIngreso
        : tipo === 'GASTO'
        ? this.categoriasGasto
        : this.categoriasAhorro;

    this.formulario.patchValue({ tipo, categoria: lista[0] });
  }

  registrarMovimiento(): void {
    if (this.formulario.invalid) {
      this.formulario.markAllAsTouched();
      return;
    }

    const raw = this.formulario.getRawValue();
    const nuevo: Movimiento = {
      id: Date.now(),
      fecha: raw.fecha,
      tipo: raw.tipo,
      categoria: raw.categoria,
      monto: Number(raw.monto),
      descripcion: raw.descripcion.trim(),
    };

    this.movimientos.update((actuales) => [nuevo, ...actuales]);
    this.diaSeleccionado.set(raw.fecha);
    this.formulario.patchValue({ monto: 0, descripcion: '' });
  }

  descargarBalanceMensualPdf(): void {
    this.pdfService.generarBalanceMensual(this.resumenMensual(), this.movimientosDelMes());
  }

  private obtenerFechaHoy(): string {
    const hoy = new Date();
    return `${hoy.getFullYear()}-${String(hoy.getMonth() + 1).padStart(2, '0')}-${String(
      hoy.getDate()
    ).padStart(2, '0')}`;
  }

  private obtenerMesHoy(): string {
    return this.obtenerFechaHoy().slice(0, 7);
  }
}