"""
database.py - Gestión de base de datos SQLite para StockGuard (Versión Terminal).
Almacena secciones, ingredientes, movimientos históricos, traspasos y conteos físicos.
"""
import sqlite3
import os
import math

DB_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "stockguard.db")

SECCIONES_VALIDAS = ("Frío", "Plancha", "Meriendas", "Papas")
TIPOS_VALIDOS = ("ENTRADA", "SALIDA", "MERMA", "TRASPASO_IN", "TRASPASO_OUT", "CONTEO_FISICO")
EXCLUSIVOS = {"Posta": "Papas", "Carne de Plancha": "Plancha"}
MAX_KG = 1000


def _validar_cantidad(cantidad, permitir_cero=False):
    if isinstance(cantidad, bool) or not isinstance(cantidad, (int, float)):
        raise ValueError("La cantidad debe ser un número.")
    if not math.isfinite(cantidad):
        raise ValueError("La cantidad no es válida.")
    if cantidad < 0 or (cantidad == 0 and not permitir_cero):
        raise ValueError("La cantidad debe ser mayor a 0.")
    if cantidad > MAX_KG:
        raise ValueError(f"La cantidad supera el máximo permitido ({MAX_KG} kg).")


def _validar_exclusivo(seccion, ingrediente):
    dueno = EXCLUSIVOS.get(ingrediente)
    if dueno and seccion != dueno:
        raise ValueError(f"'{ingrediente}' es exclusivo de {dueno}.")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    cur = conn.cursor()

    cur.execute("""
        CREATE TABLE IF NOT EXISTS ingredientes (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            seccion TEXT NOT NULL,
            nombre TEXT NOT NULL,
            stock_inicial REAL NOT NULL,
            stock_actual REAL NOT NULL,
            stock_fisico REAL NOT NULL,
            stock_minimo REAL NOT NULL,
            stock_alerta REAL NOT NULL,
            precio_kg INTEGER NOT NULL,
            UNIQUE(seccion, nombre)
        )
    """)

    cur.execute("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fecha TEXT NOT NULL,
            dia_semana TEXT NOT NULL,
            turno TEXT NOT NULL,
            seccion TEXT NOT NULL,
            ingrediente TEXT NOT NULL,
            tipo TEXT NOT NULL,
            cantidad REAL NOT NULL,
            responsable TEXT NOT NULL,
            observacion TEXT DEFAULT ''
        )
    """)

    conn.commit()
    conn.close()


def get_all_ingredientes():
    conn = get_connection()
    rows = conn.execute("SELECT * FROM ingredientes ORDER BY seccion, nombre").fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_ingredientes_by_seccion(seccion):
    conn = get_connection()
    rows = conn.execute(
        "SELECT * FROM ingredientes WHERE seccion = ? ORDER BY nombre", (seccion,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_movimientos(filtro_seccion=None, filtro_dia=None):
    conn = get_connection()
    query = "SELECT * FROM movimientos WHERE 1=1"
    params = []
    if filtro_seccion and filtro_seccion != "Todas":
        query += " AND seccion = ?"
        params.append(filtro_seccion)
    if filtro_dia and filtro_dia != "Todos":
        query += " AND dia_semana = ?"
        params.append(filtro_dia)
    query += " ORDER BY id DESC"
    rows = conn.execute(query, params).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def registrar_movimiento(fecha, dia_semana, turno, seccion, ingrediente, tipo, cantidad, responsable, observacion=""):
    if tipo not in TIPOS_VALIDOS:
        raise ValueError(f"Tipo de movimiento no válido: {tipo}")
    if seccion not in SECCIONES_VALIDAS:
        raise ValueError(f"Sección no válida: {seccion}")
    if not str(responsable).strip():
        raise ValueError("El responsable es obligatorio.")
    _validar_cantidad(cantidad, permitir_cero=(tipo == "CONTEO_FISICO"))
    _validar_exclusivo(seccion, ingrediente)

    conn = get_connection()
    cur = conn.cursor()

    row = cur.execute(
        "SELECT id, stock_actual, stock_fisico FROM ingredientes WHERE seccion = ? AND nombre = ?",
        (seccion, ingrediente)
    ).fetchone()

    if not row:
        conn.close()
        raise ValueError(f"Ingrediente '{ingrediente}' no encontrado en '{seccion}'.")

    stock_actual = row["stock_actual"]

    if tipo in ("ENTRADA", "TRASPASO_IN"):
        nuevo_stock = round(stock_actual + cantidad, 3)
        cur.execute("UPDATE ingredientes SET stock_actual = ? WHERE id = ?", (nuevo_stock, row["id"]))
    elif tipo in ("SALIDA", "MERMA", "TRASPASO_OUT"):
        if cantidad > stock_actual:
            conn.close()
            raise ValueError(f"Stock insuficiente ({stock_actual:.2f} kg disponibles).")
        nuevo_stock = round(stock_actual - cantidad, 3)
        cur.execute("UPDATE ingredientes SET stock_actual = ? WHERE id = ?", (nuevo_stock, row["id"]))
    elif tipo == "CONTEO_FISICO":
        cur.execute("UPDATE ingredientes SET stock_fisico = ? WHERE id = ?", (round(cantidad, 3), row["id"]))
    else:
        conn.close()
        raise ValueError(f"Tipo de movimiento no válido: {tipo}")

    cur.execute("""
        INSERT INTO movimientos (fecha, dia_semana, turno, seccion, ingrediente, tipo, cantidad, responsable, observacion)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (fecha, dia_semana, turno, seccion, ingrediente, tipo, round(cantidad, 3), responsable, observacion))

    conn.commit()
    conn.close()


def agregar_ingrediente(seccion, nombre, stock_inicial, stock_minimo, stock_alerta, precio_kg):
    nombre = " ".join(str(nombre).split())
    if seccion not in SECCIONES_VALIDAS:
        raise ValueError(f"Sección no válida: {seccion}")
    if not 2 <= len(nombre) <= 40:
        raise ValueError("El nombre debe tener entre 2 y 40 caracteres.")
    _validar_exclusivo(seccion, nombre)
    for v in (stock_inicial, stock_minimo, stock_alerta):
        _validar_cantidad(v, permitir_cero=True)
    if stock_minimo >= stock_alerta:
        raise ValueError("El stock mínimo (rojo) debe ser menor que el de alerta (amarillo).")
    if isinstance(precio_kg, bool) or not isinstance(precio_kg, int) or not 1 <= precio_kg <= 1_000_000:
        raise ValueError("El precio por kg debe ser un entero entre 1 y 1.000.000 CLP.")
    conn = get_connection()
    cur = conn.cursor()
    if cur.execute(
        "SELECT 1 FROM ingredientes WHERE seccion = ? AND nombre = ? COLLATE NOCASE", (seccion, nombre)
    ).fetchone():
        conn.close()
        raise ValueError(f"'{nombre}' ya existe en {seccion}.")
    cur.execute("""
        INSERT INTO ingredientes (seccion, nombre, stock_inicial, stock_actual, stock_fisico, stock_minimo, stock_alerta, precio_kg)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (seccion, nombre, stock_inicial, stock_inicial, stock_inicial, stock_minimo, stock_alerta, precio_kg))
    conn.commit()
    conn.close()


def traspasar_ingrediente(fecha, dia_semana, turno, origen, destino, ingrediente, cantidad, responsable):
    if origen == destino:
        raise ValueError("La sección de origen y destino deben ser distintas.")
    if origen not in SECCIONES_VALIDAS or destino not in SECCIONES_VALIDAS:
        raise ValueError("Sección de origen o destino no válida.")
    _validar_cantidad(cantidad)
    _validar_exclusivo(destino, ingrediente)
    conn = get_connection()
    cur = conn.cursor()
    orig = cur.execute(
        "SELECT * FROM ingredientes WHERE seccion = ? AND nombre = ?", (origen, ingrediente)
    ).fetchone()
    if not orig:
        conn.close()
        raise ValueError(f"'{ingrediente}' no existe en {origen}.")
    if cantidad > orig["stock_actual"]:
        conn.close()
        raise ValueError(f"Stock insuficiente en {origen} ({orig['stock_actual']:.2f} kg).")

    dest = cur.execute(
        "SELECT * FROM ingredientes WHERE seccion = ? AND nombre = ?", (destino, ingrediente)
    ).fetchone()
    if not dest:
        cur.execute("""
            INSERT INTO ingredientes (seccion, nombre, stock_inicial, stock_actual, stock_fisico, stock_minimo, stock_alerta, precio_kg)
            VALUES (?, ?, 0.0, 0.0, 0.0, ?, ?, ?)
        """, (destino, ingrediente, orig["stock_minimo"], orig["stock_alerta"], orig["precio_kg"]))
    conn.commit()
    conn.close()

    registrar_movimiento(
        fecha, dia_semana, turno, origen, ingrediente, "TRASPASO_OUT", cantidad, responsable,
        f"Traspaso hacia {destino}"
    )
    registrar_movimiento(
        fecha, dia_semana, turno, destino, ingrediente, "TRASPASO_IN", cantidad, responsable,
        f"Recibido desde {origen}"
    )