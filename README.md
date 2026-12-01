# StockGuard - versión gráfica con calculadora

## Estructura del proyecto

- `main.py`: punto de entrada. Su única función es llamar a la interfaz gráfica.
- `StockGuard/interfaz.py`: ventana de escritorio, ventanas emergentes y calculadora numérica.
- `StockGuard/database.py`: acceso y validaciones de SQLite.
- `StockGuard/math_engine.py`: cálculos vectoriales y matriz de inventario.
- `StockGuard/seed.py`: datos demostrativos iniciales.

## Ejecutar

1. Extrae el ZIP.
2. Abre la carpeta raíz en VS Code.
3. Ejecuta desde la terminal: `python main.py`.

`main.py` importa y ejecuta `StockGuard/interfaz.py`. La interfaz gráfica está separada del punto de entrada.

## Funciones

- Selección de Frío, Plancha, Meriendas y Papas.
- Consulta y búsqueda de ingredientes por sección.
- Ventana emergente para agregar ingredientes, con calculadora para stock inicial, niveles de alerta y precio por kg.
- Ventana emergente para registrar entradas y salidas, con calculadora de cantidades y vista previa del stock resultante.
- Calculadora de merma: se ingresa el stock físico contado y el programa calcula automáticamente la diferencia y el costo.
- Actualización del inventario físico mediante conteo y recálculo de diferencias.
- Lógica matemática con el formato de la presentación y matriz de stock por sección.

## Calculadora integrada

La calculadora admite suma, resta, multiplicación, división y paréntesis. Su valor se puede aplicar directamente al campo activo de cada formulario. Está disponible al agregar insumos, registrar entradas/salidas, calcular mermas y actualizar el inventario físico.

## Modelo matemático de la presentación

- Vector de stock esperado: `Se = Si + E - U`
- Vector de merma o diferencia: `M = Se - Sr`
- Costo total por producto punto: `C = M · p = Σ mk · pk`

`Si` es stock inicial, `E` entradas, `U` usos registrados, `Se` stock esperado, `Sr` stock físico contado, `M` vector de diferencias y `p` vector de precios unitarios. Para el costo de pérdida se suman las diferencias positivas; los excedentes no se contabilizan como pérdida.

La matriz `A[sección, insumo]` organiza el stock físico por sección. Posta pertenece únicamente a Papas y Carne de Plancha se mantiene en una columna separada.

## Consideraciones

- La base SQLite se crea en `StockGuard/stockguard.db` al primer inicio.
- Los datos precargados son demostrativos (lunes a jueves), no datos reales certificados del local.
- La lectura de balanza aún no se conecta a un equipo físico USB/serial; la cantidad se ingresa con la calculadora o teclado.
- Los apartados de Traspasos y Panel del jefe permanecen fuera de esta versión.
