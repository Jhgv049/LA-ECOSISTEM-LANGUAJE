"""LAStyle UI: CSS real para interfaces escritas en Python (usa el motor web del sistema)."""
import base64
import html as _html
import json
import mimetypes
import re
import sys
from pathlib import Path

__version__ = "0.1.1"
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


def _data_uri(valor, base):
    """Convierte una ruta local (relativa o absoluta) en datos dentro de la pagina."""
    v = valor.strip()
    if not v or v.startswith(("#", "data:", "//")) or re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:(?![\\/])", v):
        return valor  # ya es una URL (https:, data:, mailto:...) o un ancla
    ruta = Path(v.split("?")[0].split("#")[0])
    if not ruta.is_absolute():
        ruta = Path(base) / ruta
    if not ruta.is_file():
        return valor
    tipo = _TIPOS.get(ruta.suffix.lower()) or mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
    return f"data:{tipo};base64," + base64.b64encode(ruta.read_bytes()).decode("ascii")


def _css_con_imagenes(css, base):
    return _URL_CSS.sub(lambda m: f'url("{_data_uri(m.group(2), base)}")', css)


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
        return _data_uri(value, self.app.base) if name.lower() in _RUTA_ATTRS else value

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
    def __init__(self, title="LAStyle UI", width=800, height=600):
        self.title, self.width, self.height = title, width, height
        self._elements, self._styles, self._window = [], [], None
        self._values = {}
        self.base = _carpeta_base()  # carpeta desde la que se buscan imagenes y archivos
        self.body = Element(self, "body")

    def style(self, css):
        """Agrega CSS tal cual. Las url() con rutas de tu carpeta se cargan solas."""
        css = _css_con_imagenes(str(css), self.base)
        self._styles.append(css)
        if self._window:
            self._js(f"(function(){{var s=document.createElement('style');s.textContent={json.dumps(css)};"
                     f"document.head.appendChild(s)}})()")

    def style_file(self, path):
        """Carga un archivo .lastyle o .css. Sus url() se buscan junto a ese archivo."""
        p = Path(path)
        if not p.is_absolute() and not p.is_file():
            p = self.base / p
        texto = p.read_text(encoding="utf-8-sig")
        self._styles.append(_css_con_imagenes(texto, p.resolve().parent))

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
        css = re.sub(r"(?i)</(style)", r"<\\/\1", "\n".join(self._styles))
        script = _SCRIPT.replace("__SEND__", "window.pywebview.api.event")
        return (f'<!doctype html><html><head><meta charset="utf-8">'
                f"<title>{_html.escape(self.title)}</title><style>{css}</style>"
                f"<script>{script}</script></head>"
                f"{self.body.html()}</html>")

    def run(self):
        try:
            import webview
        except ImportError:
            raise SystemExit("Falta el motor de ventanas. Instala con: python -m pip install pywebview")
        self._window = webview.create_window(
            self.title, html=self.html(), js_api=_Api(self),
            width=self.width, height=self.height)
        webview.start()
        self._window = None
