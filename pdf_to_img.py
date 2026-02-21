import os
import fitz  # PyMuPDF
from pathlib import Path

INPUT_DIR = "output_pdf"
OUTPUT_DIR = "output_img"

def convert_pdfs_to_images():
    if not os.path.exists(INPUT_DIR):
        print(f"Error: El directorio de entrada '{INPUT_DIR}' no existe.")
        return

    # Usamos glob para encontrar todos los archivos PDF de forma recursiva
    pdf_paths = list(Path(INPUT_DIR).rglob("*.pdf"))
    
    if not pdf_paths:
        print(f"No se encontraron archivos PDF en '{INPUT_DIR}'.")
        return
        
    print(f"Se encontraron {len(pdf_paths)} archivos PDF para procesar.")

    for pdf_path in pdf_paths:
        try:
            filename = pdf_path.name
            
            # Extraer el número de mesa del nombre del archivo
            # El formato en scraper_url.py es: E14_ASA_X_07_001_001_01_001_X_XXX.pdf
            # Donde `001` (posición -3) es el número de la mesa.
            parts = filename.split('_')
            if len(parts) >= 3:
                mesa = parts[-3]
            else:
                print(f"Advertencia: Nombre de archivo no reconocido '{filename}'. Se omitirá.")
                continue

            # Construir la estructura de directorios relativos
            # pdf_path.parent es el directorio del pdf relativo al path donde se ejecuta
            rel_dir = pdf_path.parent.relative_to(INPUT_DIR)
            
            # El nuevo directorio de guardado será output_img/{municipio}/{zona}/{puesto}/{mesa}/
            save_dir = Path(OUTPUT_DIR) / rel_dir / mesa
            save_dir.mkdir(parents=True, exist_ok=True)
            
            # Abrir el PDF y convertir cada página
            pdf_document = fitz.open(pdf_path)
            for page_num in range(len(pdf_document)):
                page = pdf_document.load_page(page_num)
                # Matrix(zoom_x, zoom_y) donde 2.0 mejora la resolución (~144-200 DPI) para mayor nitidez
                mat = fitz.Matrix(2.0, 2.0)
                pix = page.get_pixmap(matrix=mat)
                
                # Guardar imagen con nombre: pagina_1.png, pagina_2.png, etc.
                img_filename = f"pagina_{page_num + 1}.png"
                img_path = save_dir / img_filename
                
                pix.save(str(img_path))
                
            pdf_document.close()
            print(f"Convertido: {filename} -> {save_dir}/")
        
        except Exception as e:
            print(f"Error al procesar el archivo {pdf_path}: {e}")

if __name__ == "__main__":
    print("Iniciando la conversión de PDFs a imágenes...")
    convert_pdfs_to_images()
    print("Conversión completada.")
