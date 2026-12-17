"""LAStyle UI: CSS real para interfaces escritas en Python (usa el motor web del sistema)."""
import base64
import html as _html
import json
import mimetypes
import os
import re
import sys
import threading
import time
from pathlib import Path

__version__ = "0.1.3"
__all__ = ["App", "Element"]

_VOID = {"input", "img", "br", "hr", "source", "meta", "link", "wbr"}
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_:-]*$")
_EVENT = re.compile(r"^[a-z]+$")
_URL_CSS = re.compile(r"""url\(\s*(['"]?)([^'")]+)\1\s*\)""", re.I)
_RUTA_ATTRS = {"src", "href", "poster"}
_TIPOS = {".svg": "image/svg+xml", ".webp": "image/webp", ".woff": "font/woff", ".woff2": "font/woff2",
          ".ttf": "font/ttf", ".otf": "font/otf", ".ico": "image/x-icon", ".mp3": "audio/mpeg",
          ".mp4": "video/mp4", ".ogg": "audio/ogg", ".wav": "audio/wav"}

# Recoge lo que el usuario escribio en cada input, textarea y select
_SCRIPT = """
function __lasVals() {
  var o = {};
  document.querySelectorAll('input[data-las],textarea[data-las],select[data-las]').forEach(function (e) {
    o[e.getAttribute('data-las')] = (e.type === 'checkbox' || e.type === 'radio') ? e.checked : e.value;
  });
  return o;
}
function __las(uid, ev, e) {
  if (ev === 'submit' && e) e.preventDefault();
  __SEND__(uid, ev, __lasVals());
}
"""


def _carpeta_base():
    principal = sys.modules.get("__main__")
    archivo = getattr(principal, "__file__", None)
    return Path(archivo).resolve().parent if archivo else Path.cwd()


_FUENTES = {".woff", ".woff2", ".ttf", ".otf", ".eot"}
_PREFIJOS = ("backdrop-filter", "mask-image", "mask-size", "mask-position", "mask-repeat", "mask",
             "user-select", "appearance", "background-clip", "text-size-adjust",
             "box-decoration-break", "text-stroke", "text-fill-color", "line-clamp")
_PREFIJO_RE = re.compile(r"(^|[;{\s])(" + "|".join(re.escape(p) for p in _PREFIJOS) + r")(\s*:\s*)([^;}]+)", re.M)

# CSS opcional (app.normalize()) para que los controles se vean igual en todos los sistemas
_NORMALIZAR = """
*, *::before, *::after { box-sizing: border-box; }
html { -webkit-text-size-adjust: 100%; text-size-adjust: 100%; }
body { margin: 0; -webkit-font-smoothing: antialiased; }
button, input, select, textarea { font: inherit; color: inherit; margin: 0; }
img, video, canvas, svg { display: block; max-width: 100%; }
"""


def _ruta_local(valor, base):
    """Devuelve la ruta del archivo si valor es una ruta de tu computadora; si no, None."""
    v = valor.strip()
    if not v or v.startswith(("#", "data:", "//")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:(?![\\/])", v):
        return None  # ya es una URL (https:, data:, mailto:...) o un ancla
    ruta = Path(v.split("?")[0].split("#")[0])
    if not ruta.is_absolute():
        ruta = Path(base) / ruta
    return ruta.resolve() if ruta.is_file() else None


def _data_uri(ruta):
    tipo = _TIPOS.get(ruta.suffix.lower()) or mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    return f"data:{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode("ascii")


def _enlace(valor, base, vigilar=None):
    """Imagenes, audio y video: enlace directo al archivo (sin limite de tamano).
    Fuentes: dentro de la pagina (el motor no deja cargarlas de otra carpeta)."""
    ruta = _ruta_local(valor, base)
    if ruta is None:
        return valor
    if vigilar is not None:
        vigilar.add(ruta)
    if ruta.suffix.lower() in _FUENTES:
        return _data_uri(ruta)
    return ruta.as_uri() + f"?v={ruta.stat().st_mtime_ns}"


def _prefijos(css):
    """Agrega la version -webkit- de las propiedades que algunos motores aun necesitan."""
    return _PREFIJO_RE.sub(lambda m: f"{m.group(1)}-webkit-{m.group(2)}{m.group(3)}{m.group(4)}; "
                                     f"{m.group(2)}{m.group(3)}{m.group(4)}", css)


def _procesar_css(css, base, vigilar=None):
    css = _URL_CSS.sub(lambda m: f'url("{_enlace(m.group(2), base, vigilar)}")', css)
    return _prefijos(css)


class _Html:
    """HTML escrito tal cual (con add_html)."""

    def __init__(self, code):
        self.code = str(code)

    def html(self):
        return self.code


class Element:
    def __init__(self, app, tag, text="", class_="", id="", on_click=None, attrs=None,
                 on_input=None, on_change=None):
        attrs = dict(attrs or {})
        for name in [tag, *attrs]:
            if not _NAME.match(name):
                raise ValueError(f"nombre no valido: {name!r}")
        if class_:
            attrs["class"] = class_
        if id:
            attrs["id"] = id
        self.app, self.tag, self.attrs, self._text = app, tag, attrs, str(text)
        self.children, self.events = [], {}
        self.uid = len(app._elements)
        app._elements.append(self)
        for event, fn in (("click", on_click), ("input", on_input), ("change", on_change)):
            if fn:
                self.on(event, fn)

    # --- Construir ---
    def add(self, tag, text="", **kw):
        child = Element(self.app, tag, text, **kw)
        self.children.append(child)
        if self.app._window:
            self.app._js(f"{self._sel()}.insertAdjacentHTML('beforeend',{json.dumps(child.html())})")
        return child

    def add_html(self, code):
        """Agrega HTML escrito tal cual dentro de este elemento. El CSS tambien se le aplica."""
        piece = _Html(code)
        self.children.append(piece)
        if self.app._window:
            self.app._js(f"{self._sel()}.insertAdjacentHTML('beforeend',{json.dumps(piece.html())})")
        return self

    # --- Eventos ---
    def on(self, event, function):
        """Ejecuta function() con un evento: 'click', 'input', 'change', 'keydown', 'submit'..."""
        if not _EVENT.match(event):
            raise ValueError(f"evento no valido: {event!r}")
        self.events[event] = function
        if self.app._window:
            self.app._js(f"{self._sel()}.setAttribute('on{event}',{json.dumps(self._handler(event))})")
        return self

    def on_click(self, function):
        return self.on("click", function)

    def _handler(self, event):
        return f"__las({self.uid},'{event}',event)"

    # --- Leer y cambiar mientras la ventana esta abierta ---
    def _sel(self):
        return f"document.querySelector('[data-las=\"{self.uid}\"]')"

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        """Cambia el texto (reemplaza a los hijos)."""
        self._text, self.children = str(value), []
        self.app._js(f"{self._sel()}.textContent={json.dumps(self._text)}")

    def set_html(self, code):
        """Reemplaza el contenido por HTML escrito tal cual."""
        self._text, self.children = "", [_Html(code)]
        self.app._js(f"{self._sel()}.innerHTML={json.dumps(str(code))}")

    @property
    def value(self):
        """Lo que el usuario escribio (input, textarea, select). Casillas: True o False."""
        key = str(self.uid)
        if key in self.app._values:
            return self.app._values[key]
        if self.attrs.get("type") in ("checkbox", "radio"):
            return "checked" in self.attrs
        return self.attrs.get("value", self._text if self.tag == "textarea" else "")

    @value.setter
    def value(self, v):
        self.app._values[str(self.uid)] = v
        if isinstance(v, bool):
            if v:
                self.attrs["checked"] = ""
            else:
                self.attrs.pop("checked", None)
            self.app._js(f"{self._sel()}.checked={json.dumps(v)}")
        else:
            self.attrs["value"] = str(v)
            self.app._js(f"{self._sel()}.value={json.dumps(str(v))}")

    def set_attr(self, name, value):
        if not _NAME.match(name):
            raise ValueError(f"nombre no valido: {name!r}")
        self.attrs[name] = str(value)
        self.app._js(f"{self._sel()}.setAttribute({json.dumps(name)},{json.dumps(self._attr_value(name, value))})")

    def _attr_value(self, name, value):
        value = str(value)
        return _enlace(value, self.app.base, self.app._vigilar) if name.lower() in _RUTA_ATTRS else value

    def html(self):
        attrs = "".join(f' {k}="{_html.escape(self._attr_value(k, v))}"' for k, v in self.attrs.items())
        attrs += f' data-las="{self.uid}"'
        for event in self.events:
            attrs += f' on{event}="{self._handler(event)}"'
        if self.tag in _VOID:
            return f"<{self.tag}{attrs}>"
        inner = _html.escape(self._text) + "".join(c.html() for c in self.children)
        return f"<{self.tag}{attrs}>{inner}</{self.tag}>"


class _Api:
    def __init__(self, app):
        self._app = app

    def event(self, uid, name, values=None):
        app = self._app
        app._values.update({str(k): v for k, v in dict(values or {}).items()})
        element = app._elements[int(uid)]
        handler = element.events.get(str(name))
        if handler:
            handler()


class App:
    def __init__(self, title="LAStyle UI", width=800, height=600, live=True, engine="auto"):
        """live: aplica solos los cambios de tus .lastyle e imagenes, y reinicia el programa
        cuando guardas tu .py (Python).
        engine: "auto" usa Chromium en Mac y Linux si esta instalado (igual que Windows); "system" no."""
        self.title, self.width, self.height = title, width, height
        self.live, self.engine = live, engine
        self._elements, self._estilos, self._window = [], [], None
        self._values = {}
        self._vigilar = set()
        self._abierta = False
        self.base = _carpeta_base()  # carpeta desde la que se buscan imagenes y archivos
        self.body = Element(self, "body")

    # --- CSS ---
    def style(self, css):
        """Agrega CSS tal cual. Las url() con rutas de tu carpeta se cargan solas."""
        self._estilos.append({"archivo": None, "css": str(css), "base": self.base})
        self._actualizar_css()

    def style_file(self, path):
        """Carga un archivo .lastyle o .css. Sus url() se buscan junto a ese archivo.
        Si lo cambias con la ventana abierta, se aplica solo."""
        p = Path(path)
        if not p.is_absolute() and not p.is_file():
            p = self.base / p
        p = p.resolve()
        p.read_text(encoding="utf-8-sig")  # avisa ya si no existe
        self._estilos.append({"archivo": p, "css": None, "base": p.parent})
        self._actualizar_css()

    def normalize(self):
        """CSS base opcional para que botones, campos y textos se vean igual en Windows, Mac y Linux."""
        self._estilos.insert(0, {"archivo": None, "css": _NORMALIZAR, "base": self.base})
        self._actualizar_css()

    def _css(self):
        partes = []
        for e in self._estilos:
            if e["archivo"] is not None:
                self._vigilar.add(e["archivo"])
                try:
                    texto = e["archivo"].read_text(encoding="utf-8-sig")
                except OSError:
                    continue
            else:
                texto = e["css"]
            partes.append(_procesar_css(texto, e["base"], self._vigilar))
        return re.sub(r"(?i)</(style)", r"<\\/\1", "\n".join(partes))

    def _actualizar_css(self):
        if self._window:
            self._js(f"document.getElementById('lastyle-css').textContent={json.dumps(self._css())}")

    # --- HTML ---
    def add(self, tag, text="", **kw):
        return self.body.add(tag, text, **kw)

    def add_html(self, code):
        """Agrega HTML escrito tal cual al final de la ventana."""
        self.body.add_html(code)
        return self.body

    def _js(self, code):
        if self._window:
            self._window.evaluate_js(code)

    def html(self):
        script = _SCRIPT.replace("__SEND__", "window.pywebview.api.event")
        return (f'<!doctype html><html><head><meta charset="utf-8">'
                f"<title>{_html.escape(self.title)}</title><style id=\"lastyle-css\">{self._css()}</style>"
                f"<script>{script}</script></head>"
                f"{self.body.html()}</html>")

    # --- Recarga en vivo ---
    def _fechas(self):
        fechas = {}
        for ruta in list(self._vigilar):
            try:
                fechas[ruta] = ruta.stat().st_mtime_ns
            except OSError:
                fechas[ruta] = None
        return fechas

    def _guardar_posicion(self):
        archivo = os.environ.get("LASTYLE_POS")
        if not archivo or not self._window:
            return
        try:
            w = self._window
            datos = json.dumps({"x": w.x, "y": w.y, "width": w.width, "height": w.height})
            if datos != getattr(self, "_ultima_pos", None):
                Path(archivo).write_text(datos, encoding="utf-8")
                self._ultima_pos = datos
        except Exception:  # noqa: BLE001
            pass

    def _vigilar_cambios(self):
        antes = self._fechas()
        while self._abierta:
            time.sleep(0.4)
            self._guardar_posicion()
            ahora = self._fechas()
            if ahora == antes:
                continue
            cambiados = [r for r in ahora if ahora[r] != antes.get(r)]
            antes = ahora
            try:
                self._actualizar_css()
                for el in self._elements:
                    for nombre, valor in el.attrs.items():
                        ruta = _ruta_local(str(valor), self.base) if nombre.lower() in _RUTA_ATTRS else None
                        if ruta is not None and ruta in cambiados:
                            self._js(f"{el._sel()}.setAttribute({json.dumps(nombre)},"
                                     f"{json.dumps(el._attr_value(nombre, valor))})")
                print("LAStyle UI: actualizado (" + ", ".join(r.name for r in cambiados) + ")", flush=True)
            except Exception as e:  # noqa: BLE001
                print(f"LAStyle UI: no se pudo actualizar: {e}", flush=True)

    # --- Recarga del codigo: reinicia el programa al guardar tu .py ---
    def _archivo_principal(self):
        principal = sys.modules.get("__main__")
        archivo = getattr(principal, "__file__", None)
        if not archivo or not archivo.lower().endswith(".py") or os.environ.get("LASTYLE_HIJO") == "1":
            return None
        return Path(archivo).resolve()

    def _codigo_vigilado(self, principal):
        carpeta = principal.parent
        archivos = set(carpeta.glob("*.py"))
        for modulo in list(sys.modules.values()):
            f = getattr(modulo, "__file__", None)
            if f and f.endswith(".py"):
                ruta = Path(f).resolve()
                if carpeta in ruta.parents and "site-packages" not in ruta.parts:
                    archivos.add(ruta)
        fechas = {}
        for ruta in archivos:
            try:
                fechas[ruta] = ruta.stat().st_mtime_ns
            except OSError:
                pass
        return fechas

    @staticmethod
    def _error_de_escritura(rutas):
        for ruta in rutas:
            try:
                compile(ruta.read_text(encoding="utf-8-sig"), str(ruta), "exec")
            except SyntaxError as e:
                return f"{ruta.name}, linea {e.lineno}: {e.msg}"
            except OSError:
                pass
        return None

    def _supervisar(self, principal):
        import subprocess
        carpeta = Path.home() / ".lastyle" / "ventanas"
        carpeta.mkdir(parents=True, exist_ok=True)
        pos = carpeta / f"pos-{os.getpid()}.json"
        env = dict(os.environ, LASTYLE_HIJO="1", LASTYLE_POS=str(pos))
        print("LAStyle UI: recarga en vivo activada. Guarda tu .py y el programa se reinicia solo.", flush=True)
        hijo = None
        try:
            while True:
                hijo = subprocess.Popen([sys.executable] + sys.argv, env=env)
                antes = self._codigo_vigilado(principal)
                caido = False
                while True:
                    time.sleep(0.4)
                    ahora = self._codigo_vigilado(principal)
                    if ahora != antes:
                        cambiados = [r for r in ahora if ahora[r] != antes.get(r)]
                        antes = ahora
                        error = self._error_de_escritura(cambiados)
                        if error:
                            print(f"LAStyle UI: hay un error, no se reinicia todavia -> {error}", flush=True)
                            continue
                        print("LAStyle UI: reiniciando (" + ", ".join(r.name for r in cambiados) + ")", flush=True)
                        if hijo.poll() is None:
                            hijo.terminate()
                            try:
                                hijo.wait(5)
                            except subprocess.TimeoutExpired:
                                hijo.kill()
                        break
                    if not caido and hijo.poll() is not None:
                        if hijo.returncode == 0:
                            return 0  # cerraste la ventana
                        print("LAStyle UI: el programa se cerro con un error. Corrigelo y guarda para "
                              "volver a abrirlo (Ctrl+C para salir).", flush=True)
                        caido = True
        except KeyboardInterrupt:
            if hijo is not None and hijo.poll() is None:
                hijo.terminate()
            return 0
        finally:
            try:
                pos.unlink()
            except OSError:
                pass

    # --- Ventana ---
    def _motor(self):
        if self.engine != "auto" or sys.platform == "win32":
            return None
        try:  # Chromium (igual que WebView2 en Windows) si esta instalado: pip install "lastyle[chromium]"
            import qtpy  # noqa: F401
            from qtpy import QtWebEngineWidgets  # noqa: F401
            return "qt"
        except Exception:  # noqa: BLE001
            return None

    def run(self):
        try:
            import webview
        except ImportError:
            raise SystemExit("Falta el motor de ventanas. Instala con: python -m pip install pywebview")
        principal = self._archivo_principal() if self.live else None
        if principal is not None:
            sys.exit(self._supervisar(principal))
        lugar = {}
        try:
            lugar = json.loads(Path(os.environ["LASTYLE_POS"]).read_text(encoding="utf-8"))
        except (KeyError, OSError, ValueError):
            pass
        carpeta = Path.home() / ".lastyle" / "ventanas"
        carpeta.mkdir(parents=True, exist_ok=True)
        for vieja in carpeta.glob("ventana-*.html"):  # restos de ventanas cerradas a la fuerza
            try:
                if time.time() - vieja.stat().st_mtime > 86400:
                    vieja.unlink()
            except OSError:
                pass
        pagina = carpeta / f"ventana-{os.getpid()}.html"
        pagina.write_text(self.html(), encoding="utf-8")
        self._window = webview.create_window(
            self.title, url=pagina.as_uri(), js_api=_Api(self),
            width=lugar.get("width", self.width), height=lugar.get("height", self.height),
            x=lugar.get("x"), y=lugar.get("y"))
        self._abierta = True
        try:
            if self.live:
                webview.start(self._vigilar_cambios, gui=self._motor())
            else:
                webview.start(gui=self._motor())
        finally:
            self._abierta = False
            self._window = None
            try:
                pagina.unlink()
            except OSError:
                pass
