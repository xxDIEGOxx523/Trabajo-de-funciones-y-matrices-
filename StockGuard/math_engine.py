"""
math_engine.py - Motor matemático de StockGuard.
Vectores (S_e, M, C = M·p), matriz de stock por sección y grafo de traspasos.
"""
from database import get_all_ingredientes, get_movimientos

PRODUCTOS_CLAVE = ["Camarón", "Pollo", "Carne de Plancha", "Posta"]


def estado_semaforo(stock_actual, stock_minimo, stock_alerta):
    if stock_actual <= stock_minimo:
        return "ROJO"
    if stock_actual <= stock_alerta:
        return "AMARILLO"
    return "VERDE"


def calcular_vectores():
    items = get_all_ingredientes()
    movs = get_movimientos()

    entradas, usos = {}, {}
    for m in movs:
        clave = (m["seccion"], m["ingrediente"])
        if m["tipo"] in ("ENTRADA", "TRASPASO_IN"):
            entradas[clave] = entradas.get(clave, 0.0) + m["cantidad"]
        elif m["tipo"] in ("SALIDA", "MERMA", "TRASPASO_OUT"):
            usos[clave] = usos.get(clave, 0.0) + m["cantidad"]

    etiquetas, S_i, E, U, S_e, S_r, M, p, C_ind = [], [], [], [], [], [], [], [], []
    for it in items:
        clave = (it["seccion"], it["nombre"])
        etiquetas.append(f"{it['nombre']} ({it['seccion']})"[:25])
        S_i.append(it["stock_inicial"])
        E.append(round(entradas.get(clave, 0.0), 3))
        U.append(round(usos.get(clave, 0.0), 3))
        S_e.append(it["stock_actual"])
        S_r.append(it["stock_fisico"])
        dif = round(it["stock_actual"] - it["stock_fisico"], 3)
        M.append(dif)
        p.append(it["precio_kg"])
        C_ind.append(max(0.0, dif) * it["precio_kg"])

    return {
        "etiquetas": etiquetas,
        "S_i": S_i, "E": E, "U": U, "S_e": S_e, "S_r": S_r, "M": M, "p": p,
        "C_ind": C_ind,
        "merma_total_kg": sum(max(0.0, x) for x in M),
        "costo_total_clp": sum(C_ind),
    }


def construir_matriz_stock():
    items = get_all_ingredientes()
    secciones = ["Frío", "Plancha", "Meriendas", "Papas"]
    matriz = {s: {n: None for n in PRODUCTOS_CLAVE} for s in secciones}
    for it in items:
        if it["seccion"] in matriz and it["nombre"] in PRODUCTOS_CLAVE:
            matriz[it["seccion"]][it["nombre"]] = it["stock_actual"]
    return secciones, PRODUCTOS_CLAVE, matriz


def obtener_traspasos_grafo():
    aristas = {}
    prefijo = "Traspaso hacia "
    for m in get_movimientos():
        if m["tipo"] == "TRASPASO_OUT" and m["observacion"].startswith(prefijo):
            dest = m["observacion"][len(prefijo):].strip()
            clave = (m["seccion"], dest, m["ingrediente"])
            aristas[clave] = round(aristas.get(clave, 0.0) + m["cantidad"], 3)
    return aristas