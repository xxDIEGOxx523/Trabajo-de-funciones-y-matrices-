"""Punto de entrada de StockGuard: delega la ejecución a interfaz.py."""
import os
import sys

CARPETA_PROYECTO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "StockGuard")
if CARPETA_PROYECTO not in sys.path:
    sys.path.insert(0, CARPETA_PROYECTO)

from interfaz import main

if __name__ == "__main__":
    main()
