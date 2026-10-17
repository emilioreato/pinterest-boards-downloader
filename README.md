# Pinterest Boards Downloader

Script de Python que abre un tablero de Pinterest en Chrome, recopila las URLs de imágenes que aparecen al recorrer la página y permite descargarlas en una carpeta local.

## Requisitos

- Windows y Python 3.
- Google Chrome instalado en `C:\Program Files\Google\Chrome\Application\chrome.exe` (ruta configurada actualmente en el script).
- Acceso al tablero que quieras recorrer.
- Las dependencias indicadas en la instalación.

## Instalación

Desde la carpeta del proyecto, crea y activa un entorno virtual:

    python -m venv .venv
    .venv\Scripts\activate

Instala las dependencias:

    python -m pip install requests keyboard beautifulsoup4 selenium webdriver-manager tqdm

## Configuración y uso

1. Abre `lol.py` y sustituye el valor de `BOARD_URL` por la dirección de un tablero al que tengas acceso. No publiques enlaces de invitación privados.
2. Ejecuta el script:

       python lol.py

3. Chrome se abrirá con el tablero. El programa espera unos segundos para que puedas ajustar el zoom y después empieza a desplazarse por la página.
4. Pulsa `Esc` para detener el recorrido. También se detiene tras tres desplazamientos seguidos sin encontrar imágenes nuevas.
5. Cuando se cierre el navegador, revisa la lista de URLs y pulsa `Enter` para iniciar la descarga.

Las imágenes se guardan junto al script, dentro de `pinterest_tablero/`, con nombres consecutivos.

## Límites

El script lee las imágenes presentes en la página de Pinterest mediante Selenium; no utiliza una API oficial. La carga dinámica y los cambios en la web pueden hacer que algunas imágenes no se detecten. También intenta solicitar la variante original de cada imagen, que puede no estar disponible. Los errores de descarga se muestran en la terminal.

Descarga únicamente contenido que tengas derecho a guardar y respeta las condiciones del sitio.

---

README redactado con asistencia de IA. El código del proyecto no se modificó para esta documentación.
