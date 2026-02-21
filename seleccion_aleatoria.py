import pandas as pd
import os

def generar_muestra_aleatoria():
    file_name = "DIVIPOLA_BOYACA_2026_02_20.xlsx"  
    folder_name = "divipola_file"
    file_path = os.path.join(folder_name, file_name)
    
    if not os.path.exists(file_path):
        print(f"Error: El archivo '{file_path}' no existe.")
        return
    
    print(f"Cargando archivo y preparando todas las mesas disponibles: {file_path}")
    # Leemos el archivo respetando el formato numérico como texto para no perder ceros a la izquierda
    df = pd.read_excel(file_path, dtype=str)
    
    todas_las_mesas = []
    RESULT_TYPE = "ASA"  # Según tu `scraper_url.py`
    
    for _, row in df.iterrows():
        try:
            codigo_municipio = str(row['codigo_municipio'])
            codigo_zona = '0' + str(row['codigo_zona'])
            codigo_puesto = str(row['codigo_puesto'])
            
            # En caso de que haya columnas nulas o vacías, evitamos errores
            num_mesas_val = row.get('numero_mesas', '0')
            if pd.isna(num_mesas_val):
                numero_mesas = 0
            else:
                numero_mesas = int(num_mesas_val)
                
        except KeyError as e:
            print(f"Error leyendo la columna {e}. Verifica que las columnas coincidan con el Excel original.")
            return
            
        # Generar un registro por cada mesa (que equivale a un PDF)
        for i in range(1, numero_mesas + 1):
            codigo_mesa = str(i).zfill(3)
            
            # Recreamos el nombre del PDF con la misma lógica que `scraper_url.py`
            pdf_filename = f"E14_{RESULT_TYPE}_X_07_{codigo_municipio}_{codigo_zona}_{codigo_puesto}_{codigo_mesa}_X_XXX.pdf"
            local_path = os.path.join("output_pdf", codigo_municipio, codigo_zona, codigo_puesto, pdf_filename)
            
            # Creamos un bloque de datos que además arrastra la información original de DIVIPOLA
            mesa_data = row.to_dict()
            mesa_data['mesa_seleccionada'] = str(i)
            mesa_data['codigo_mesa_pdf'] = codigo_mesa
            mesa_data['pdf_filename'] = pdf_filename
            mesa_data['ruta_descarga'] = local_path
            
            todas_las_mesas.append(mesa_data)
            
    df_mesas = pd.DataFrame(todas_las_mesas)
    print(f"Se estructuraron un total de {len(df_mesas)} mesas (PDFs).")
    
    if len(df_mesas) < 30:
        print("Aviso: Hay menos de 30 mesas en total. Exportándolas todas...")
        muestra = df_mesas
    else:
        print("Seleccionando 30 PDFs de forma completamente aleatoria...")
        muestra = df_mesas.sample(n=30)
        
    # Guardamos los resultados en un nuevo excel
    output_path = "muestra_aleatoria_30_pdfs.xlsx"
    muestra.to_excel(output_path, index=False)
    print(f"¡Éxito! Muestra guardada en el archivo: {output_path}")

if __name__ == "__main__":
    generar_muestra_aleatoria()
