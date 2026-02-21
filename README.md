# Scrap E-14 Colombia

Este proyecto automatiza la extracción, procesamiento y análisis de los formularios E-14 (Actas de escrutinio de mesa) de la Registraduría Nacional del Estado Civil de Colombia. El objetivo principal es descargar los PDFs, convertirlos a imágenes y procesarlos mediante modelos generativos (LLMs) para extraer resultados electorales de forma estructurada.

## 🚀 Estado del Proyecto

- **Scraping y Descarga:** Operativo.
- **Conversión PDF a Imagen:** Operativo.
- **Análisis Estadístico (Muestreo):** Operativo.
- **Módulo OCR:** ⚠️ **EN DESARROLLO**. Se está trabajando en la validación de la precisión de los modelos (Gemini/GPT/Claude).

---

## 🛠️ Requisitos e Instalación

1.  **Clonar el repositorio:**

    ```bash
    git clone <url-del-repo>
    cd scrap_e14
    ```

2.  **Configurar el entorno virtual:**

    ```bash
    python3 -m venv .venv
    source .venv/bin/activate
    ```

3.  **Instalar dependencias:**

    ```bash
    pip install -r requirements.txt
    ```

4.  **Variables de Entorno:**
    Crea un archivo `.env` en la raíz con tu API Key de Google GenAI:
    ```env
    GOOGLE_API_KEY=tu_api_key_aqui
    ```

---

## 📂 Estructura de Módulos y Uso

### 1. Descarga de Archivos (`scraper_url.py`)

Genera las URLs y descarga los archivos PDF organizados por Municipio, Zona y Puesto.

- **Entrada:** Requiere el archivo Excel de DIVIPOLA en `divipola_file/`.
- **Ejecución:**
  ```bash
  python3 scraper_url.py
  ```

### 2. Conversión a Imágenes (`pdf_to_img.py`)

Transforma cada página de los PDFs descargados en imágenes `.jpg` para facilitar el procesamiento por los LLMs.

- **Ejecución:**
  ```bash
  python3 pdf_to_img.py
  ```

### 3. Selección de Muestra Aleatoria (`seleccion_aleatoria.py`)

Genera un archivo Excel (`muestra_aleatoria_30_pdfs.xlsx`) con 30 registros seleccionados al azar para realizar el experimento de validación manual (Ground Truth).

- **Ejecución:**
  ```bash
  python3 seleccion_aleatoria.py
  ```

### 4. Servicio OCR (`ocr_e14.py`)

⚠️ **MODULO EN DESARROLLO**
Contiene la lógica para interactuar con Gemini 1.5 y extraer el JSON estructurado de los formularios.

- **Funcionalidad:** Implementa análisis forense de la caligrafía (detección de repintados) y extracción de tablas de votación.

---

## 📊 Diseño del Experimento

Para determinar cuál es el mejor modelo de lenguaje (Gemini, Claude, GPT), se utiliza una variable aleatoria basada en la **cantidad de errores en la transcripción**.

1. Se seleccionan 30-50 PDFs aleatorios.
2. Se transcriben manualmente para crear la "Verdad Terrestre".
3. Se comparan los resultados del OCR contra la transcripción manual.
4. Se aplica la **Prueba de Friedman** para determinar el ganador estadístico.

---

## 🛡️ Gitignore

El proyecto está configurado para ignorar los archivos pesados (`output_pdf/`, `output_img/`) y archivos de sistema para mantener el repositorio limpio.
