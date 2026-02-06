import requests
import json
from bs4 import BeautifulSoup
import os
from dotenv import load_dotenv
import logging
import time

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    datefmt='%Y-%m-%d %H:%M:%S'
)
logger = logging.getLogger(__name__)

load_dotenv(override=True)

BASE_URL = os.getenv("BASE_URL")
USER = os.getenv("USER")
PASS = os.getenv("PASS")
OUTPUT_PATH = 'out'

print(USER)

def run_http_client():

    session = requests.Session()

    os.makedirs(OUTPUT_PATH, exist_ok=True)
    
    print("--- Iniciando Cliente HTTP ---")

    # Autenticacion básica
    try:
        auth_url = f"{BASE_URL}/basic-auth/{USER}/{PASS}"
        response = session.get(auth_url, auth=(USER, PASS), timeout=10)
        response.raise_for_status()
        
        data = response.json()
        if data.get("authenticated") and data.get("user") == USER:
            logger.info(f"Autenticacion confirmada para el usuario: {USER}")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error crítico en la autenticacion: {e}")

    # Manejo de cookies
    try:
        session.get(f"{BASE_URL}/cookies/set?session=activa")
        # Validamos directamente en el objeto session.cookies (más robusto)
        if session.cookies.get("session") == "activa":
            logger.info("Cookie 'session=activa' persistida correctamente en la sesion")
        
        res_cookies = session.get(f"{BASE_URL}/cookies")
        logger.debug(f"Estado del servidor de cookies: {res_cookies.json()}")
    except Exception as e:
        logger.warning(f"No se pudo verificar el estado de las cookies: {e}")

    # Manejo de errores 403
    status_403_url = f"{BASE_URL}/status/403"
    for intento in range(1, 3):
        res_403 = session.get(status_403_url)
        if res_403.status_code == 403:
            logger.warning(f"Acceso denegado (403) en {status_403_url}. Intento {intento}/2")
            if intento < 2: time.sleep(1) # Pequeña espera entre reintentos
        else:
            logger.info(f"Acceso permitido inesperadamente: {res_403.status_code}")
            break

    # Extraccion y procesamiento de datos
    try:
        # JSON
        res_json = session.get(f"{BASE_URL}/get")
        with open(f"{OUTPUT_PATH}/datos.json", "w") as f:
            json.dump(res_json.json(), f, indent=4)
        logger.info("Datos JSON guardados exitosamente.")

        # XML
        res_xml = session.get(f"{BASE_URL}/xml")
        with open(f"{OUTPUT_PATH}/datos.xml", "w") as f:
            f.write(res_xml.text)
        logger.info("Datos XML guardados exitosamente.")
    except IOError as e:
        logger.error(f"Error de escritura en archivos de datos: {e}")

    # HTML
    try:
        res_html = session.get(f"{BASE_URL}/html")
        res_html.raise_for_status()
        
        soup = BeautifulSoup(res_html.text, 'lxml')
        
        # httpbin.org/html usa <h1> para el título del relato.
        tag_titulo = soup.title or soup.h1
        titulo_texto = tag_titulo.get_text(strip=True) if tag_titulo else "Título no encontrado"

        with open(f"{OUTPUT_PATH}/titulo.html", "w", encoding="utf-8") as f:
            # Guardamos el formato solicitado 
            f.write(f"<html><body><h1>{titulo_texto}</h1></body></html>")
            
        logger.info(f"Título HTML procesado: '{titulo_texto}'")

    except requests.exceptions.RequestException as e:
        logger.error(f"Fallo al parsear el contenido HTML: {e}")

    # Envío de Formularios
    form_data = {
        "nombre": "Juan", "apellido": "Pérez",
        "email": "juan.perez@example.com", "mensaje": "Este es un mensaje de prueba."
    }
    res_post = session.post(f"{BASE_URL}/post", data=form_data)
    # Verificamos que el servidor haya recibido los datos correctamente
    echo_data = res_post.json().get("form", {})
    if echo_data.get("email") == form_data["email"]:
        logger.info("Envío de formulario verificado por el servidor.")
    else:
        logger.error("Los datos recibidos por el servidor no coinciden con los enviados.")
        
    # Manejo de redirecciones
    target = "/get"
    redir_url = f"{BASE_URL}/redirect-to?url={target}"
    try:
        # Capturamos la respuesta final, pero Requests guarda los saltos previos en .history
        response_final = session.get(redir_url, allow_redirects=True, timeout=10)
        
        # Inspeccionamos si hubo saltos
        if response_final.history:
            logger.info(f"Se detectaron {len(response_final.history)} redirecciones:")
            for resp in response_final.history:
                logger.info(f"   -> Salto: {resp.status_code} desde {resp.url}")
            
            logger.info(f"Destino final alcanzado: {response_final.url} (Status: {response_final.status_code})")
        else:
            logger.info("No hubo redirecciones intermedias.")

        # Validación técnica del destino final
        if response_final.url.endswith(target):
            logger.info(f"El cliente llegó correctamente al endpoint objetivo: {target}")

    except requests.exceptions.TooManyRedirects:
        logger.error("Se detectó un bucle infinito de redirecciones.")
    except requests.exceptions.RequestException as e:
        logger.error(f"Error durante el seguimiento de la redireccion: {e}")

if __name__ == "__main__":
    run_http_client()