"""LAHtml: HTML y CSS (LAStyle incluido) para programas en Python (usa el motor web del sistema)."""
import json
import mimetypes
from pathlib import Path

__all__ = ["App"]

# Para que el servidor interno entregue .lahtml como HTML y .lastyle como CSS
mimetypes.add_type("text/html", ".lahtml")
mimetypes.add_type("text/css", ".lastyle")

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
        self._handlers, self._pending, self._values = [], [], {}
        self._styles = []
        self._window, self._ready = None, False

    # --- Contenido -------------------------------------------------------
    def load(self, path):
        """Carga un archivo .lahtml o .html. Las imagenes, CSS y JS con rutas relativas funcionan."""
        p = Path(path).resolve()
        if not p.is_file():
            raise FileNotFoundError(f"No existe el archivo: {p}")
        self._path, self._code = p, ""

    def html(self, code):
        """Usa HTML escrito directamente en el codigo."""
        self._path, self._code = None, str(code)

    # --- CSS (LAStyle incluido) ------------------------------------------
    def style(self, css):
        """Agrega CSS tal cual, sin traducirlo."""
        self._styles.append(str(css))

    def style_file(self, path):
        """Carga un archivo .lastyle o .css."""
        p = Path(path)
        if not p.is_file() and self._path is not None:
            p = self._path.parent / path
        self.style(p.read_text(encoding="utf-8-sig"))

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
                .replace("__STYLES__", json.dumps("\n".join(self._styles)))
                .replace("__SEND__", "window.pywebview.api.event"))

    # --- Ventana ---------------------------------------------------------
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
            content = {"url": str(self._path)}
        else:
            content = {"html": self._code}
        self._window = webview.create_window(
            self.title, js_api=_Api(self), width=self.width, height=self.height, **content)
        self._window.events.loaded += self._loaded
        webview.start(http_server=self._path is not None)
        self._window, self._ready = None, False
