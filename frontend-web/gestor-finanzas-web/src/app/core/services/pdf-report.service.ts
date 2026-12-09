import { Injectable } from '@angular/core';
import { jsPDF } from 'jspdf';
import autoTable from 'jspdf-autotable';
import { Movimiento, ResumenMes } from '../../shared/models/finanzas.model';

@Injectable({ providedIn: 'root' })
export class PdfReportService {
  generarBalanceMensual(resumen: ResumenMes, movimientos: Movimiento[]): void {
    const doc = new jsPDF();

    doc.setFontSize(16);
    doc.text(`Balance Mensual - ${resumen.mes}`, 14, 20);

    doc.setFontSize(11);
    doc.text(`Ingresos totales: $${resumen.ingresosTotales.toLocaleString('es-CO')} COP`, 14, 32);
    doc.text(`Gastos totales: $${resumen.gastosTotales.toLocaleString('es-CO')} COP`, 14, 39);
    doc.text(`Ahorro acumulado: $${resumen.ahorroTotal.toLocaleString('es-CO')} COP`, 14, 46);
    doc.text(`Balance neto: $${resumen.balance.toLocaleString('es-CO')} COP`, 14, 53);

    autoTable(doc, {
      startY: 62,
      head: [['Fecha', 'Tipo', 'Categoría', 'Descripción', 'Monto (COP)']],
      body: movimientos.map((m) => [
        m.fecha,
        m.tipo,
        m.categoria,
        m.descripcion,
        `$${m.monto.toLocaleString('es-CO')}`,
      ]),
    });

    doc.save(`balance-mensual-${resumen.mes}.pdf`);
  }
}