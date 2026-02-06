# Prueba Técnica: ETL y Automatización con Python y Pentaho

Este proyecto contiene la solución integral para el ejercicio de desarrollo de un cliente HTTP, procesamiento de datos sintéticos y automatización de flujos ETL.

## 1. Requisitos del Sistema

### Python 3.12+
Es necesario contar con las siguientes librerías instaladas:
* `requests`: Para la interacción con la API.
* `pandas` & `numpy`: Procesamiento de datos y cálculo de percentiles.
* `matplotlib`: Generación de gráficos estadísticos.
* `beautifulsoup4` & `lxml`: Extracción y parseo de HTML.
* `python-dotenv`: Manejo de variables de entorno.

Estas librerias estan incluidas en `requirements.txt` y se pueden instalar directamente ejecutando

```bash
pip install -r requirements.txt
```

### Pentaho Data Integration (PDI) 11.0+
* **Java**: JDK 17 configurado.
* **Driver JDBC**: El archivo `sqlite-jdbc.jar` debe estar presente en la carpeta `data-integration/lib`.

---

## 2. Estructura de la Solución

* **`cliente_http/`**: Implementación del cliente automatizado y archivos de salida (`datos.json`, `datos.xml`, `titulo.html`).
* **`procesamiento/`**: Scripts para la generación de logs (`generar_datos.py`) y cálculo de métricas diarias (`calcular_kpi.py`).
* **`etl_pdi/`**: Archivos de Pentaho (`.ktr` y `.kjb`) para la carga e integridad de datos.
* **`reporte/`**: Script para la creación del informe visual en HTML con alertas de umbral.

---

## 3. Guía de Ejecución

### Fase 1: Cliente HTTP y Scraping
Ejecuta la interacción con los endpoints de `httpbin.org`:
```bash
python cliente_http/main.py
```

### Fase 2: Generacion de Datos y Calculo de KPIs

1. **Generar Bitácora**: Crea 500 registros con semilla 42 para reproducibilidad de resultados.

```bash
python procesamiento/generar_datos.py --n_registros 500 --seed 42
```

2. **Calcular KPIs**: Normaliza los nombres de los endpoints y genera el resumen diario en CSV

```bash
python procesamiento/calcular_kpi.py
```

### Fase 3: Proceso ETL (Pentaho)

Abrir y ejecutar el Job etl_pdi/j_daily_kpi.kjb en Spoon:

1. Creación de Tablas: El Job incluye un paso SQL que asegura la existencia de las tablas stg y fct en SQLite.

2. Carga e Idempotencia: La transformación t_load_kpi.ktr utiliza la opción "Truncate table" para permitir re-ejecuciones sin duplicar datos.

3. Validación de Integridad: Se utiliza un paso de Custom SQL para verificar que requests_total coincida con la suma de los estados (2xx + 4xx + 5xx).

### Fase 4: Reporte Ejecutivo

Generar el reporte visual final con gráficos estadísticos:

```bash
python reporte/generar_reporte.py --input out/kpi_por_endpoint_dia.csv --output out/report/kpi_diario.html --umbral_p90 300
```

El reporte marca en rojo los valores de $p90\_elapsed\_ms$ que superen el umbral definido .

## Notas

* **Seguridad**: Se movieron las crendenciales a variables de entorno contenidas en un `.env`. Aunque en produccion seria mejor usar un secret manager.

* **Idempotencia**: Todos los procesos están diseñados para ser repetibles; las tablas de la base de datos y los archivos de salida se refrescan en cada ejecución exitosa.


* **Normalización**: Se implementó una lógica para limpiar rutas variables (ej. /status/403 se agrupa como /status) para una agregación coherente.


* **Manejo de Errores**: Se incluyeron bloques de captura de excepciones y registros de log tanto en Python como en Pentaho para facilitar la auditoría.# etl_technical_test
