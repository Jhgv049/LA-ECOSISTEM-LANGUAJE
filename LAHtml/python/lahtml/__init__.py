"""LAHtml: HTML y CSS (LAStyle incluido) para programas en Python (usa el motor web del sistema)."""
import json
import os
import sys
import time
from pathlib import Path

__version__ = "0.1.1"
__all__ = ["App"]

try:
    from lastyle import css as _css  # la parte de CSS de LAStyle UI (se actualiza con LAStyle UI)
except ImportError:  # pragma: no cover
    raise SystemExit("LAHtml necesita LAStyle UI 0.1.4 o mas nueva: python -m pip install lastyle")


def _carpeta_base():
    principal = sys.modules.get("__main__")
    archivo = getattr(principal, "__file__", None)
    return Path(archivo).resolve().parent if archivo else Path.cwd()


_SCRIPT = r"""
(function () {
  if (window.__lahtml_ok) return;
  window.__lahtml_ok = true;
  window.__lahtml_all = function (s) {
    return Array.prototype.slice.call(document.querySelectorAll(s));
  };
  function valores() {
    var o = {};
    window.__lahtml_all('input,textarea,select').forEach(function (e) {
      if (e.type === 'radio') {
        if (e.name && (e.checked || !(e.name in o))) o[e.name] = e.checked ? e.value : '';
        if (e.id) o[e.id] = e.checked;
        return;
      }
      var k = e.id || e.name;
      if (!k) return;
      o[k] = e.type === 'checkbox' ? e.checked : e.value;
    });
    return o;
  }
  var css = __STYLES__;
  if (css) {
    var poner = function () {
      var st = document.createElement('style');
      st.setAttribute('data-lahtml', '');
      st.id = 'lahtml-css';
      st.textContent = css;
      (document.head || document.documentElement).appendChild(st);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', poner);
    else poner();
  }
  var h = __HANDLERS__;
  h.forEach(function (x, i) {
    document.addEventListener(x[1], function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest(x[0]) : null;
      if (!t) return;
      if (x[1] === 'submit') ev.preventDefault();
      __SEND__(i, valores());
    }, true);
  });
})();
"""


def _clave(nombre):
    return nombre[1:] if nombre.startswith("#") else nombre


class _Api:
    def __init__(self, app):
        self._app = app

    def event(self, index, values):
        app = self._app
        app._values = dict(values or {})
        handler = app._handlers[int(index)][2]
        handler()


class App:
    def __init__(self, title="LAHtml", width=800, height=600):
        self.title, self.width, self.height = title, width, height
        self._path, self._code = None, ""
        self.base = _carpeta_base()  # donde se buscan las imagenes y archivos de html()
        self.live = True  # recarga en vivo de tus .lastyle e imagenes
        self._estilos = []  # (archivo o None, css, carpeta)
        self._vigilar = set()
        self._enlazados = set()
        self._handlers, self._pending, self._values = [], [], {}
        self._window, self._ready = None, False

    # --- Contenido -------------------------------------------------------
    def load(self, path):
        """Carga un archivo .lahtml o .html. Las imagenes, CSS y JS con rutas relativas funcionan."""
        p = Path(path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"No existe el archivo: {p}")
        self._path, self._code = p, ""

    def html(self, code):
        """Usa HTML escrito directamente en el codigo. Las imagenes y archivos con rutas
        relativas se buscan junto a tu programa (o en app.base)."""
        self._path, self._code = None, str(code)

    # --- CSS (LAStyle incluido) ------------------------------------------
    def style(self, css):
        """Agrega CSS tal cual (con los prefijos -webkit- que hagan falta)."""
        self._estilos.append((None, str(css), self.base))

    def style_file(self, path):
        """Carga un archivo .lastyle o .css. Sus url() se buscan junto a ese archivo.
        Tambien puedes enlazarlo en el HTML: <link rel="stylesheet" href="estilo.lastyle">"""
        p = Path(path)
        if not p.is_file():
            p = (self._path.parent if self._path is not None else self.base) / path
        p = p.resolve()
        _css.leer(p)  # avisa ya si no existe
        self._estilos.append((p, None, p.parent))

    def normalize(self):
        """CSS base opcional para que botones, campos y textos se vean igual en todos los sistemas."""
        self._estilos.insert(0, (None, _css.NORMALIZAR, self.base))

    def _css(self):
        partes = []
        for archivo, texto, carpeta in self._estilos:
            if archivo is not None:
                try:
                    partes.append(_css.css_de_archivo(archivo, self._vigilar))
                except OSError:
                    pass
            else:
                partes.append(_css.procesar_css(texto, carpeta, self._vigilar))
        return "\n".join(partes)

    # --- Eventos ---------------------------------------------------------
    def on(self, selector, event, function):
        """Ejecuta function() cuando ocurre event ('click', 'input', 'change', 'submit'...) en selector."""
        self._handlers.append((selector, event, function))

    def on_click(self, selector, function):
        self.on(selector, "click", function)

    def value(self, name):
        """Valor de un input, textarea o select por su id o name (True/False en casillas)."""
        return self._values.get(_clave(name), "")

    # --- Cambiar la pagina -----------------------------------------------
    def set_text(self, selector, text):
        self._each(selector, f"e.textContent={json.dumps(str(text))}")

    def set_html(self, selector, code):
        self._each(selector, f"e.innerHTML={json.dumps(str(code))}")

    def set_value(self, selector, value):
        self._values[_clave(selector)] = value
        if isinstance(value, bool):
            self._each(selector, f"e.checked={json.dumps(value)}")
        else:
            self._each(selector, f"e.value={json.dumps(str(value))}")

    def set_attr(self, selector, name, value):
        self._each(selector, f"e.setAttribute({json.dumps(name)},{json.dumps(str(value))})")

    def add_class(self, selector, name):
        self._each(selector, f"e.classList.add({json.dumps(name)})")

    def remove_class(self, selector, name):
        self._each(selector, f"e.classList.remove({json.dumps(name)})")

    def _each(self, selector, action):
        self._run_js(f"window.__lahtml_all({json.dumps(selector)}).forEach(function(e){{{action}}})")

    def _run_js(self, js):
        if self._window is not None and self._ready:
            self._window.evaluate_js(js)
        else:
            self._pending.append(js)

    def script(self):
        handlers = json.dumps([[s, e] for s, e, _ in self._handlers])
        return (_SCRIPT.replace("__HANDLERS__", handlers)
                .replace("__STYLES__", '""')  # el CSS ya va dentro de la pagina
                .replace("__SEND__", "window.pywebview.api.event"))

    # --- Ventana ---------------------------------------------------------
    def _cambios(self, cambiados):
        if not (self._window and self._ready):
            return
        js = _css.js_actualizar_enlaces(self._enlazados, self._vigilar)
        js += ("(function(){var s=document.getElementById('lahtml-css');if(s)s.textContent="
               + json.dumps(self._css()) + ";})();")
        js += _css.js_refrescar_archivos(cambiados)
        self._window.evaluate_js(js)
        print("LAHtml: actualizado (" + ", ".join(Path(r).name for r in cambiados) + ")", flush=True)

    def _loaded(self):
        self._window.evaluate_js(self.script())
        pending, self._pending = self._pending, []
        for js in pending:
            self._window.evaluate_js(js)
        self._ready = True

    def run(self):
        try:
            import webview
        except ImportError:
            raise SystemExit("Falta el motor de ventanas. Instala con: python -m pip install pywebview")
        if self._path is not None:
            documento, carpeta = self._path.read_text(encoding="utf-8-sig"), self._path.parent
        else:
            documento, carpeta = self._code, self.base
        temporal = Path.home() / ".lahtml" / "ventanas"
        temporal.mkdir(parents=True, exist_ok=True)
        for vieja in temporal.glob("ventana-*.html"):  # restos de ventanas cerradas a la fuerza
            try:
                if time.time() - vieja.stat().st_mtime > 86400:
                    vieja.unlink()
            except OSError:
                pass
        pagina = temporal / f"ventana-{os.getpid()}.html"
        documento = _css.incluir_enlaces(documento, carpeta, self._vigilar)
        estilo = f'<style id="lahtml-css">\n{_css.para_style(self._css())}\n</style>'
        cierre = documento.lower().find("</head>")
        documento = documento[:cierre] + estilo + documento[cierre:] if cierre >= 0 else estilo + documento
        documento = _css.con_base(documento, carpeta)
        self._enlazados = _css.enlaces_incluidos(documento)
        self._vigilar |= _css.archivos_en_html(documento, carpeta)
        pagina.write_text(documento, encoding="utf-8")
        self._window = webview.create_window(
            self.title, url=pagina.as_uri(), js_api=_Api(self), width=self.width, height=self.height)
        self._window.events.loaded += self._loaded
        vigilante = _css.Vigilante(lambda: self._vigilar, self._cambios) if self.live else None
        try:
            if vigilante:
                webview.start(vigilante.bucle)
            else:
                webview.start()
        finally:
            if vigilante:
                vigilante.detener()
            self._window, self._ready = None, False
            try:
                pagina.unlink()
            except OSError:
                pass
