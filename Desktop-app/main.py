import calendar
from datetime import date
import customtkinter as ctk
from api_client import ApiClient

ctk.set_appearance_mode("light")


def fmt_moneda(valor: float) -> str:
    signo = "-" if valor < 0 else ""
    return f"{signo}${abs(valor):,.0f}"


class AppFinanzas(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Gestor de Finanzas")
        self.geometry("1280x860")
        self.configure(fg_color="#F4F6F9")

        self.api = ApiClient("http://127.0.0.1:8000")
        self.id_usuario = 1
        self.usuario_nombre = "leinny villegas"

        hoy = date.today()
        self.anio = hoy.year
        self.mes = hoy.month
        self.fecha_seleccionada = hoy.isoformat()
        self.filtro_historial = "Todos"

        self.movimientos_mes: list[dict] = []
        self.categorias_por_nombre: dict[str, int] = {}

        self._construir_layout()
        self.cargar_categorias(self.combo_tipo.get())
        self.cargar_datos_mes()

    def _construir_layout(self):
        self.scroll = ctk.CTkScrollableFrame(self, fg_color="#F4F6F9")
        self.scroll.pack(fill="both", expand=True, padx=24, pady=18)

        # --- Encabezado ---
        header = ctk.CTkFrame(self.scroll, fg_color="transparent")
        header.pack(fill="x", pady=(0, 14))

        left_hdr = ctk.CTkFrame(header, fg_color="transparent")
        left_hdr.pack(side="left")

        self.lbl_titulo = ctk.CTkLabel(
            left_hdr,
            text=f"Gestor de Finanzas - {self.anio}-{self.mes:02d}",
            font=ctk.CTkFont(size=26, weight="bold"),
            text_color="#0F172A",
        )
        self.lbl_titulo.pack(anchor="w")

        self.lbl_sesion = ctk.CTkLabel(
            left_hdr,
            text=f"Sesión activa: {self.usuario_nombre}",
            font=ctk.CTkFont(size=12),
            text_color="#64748B",
        )
        self.lbl_sesion.pack(anchor="w")

        right_hdr = ctk.CTkFrame(header, fg_color="transparent")
        right_hdr.pack(side="right")

        ctk.CTkButton(
            right_hdr,
            text="Mes anterior",
            fg_color="#FFFFFF",
            text_color="#1E293B",
            hover_color="#E2E8F0",
            border_width=1,
            border_color="#CBD5E1",
            width=110,
            command=self.mes_anterior,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right_hdr,
            text="Mes siguiente",
            fg_color="#FFFFFF",
            text_color="#1E293B",
            hover_color="#E2E8F0",
            border_width=1,
            border_color="#CBD5E1",
            width=110,
            command=self.mes_siguiente,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right_hdr,
            text="Descargar PDF mensual",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            width=165,
            command=self.aviso_pdf,
        ).pack(side="left", padx=4)

        ctk.CTkButton(
            right_hdr,
            text="Cerrar sesión",
            fg_color="#DC2626",
            hover_color="#B91C1C",
            text_color="#FFFFFF",
            width=115,
            command=self.destroy,
        ).pack(side="left", padx=4)

        # --- 4 Tarjetas KPI ---
        kpi_row = ctk.CTkFrame(self.scroll, fg_color="transparent")
        kpi_row.pack(fill="x", pady=(0, 16))
        for col in range(4):
            kpi_row.grid_columnconfigure(col, weight=1, uniform="kpi")

        self.kpi_ingresos = self._crear_tarjeta_kpi(kpi_row, 0, "Ingresos totales", "#16A34A")
        self.kpi_gastos = self._crear_tarjeta_kpi(kpi_row, 1, "Gastos totales", "#DC2626")
        self.kpi_ahorro = self._crear_tarjeta_kpi(kpi_row, 2, "Ahorro acumulado", "#2563EB")
        self.kpi_balance = self._crear_tarjeta_kpi(kpi_row, 3, "Balance disponible", "#0F172A")

        # --- Dos columnas principales ---
        main_grid = ctk.CTkFrame(self.scroll, fg_color="transparent")
        main_grid.pack(fill="x", pady=(0, 16))
        main_grid.grid_columnconfigure(0, weight=1, uniform="cols")
        main_grid.grid_columnconfigure(1, weight=1, uniform="cols")

        # Columna izquierda: Calendario mensual
        cal_card = ctk.CTkFrame(
            main_grid,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E2E8F0",
        )
        cal_card.grid(row=0, column=0, padx=(0, 10), sticky="nsew")

        ctk.CTkLabel(
            cal_card,
            text="Calendario mensual",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#0F172A",
        ).pack(anchor="w", padx=18, pady=(16, 2))

        ctk.CTkLabel(
            cal_card,
            text="Haz clic en un día para ver el resumen de sus registros y precargar la fecha.",
            font=ctk.CTkFont(size=12),
            text_color="#64748B",
        ).pack(anchor="w", padx=18, pady=(0, 12))

        self.cal_grid = ctk.CTkFrame(cal_card, fg_color="transparent")
        self.cal_grid.pack(fill="both", expand=True, padx=14, pady=(0, 16))

        # Columna derecha: Resumen del día + Movimientos de la fecha + Registro rápido
        right_col = ctk.CTkFrame(main_grid, fg_color="transparent")
        right_col.grid(row=0, column=1, padx=(10, 0), sticky="nsew")

        day_card = ctk.CTkFrame(
            right_col,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E2E8F0",
        )
        day_card.pack(fill="x", pady=(0, 14))

        self.lbl_resumen_dia = ctk.CTkLabel(
            day_card,
            text=f"Resumen del día ({self.fecha_seleccionada})",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#0F172A",
        )
        self.lbl_resumen_dia.pack(anchor="w", padx=18, pady=(16, 10))

        mini_box = ctk.CTkFrame(day_card, fg_color="#F8FAFC", corner_radius=8)
        mini_box.pack(fill="x", padx=18, pady=(0, 12))
        for c in range(2):
            mini_box.grid_columnconfigure(c, weight=1, uniform="mini")

        self.lbl_dia_reg = ctk.CTkLabel(mini_box, text="Registros del día\n0", font=ctk.CTkFont(size=13, weight="bold"), justify="left")
        self.lbl_dia_reg.grid(row=0, column=0, padx=14, pady=10, sticky="w")

        self.lbl_dia_ing = ctk.CTkLabel(mini_box, text="Ingresos\n$0", font=ctk.CTkFont(size=13, weight="bold"), text_color="#16A34A", justify="left")
        self.lbl_dia_ing.grid(row=0, column=1, padx=14, pady=10, sticky="w")

        self.lbl_dia_gas = ctk.CTkLabel(mini_box, text="Gastos\n$0", font=ctk.CTkFont(size=13, weight="bold"), text_color="#DC2626", justify="left")
        self.lbl_dia_gas.grid(row=1, column=0, padx=14, pady=(0, 10), sticky="w")

        self.lbl_dia_bal = ctk.CTkLabel(mini_box, text="Balance del día\n$0", font=ctk.CTkFont(size=13, weight="bold"), text_color="#0F172A", justify="left")
        self.lbl_dia_bal.grid(row=1, column=1, padx=14, pady=(0, 10), sticky="w")

        ctk.CTkLabel(
            day_card,
            text="Movimientos de la fecha",
            font=ctk.CTkFont(size=15, weight="bold"),
            text_color="#0F172A",
        ).pack(anchor="w", padx=18, pady=(4, 4))

        self.lbl_mov_fecha = ctk.CTkLabel(
            day_card,
            text="No hay movimientos registrados para este día.",
            font=ctk.CTkFont(size=12),
            text_color="#64748B",
            justify="left",
        )
        self.lbl_mov_fecha.pack(anchor="w", padx=18, pady=(0, 16))

        # Registro rápido
        reg_card = ctk.CTkFrame(
            right_col,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E2E8F0",
        )
        reg_card.pack(fill="x")

        ctk.CTkLabel(
            reg_card,
            text="Registro rápido",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#0F172A",
        ).pack(anchor="w", padx=18, pady=(16, 10))

        form = ctk.CTkFrame(reg_card, fg_color="transparent")
        form.pack(fill="x", padx=18, pady=(0, 16))
        form.grid_columnconfigure(0, weight=1)
        form.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(form, text="Fecha", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=0, sticky="w", padx=(0, 8))
        self.entry_fecha = ctk.CTkEntry(form, fg_color="#FFFFFF", border_color="#CBD5E1")
        self.entry_fecha.insert(0, self.fecha_seleccionada)
        self.entry_fecha.grid(row=1, column=0, sticky="ew", padx=(0, 8), pady=(2, 10))

        ctk.CTkLabel(form, text="Tipo", font=ctk.CTkFont(size=12, weight="bold")).grid(row=0, column=1, sticky="w", padx=(8, 0))
        self.combo_tipo = ctk.CTkOptionMenu(
            form,
            values=["GASTO", "INGRESO", "AHORRO"],
            fg_color="#FFFFFF",
            button_color="#E2E8F0",
            button_hover_color="#CBD5E1",
            text_color="#0F172A",
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color="#0F172A",
            command=self.cargar_categorias,
        )
        self.combo_tipo.set("GASTO")
        self.combo_tipo.grid(row=1, column=1, sticky="ew", padx=(8, 0), pady=(2, 10))

        ctk.CTkLabel(form, text="Categoría", font=ctk.CTkFont(size=12, weight="bold")).grid(row=2, column=0, sticky="w", padx=(0, 8))
        self.combo_categoria = ctk.CTkOptionMenu(
            form,
            values=["Cargando..."],
            fg_color="#FFFFFF",
            button_color="#E2E8F0",
            button_hover_color="#CBD5E1",
            text_color="#0F172A",
            dropdown_fg_color="#FFFFFF",
            dropdown_text_color="#0F172A",
        )
        self.combo_categoria.grid(row=3, column=0, sticky="ew", padx=(0, 8), pady=(2, 10))

        ctk.CTkLabel(form, text="Monto", font=ctk.CTkFont(size=12, weight="bold")).grid(row=2, column=1, sticky="w", padx=(8, 0))
        self.entry_monto = ctk.CTkEntry(form, placeholder_text="0", fg_color="#FFFFFF", border_color="#CBD5E1")
        self.entry_monto.grid(row=3, column=1, sticky="ew", padx=(8, 0), pady=(2, 10))

        ctk.CTkLabel(form, text="Descripción", font=ctk.CTkFont(size=12, weight="bold")).grid(row=4, column=0, columnspan=2, sticky="w")
        self.entry_desc = ctk.CTkEntry(
            form,
            placeholder_text="Ej. Pago de servicios o mercado",
            fg_color="#FFFFFF",
            border_color="#CBD5E1",
        )
        self.entry_desc.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(2, 12))

        ctk.CTkButton(
            form,
            text="Guardar movimiento",
            fg_color="#2563EB",
            hover_color="#1D4ED8",
            text_color="#FFFFFF",
            command=self.guardar_movimiento,
        ).grid(row=6, column=0, columnspan=2, sticky="ew")

        self.lbl_estado = ctk.CTkLabel(form, text="", font=ctk.CTkFont(size=12))
        self.lbl_estado.grid(row=7, column=0, columnspan=2, sticky="w", pady=(6, 0))

        # --- Historial del mes ---
        hist_card = ctk.CTkFrame(
            self.scroll,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E2E8F0",
        )
        hist_card.pack(fill="x")

        hist_top = ctk.CTkFrame(hist_card, fg_color="transparent")
        hist_top.pack(fill="x", padx=18, pady=(16, 10))

        self.lbl_hist_titulo = ctk.CTkLabel(
            hist_top,
            text=f"Historial del mes ({self.anio}-{self.mes:02d})",
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#0F172A",
        )
        self.lbl_hist_titulo.pack(side="left")

        filtros = ctk.CTkFrame(hist_top, fg_color="transparent")
        filtros.pack(side="right")

        self.botones_filtro: dict[str, ctk.CTkButton] = {}
        for nombre in ("Todos", "Ingresos", "Gastos", "Ahorro"):
            btn = ctk.CTkButton(
                filtros,
                text=nombre,
                width=85,
                command=lambda f=nombre: self.cambiar_filtro(f),
            )
            btn.pack(side="left", padx=3)
            self.botones_filtro[nombre] = btn

        self._actualizar_estilo_filtros()

        self.txt_historial = ctk.CTkTextbox(
            hist_card,
            height=160,
            fg_color="#F8FAFC",
            text_color="#0F172A",
            border_width=1,
            border_color="#E2E8F0",
        )
        self.txt_historial.pack(fill="x", padx=18, pady=(0, 18))

    def _crear_tarjeta_kpi(self, parent, col: int, titulo: str, color_valor: str) -> ctk.CTkLabel:
        card = ctk.CTkFrame(
            parent,
            fg_color="#FFFFFF",
            corner_radius=12,
            border_width=1,
            border_color="#E2E8F0",
        )
        card.grid(row=0, column=col, padx=(0 if col == 0 else 8, 0 if col == 3 else 8), sticky="ew")

        ctk.CTkLabel(card, text=titulo, font=ctk.CTkFont(size=12), text_color="#64748B").pack(
            anchor="w", padx=16, pady=(14, 4)
        )
        lbl_val = ctk.CTkLabel(
            card,
            text="$0",
            font=ctk.CTkFont(size=22, weight="bold"),
            text_color=color_valor,
        )
        lbl_val.pack(anchor="w", padx=16, pady=(0, 14))
        return lbl_val

    def _actualizar_estilo_filtros(self):
        for nombre, btn in self.botones_filtro.items():
            activo = nombre == self.filtro_historial
            btn.configure(
                fg_color="#2563EB" if activo else "#FFFFFF",
                text_color="#FFFFFF" if activo else "#1E293B",
                hover_color="#1D4ED8" if activo else "#E2E8F0",
                border_width=0 if activo else 1,
                border_color="#CBD5E1",
            )

    def cambiar_filtro(self, filtro: str):
        self.filtro_historial = filtro
        self._actualizar_estilo_filtros()
        self.render_historial()

    def mes_anterior(self):
        if self.mes == 1:
            self.mes = 12
            self.anio -= 1
        else:
            self.mes -= 1
        self.fecha_seleccionada = f"{self.anio}-{self.mes:02d}-01"
        self.entry_fecha.delete(0, "end")
        self.entry_fecha.insert(0, self.fecha_seleccionada)
        self.cargar_datos_mes()

    def mes_siguiente(self):
        if self.mes == 12:
            self.mes = 1
            self.anio += 1
        else:
            self.mes += 1
        self.fecha_seleccionada = f"{self.anio}-{self.mes:02d}-01"
        self.entry_fecha.delete(0, "end")
        self.entry_fecha.insert(0, self.fecha_seleccionada)
        self.cargar_datos_mes()

    def aviso_pdf(self):
        self.lbl_estado.configure(
            text="Exportación PDF pendiente de conectar al endpoint correspondiente.",
            text_color="#2563EB",
        )

    def cargar_categorias(self, tipo: str):
        ok, data = self.api.obtener_categorias(tipo=tipo)
        self.categorias_por_nombre.clear()

        if not ok:
            self.combo_categoria.configure(values=["Sin categorías"])
            self.combo_categoria.set("Sin categorías")
            self.lbl_estado.configure(text=str(data), text_color="#DC2626")
            return

        if not isinstance(data, list) or not data:
            self.combo_categoria.configure(values=["Sin categorías"])
            self.combo_categoria.set("Sin categorías")
            self.lbl_estado.configure(
                text=f"Respuesta vacía para {tipo}",
                text_color="#DC2626",
            )
            return

        nombres = []
        for cat in data:
            if isinstance(cat, dict):
                nombre = cat.get("nombre") or cat.get("name") or ""
                cat_id = cat.get("id_categoria") if cat.get("id_categoria") is not None else cat.get("id")
                if nombre and cat_id is not None:
                    self.categorias_por_nombre[str(nombre)] = int(cat_id)
                    nombres.append(str(nombre))

        if not nombres:
            self.combo_categoria.configure(values=["Sin categorías"])
            self.combo_categoria.set("Sin categorías")
            self.lbl_estado.configure(
                text="Estructura de categoría inesperada en el backend",
                text_color="#DC2626",
            )
            return

        self.combo_categoria.configure(values=nombres)
        self.combo_categoria.set(nombres[0])
        self.lbl_estado.configure(
            text=f"Categorías {tipo} cargadas ({len(nombres)})",
            text_color="#16A34A",
        )

    def cargar_datos_mes(self):
        prefijo_mes = f"{self.anio}-{self.mes:02d}"
        self.lbl_titulo.configure(text=f"Gestor de Finanzas - {prefijo_mes}")
        self.lbl_hist_titulo.configure(text=f"Historial del mes ({prefijo_mes})")

        ok, data = self.api.listar_movimientos(id_usuario=self.id_usuario)
        if ok and isinstance(data, list):
            self.movimientos_mes = [
                m for m in data if str(m.get("fecha_movimiento", "")).startswith(prefijo_mes)
            ]
        else:
            self.movimientos_mes = []

        self.render_kpis()
        self.render_calendario()
        self.render_resumen_dia()
        self.render_historial()

    def render_kpis(self):
        ingresos = sum(float(m.get("monto", 0)) for m in self.movimientos_mes if m.get("tipo") == "INGRESO")
        gastos = sum(float(m.get("monto", 0)) for m in self.movimientos_mes if m.get("tipo") == "GASTO")
        ahorro = sum(float(m.get("monto", 0)) for m in self.movimientos_mes if m.get("tipo") == "AHORRO")
        balance = ingresos - gastos - ahorro

        self.kpi_ingresos.configure(text=fmt_moneda(ingresos))
        self.kpi_gastos.configure(text=fmt_moneda(gastos))
        self.kpi_ahorro.configure(text=fmt_moneda(ahorro))
        self.kpi_balance.configure(text=fmt_moneda(balance))

    def render_calendario(self):
        for widget in self.cal_grid.winfo_children():
            widget.destroy()

        dias_semana = ["Lun", "Mar", "Mié", "Jue", "Vie", "Sáb", "Dom"]
        for c, d in enumerate(dias_semana):
            self.cal_grid.grid_columnconfigure(c, weight=1, uniform="cal")
            ctk.CTkLabel(self.cal_grid, text=d, font=ctk.CTkFont(size=12, weight="bold"), text_color="#475569").grid(
                row=0, column=c, pady=(0, 6)
            )

        por_dia: dict[str, list[dict]] = {}
        for m in self.movimientos_mes:
            f_str = str(m.get("fecha_movimiento", ""))
            por_dia.setdefault(f_str, []).append(m)

        cal = calendar.Calendar(firstweekday=0)
        semanas = cal.monthdayscalendar(self.anio, self.mes)

        for r, semana in enumerate(semanas, start=1):
            for c, dia in enumerate(semana):
                if dia == 0:
                    continue
                fecha_str = f"{self.anio}-{self.mes:02d}-{dia:02d}"
                movs_dia = por_dia.get(fecha_str, [])
                seleccionado = fecha_str == self.fecha_seleccionada

                texto_btn = str(dia)
                if movs_dia:
                    neto = sum(
                        float(x.get("monto", 0)) if x.get("tipo") == "INGRESO" else -float(x.get("monto", 0))
                        for x in movs_dia
                    )
                    texto_btn = f"{dia}\n{len(movs_dia)} reg.\n{fmt_moneda(neto)}"

                btn = ctk.CTkButton(
                    self.cal_grid,
                    text=texto_btn,
                    height=64,
                    fg_color="#EFF6FF" if seleccionado else "#FFFFFF",
                    text_color="#1D4ED8" if seleccionado else "#0F172A",
                    hover_color="#DBEAFE" if seleccionado else "#F1F5F9",
                    border_width=1.5 if seleccionado else 1,
                    border_color="#2563EB" if seleccionado else "#E2E8F0",
                    font=ctk.CTkFont(size=11, weight="bold" if seleccionado or movs_dia else "normal"),
                    command=lambda f=fecha_str: self.seleccionar_fecha(f),
                )
                btn.grid(row=r, column=c, padx=3, pady=3, sticky="nsew")

    def seleccionar_fecha(self, fecha_str: str):
        self.fecha_seleccionada = fecha_str
        self.entry_fecha.delete(0, "end")
        self.entry_fecha.insert(0, fecha_str)
        self.render_calendario()
        self.render_resumen_dia()

    def render_resumen_dia(self):
        self.lbl_resumen_dia.configure(text=f"Resumen del día ({self.fecha_seleccionada})")
        movs = [m for m in self.movimientos_mes if str(m.get("fecha_movimiento")) == self.fecha_seleccionada]

        ing = sum(float(m.get("monto", 0)) for m in movs if m.get("tipo") == "INGRESO")
        gas = sum(float(m.get("monto", 0)) for m in movs if m.get("tipo") == "GASTO")
        aho = sum(float(m.get("monto", 0)) for m in movs if m.get("tipo") == "AHORRO")
        bal = ing - gas - aho

        self.lbl_dia_reg.configure(text=f"Registros del día\n{len(movs)}")
        self.lbl_dia_ing.configure(text=f"Ingresos\n{fmt_moneda(ing)}")
        self.lbl_dia_gas.configure(text=f"Gastos\n{fmt_moneda(gas)}")
        self.lbl_dia_bal.configure(text=f"Balance del día\n{fmt_moneda(bal)}")

        if not movs:
            self.lbl_mov_fecha.configure(text="No hay movimientos registrados para este día.")
        else:
            lineas = [
                f"• {m.get('tipo')} — {m.get('categoria_nombre')}: {fmt_moneda(float(m.get('monto', 0)))} ({m.get('descripcion')})"
                for m in movs
            ]
            self.lbl_mov_fecha.configure(text="\n".join(lineas))

    def render_historial(self):
        mapa_filtro = {
            "Ingresos": "INGRESO",
            "Gastos": "GASTO",
            "Ahorro": "AHORRO",
        }
        tipo_obj = mapa_filtro.get(self.filtro_historial)
        lista = (
            self.movimientos_mes
            if not tipo_obj
            else [m for m in self.movimientos_mes if m.get("tipo") == tipo_obj]
        )

        self.txt_historial.delete("1.0", "end")
        if not lista:
            self.txt_historial.insert("end", "No hay movimientos para el filtro seleccionado.\n")
            return

        for m in lista:
            self.txt_historial.insert(
                "end",
                f"{m.get('fecha_movimiento')}  |  {m.get('tipo'):7}  |  {m.get('categoria_nombre'):12}  |  "
                f"{fmt_moneda(float(m.get('monto', 0))):>10}  |  {m.get('descripcion')}\n",
            )

    def guardar_movimiento(self):
        cat_nombre = self.combo_categoria.get()
        id_cat = self.categorias_por_nombre.get(cat_nombre)
        if id_cat is None:
            self.lbl_estado.configure(text="Selecciona una categoría válida.", text_color="#DC2626")
            return

        try:
            monto = float(self.entry_monto.get().strip())
            if monto <= 0:
                raise ValueError()
        except ValueError:
            self.lbl_estado.configure(text="Ingresa un monto mayor que 0.", text_color="#DC2626")
            return

        desc = self.entry_desc.get().strip()
        if not (2 <= len(desc) <= 120):
            self.lbl_estado.configure(text="La descripción debe tener entre 2 y 120 caracteres.", text_color="#DC2626")
            return

        fecha_str = self.entry_fecha.get().strip()
        tipo = self.combo_tipo.get().strip()

        ok, res = self.api.crear_movimiento(
            id_usuario=self.id_usuario,
            id_categoria=id_cat,
            descripcion=desc,
            monto=monto,
            tipo=tipo,
            fecha_movimiento=fecha_str,
        )
        if not ok:
            self.lbl_estado.configure(text=f"Error: {res}", text_color="#DC2626")
            return

        self.entry_monto.delete(0, "end")
        self.entry_desc.delete(0, "end")
        self.fecha_seleccionada = fecha_str
        self.lbl_estado.configure(text="Movimiento guardado.", text_color="#16A34A")
        self.cargar_datos_mes()


if __name__ == "__main__":
    app = AppFinanzas()
    app.mainloop()