"""
StockGuard - Interfaz gráfica de escritorio
Ejecutar: python main.py
Requiere Python 3 con Tkinter (incluido normalmente en Windows).
"""
import ast
import math
import datetime
import tkinter as tk
from tkinter import ttk, messagebox

from database import (
    init_db,
    get_ingredientes_by_seccion,
    registrar_movimiento,
    agregar_ingrediente,
    get_movimientos,
    traspasar_ingrediente
)
from seed import cargar_semilla, SECCIONES
from math_engine import estado_semaforo, calcular_vectores, construir_matriz_stock

BG = "#F4F1FB"
PANEL = "#FFFFFF"
INK = "#202238"
MUTED = "#73758C"
PURPLE = "#7653C6"
PURPLE_DARK = "#4D318F"
PURPLE_LIGHT = "#E8DFFF"
TEAL = "#159B8A"
TEAL_DARK = "#08796D"
CORAL = "#F06B5F"
BORDER = "#DDD6ED"
RED = "#D94C62"
AMBER = "#E2A52E"
GREEN = "#239B76"
DARK_CARD = "#24243A"


class CalculatorDialog:
    """Calculadora numérica con operaciones básicas para todos los formularios."""

    def __init__(self, master, target_var, title, integer_only=False):
        self.target_var = target_var
        self.integer_only = integer_only
        self.expression = tk.StringVar(value=str(target_var.get() or ""))
        self.just_opened = True
        self.window = tk.Toplevel(master)
        self.window.title(title)
        self.window.configure(bg=BG)
        self.window.transient(master)
        self.window.resizable(False, False)
        self.window.geometry("350x485")
        self.window.update_idletasks()
        px, py = master.winfo_rootx(), master.winfo_rooty()
        pw, ph = max(master.winfo_width(), 350), max(master.winfo_height(), 485)
        x = px + max(0, (pw - 350) // 2)
        y = py + max(0, (ph - 485) // 2)
        self.window.geometry(f"350x485+{x}+{y}")
        self.window.grab_set()

        outer = tk.Frame(
            self.window, bg=PANEL, padx=18, pady=16,
            highlightbackground=BORDER, highlightthickness=1
        )
        outer.pack(fill="both", expand=True, padx=10, pady=10)

        tk.Label(
            outer, text="STOCKGUARD · CALCULADORA", bg=PANEL, fg=TEAL,
            font=("Segoe UI Semibold", 8)
        ).pack(anchor="w")

        self.display = tk.Entry(
            outer, textvariable=self.expression, justify="right",
            font=("Consolas", 21, "bold"), bg="#F0EAFE", fg=PURPLE_DARK,
            relief="flat", bd=0
        )
        self.display.pack(fill="x", ipady=12, pady=(8, 12))
        self.display.bind("<Return>", lambda _e: self.evaluate())
        self.display.bind("<Escape>", lambda _e: self.window.destroy())

        pad = tk.Frame(outer, bg=PANEL)
        pad.pack(fill="both", expand=True)

        keys = [
            ("C", "⌫", "(", ")"),
            ("7", "8", "9", "÷"),
            ("4", "5", "6", "×"),
            ("1", "2", "3", "−"),
            ("0", ".", "=", "+"),
        ]

        for r, row in enumerate(keys):
            pad.grid_rowconfigure(r, weight=1)
            for c, key in enumerate(row):
                pad.grid_columnconfigure(c, weight=1)
                color = TEAL if key == "=" else (
                    PURPLE_DARK if key in ("+", "−", "×", "÷") else "#EEE9FA"
                )
                fg = "white" if key in ("=", "+", "−", "×", "÷") else PURPLE_DARK
                tk.Button(
                    pad, text=key, command=lambda k=key: self.press(k),
                    bg=color, fg=fg, activebackground=PURPLE,
                    activeforeground="white",
                    font=("Segoe UI Semibold", 13), relief="flat", bd=0,
                    cursor="hand2"
                ).grid(
                    row=r, column=c, sticky="nsew",
                    padx=3, pady=3, ipadx=3, ipady=8
                )

        bottom = tk.Frame(outer, bg=PANEL)
        bottom.pack(fill="x", pady=(10, 0))

        tk.Button(
            bottom, text="Cancelar", command=self.window.destroy,
            bg="#FCE8E8", fg=RED, activebackground="#F8D5D8",
            relief="flat", bd=0, padx=12, pady=9,
            font=("Segoe UI Semibold", 9)
        ).pack(side="left")

        tk.Button(
            bottom, text="Usar este valor", command=self.apply,
            bg=TEAL, fg="white", activebackground=TEAL_DARK,
            relief="flat", bd=0, padx=14, pady=9,
            font=("Segoe UI Semibold", 9)
        ).pack(side="right")

        self.display.focus_set()

    def press(self, key):
        current = self.expression.get()

        if key == "C":
            self.expression.set("")
            self.just_opened = False
        elif key == "⌫":
            self.expression.set(current[:-1])
            self.just_opened = False
        elif key == "=":
            self.evaluate()
        else:
            key_map = {"÷": "/", "×": "*", "−": "-"}
            if self.just_opened and key not in ("+", "−", "×", "÷", ")"):
                current = ""
            self.just_opened = False
            char = key_map.get(key, key)
            if char == "." and not current:
                current = "0"
            self.expression.set(current + char)

    def _safe_eval(self, text):
        text = text.strip().replace(",", ".").replace("×", "*").replace("÷", "/").replace("−", "-")
        if not text:
            raise ValueError("Ingresa una operación.")

        node = ast.parse(text, mode="eval")

        def visit(n):
            if isinstance(n, ast.Expression):
                return visit(n.body)

            if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) and not isinstance(n.value, bool):
                return float(n.value)

            if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
                value = visit(n.operand)
                return value if isinstance(n.op, ast.UAdd) else -value

            if isinstance(n, ast.BinOp) and isinstance(n.op, (ast.Add, ast.Sub, ast.Mult, ast.Div)):
                left, right = visit(n.left), visit(n.right)

                if isinstance(n.op, ast.Add):
                    return left + right
                if isinstance(n.op, ast.Sub):
                    return left - right
                if isinstance(n.op, ast.Mult):
                    return left * right
                if right == 0:
                    raise ValueError("No se puede dividir por cero.")
                return left / right

            raise ValueError("Operación no permitida.")

        value = visit(node)

        if not math.isfinite(value) or abs(value) > 1_000_000_000:
            raise ValueError("El resultado está fuera del rango permitido.")

        return value

    def _format(self, value):
        if abs(value - round(value)) < 1e-10:
            return str(int(round(value)))
        return f"{value:.3f}".rstrip("0").rstrip(".")

    def evaluate(self):
        try:
            self.expression.set(self._format(self._safe_eval(self.expression.get())))
            self.just_opened = True
        except Exception as exc:
            messagebox.showerror("Calculadora", str(exc), parent=self.window)

    def apply(self):
        try:
            value = self._safe_eval(self.expression.get())

            if value < 0:
                raise ValueError("No se permiten cantidades negativas.")

            if self.integer_only and not float(value).is_integer():
                raise ValueError("Este campo requiere un número entero de pesos chilenos.")

            self.target_var.set(str(int(value)) if self.integer_only else self._format(value))
            self.window.destroy()

        except Exception as exc:
            messagebox.showerror("Valor no válido", str(exc), parent=self.window)


class StockGuardApp:
    def __init__(self, root):
        self.root = root
        self.root.title("StockGuard | Control de inventario")
        self.root.geometry("1180x740")
        self.root.minsize(1000, 650)
        self.root.configure(bg=BG)
        self.seccion_actual = "Plancha"
        self.responsable = "Encargado"
        self.turno = "Turno actual"

        self._style()
        self.nav_buttons = {}
        self.active_nav = None

        init_db()
        cargar_semilla(force_reset=False)

        self._layout()
        self.show_home()

    def _style(self):
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass

        st.configure(
            "Treeview", background="white", fieldbackground="white",
            foreground=INK, rowheight=36, borderwidth=0,
            font=("Segoe UI", 9)
        )
        st.configure(
            "Treeview.Heading", background=PURPLE_LIGHT,
            foreground=PURPLE_DARK,
            font=("Segoe UI Semibold", 9), relief="flat", padding=8
        )
        st.map(
            "Treeview", background=[("selected", "#DDD0FA")],
            foreground=[("selected", INK)]
        )
        st.configure("TCombobox", padding=6)
        st.configure("TEntry", padding=6)

    def _layout(self):
        self.shell = tk.Frame(self.root, bg=BG)
        self.shell.pack(fill="both", expand=True)

        self.sidebar = tk.Frame(self.shell, bg=PURPLE, width=78)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        tk.Label(
            self.sidebar, text="SG", bg=PURPLE_DARK, fg="white",
            font=("Segoe UI", 15, "bold"), width=3, pady=9
        ).pack(pady=(22, 28))

        self._nav_button("⌂", "Inicio", self.show_home, "home")
        self._nav_button("▦", "Inventario", self.show_inventory, "inventory")
        self._nav_button("↻", "Movimientos", self.show_history, "history")
        self._nav_button("∑", "Lógica matemática", self.show_math, "math")
        self._nav_button("?", "Ayuda", self.show_help, "help")

        tk.Label(
            self.sidebar, text="v1.0", bg=PURPLE, fg="#DAD4E8",
            font=("Segoe UI", 8)
        ).pack(side="bottom", pady=18)

        self.main = tk.Frame(self.shell, bg=BG)
        self.main.pack(side="left", fill="both", expand=True)

        self.topbar = tk.Frame(self.main, bg=BG, height=66)
        self.topbar.pack(fill="x", padx=30, pady=(15, 0))
        self.topbar.pack_propagate(False)

        self.brand = tk.Label(
            self.topbar, text="StockGuard / Inventario",
            bg=BG, fg=INK, font=("Segoe UI Semibold", 12)
        )
        self.brand.pack(side="left", anchor="center")

        self.user_label = tk.Label(
            self.topbar, text="Usuario: Encargado",
            bg=BG, fg=MUTED, font=("Segoe UI", 9)
        )
        self.user_label.pack(side="right", anchor="center")

        self.content = tk.Frame(self.main, bg=BG)
        self.content.pack(fill="both", expand=True, padx=30, pady=(8, 28))

    def _nav_button(self, symbol, label, command, key):
        b = tk.Button(
            self.sidebar, text=symbol, command=command,
            bg=PURPLE, fg="white", activebackground=PURPLE_DARK,
            activeforeground="white", relief="flat", bd=0,
            font=("Segoe UI", 17), cursor="hand2", width=4, pady=10
        )
        b.pack(pady=3)
        self.nav_buttons[key] = b
        b.bind("<Enter>", lambda e, k=key: self._nav_hover(k, True))
        b.bind("<Leave>", lambda e, k=key: self._nav_hover(k, False))

    def _nav_hover(self, key, hovered):
        button = self.nav_buttons[key]
        if key == self.active_nav:
            button.configure(bg=PURPLE_DARK)
        else:
            button.configure(bg=PURPLE_DARK if hovered else PURPLE)

    def _set_active_nav(self, key):
        self.active_nav = key
        for name, button in self.nav_buttons.items():
            button.configure(bg=PURPLE_DARK if name == key else PURPLE)

    def _clear(self):
        for w in self.content.winfo_children():
            w.destroy()

    def _title(self, title, subtitle=None):
        tk.Label(
            self.content, text=title, bg=BG, fg=INK,
            font=("Segoe UI Semibold", 22)
        ).pack(anchor="w", pady=(5, 3))

        if subtitle:
            tk.Label(
                self.content, text=subtitle, bg=BG, fg=MUTED,
                font=("Segoe UI", 10)
            ).pack(anchor="w", pady=(0, 18))

    def _card(self, parent, padx=18, pady=16):
        f = tk.Frame(
            parent, bg=PANEL, highlightbackground=BORDER,
            highlightthickness=1
        )
        f.pack_propagate(False)
        return f

    def _button(self, parent, text, command, primary=False):
        return tk.Button(
            parent, text=text, command=command,
            bg=TEAL if primary else PURPLE_LIGHT,
            fg="white" if primary else PURPLE_DARK,
            activebackground=TEAL_DARK if primary else "#D8C9F6",
            activeforeground="white" if primary else PURPLE_DARK,
            relief="flat", bd=0, padx=16, pady=9,
            font=("Segoe UI Semibold", 9), cursor="hand2"
        )

    def show_home(self):
        self._set_active_nav("home")
        self._clear()
        self.brand.configure(text="StockGuard / Inventario")

        self._title(
            "Selecciona una sección",
            "Controla existencias, registra operaciones y calcula diferencias con precisión."
        )

        grid = tk.Frame(self.content, bg=BG)
        grid.pack(fill="both", expand=True, anchor="n")

        section_colors = [TEAL, "#ED8A45", "#8B68D4", "#DF6480"]

        for i, sec in enumerate(SECCIONES):
            accent = section_colors[i % len(section_colors)]
            items = get_ingredientes_by_seccion(sec)
            rojos = sum(
                estado_semaforo(
                    x["stock_actual"], x["stock_minimo"], x["stock_alerta"]
                ) == "ROJO"
                for x in items
            )

            card = tk.Frame(
                grid, bg=PANEL, highlightbackground=BORDER,
                highlightthickness=1
            )
            card.grid(
                row=i // 2, column=i % 2,
                padx=(0, 18), pady=(0, 18), sticky="nsew"
            )

            grid.grid_columnconfigure(i % 2, weight=1)
            grid.grid_rowconfigure(i // 2, weight=1)

            icon = {
                "Frío": "❄", "Plancha": "♨",
                "Meriendas": "▤", "Papas": "◉"
            }.get(sec, "▦")

            tk.Frame(card, bg=accent, height=5).pack(fill="x")
            tk.Label(
                card, text=icon, bg=PANEL, fg=accent,
                font=("Segoe UI", 25)
            ).pack(anchor="w", padx=22, pady=(14, 4))

            tk.Label(
                card, text=sec, bg=PANEL, fg=INK,
                font=("Segoe UI Semibold", 16)
            ).pack(anchor="w", padx=22)

            tk.Label(
                card,
                text=f"{len(items)} ingredientes  ·  {rojos} alertas rojas",
                bg=PANEL, fg=MUTED, font=("Segoe UI", 9)
            ).pack(anchor="w", padx=22, pady=(4, 12))

            b = self._button(
                card, "Abrir sección  →",
                lambda s=sec: self.show_inventory(s), True
            )
            b.pack(anchor="w", padx=22, pady=(0, 20))

        vec = calcular_vectores()
        foot = tk.Frame(self.content, bg=DARK_CARD)
        foot.pack(fill="x", pady=(2, 0))

        tk.Label(
            foot,
            text=(
                f"RESUMEN ACTUAL     Merma detectada: "
                f"{vec['merma_total_kg']:.2f} kg     ·     "
                f"Costo estimado: {self._clp(vec['costo_total_clp'])}"
            ),
            bg=DARK_CARD, fg="white",
            font=("Segoe UI Semibold", 10), pady=14
        ).pack(anchor="w", padx=18)

    def show_inventory(self, section=None):
        self._set_active_nav("inventory")

        if section:
            self.seccion_actual = section

        sec = self.seccion_actual
        self._clear()
        self.brand.configure(text=f"StockGuard / {sec}")

        self._title(
            f"Inventario · {sec}",
            "Consulta existencias y utiliza la calculadora para registrar movimientos o diferencias."
        )

        toolbar = tk.Frame(self.content, bg=BG)
        toolbar.pack(fill="x", pady=(0, 12))

        search = tk.StringVar()
        ent = ttk.Entry(toolbar, textvariable=search, width=38)
        ent.pack(side="left", ipady=5)

        tk.Label(
            toolbar, text="⌕", bg=BG, fg=PURPLE,
            font=("Segoe UI", 15)
        ).pack(side="left", padx=(7, 0))

        self._button(
            toolbar, "+ Agregar ingrediente",
            lambda: self.add_ingredient(sec), True
        ).pack(side="right")

        table_frame = tk.Frame(
            self.content, bg=PANEL,
            highlightbackground=BORDER, highlightthickness=1
        )
        table_frame.pack(fill="both", expand=True)

        cols = ("nombre", "esperado", "fisico", "merma", "costo", "estado")
        tree = ttk.Treeview(table_frame, columns=cols, show="headings")

        heads = {
            "nombre": "Ingrediente",
            "esperado": "Stock esperado",
            "fisico": "Stock físico",
            "merma": "Merma (kg)",
            "costo": "Costo estimado",
            "estado": "Estado"
        }

        widths = {
            "nombre": 245, "esperado": 135, "fisico": 135,
            "merma": 120, "costo": 140, "estado": 110
        }

        for col in cols:
            tree.heading(col, text=heads[col])
            tree.column(
                col, width=widths[col],
                anchor="w" if col == "nombre" else "center"
            )

        tree.pack(fill="both", expand=True, padx=10, pady=10)
        tree.tag_configure("ROJO", foreground=RED)
        tree.tag_configure("AMARILLO", foreground=AMBER)
        tree.tag_configure("VERDE", foreground=GREEN)

        def populate(*_):
            tree.delete(*tree.get_children())
            query = search.get().strip().lower()
            data = calcular_vectores()["detalle"]

            for item in data:
                if item["seccion"] != sec:
                    continue
                if query and query not in item["nombre"].lower():
                    continue

                status = estado_semaforo(
                    item["stock_actual"],
                    item["stock_minimo"],
                    item["stock_alerta"]
                )

                tree.insert(
                    "", "end", iid=str(item["id"]),
                    values=(
                        item["nombre"],
                        f"{item['Se']:.2f} kg",
                        f"{item['Sr']:.2f} kg",
                        f"{item['M']:+.2f}",
                        self._clp(item["C"]),
                        status
                    ),
                    tags=(status,)
                )

        populate()
        search.trace_add("write", populate)

        actions = tk.Frame(self.content, bg=BG)
        # Mantener las acciones visibles sobre la tabla, sin tener que bajar.
        actions.pack(fill="x", pady=(0, 10), before=table_frame)

        def selected():
            sel = tree.selection()
            if not sel:
                messagebox.showinfo(
                    "StockGuard",
                    "Selecciona un ingrediente de la lista."
                )
                return None

            iid = int(sel[0])
            return next(
                (x for x in get_ingredientes_by_seccion(sec) if x["id"] == iid),
                None
            )

        self._button(
            actions, "Calcular merma",
            lambda: self.count_dialog(sec, selected(), mode="merma"), True
        ).pack(side="left")

        update_btn = self._button(
            actions, "Actualizar inventario",
            lambda: self.count_dialog(sec, selected(), mode="actualizar")
        )
        update_btn.configure(
            bg="#FCE3D9", fg="#A7472D",
            activebackground="#F6CEC0", activeforeground="#8D3925"
        )
        update_btn.pack(side="left", padx=8)

        self._button(
            actions, "Registrar entrada / salida",
            lambda: self.movement_dialog(sec, selected())
        ).pack(side="left")

        self._button(
            actions, "Traspasar ingrediente",
            lambda: self.transfer_dialog(sec, selected()), True
        ).pack(side="left", padx=8)

        self._button(
            actions, "Actualizar vista", populate
        ).pack(side="right")

        tk.Label(
            actions,
            text="Posta: Papas  ·  Carne de Plancha: Plancha",
            bg=BG, fg=PURPLE_DARK,
            font=("Segoe UI Semibold", 8)
        ).pack(side="right", padx=14)

    def show_history(self):
        self._set_active_nav("history")
        self._clear()
        self.brand.configure(text="StockGuard / Historial de movimientos")

        self._title(
            "Historial de movimientos",
            "Consulta las operaciones registradas en el inventario."
        )

        filters = tk.Frame(self.content, bg=BG)
        filters.pack(fill="x", pady=(0, 12))

        tk.Label(
            filters, text="Sección:", bg=BG, fg=INK,
            font=("Segoe UI Semibold", 9)
        ).pack(side="left", padx=(0, 6))

        section_var = tk.StringVar(value="Todas")
        section_combo = ttk.Combobox(
            filters, textvariable=section_var,
            values=["Todas"] + list(SECCIONES),
            state="readonly", width=16
        )
        section_combo.pack(side="left", padx=(0, 18))

        tk.Label(
            filters, text="Día:", bg=BG, fg=INK,
            font=("Segoe UI Semibold", 9)
        ).pack(side="left", padx=(0, 6))

        day_var = tk.StringVar(value="Todos")
        day_combo = ttk.Combobox(
            filters, textvariable=day_var,
            values=[
                "Todos", "Lunes", "Martes", "Miércoles",
                "Jueves", "Viernes", "Sábado", "Domingo"
            ],
            state="readonly", width=16
        )
        day_combo.pack(side="left")

        table_frame = tk.Frame(
            self.content, bg=PANEL,
            highlightbackground=BORDER, highlightthickness=1
        )
        table_frame.pack(fill="both", expand=True)

        columns = (
            "fecha", "dia", "seccion", "ingrediente",
            "tipo", "cantidad", "responsable", "observacion"
        )

        tree = ttk.Treeview(
            table_frame, columns=columns, show="headings"
        )

        headings = {
            "fecha": "Fecha",
            "dia": "Día",
            "seccion": "Sección",
            "ingrediente": "Ingrediente",
            "tipo": "Movimiento",
            "cantidad": "Cantidad (kg)",
            "responsable": "Responsable",
            "observacion": "Observación"
        }

        widths = {
            "fecha": 125, "dia": 90, "seccion": 95,
            "ingrediente": 130, "tipo": 120, "cantidad": 100,
            "responsable": 110, "observacion": 180
        }

        for col in columns:
            tree.heading(col, text=headings[col])
            tree.column(col, width=widths[col], anchor="center")

        scrollbar = ttk.Scrollbar(
            table_frame, orient="vertical", command=tree.yview
        )
        tree.configure(yscrollcommand=scrollbar.set)

        tree.pack(side="left", fill="both", expand=True, padx=(8, 0), pady=8)
        scrollbar.pack(side="right", fill="y", pady=8, padx=(0, 8))

        def load_movements(*_):
            tree.delete(*tree.get_children())

            movements = get_movimientos(
                filtro_seccion=section_var.get(),
                filtro_dia=day_var.get()
            )

            for movement in movements:
                tree.insert(
                    "", "end",
                    values=(
                        movement["fecha"],
                        movement["dia_semana"],
                        movement["seccion"],
                        movement["ingrediente"],
                        movement["tipo"],
                        f"{movement['cantidad']:.2f}",
                        movement["responsable"],
                        movement["observacion"]
                    )
                )

        self._button(
            filters, "Actualizar historial",
            load_movements, True
        ).pack(side="right")

        section_combo.bind("<<ComboboxSelected>>", load_movements)
        day_combo.bind("<<ComboboxSelected>>", load_movements)

        load_movements()

    def _dialog_base(self, title, geometry=None):
        win = tk.Toplevel(self.root)
        win.title(title)
        win.configure(bg=BG)
        win.transient(self.root)

        if geometry:
            win.geometry(geometry)
            win.update_idletasks()
            width = win.winfo_width()
            height = win.winfo_height()
            parent_w = max(self.root.winfo_width(), width)
            parent_h = max(self.root.winfo_height(), height)
            x = self.root.winfo_rootx() + max(0, (parent_w - width) // 2)
            y = self.root.winfo_rooty() + max(0, (parent_h - height) // 2)
            win.geometry(f"{width}x{height}+{x}+{y}")

        win.grab_set()
        win.resizable(False, False)
        return win

    def open_calculator(
        self, target_var, title="Calculadora StockGuard",
        integer_only=False, parent=None
    ):
        CalculatorDialog(
            parent or self.root, target_var, title,
            integer_only=integer_only
        )

    def _dialog_header(self, parent, eyebrow, title, subtitle):
        tk.Label(
            parent, text=eyebrow.upper(), bg=PANEL, fg=TEAL,
            font=("Segoe UI Semibold", 8)
        ).pack(anchor="w")

        tk.Label(
            parent, text=title, bg=PANEL, fg=INK,
            font=("Segoe UI Semibold", 17)
        ).pack(anchor="w", pady=(2, 2))

        tk.Label(
            parent, text=subtitle, bg=PANEL, fg=MUTED,
            font=("Segoe UI", 9), wraplength=620, justify="left"
        ).pack(anchor="w", pady=(0, 12))

    def _calculator_field(self, parent, label, variable, integer_only=False):
        row = tk.Frame(parent, bg=PANEL)
        row.pack(fill="x", pady=4)

        tk.Label(
            row, text=label, bg=PANEL, fg=INK,
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w")

        line = tk.Frame(row, bg=PANEL)
        line.pack(fill="x", pady=(3, 0))

        entry = ttk.Entry(
            line, textvariable=variable, width=20,
            font=("Segoe UI", 10)
        )
        entry.pack(side="left", ipady=4)

        self._button(
            line, "Calculadora",
            lambda: self.open_calculator(
                variable, label, integer_only,
                parent=parent.winfo_toplevel()
            )
        ).pack(side="left", padx=7)

        return entry

    def movement_dialog(self, sec, item, default_type="SALIDA"):
        if not item:
            return

        win = self._dialog_base(
            "StockGuard · Registrar movimiento", "610x560"
        )
        box = tk.Frame(win, bg=PANEL, padx=24, pady=20)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        self._dialog_header(
            box, f"{item['nombre']} · {sec}", "Actualizar stock",
            "Utiliza la calculadora para registrar una entrada o una salida de inventario."
        )

        typ = tk.StringVar(value=default_type)
        qty = tk.StringVar(value="0.00")
        resp = tk.StringVar(value=self.responsable)
        obs = tk.StringVar()

        self._field(
            box, "Tipo de movimiento",
            ttk.Combobox(
                box, textvariable=typ,
                values=["ENTRADA", "SALIDA"],
                state="readonly", width=28
            )
        )
        self._calculator_field(box, "Cantidad del movimiento (kg)", qty)
        self._field(
            box, "Responsable",
            ttk.Entry(box, textvariable=resp, width=31)
        )
        self._field(
            box, "Observación",
            ttk.Entry(box, textvariable=obs, width=31)
        )

        preview = tk.Label(
            box, text="", bg=PURPLE_LIGHT, fg=PURPLE_DARK,
            font=("Segoe UI Semibold", 10), padx=10, pady=10,
            justify="left"
        )
        preview.pack(fill="x", pady=(12, 4))

        def refresh_preview(*_):
            try:
                amount = float(qty.get().replace(",", "."))
                new_stock = (
                    item["stock_actual"] + amount
                    if typ.get() == "ENTRADA"
                    else item["stock_actual"] - amount
                )

                if new_stock < 0:
                    preview.configure(
                        text="Stock insuficiente: la cantidad supera las existencias disponibles.",
                        fg=RED
                    )
                else:
                    preview.configure(
                        text=(
                            f"Stock actual: {item['stock_actual']:.2f} kg"
                            f"     →     Stock proyectado: {new_stock:.2f} kg"
                        ),
                        fg=PURPLE_DARK
                    )

            except ValueError:
                preview.configure(
                    text="Ingresa una cantidad válida en kilogramos.",
                    fg=RED
                )

        qty.trace_add("write", refresh_preview)
        typ.trace_add("write", refresh_preview)
        refresh_preview()

        def save():
            try:
                amount = float(qty.get().replace(",", "."))
                now = datetime.datetime.now()
                days = [
                    "Lunes", "Martes", "Miércoles", "Jueves",
                    "Viernes", "Sábado", "Domingo"
                ]

                registrar_movimiento(
                    now.strftime("%Y-%m-%d %H:%M"),
                    days[now.weekday()],
                    self.turno,
                    sec,
                    item["nombre"],
                    typ.get(),
                    amount,
                    resp.get().strip(),
                    obs.get().strip()
                )

                self.responsable = resp.get().strip() or self.responsable
                self.user_label.configure(
                    text=f"Usuario: {self.responsable}"
                )

                win.destroy()
                self.show_inventory(sec)
                messagebox.showinfo(
                    "StockGuard", "Movimiento guardado correctamente."
                )

            except Exception as exc:
                messagebox.showerror(
                    "No se pudo actualizar", str(exc), parent=win
                )

        buttons = tk.Frame(box, bg=PANEL)
        buttons.pack(fill="x", pady=(14, 0))

        self._button(
            buttons, "Cancelar", win.destroy
        ).pack(side="right", padx=(8, 0))

        self._button(
            buttons, "Guardar movimiento", save, True
        ).pack(side="right")

    def transfer_dialog(self, sec, item):
        """Ventana para traspasar un ingrediente entre dos secciones."""
        if not item:
            return

        destinations = [s for s in SECCIONES if s != sec]

        win = self._dialog_base(
            "StockGuard · Traspasar ingrediente", "650x650"
        )
        box = tk.Frame(win, bg=PANEL, padx=24, pady=20)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        self._dialog_header(
            box,
            f"{item['nombre']} · {sec}",
            "Traspasar ingrediente",
            "Mueve existencias desde la sección actual hacia otra sección."
        )

        destination = tk.StringVar(value=destinations[0])
        quantity = tk.StringVar(value="0.00")
        responsible = tk.StringVar(value=self.responsable)

        tk.Label(
            box,
            text=f"Ingrediente: {item['nombre']}",
            bg=PANEL, fg=INK,
            font=("Segoe UI Semibold", 10)
        ).pack(anchor="w", pady=(5, 10))

        tk.Label(
            box,
            text=f"Stock disponible en {sec}: {item['stock_actual']:.2f} kg",
            bg=PURPLE_LIGHT, fg=PURPLE_DARK,
            font=("Segoe UI Semibold", 10),
            padx=10, pady=9
        ).pack(fill="x", pady=(0, 12))

        self._field(
            box, "Sección de destino",
            ttk.Combobox(
                box, textvariable=destination,
                values=destinations, state="readonly", width=28
            )
        )

        self._calculator_field(
            box, "Cantidad a traspasar (kg)", quantity
        )

        self._field(
            box, "Responsable",
            ttk.Entry(box, textvariable=responsible, width=31)
        )

        preview = tk.Label(
            box, text="", bg=PURPLE_LIGHT, fg=PURPLE_DARK,
            font=("Segoe UI Semibold", 9), padx=10, pady=10,
            justify="left"
        )
        preview.pack(fill="x", pady=(12, 4))

        def refresh_preview(*_):
            try:
                amount = float(quantity.get().replace(",", "."))

                if amount <= 0:
                    raise ValueError

                if amount > item["stock_actual"]:
                    preview.configure(
                        text="No hay stock suficiente para realizar el traspaso.",
                        fg=RED
                    )
                    return

                preview.configure(
                    text=(
                        f"Origen: {sec} → Destino: {destination.get()}\n"
                        f"Cantidad: {amount:.2f} kg\n"
                        f"Stock restante: {item['stock_actual'] - amount:.2f} kg"
                    ),
                    fg=PURPLE_DARK
                )

            except ValueError:
                preview.configure(
                    text="Ingresa una cantidad válida mayor que cero.",
                    fg=RED
                )

        quantity.trace_add("write", refresh_preview)
        destination.trace_add("write", refresh_preview)
        refresh_preview()

        def save():
            try:
                amount = float(quantity.get().replace(",", "."))
                resp = responsible.get().strip()

                if not resp:
                    raise ValueError("El responsable es obligatorio.")

                now = datetime.datetime.now()
                days = [
                    "Lunes", "Martes", "Miércoles", "Jueves",
                    "Viernes", "Sábado", "Domingo"
                ]

                destination_name = destination.get()

                traspasar_ingrediente(
                    now.strftime("%Y-%m-%d %H:%M"),
                    days[now.weekday()],
                    self.turno,
                    sec,
                    destination_name,
                    item["nombre"],
                    amount,
                    resp
                )

                self.responsable = resp
                self.user_label.configure(
                    text=f"Usuario: {self.responsable}"
                )

                win.destroy()
                self.show_inventory(sec)

                messagebox.showinfo(
                    "Traspaso realizado",
                    f"Se traspasaron {amount:.2f} kg de {item['nombre']} "
                    f"desde {sec} hacia {destination_name}."
                )

            except Exception as exc:
                messagebox.showerror(
                    "No se pudo realizar el traspaso",
                    str(exc),
                    parent=win
                )

        buttons = tk.Frame(box, bg=PANEL)
        buttons.pack(fill="x", pady=(14, 0))

        self._button(
            buttons, "Cancelar", win.destroy
        ).pack(side="right", padx=(8, 0))

        self._button(
            buttons, "Confirmar traspaso", save, True
        ).pack(side="right")

    def count_dialog(self, sec, item, mode="actualizar"):
        if not item:
            return

        is_merma = mode == "merma"
        title = "Calculadora de merma" if is_merma else "Actualizar inventario físico"

        win = self._dialog_base(
            f"StockGuard · {title}", "720x640"
        )
        box = tk.Frame(win, bg=PANEL, padx=24, pady=18)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        subtitle = (
            "Ingresa el stock físico medido. StockGuard calcula la diferencia y el costo usando el modelo vectorial de la presentación."
            if is_merma else
            "Registra el resultado del conteo físico. El sistema actualizará el inventario real y recalculará la diferencia."
        )

        self._dialog_header(
            box, f"{item['nombre']} · {sec}", title, subtitle
        )

        detail = next(
            x for x in calcular_vectores()["detalle"]
            if x["id"] == item["id"]
        )

        actual = tk.StringVar(value=f"{detail['Sr']:.2f}")

        tk.Label(
            box, text="MODELO VECTORIAL · DATOS ACTUALES",
            bg=DARK_CARD, fg="#61D9C4",
            font=("Segoe UI Semibold", 8), padx=12, pady=8
        ).pack(fill="x", pady=(0, 6))

        formulas = tk.Frame(box, bg="#F6F3FC", padx=12, pady=9)
        formulas.pack(fill="x")

        tk.Label(
            formulas,
            text=(
                f"Si = {detail['Si']:.2f} kg     |     "
                f"E = {detail['E']:.2f} kg     |     "
                f"U = {detail['U']:.2f} kg"
            ),
            bg="#F6F3FC", fg=INK, font=("Consolas", 9)
        ).pack(anchor="w")

        tk.Label(
            formulas,
            text=(
                f"Se = Si + E - U = {detail['Se']:.2f} kg     |     "
                f"Precio p = ${int(detail['p']):,}/kg"
            ).replace(",", "."),
            bg="#F6F3FC", fg=PURPLE_DARK,
            font=("Consolas", 9, "bold")
        ).pack(anchor="w", pady=(5, 0))

        self._calculator_field(
            box, "Stock físico contado Sr (kg)", actual
        )

        result = tk.Frame(
            box, bg=DARK_CARD, padx=14, pady=11
        )
        result.pack(fill="x", pady=(10, 0))

        result_title = tk.Label(
            result, text="RESULTADO DE LA CALCULADORA",
            bg=DARK_CARD, fg="#61D9C4",
            font=("Segoe UI Semibold", 8)
        )
        result_title.pack(anchor="w")

        result_value = tk.Label(
            result, text="", bg=DARK_CARD, fg="white",
            justify="left", font=("Consolas", 10, "bold")
        )
        result_value.pack(anchor="w", pady=(5, 0))

        def refresh(*_):
            try:
                sr = float(actual.get().replace(",", "."))

                if sr < 0 or sr > 1000:
                    raise ValueError

                m = round(detail["Se"] - sr, 3)
                cost = max(0.0, m) * detail["p"]
                label = (
                    "Merma" if m > 0
                    else ("Excedente" if m < 0 else "Sin diferencia")
                )

                result_value.configure(
                    text=(
                        f"Sr = {sr:.2f} kg\n"
                        f"M = Se - Sr = {m:+.2f} kg  ({label})\n"
                        f"C = M · p = {self._clp(cost)}"
                    )
                )
                return sr, m, cost

            except ValueError:
                result_value.configure(
                    text="Ingresa un valor válido entre 0 y 1.000 kg."
                )
                return None

        actual.trace_add("write", refresh)
        refresh()

        def save():
            try:
                values = refresh()

                if values is None:
                    raise ValueError("El stock físico ingresado no es válido.")

                sr, m, cost = values
                now = datetime.datetime.now()
                days = [
                    "Lunes", "Martes", "Miércoles", "Jueves",
                    "Viernes", "Sábado", "Domingo"
                ]

                note = (
                    "Conteo físico y cálculo de merma"
                    if is_merma else "Actualización de inventario físico"
                )

                registrar_movimiento(
                    now.strftime("%Y-%m-%d %H:%M"),
                    days[now.weekday()],
                    self.turno,
                    sec,
                    item["nombre"],
                    "CONTEO_FISICO",
                    sr,
                    self.responsable,
                    note
                )

                win.destroy()
                self.show_inventory(sec)

                if is_merma:
                    messagebox.showinfo(
                        "Cálculo guardado",
                        f"Merma calculada: {m:+.2f} kg\n"
                        f"Costo estimado: {self._clp(cost)}"
                    )
                else:
                    messagebox.showinfo(
                        "Inventario actualizado",
                        f"Stock físico actualizado a {sr:.2f} kg.\n"
                        f"Diferencia calculada: {m:+.2f} kg."
                    )

            except Exception as exc:
                messagebox.showerror(
                    "No se pudo guardar", str(exc), parent=win
                )

        buttons = tk.Frame(box, bg=PANEL)
        buttons.pack(fill="x", pady=(12, 0))

        self._button(
            buttons, "Cancelar", win.destroy
        ).pack(side="right", padx=(8, 0))

        self._button(
            buttons, "Guardar cálculo y actualizar", save, True
        ).pack(side="right")

    def _field(self, parent, label, widget):
        tk.Label(
            parent, text=label, bg=PANEL, fg=INK,
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w", pady=(7, 2))
        widget.pack(anchor="w", ipady=4)

    def add_ingredient(self, sec):
        win = self._dialog_base(
            "StockGuard · Agregar ingrediente", "690x680"
        )
        box = tk.Frame(win, bg=PANEL, padx=24, pady=20)
        box.pack(fill="both", expand=True, padx=12, pady=12)

        self._dialog_header(
            box, f"Inventario · {sec}", "Agregar ingrediente",
            "Completa el nombre, define los niveles de stock y el precio. Puedes abrir la calculadora para cada valor numérico."
        )

        form = tk.Frame(box, bg=PANEL)
        form.pack(fill="x")

        name = tk.StringVar()
        self._field(
            form, "Nombre del ingrediente",
            ttk.Entry(form, textvariable=name, width=45)
        )

        numeric = [
            tk.StringVar(value=v)
            for v in ("0.00", "0.00", "0.50", "1000")
        ]

        specs = [
            ("Stock inicial (kg)", numeric[0], False),
            ("Stock mínimo · alerta roja (kg)", numeric[1], False),
            ("Stock de alerta · amarillo (kg)", numeric[2], False),
            ("Precio por kilogramo (CLP)", numeric[3], True)
        ]

        for label, var, integer in specs:
            self._calculator_field(
                form, label, var, integer_only=integer
            )

        foot = tk.Label(
            form,
            text="El stock inicial también será el stock esperado y físico inicial.",
            bg=PURPLE_LIGHT, fg=PURPLE_DARK,
            font=("Segoe UI", 8), padx=10, pady=8
        )
        foot.pack(fill="x", pady=(12, 0))

        def save():
            try:
                agregar_ingrediente(
                    sec,
                    name.get(),
                    float(numeric[0].get().replace(",", ".")),
                    float(numeric[1].get().replace(",", ".")),
                    float(numeric[2].get().replace(",", ".")),
                    int(float(numeric[3].get().replace(",", ".")))
                )

                win.destroy()
                self.show_inventory(sec)
                messagebox.showinfo(
                    "StockGuard", "Ingrediente agregado correctamente."
                )

            except Exception as exc:
                messagebox.showerror(
                    "No se pudo agregar", str(exc), parent=win
                )

        buttons = tk.Frame(box, bg=PANEL)
        buttons.pack(fill="x", pady=(14, 0))

        self._button(
            buttons, "Cancelar", win.destroy
        ).pack(side="right", padx=(8, 0))

        self._button(
            buttons, "Agregar al inventario", save, True
        ).pack(side="right")

    def show_math(self):
        self._set_active_nav("math")
        self._clear()
        self.brand.configure(text="StockGuard / Lógica matemática")

        self._title(
            "Lógica matemática",
            "Modelo vectorial y matriz de inventario utilizado para calcular diferencias y costo estimado."
        )

        vec = calcular_vectores()

        formula_card = tk.Frame(
            self.content, bg=PANEL,
            highlightbackground=BORDER, highlightthickness=1,
            padx=18, pady=12
        )
        formula_card.pack(fill="x", pady=(0, 10))

        tk.Label(
            formula_card, text="1. VECTOR DE STOCK ESPERADO (kg)",
            bg=PANEL, fg=PURPLE,
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w")

        tk.Label(
            formula_card, text="Sₑ = Sᵢ + E − U",
            bg=PANEL, fg=INK,
            font=("Cambria Math", 16, "bold")
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            formula_card,
            text="Suma entradas y resta usos registrados componente a componente.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 8)
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            formula_card, text="2. VECTOR DE MERMA O DIFERENCIA (kg)",
            bg=PANEL, fg=PURPLE,
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w")

        tk.Label(
            formula_card, text="M = Sₑ − Sᵣ",
            bg=PANEL, fg=INK,
            font=("Cambria Math", 16, "bold")
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            formula_card,
            text="Resta el conteo físico real al stock teórico esperado.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 8)
        ).pack(anchor="w", pady=(0, 8))

        tk.Label(
            formula_card, text="3. COSTO TOTAL POR PRODUCTO PUNTO (CLP)",
            bg=PANEL, fg=PURPLE,
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w")

        tk.Label(
            formula_card, text="C = M · p = Σ mₖ · pₖ",
            bg=PANEL, fg=INK,
            font=("Cambria Math", 16, "bold")
        ).pack(anchor="w", pady=(2, 0))

        tk.Label(
            formula_card,
            text="Multiplica cada kg faltante por su precio unitario y suma la pérdida.",
            bg=PANEL, fg=MUTED, font=("Segoe UI", 8)
        ).pack(anchor="w")

        live = tk.Frame(
            self.content, bg=DARK_CARD, padx=16, pady=10
        )
        live.pack(fill="x", pady=(0, 10))

        tk.Label(
            live, text="RESULTADO ACTUAL DEL INVENTARIO",
            bg=DARK_CARD, fg="#55D6BF",
            font=("Segoe UI Semibold", 9)
        ).pack(anchor="w")

        tk.Label(
            live,
            text=(
                f"Merma acumulada = {vec['merma_total_kg']:.2f} kg"
                f"     |     Costo total = {self._clp(vec['costo_total_clp'])}"
            ),
            bg=DARK_CARD, fg="white",
            font=("Segoe UI Semibold", 12)
        ).pack(anchor="w", pady=(4, 0))

        tk.Label(
            self.content, text="Matriz de stock A[sección, insumo] (kg)",
            bg=BG, fg=INK, font=("Segoe UI Semibold", 10)
        ).pack(anchor="w", pady=(0, 4))

        sections, names, matrix = construir_matriz_stock()
        cols = ("seccion",) + tuple(names)

        tree = ttk.Treeview(
            self.content, columns=cols, show="headings", height=4
        )
        tree.heading("seccion", text="Sección")
        tree.column("seccion", width=130)

        for name in names:
            label = {
                "Carne de Plancha": "Carne Pl.",
                "Posta": "Posta Papas"
            }.get(name, name)
            tree.heading(name, text=label)
            tree.column(name, width=145, anchor="center")

        for sec in sections:
            values = [sec] + [
                "—" if matrix[sec][name] is None
                else f"{matrix[sec][name]:.2f}"
                for name in names
            ]
            tree.insert("", "end", values=values)

        tree.pack(fill="x")

        tk.Label(
            self.content,
            text="Regla de integridad: Posta pertenece solo a Papas; Carne de Plancha mantiene columna separada.",
            bg=BG, fg=MUTED, font=("Segoe UI", 8)
        ).pack(anchor="w", pady=(5, 0))

    def show_help(self):
        self._set_active_nav("help")
        self._clear()
        self.brand.configure(text="StockGuard / Ayuda")

        self._title(
            "Guía rápida",
            "Conceptos utilizados por el sistema."
        )

        box = tk.Frame(
            self.content, bg=PANEL,
            highlightbackground=BORDER, highlightthickness=1,
            padx=22, pady=18
        )
        box.pack(fill="x", anchor="n")

        lines = [
            ("Stock esperado", "Stock inicial + entradas - usos registrados."),
            ("Diferencia / merma", "Stock esperado - stock físico contado."),
            ("Costo estimado", "Kilogramos faltantes x precio por kilogramo."),
            ("Alertas", "Rojo: bajo el mínimo. Amarillo: bajo el nivel de alerta. Verde: stock suficiente."),
            ("Separación de carnes", "Posta es exclusiva de Papas; Carne de Plancha se mantiene separada."),
            ("Modelo matemático", "Se = Si + E - U; M = Se - Sr; C = M · p = suma de cada diferencia por su precio unitario.")
        ]

        for h, body in lines:
            tk.Label(
                box, text=h, bg=PANEL, fg=PURPLE,
                font=("Segoe UI Semibold", 10)
            ).pack(anchor="w", pady=(5, 1))

            tk.Label(
                box, text=body, bg=PANEL, fg=INK,
                font=("Segoe UI", 9)
            ).pack(anchor="w")

    def _clp(self, value):
        return "$" + f"{int(round(value)):,}".replace(",", ".")


def main():
    root = tk.Tk()
    app = StockGuardApp(root)
    root.mainloop()


if __name__ == "__main__":
    main()
