import pandas as pd
import os
import asyncio
import aiohttp
import uuid
import logging

file_name = "DIVIPOLA_BOYACA_2026_02_20.xlsx"  
folder_name = "divipola_file"
BASE_URL = "https://divulgacione14.registraduria.gov.co/assets/E14/pdf/07/"
OUTPUT_DIR = "output_pdf"

"""
Asamblea departamental: ASA
"""
RESULT_TYPE = "ASA"

# Configuración del log de errores
logging.basicConfig(
    filename='error_download.log',
    level=logging.ERROR,
    format='%(asctime)s - %(message)s'
)

file_path = os.path.join(folder_name, file_name)

def load_excel():
    if not os.path.exists(file_path):
        print(f"Error: El archivo '{file_path}' no se encuentra en la carpeta '{folder_name}'.")
        return None
    
    try:
        df = pd.read_excel(file_path, dtype=str)
        print(f"Archivo '{file_name}' cargado exitosamente.")
        
        return df
    except Exception as e:
        print(f"Ocurrió un error al cargar el archivo: {e}")
        return None

async def download_pdf(session, url, save_path, semaphore):
    """Descarga un PDF de manera asíncrona usando un semáforo para no saturar el servidor."""
    async with semaphore:
        if os.path.exists(save_path):
            # Opcional: ignorar si ya existe
            return

        try:
            async with session.get(url) as response:
                if response.status == 200:
                    content = await response.read()
                    with open(save_path, 'wb') as f:
                        f.write(content)
                else:
                    msg = f"Error {response.status} al descargar: {url}"
                    print(msg)
                    logging.error(msg)
        except Exception as e:
            msg = f"Excepción al intentar descargar {url}: {e}"
            print(msg)
            logging.error(msg)

async def main():
    divipola_df = load_excel()
    if divipola_df is None:
        return

    # Usamos un semáforo para limitar la concurrencia a 20 peticiones simultáneas
    semaphore = asyncio.Semaphore(20)

    # Creamos el cliente HTTP persistente para todas las descargas
    async with aiohttp.ClientSession() as session:
        tasks = []
        
        for index, row in divipola_df.iterrows():
            codigo_municipio = row['codigo_municipio']
            codigo_zona = '0' + row['codigo_zona']
            codigo_puesto = row['codigo_puesto']
            
            # Se crea la estructura de directorios: output_pdf/{municipio}/{zona}/{puesto}/
            save_dir = os.path.join(OUTPUT_DIR, codigo_municipio, codigo_zona, codigo_puesto)
            os.makedirs(save_dir, exist_ok=True)
            
            # Normalmente las mesas empiezan en 1, no en 0. (Ajusté tu range para que sea 1 a numero_mesas)
            for i in range(1, int(row['numero_mesas']) + 1):
                # zfill(3) rellena con ceros a la izquierda hasta tener 3 caracteres, equivalente a tus if/else
                codigo_mesa = str(i).zfill(3) 
                
                # Construimos el nombre del archivo PDF
                # Ej: E14_ASA_X_07_001_001_01_001_X_XXX.pdf
                pdf_filename = f"E14_{RESULT_TYPE}_X_07_{codigo_municipio}_{codigo_zona}_{codigo_puesto}_{codigo_mesa}_X_XXX.pdf"
                
                # Construimos la URL completa sin el parámetro UUID
                # Ej: https://divulgacione14.registraduria.gov.co/assets/E14/pdf/07/001/001/01/001/ASA/E14_ASA_X_07_001_001_01_001_X_XXX.pdf
                url = f"{BASE_URL}{codigo_municipio}/{codigo_zona}/{codigo_puesto}/{codigo_mesa}/{RESULT_TYPE}/{pdf_filename}"
                
                # Agregamos el identificador uuid dinámicamente como en la página web
                req_uuid = uuid.uuid4()
                url_with_uuid = f"{url}?uuid={req_uuid}"
                
                save_path = os.path.join(save_dir, pdf_filename)
                
                # Agregamos la tarea de descarga a nuestra lista de tareas pendientes
                task = asyncio.create_task(download_pdf(session, url_with_uuid, save_path, semaphore))
                tasks.append(task)
        
        # Ejecutamos todas las descargas
        if tasks:
            print(f"Iniciando descarga masiva de {len(tasks)} archivos PDF...")
            await asyncio.gather(*tasks)
            print("¡Descarga masiva completada!")

if __name__ == "__main__":
    asyncio.run(main())
