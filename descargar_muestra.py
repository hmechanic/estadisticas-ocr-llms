import pandas as pd
import os
import asyncio
import aiohttp
import uuid
import logging

# Configuración
MUESTRA_FILE = "muestra_aleatoria_25_pdfs.xlsx"
BASE_URL = "https://divulgacione14.registraduria.gov.co/assets/E14/pdf/07/"
OUTPUT_DIR = "output_pdf_muestra"
RESULT_TYPE = "ASA"  # Asamblea departamental

# Configuración del log de errores
logging.basicConfig(
    filename='error_download_muestra.log',
    level=logging.ERROR,
    format='%(asctime)s - %(message)s'
)

def load_muestra():
    if not os.path.exists(MUESTRA_FILE):
        print(f"Error: El archivo '{MUESTRA_FILE}' no existe. Por favor, ejecuta 'seleccion_aleatoria.py' primero.")
        return None
    
    try:
        # Cargamos el Excel de la muestra
        df = pd.read_excel(MUESTRA_FILE, dtype=str)
        print(f"Archivo de muestra '{MUESTRA_FILE}' cargado exitosamente.")
        return df
    except Exception as e:
        print(f"Ocurrió un error al cargar el archivo de muestra: {e}")
        return None

async def download_pdf(session, url, save_path, semaphore):
    """Descarga un PDF de manera asíncrona usando un semáforo."""
    async with semaphore:
        if os.path.exists(save_path):
            print(f"El archivo ya existe: {save_path}")
            return

        try:
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.read()
                    # Asegurar que el directorio existe antes de escribir
                    os.makedirs(os.path.dirname(save_path), exist_ok=True)
                    with open(save_path, 'wb') as f:
                        f.write(content)
                    print(f"Descargado: {os.path.basename(save_path)}")
                else:
                    msg = f"Error {response.status} al descargar: {url}"
                    print(msg)
                    logging.error(msg)
        except Exception as e:
            msg = f"Excepción al intentar descargar {url}: {e}"
            print(msg)
            logging.error(msg)

async def main():
    muestra_df = load_muestra()
    if muestra_df is None:
        return

    # Usamos un semáforo para limitar la concurrencia
    semaphore = asyncio.Semaphore(10)

    async with aiohttp.ClientSession() as session:
        tasks = []
        
        for index, row in muestra_df.iterrows():
            # Extraer datos necesarios siguiendo la lógica de scraper_url.py
            codigo_municipio = str(row['codigo_municipio']).zfill(3)
            # Guía de scraper_url.py: '0' + row['codigo_zona'] para 2 dígitos, 
            # pero el usuario indica que deben ser 3 números rellenados con ceros.
            codigo_zona = str(row['codigo_zona']).zfill(3)
            codigo_puesto = str(row['codigo_puesto']).zfill(2)
            codigo_mesa = str(row['codigo_mesa_pdf']).zfill(3)
            # Reconstruimos el nombre del PDF exactamente como en scraper_url.py
            # Ej: E14_ASA_X_07_001_001_01_001_X_XXX.pdf
            pdf_filename = f"E14_{RESULT_TYPE}_X_07_{codigo_municipio}_{codigo_zona}_{codigo_puesto}_{codigo_mesa}_X_XXX.pdf"
            
            # Construimos la URL completa siguiendo la lógica de scraper_url.py
            url = f"{BASE_URL}{codigo_municipio}/{codigo_zona}/{codigo_puesto}/{codigo_mesa}/{RESULT_TYPE}/{pdf_filename}"
            
            # Agregamos UUID
            req_uuid = uuid.uuid4()
            url_with_uuid = f"{url}?uuid={req_uuid}"
            
            # La ruta de guardado se construye dinámicamente usando OUTPUT_DIR
            save_dir = os.path.join(OUTPUT_DIR, codigo_municipio, codigo_zona, codigo_puesto)
            save_path = os.path.join(save_dir, pdf_filename)
            
            task = asyncio.create_task(download_pdf(session, url_with_uuid, save_path, semaphore))
            tasks.append(task)
        
        if tasks:
            print(f"Iniciando descarga de {len(tasks)} PDFs de la muestra aleatoria...")
            await asyncio.gather(*tasks)
            print("¡Proceso de descarga de muestra completado!")
        else:
            print("No se encontraron tareas de descarga.")

if __name__ == "__main__":
    asyncio.run(main())
