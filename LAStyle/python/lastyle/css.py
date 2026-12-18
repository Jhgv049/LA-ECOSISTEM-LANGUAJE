"""Parte compartida de LAStyle UI: todo lo que trata el CSS (.lastyle).

La usan LAStyle UI, LAHtml y LAMez UI. Al actualizar LAStyle UI, los tres reciben las mejoras.
"""
import base64
import html as _html
import mimetypes
import re
import threading
import time
from pathlib import Path

TIPOS = {".svg": "image/svg+xml", ".webp": "image/webp", ".woff": "font/woff", ".woff2": "font/woff2",
         ".ttf": "font/ttf", ".otf": "font/otf", ".ico": "image/x-icon", ".mp3": "audio/mpeg",
         ".mp4": "video/mp4", ".ogg": "audio/ogg", ".wav": "audio/wav", ".lastyle": "text/css"}
FUENTES = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
PREFIJOS = ("backdrop-filter", "mask-image", "mask-size", "mask-position", "mask-repeat", "mask",
            "user-select", "appearance", "background-clip", "text-size-adjust",
            "box-decoration-break", "text-stroke", "text-fill-color", "line-clamp")

# CSS opcional para que botones, campos y textos se vean igual en Windows, Mac y Linux
NORMALIZAR = """
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { margin: 0; -webkit-font-smoothing: antialiased; }
button, input, select, textarea { font: inherit; color: inherit; margin: 0; }
img, video, canvas, svg { display: block; max-width: 100%; }
"""

_URL_CSS = re.compile(r"""url\(\s*(['"]?)([^'")]+)\1\s*\)""", re.I)
_PREFIJO_RE = re.compile(r"(^|[;{\s])(" + "|".join(re.escape(p) for p in PREFIJOS) + r")(\s*:\s*)([^;}]+)", re.M)
_LINK = re.compile(r"<link\b[^>]*>", re.I)
_ATTR = re.compile(r"""([\w:-]+)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))""")


def leer(ruta):
    return Path(ruta).read_text(encoding="utf-8-sig")


def ruta_local(valor, base):
    """Devuelve la ruta del archivo si valor es una ruta de tu computadora que existe; si no, None."""
    v = str(valor).strip()
    if not v or v.startswith(("#", "data:", "//")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:(?![\\/])", v):
        return None  # ya es una URL (https:, data:, mailto:...) o un ancla
    ruta = Path(v.split("?")[0].split("#")[0])
    if not ruta.is_absolute():
        ruta = Path(base) / ruta
    return ruta.resolve() if ruta.is_file() else None


def data_uri(ruta):
    ruta = Path(ruta)
    tipo = TIPOS.get(ruta.suffix.lower()) or mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    return f"data:{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode("ascii")


def url_archivo(ruta):
    """Forma normal de enlazar un archivo: file:///... con la fecha para no usar una copia vieja."""
    ruta = Path(ruta)
    return ruta.as_uri() + f"?v={ruta.stat().st_mtime_ns}"


def enlace(valor, base, vigilar=None, incrustar=False, enlazar=None):
    """Ruta local -> enlace al archivo (sin limite de tamano) o, con incrustar=True, datos dentro
    de la pagina (para paginas web de un solo archivo). Las fuentes siempre van dentro.
    enlazar(ruta) permite elegir otra forma de enlazar (por ejemplo, un servidor local)."""
    ruta = ruta_local(valor, base)
    if ruta is None:
        return valor
    if vigilar is not None:
        vigilar.add(ruta)
    if incrustar or ruta.suffix.lower() in FUENTES:
        return data_uri(ruta)
    return (enlazar or url_archivo)(ruta)


def prefijos(css):
    """Agrega la version -webkit- de las propiedades que algunos motores aun necesitan."""
    return _PREFIJO_RE.sub(lambda m: f"{m.group(1)}-webkit-{m.group(2)}{m.group(3)}{m.group(4)}; "
                                     f"{m.group(2)}{m.group(3)}{m.group(4)}", css)


def procesar_css(css, base, vigilar=None, incrustar=False, enlazar=None):
    """Prepara CSS: rutas de url() junto a 'base' y prefijos -webkit-."""
    css = _URL_CSS.sub(lambda m: f'url("{enlace(m.group(2), base, vigilar, incrustar, enlazar)}")', css)
    return prefijos(css)


def para_style(css):
    """Evita que el CSS cierre la etiqueta <style> por accidente."""
    return re.sub(r"(?i)</(style)", r"<\\/\1", css)


def css_de_archivo(ruta, vigilar=None, incrustar=False, enlazar=None):
    ruta = Path(ruta).resolve()
    if vigilar is not None:
        vigilar.add(ruta)
    return procesar_css(leer(ruta), ruta.parent, vigilar, incrustar, enlazar)


def atributos(etiqueta):
    return {a.group(1).lower(): next(g for g in a.groups()[2:] if g is not None)
            for a in _ATTR.finditer(etiqueta)}


def incluir_enlaces(documento, carpeta, vigilar=None, incrustar=False, enlazar=None):
    """<link rel="stylesheet" href="estilo.lastyle"> (o .css) de tu carpeta -> <style> con su CSS.
    Cada <style> lleva data-lastyle="ruta" para poder actualizarlo en vivo."""
    def cambiar(m):
        a = atributos(m.group(0))
        href = a.get("href", "")
        if "stylesheet" not in a.get("rel", "").lower():
            return m.group(0)
        if not href.lower().split("?")[0].endswith((".lastyle", ".css")):
            return m.group(0)
        ruta = ruta_local(href, carpeta)
        if ruta is None:
            return m.group(0)
        css = css_de_archivo(ruta, vigilar, incrustar, enlazar)
        return f'<style data-lastyle="{_html.escape(str(ruta))}">\n{para_style(css)}\n</style>'
    return _LINK.sub(cambiar, documento)


def con_base(documento, carpeta, url=None):
    """Agrega <base> para que las rutas relativas del HTML se busquen en 'carpeta'
    (o en 'url', si la carpeta se sirve por otro camino)."""
    if re.search(r"<base\b", documento, re.I):
        return documento
    destino = url or (Path(carpeta).resolve().as_uri() + "/")
    etiqueta = f'<base href="{_html.escape(destino)}">'
    cabeza = re.search(r"<head\b[^>]*>", documento, re.I)
    if cabeza:
        return documento[:cabeza.end()] + etiqueta + documento[cabeza.end():]
    return etiqueta + documento


def enlaces_incluidos(documento):
    """Rutas de los .lastyle que incluir_enlaces() metio en el documento."""
    return {Path(_html.unescape(m.group(1))) for m in re.finditer(r'<style data-lastyle="([^"]+)"', documento)}


def js_actualizar_enlaces(rutas, vigilar=None, enlazar=None):
    """JavaScript que vuelve a poner el CSS de cada <style data-lastyle="ruta"> (recarga en vivo)."""
    import json
    partes = []
    for ruta in rutas:
        try:
            css = para_style(css_de_archivo(ruta, vigilar, enlazar=enlazar))
        except OSError:
            continue
        partes.append("document.querySelectorAll('style[data-lastyle]').forEach(function(s){"
                      f"if(s.getAttribute('data-lastyle')==={json.dumps(str(ruta))})s.textContent={json.dumps(css)};}});")
    return "".join(partes)


_ARCHIVO_HTML = re.compile(r"""<(?:img|video|audio|source|embed|track)\b[^>]*>""", re.I)


def archivos_en_html(documento, carpeta):
    """Archivos de tu carpeta usados por imagenes, audios y videos del HTML (para vigilarlos)."""
    rutas = set()
    for m in _ARCHIVO_HTML.finditer(documento):
        a = atributos(m.group(0))
        for nombre in ("src", "poster"):
            ruta = ruta_local(a.get(nombre, ""), carpeta)
            if ruta is not None:
                rutas.add(ruta)
    return rutas


def js_refrescar_archivos(rutas, enlazar=None):
    """JavaScript que vuelve a cargar las imagenes, audios y videos de la pagina que usan esos archivos."""
    import json
    urls = [((enlazar(Path(r).resolve()) if enlazar else Path(r).resolve().as_uri())).split("?")[0] for r in rutas]
    return ("(function(u){var t=Date.now();document.querySelectorAll('img[src],video[src],audio[src],"
            "source[src],video[poster]').forEach(function(e){['src','poster'].forEach(function(a){"
            "var v=e.getAttribute(a);if(!v)return;var abs=new URL(v,document.baseURI).href.split('?')[0];"
            "if(u.indexOf(decodeURI(abs))>=0||u.indexOf(abs)>=0)e.setAttribute(a,abs+'?v='+t);});});})("
            + json.dumps(urls) + ");")


class Vigilante:
    """Mira cada cierto tiempo si cambiaron unos archivos y avisa con la lista de los cambiados."""

    def __init__(self, archivos, al_cambiar, cada=0.4):
        self._archivos, self._al_cambiar, self._cada = archivos, al_cambiar, cada
        self._activo = False
        self._hilo = None

    def _fechas(self):
        fechas = {}
        for ruta in list(self._archivos()):
            try:
                fechas[ruta] = Path(ruta).stat().st_mtime_ns
            except OSError:
                fechas[ruta] = None
        return fechas

    def _bucle(self):
        antes = self._fechas()
        while self._activo:
            time.sleep(self._cada)
            ahora = self._fechas()
            if ahora == antes:
                continue
            cambiados = [r for r in ahora if ahora[r] != antes.get(r)]
            antes = ahora
            try:
                self._al_cambiar(cambiados)
            except Exception as e:  # noqa: BLE001
                print(f"LAStyle UI: no se pudo actualizar: {e}", flush=True)

    def iniciar(self):
        self._activo = True
        self._hilo = threading.Thread(target=self._bucle, daemon=True)
        self._hilo.start()
        return self

    def bucle(self):
        """Igual que iniciar(), pero en el hilo actual (hasta llamar a detener())."""
        self._activo = True
        self._bucle()

    def detener(self):
        self._activo = False
