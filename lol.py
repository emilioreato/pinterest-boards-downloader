import os
import re
import time
import threading
import requests
import keyboard
from bs4 import BeautifulSoup
from selenium import webdriver
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.chrome.options import Options
from selenium.common.exceptions import WebDriverException
from webdriver_manager.chrome import ChromeDriverManager
from tqdm import tqdm

# ================ CONFIG ==================
BOARD_URL = "https://it.pinterest.com/argentinaroyale/todo/?invite_code=37448d7b40804e26b63fcaab2276c36d&sender=964474213857653369"
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))  # carpeta donde está este script
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "pinterest_tablero")
SCROLL_PAUSE = 5
SCROLL_STEP = 800
MAX_SCROLLS = 1000
MAX_NO_NEW_SCROLLS = 3
# ==========================================

def setup_driver():
    """Configura Selenium para abrir Google Chrome explícitamente."""
    options = Options()
    # options.add_argument("--headless")  # descomentar si no querés ver el navegador
    options.add_argument("--disable-gpu")
    options.add_argument("--no-sandbox")
    options.add_argument("--log-level=3")
    options.add_argument("--start-maximized")
    
    # Opción para forzar Chrome (ajusta la ruta si tu Chrome está en otro lugar)
    options.binary_location = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
    service = Service(ChromeDriverManager().install())
    return webdriver.Chrome(service=service, options=options)

def parse_pin_urls_from_html(html):
    """
    Devuelve una lista ordenada (sin duplicados locales) de URLs de imagen
    encontradas en los contenedores de pins del HTML, respetando el orden de aparición.
    """
    soup = BeautifulSoup(html, "html.parser")
    result = []
    seen_local = set()

    # Encontrar contenedores que parecen pines (orden natural del DOM)
    pin_divs = soup.find_all(attrs={"data-test-id": re.compile(r"pin", re.I)})

    for div in pin_divs:
        src = None
        img = div.find("img")
        if img:
            src = img.get("src") or img.get("data-src") or img.get("data-image-url") or img.get("data-original-src")
            if not src and img.has_attr("srcset"):
                try:
                    parts = [p.strip() for p in img["srcset"].split(",")]
                    if parts:
                        last = parts[-1].split(" ")[0]
                        src = last
                except Exception:
                    src = None
        if not src:
            style = div.get("style", "")
            m = re.search(r'url\((https?://i\.pinimg\.com/[^\)]+)\)', style)
            if m:
                src = m.group(1)
        if src and "pinimg.com" in src:
            src = re.sub(r"/\d+x/", "/originals/", src)
            if "/originals/" in src or "/236x/" in src or "/pin/" in src:
                if src not in seen_local:
                    seen_local.add(src)
                    result.append(src)

    return result  # lista en orden encontrado

def scroll_and_collect_pins(driver, url, stop_event):
    print("Abriendo tablero en el navegador...")
    driver.get(url)

    print("Esperando 6 segundos para que hagas zoom out en el navegador...")
    time.sleep(6)

    # Usamos dict como ordered-set para preservar orden de inserción
    collected_urls = dict()
    no_new_scrolls = 0
    scroll_count = 0

    print("Presiona ESC en cualquier momento para detener el scroll y comenzar la descarga.")
    print("También se detendrá si cerrás la ventana del navegador.")

    while scroll_count < MAX_SCROLLS and no_new_scrolls < MAX_NO_NEW_SCROLLS:
        if stop_event.is_set():
            print("Se solicitó detención por tecla ESC.")
            break
        try:
            handles = driver.window_handles
            if not handles:
                print("La ventana del navegador fue cerrada. Deteniendo scroll.")
                break
        except WebDriverException:
            print("No se puede acceder al navegador (posiblemente cerrado). Deteniendo scroll.")
            break

        try:
            driver.execute_script(f"window.scrollBy(0, {SCROLL_STEP});")
        except WebDriverException:
            print("Error al ejecutar scroll (navegador quizás cerrado). Deteniendo.")
            break

        time.sleep(SCROLL_PAUSE)

        try:
            html = driver.page_source
        except WebDriverException:
            print("Error obteniendo page_source (navegador quizás cerrado). Deteniendo.")
            break

        prev_count = len(collected_urls)
        new_urls = parse_pin_urls_from_html(html)

        # Añadimos en orden, solo si no estaban ya (preserva orden de primera aparición)
        for u in new_urls:
            if u not in collected_urls:
                collected_urls[u] = None

        new_count = len(collected_urls)

        if new_count > prev_count:
            print(f"Scroll {scroll_count+1}: {new_count} imágenes detectadas hasta ahora...")
            no_new_scrolls = 0
        else:
            no_new_scrolls += 1
            print(f"Scroll {scroll_count+1}: no se agregaron nuevas imágenes ({no_new_scrolls}/{MAX_NO_NEW_SCROLLS})")

        scroll_count += 1

    print(f"Scroll terminado tras {scroll_count} scrolls. Total imágenes únicas: {len(collected_urls)}")
    return list(collected_urls.keys())  # mantiene el orden de inserción

def download_images(img_urls, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    print(f"Descargando {len(img_urls)} imágenes en '{output_dir}'...")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/143.0.0.0 Safari/537.36",
        "Referer": BOARD_URL
    }

    for i, url in enumerate(tqdm(img_urls, desc="Descargando")):
        try:
            r = requests.get(url, headers=headers, timeout=30)
            r.raise_for_status()
            ext = os.path.splitext(url.split("?")[0])[1] or ".jpg"
            filename = f"pin_{i:05d}{ext}"
            with open(os.path.join(output_dir, filename), "wb") as f:
                f.write(r.content)
        except Exception as e:
            print(f"Error descargando {url}: {e}")

def esc_listener(stop_event):
    keyboard.on_press_key("esc", lambda e: stop_event.set())

if __name__ == "__main__":
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    print(f"Carpeta de descarga creada en: {OUTPUT_DIR}")

    stop_event = threading.Event()
    esc_listener(stop_event)

    driver = None
    img_urls = []
    try:
        driver = setup_driver()
        img_urls = scroll_and_collect_pins(driver, BOARD_URL, stop_event)
    except Exception as e:
        print(f"Ocurrió un error durante el scroll: {e}")
    finally:
        try:
            if driver:
                driver.quit()
        except Exception:
            pass
        try:
            keyboard.unhook_all()
        except Exception:
            pass

    if img_urls:
        print("\n=== LISTA DE URLS DE IMÁGENES QUE SE DESCARGARÁN ===")
        for u in img_urls:
            print(u)
        print("=== FIN DE LA LISTA ===\n")
        input("Presiona Enter para comenzar la descarga...")

        download_images(img_urls, OUTPUT_DIR)
        print("¡Descarga completada con éxito!")
    else:
        print("No se detectaron imágenes para descargar.")
