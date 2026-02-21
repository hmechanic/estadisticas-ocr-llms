import asyncio
import logging
import time
import random
import unicodedata
from playwright.async_api import async_playwright

# VARIABLES
HEADLESS = False
CORPORATION = "ASAMBLEA DEPARTAMENTAL"
DEPARTAMENTO = "BOYACÁ"

# Configuración de logging para seguimiento en consola
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def normalize_str(text):
    """
    Elimina tildes y convierte a mayúsculas para comparaciones robustas.
    Ejemplo: 'BOYACÁ' -> 'BOYACA'
    """
    if not text:
        return ""
    return "".join(
        c for c in unicodedata.normalize('NFD', text)
        if unicodedata.category(c) != 'Mn'
    ).upper().strip()

class RegistraduriaPlaywrightScraper:
    """
    Clase asíncrona robusta para automatizar la interacción con el portal de la Registraduría.
    Implementa esperas dinámicas y normalización de texto para evitar errores de carga de la SPA.
    """
    URL_BASE = "https://divulgacione14.registraduria.gov.co/app/search"

    def __init__(self, headless=False):
        self.headless = headless
        self.pw = None
        self.browser = None
        self.context = None
        self.page = None

    async def __aenter__(self):
        """Inicializa Playwright y el navegador."""
        self.pw = await async_playwright().start()
        try:
            logging.info("Iniciando navegador (Brave)...")
            self.browser = await self.pw.chromium.launch(
                headless=self.headless,
                executable_path="/usr/bin/brave-browser"
            )
        except Exception:
            logging.info("Brave no encontrado, usando Chromium por defecto...")
            self.browser = await self.pw.chromium.launch(headless=self.headless)

        self.context = await self.browser.new_context(
            viewport={'width': 1366, 'height': 768},
            user_agent="Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36"
        )
        self.page = await self.context.new_page()
        self.page.set_default_navigation_timeout(60000)
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Cierra los recursos."""
        await self.close()

    async def close(self):
        logging.info("Cerrando recursos del navegador...")
        try:
            if self.page: await self.page.close()
            if self.context: await self.context.close()
            if self.browser: await self.browser.close()
            if self.pw: await self.pw.stop()
        except Exception: 
            pass

    async def visit_search_page(self):
        """Navega a la URL base y espera a que el sitio cargue."""
        logging.info(f"Navegando a {self.URL_BASE}")
        await self.page.goto(self.URL_BASE, wait_until="networkidle", timeout=60000)
        logging.info("Página de búsqueda cargada con éxito.")

    async def _safe_select(self, selector, target_text, label_name):
        """
        Método robusto para seleccionar opciones en elementos <select> que cargan asíncronamente.
        1. Espera que el select sea visible.
        2. Espera que las opciones se carguen dinámicamente.
        3. Busca coincidencias ignorando tildes y mayúsculas.
        """
        logging.info(f"Intentando seleccionar {label_name}: {target_text}")
        try:
            # Esperar a que el select esté presente
            await self.page.wait_for_selector(selector, state="visible", timeout=15000)
            
            # Esperar a que el select tenga más opciones que la inicial (vacía/disabled)
            # Esto es clave para evitar que el script falle por buscar antes de que la API responda
            await self.page.wait_for_function(
                f"document.querySelector(\"{selector}\") && document.querySelector(\"{selector}\").options.length > 1",
                timeout=15000
            )

            # Extraer opciones disponibles para realizar búsqueda flexible
            options = await self.page.evaluate(f"""() => {{
                const sel = document.querySelector("{selector}");
                return Array.from(sel.options).map(o => ({{ text: o.text, value: o.value }}));
            }}""")

            normalized_target = normalize_str(target_text)
            target_value = None

            for opt in options:
                if normalized_target in normalize_str(opt['text']):
                    target_value = opt['value']
                    break

            if target_value:
                # Seleccionamos por el valor interno (más estable que el texto)
                await self.page.select_option(selector, value=target_value)
                # Espera aleatoria para simular comportamiento humano y permitir carga de la SPA
                await asyncio.sleep(random.uniform(1, 2))
                logging.info(f"Seleccionado {label_name}: {target_text}")
                return True
            else:
                logging.warning(f"No se encontró la opción '{target_text}' en {label_name}.")
                return False
                
        except Exception as e:
            logging.error(f"Error al seleccionar {label_name} ({target_text}): {e}")
            await self.page.screenshot(path=f"error_select_{label_name.lower()}.png")
            return False

    async def select_corporation(self, corporation_name):
        success = await self._safe_select("select[formcontrolname='corporationSelect']", corporation_name, "Corporación")
        if not success:
            raise ValueError(f"Fallo crítico: No se pudo seleccionar la corporación {corporation_name}")

    async def select_department(self, department_name):
        success = await self._safe_select("select[formcontrolname='departmentSelect']", department_name, "Departamento")
        if not success:
            mensaje = f"Fallo crítico: No se encontró el departamento '{department_name}'"
            logging.error(mensaje)
            raise ValueError(mensaje)

    async def select_municipality(self, municipality_name):
        return await self._safe_select("select[formcontrolname='municipalitySelect']", municipality_name, "Municipio")

    async def get_available_zones(self):
        """Extrae las zonas cargadas dinámicamente."""
        selector = "select[formcontrolname='zoneSelect']"
        try:
            await self.page.wait_for_selector(selector, state="visible", timeout=10000)
            options = await self.page.locator(f"{selector} option").all_inner_texts()
            return [opt.strip() for opt in options if opt.strip()]
        except Exception:
            return []

    async def select_zone(self, zone_label):
        return await self._safe_select("select[formcontrolname='zoneSelect']", zone_label, "Zona")

    async def get_available_stands(self):
        """Extrae los puestos de votación cargados dinámicamente."""
        selector = "select[formcontrolname='standSelect']"
        try:
            await self.page.wait_for_selector(selector, state="visible", timeout=10000)
            # Esperar a que carguen opciones
            await self.page.wait_for_function(
                f"document.querySelector(\"{selector}\") && document.querySelector(\"{selector}\").options.length > 1",
                timeout=10000
            )
            options = await self.page.locator(f"{selector} option").all_inner_texts()
            return [opt.strip() for opt in options if opt.strip()]
        except Exception:
            return []

    async def select_stand(self, stand_label):
        """Selecciona un puesto de votación específico."""
        return await self._safe_select("select[formcontrolname='standSelect']", stand_label, "Puesto")

    async def click_search_button(self):
        """Hace clic en el botón de búsqueda/consultar."""
        logging.info("Haciendo clic en el botón de búsqueda...")
        try:
            # Selector basado en el HTML proporcionado: botón de tipo submit con clase mainbtn
            selector = "button[type='submit'].mainbtn"
            await self.page.wait_for_selector(selector, state="visible", timeout=10000)
            await self.page.click(selector)
            # Espera aleatoria tras el click para permitir carga de resultados
            await asyncio.sleep(random.uniform(1.5, 2.5))
            logging.info("Botón de búsqueda clickeado.")
            return True
        except Exception as e:
            logging.error(f"Error al hacer clic en el botón de búsqueda: {e}")
            await self.page.screenshot(path="error_click_buscar.png")
            return False

async def main():
    total_puestos = 0
    try:
        async with RegistraduriaPlaywrightScraper(headless=HEADLESS) as scraper:
            await scraper.visit_search_page()
            
            # Pasos iniciales de filtrado
            await scraper.select_corporation(CORPORATION)
            await scraper.select_department(DEPARTAMENTO)
            
            # Carga de municipios desde archivo
            try:
                with open("municipios.txt", "r", encoding="utf-8") as f:
                    municipios = [line.strip() for line in f if line.strip()]
                
                logging.info(f"Iniciando iteración sobre {len(municipios)} municipios.")
                
                for municipio in municipios:
                    if await scraper.select_municipality(municipio):
                        # Las zonas cambian según el municipio
                        zones = await scraper.get_available_zones()
                        for zone in zones:
                            if await scraper.select_zone(zone):
                                # Los puestos cambian según la zona
                                stands = await scraper.get_available_stands()
                                for stand in stands:
                                    if await scraper.select_stand(stand):
                                        total_puestos += 1
                                        # Log unificado solicitado
                                        logging.info(f"--- [#{total_puestos}] PROCESANDO: {municipio} | ZONA: {zone} | PUESTO: {stand} ---")
                                        
                                        # Nuevo paso: Hacer clic en el botón de búsqueda
                                        await scraper.click_search_button()
                                        
                                    else:
                                        logging.warning(f"Error al seleccionar puesto {stand} en {municipio}, zona {zone}")
                            else:
                                logging.warning(f"Error al seleccionar zona {zone} en {municipio}")
                    else:
                        logging.warning(f"Omitiendo municipio {municipio} por error de selección.")
                
            except FileNotFoundError:
                logging.error("Archivo 'municipios.txt' no encontrado.")
            
            logging.info(f"Proceso completado. Total de puestos procesados: {total_puestos}")
            
    except asyncio.CancelledError:
        pass
    except KeyboardInterrupt:
        logging.info("Interrupción por usuario.")
    except Exception as e:
        logging.error(f"Error fatal en el bot: {e}")
    finally:
        logging.info("Bot apagado.")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
