"""Motor matemático StockGuard: vectores y matriz de inventario."""
from database import get_all_ingredientes, get_movimientos

PRODUCTOS_CLAVE = ["Pollo", "Camarón", "Carne de Plancha", "Posta"]
SECCIONES = ["Frío", "Plancha", "Meriendas", "Papas"]


def estado_semaforo(stock_actual, stock_minimo, stock_alerta):
    if stock_actual <= stock_minimo:
        return "ROJO"
    if stock_actual <= stock_alerta:
        return "AMARILLO"
    return "VERDE"


def calcular_vectores():
    """Calcula Se = Si + E - U; M = Se - Sr; C = M · p."""
    ingredientes = get_all_ingredientes()
    movimientos = get_movimientos()
    entradas, usos = {}, {}
    for mov in movimientos:
        clave = (mov["seccion"], mov["ingrediente"])
        if mov["tipo"] in ("ENTRADA", "TRASPASO_IN"):
            entradas[clave] = entradas.get(clave, 0.0) + mov["cantidad"]
        elif mov["tipo"] in ("SALIDA", "MERMA", "TRASPASO_OUT"):
            usos[clave] = usos.get(clave, 0.0) + mov["cantidad"]

    detalle = []
    Si, E, U, Se, Sr, M, precios, costos = [], [], [], [], [], [], [], []
    for item in ingredientes:
        clave = (item["seccion"], item["nombre"])
        si = float(item["stock_inicial"])
        e = float(entradas.get(clave, 0.0))
        u = float(usos.get(clave, 0.0))
        se = round(si + e - u, 3)
        sr = float(item["stock_fisico"])
        m = round(se - sr, 3)
        precio = float(item["precio_kg"])
        costo = max(0.0, m) * precio
        row = {**item, "Si": si, "E": e, "U": u, "Se": se, "Sr": sr, "M": m, "p": precio, "C": costo}
        detalle.append(row)
        Si.append(si); E.append(e); U.append(u); Se.append(se); Sr.append(sr); M.append(m); precios.append(precio); costos.append(costo)

    return {
        "detalle": detalle, "S_i": Si, "E": E, "U": U, "S_e": Se, "S_r": Sr,
        "M": M, "p": precios, "C_ind": costos,
        "merma_total_kg": sum(max(0.0, m) for m in M),
        "costo_total_clp": sum(costos),
        "producto_punto_clp": sum(max(0.0, M[i]) * precios[i] for i in range(len(M))),
    }


def construir_matriz_stock():
    """Matriz A[sección, insumo] con stock físico en kg."""
    items = get_all_ingredientes()
    matriz = {sec: {nombre: None for nombre in PRODUCTOS_CLAVE} for sec in SECCIONES}
    for item in items:
        sec, nombre = item["seccion"], item["nombre"]
        if sec in matriz and nombre in matriz[sec]:
            matriz[sec][nombre] = item["stock_fisico"]
    return SECCIONES, PRODUCTOS_CLAVE, matriz
