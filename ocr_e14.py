import asyncio
import json
import logging

from google import genai
from google.genai import types
from PIL import Image

from app.schemas.e14 import E14Result

logger = logging.getLogger(__name__)

_ocr_semaphore = asyncio.Semaphore(5)

PROMPT_SYSTEM = """
Actúa como un digitador electoral experto y especialista en reconocimiento óptico de caracteres (OCR) manuscritos. 
Tu tarea es extraer información del formulario E-14 (Colombia) adjunto 
y realizar un análisis forense de la caligrafía.

REGLA DE ORO: Extrae ÚNICAMENTE la información visible en las imágenes adjuntas. Si una página del E-14 no fue proporcionada, NO inventes ni asumas partidos o datos faltantes.

Reglas de extracción:
1. Extrae los datos de ubicación (Lugar, Zona, Puesto, Mesa).
2. Extrae los datos de sufragantes (total sufragantes formulario E-11, total votos en la urna, total votos incinerados).
3. Identificación de Estructura:
    - Identifica cada bloque de partido o movimiento político (Extraer el nombre del partido impreso).
    - Para cada partido, extrae el número del candidato (impreso) y la cantidad de votos (manuscrita) asociada.
    - Cada partido tiene un nuumero de votos por la lista (VOTOS SOLO POR LISTA) identificado con el id 0
    - Extrae el "Total Agrupación Política (Votos por la lista + Votos por el candidatos)/ Votos po la agrupación politica" 
    ubicado al final de cada sección.
4. Reglas de Interpretación de Manuscritos (CRÍTICO):
    - Manejo de Ceros y Rellenos de Seguridad: Ten en cuenta que los círculos pequeños, puntos, guiones o "ceros" pequeños dibujados a la izquierda de un dígito ($\circ \circ 6$) **NO son parte del valor numérico**.
    Debes ignorarlos al extraer el valor (ejemplo: si ves "$\circ \circ 6$", el valor es **6**, no 006 ni 60).
    - Detección de Anomalías de Trazo (Repintado):  Analiza el grosor y la presión de la tinta de cada número manuscrito. 
    Compara cada número con el promedio de los demás en la misma hoja. Debes identificar explícitamente si algún número presenta un trazo **significativamente más grueso, repintado, repasado o con tinta más oscura** que los demás (similar a un intento de corrección o énfasis excesivo).
5. Extrae los votos totales de la mesa (votos en blanco, votos nulos, votos no marcados).
6. Identificar el bloque de constancias de los jurados de votación y extraer su contenido.
7. Devuelve UNICAMENTE un objeto JSON válido con la siguiente estructura exacta:

{
  "ubicacion": {
    "departamento": "string",
    "municipio": "string",
    "zona": "string",
    "puesto": "string",
    "mesa": "string",
    "lugar": "string",
    "codigo_verificacion": "string"
  },
  "sufragantes": {
    "total_sufragantes_formato_e11": int,
    "total_votos_en_la_urna": int,
    "total_votos_incinerados": int
  },
  "resultados_partidos": [
    {
      "nombre_partido": "NOMBRE EXACTO DEL PARTIDO VISIBLE",
      "total_agrupacion_politica": int,
      "resultados_candidatos": [
        {"id": 0, "votos": int},
        {"id": int, "votos": int}
      ]
    }
  ],
  "totales_mesa": {
    "votos_en_blanco": int,
    "votos_nulos": int,
    "votos_no_marcados": int
  },
  "constancias_jurados": "string (dejar vacío si no hay)",
  "anomalias_detectadas": [
    {
      "tipo": "Repintado / Tachón / Descuadre Matemático",
      "ubicacion": "Ej: Partido X, Candidato Y",
      "descripcion": "Descripción detallada del hallazgo"
    }
  ]
}
"""


class OCRE14Service:
    def __init__(self, api_key: str, model_id: str):
        self.client = genai.Client(api_key=api_key)
        self.model_id = model_id

    def process_image(self, image: Image.Image, source_ref: str | None = None) -> E14Result:
        """
        Procesa una imagen de formulario E14 y retorna datos estructurados.
        Es sincrónico (el SDK de Gemini es sync); se debe llamar con run_in_executor.
        """
        logger.info(f"Iniciando OCR para: {source_ref or 'desconocido'}")

        response = self.client.models.generate_content(
            model=self.model_id,
            contents=[PROMPT_SYSTEM, image],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        data = json.loads(response.text)

        logger.info(f"OCR completado para {source_ref}")
        return data

    async def process_image_async(self, image: Image.Image, source_ref: str | None = None) -> dict:
        async with _ocr_semaphore:
            loop = asyncio.get_event_loop()
            return await loop.run_in_executor(
                None, self.process_image, image, source_ref
            )


