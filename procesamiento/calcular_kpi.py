import pandas as pd
import numpy as np
import argparse
import logging
from pathlib import Path

# Configuración de logging profesional
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def normalizar_endpoint(path: str) -> str:
    """
    Normaliza las rutas de los endpoints eliminando parámetros variables.
    Ejemplo: /status/403 -> /status
    """
    if not path:
        return "unknown"
    
    # Dividimos la ruta y tomamos la base significativa
    parts = path.strip("/").split("/")
    return f"/{parts[0]}" if parts else "/"

def procesar_kpis(input_path: str, output_path: str):
    try:
        # Carga de datos con manejo de errores de formato 
        if not Path(input_path).exists():
            raise FileNotFoundError(f"El archivo de entrada {input_path} no existe.")

        logger.info(f"Leyendo datos desde {input_path}...")
        df = pd.read_json(input_path, lines=True)

        if df.empty:
            logger.warning("El archivo de entrada está vacío.")
            return

        # Preprocesamiento y Normalización
        # Convertimos timestamp a fecha (día) para la agrupación
        df['date_utc'] = pd.to_datetime(df['timestamp_utc']).dt.date
        df['endpoint_base'] = df['endpoint'].apply(normalizar_endpoint)

        # Agregación de métricas
        logger.info("Calculando métricas por día y endpoint...")
        
        kpi_df = df.groupby(['date_utc', 'endpoint_base']).agg(
            requests_total=('status_code', 'count'),
            success_2xx=('status_code', lambda x: (x.between(200, 299)).sum()),
            client_4xx=('status_code', lambda x: (x.between(400, 499)).sum()),
            server_5xx=('status_code', lambda x: (x.between(500, 599)).sum()),
            parse_errors=('parse_result', lambda x: (x != "ok").sum()),
            avg_elapsed_ms=('elapsed_ms', 'mean'),
            # El calculo el percentil 90 consiste en ordenar los datos de menor a
            # mayor y encontrar el numero cuyo valor es mayor al 90% del dataset.
            p90_elapsed_ms=('elapsed_ms', lambda x: np.percentile(x, 90))
        ).reset_index()

        # Redondeo de decimales para limpieza visual
        kpi_df['avg_elapsed_ms'] = kpi_df['avg_elapsed_ms'].round(2)
        kpi_df['p90_elapsed_ms'] = kpi_df['p90_elapsed_ms'].round(2)

        # Exportar
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        kpi_df.to_csv(output_file, index=False)
        
        logger.info(f"KPIs generados exitosamente en: {output_path}")

    except Exception as e:
        logger.error(f"Fallo en el procesamiento de KPIs: {e}")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Procesador de KPIs de bitácoras HTTP.")
    parser.add_argument("--input", type=str, default="out/datos.jsonl", help="Archivo JSONL de entrada.")
    parser.add_argument("--output", type=str, default="out/kpi_por_endpoint_dia.csv", help="Archivo CSV de salida.")
    
    args = parser.parse_args()
    procesar_kpis(args.input, args.output)