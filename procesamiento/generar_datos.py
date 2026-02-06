import json
import random
import argparse
import logging
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Configuración de logging profesional
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Constantes de configuración según requerimientos 
ENDPOINTS = ["/get", "/post", "/status/403", "/basic-auth", "/cookies", "/xml", "/html"]
ELAPSED_RANGE = (50, 800)
PARSE_ERROR_PROB = 0.05

def record_factory(n_registros):
    """
    Generador que produce registros uno a uno, para manejar volúmenes de datos masivos sin saturar la RAM.
    """
    ahora = datetime.now(timezone.utc)
    
    for _ in range(n_registros):
        # Rango de los últimos 3 días
        dias_atras = random.uniform(0, 3)
        timestamp = ahora - timedelta(days=dias_atras)
        
        endpoint = random.choice(ENDPOINTS)
        
        # Lógica de status_code dependiente del endpoint 
        if endpoint == "/status/403":
            status_code = 403
        else:
            # 90% éxito (200), resto errores comunes de cliente/servidor
            status_code = 200 if random.random() < 0.9 else random.choice([404, 500])

        # Estructura del esquema solicitado 
        yield {
            "timestamp_utc": timestamp.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "endpoint": endpoint,
            "status_code": status_code,
            "elapsed_ms": round(random.uniform(*ELAPSED_RANGE), 2),
            "parse_result": "error" if random.random() < PARSE_ERROR_PROB else "ok"
        }

def generar_datos():
    parser = argparse.ArgumentParser(description="Generador de bitácoras HTTP profesional.")
    parser.add_argument("--n_registros", type=int, default=500, help="Registros a generar.")
    parser.add_argument("--salida", type=str, default="out/datos.jsonl", help="Ruta de salida.")
    parser.add_argument("--seed", type=int, default=42, help="Semilla de reproducibilidad.")
    args = parser.parse_args()

    # Fijar semilla para garantizar la reproducibilidad del dataset
    random.seed(args.seed)
    
    ruta_salida = Path(args.salida)
    
    try:
        # Asegurar que el directorio existe (Uso de pathlib)
        ruta_salida.parent.mkdir(parents=True, exist_ok=True)
        
        logger.info(f"Iniciando generación de {args.n_registros} registros...")
        
        # Escritura en streaming (línea por línea)
        with ruta_salida.open("w", encoding="utf-8") as f:
            for registro in record_factory(args.n_registros):
                f.write(json.dumps(registro) + "\n")
        
        logger.info(f"Dataset generado exitosamente en: {ruta_salida} (Seed: {args.seed})")
        
    except PermissionError:
        logger.error(f"Error de permisos: No se puede escribir en {ruta_salida}")
    except Exception as e:
        logger.error(f"Error inesperado durante la generación: {e}")

if __name__ == "__main__":
    generar_datos()