"""LAMez UI dentro de la pagina: Python que habla con el HTML, el CSS y C++."""
import js
from pyodide.ffi import create_proxy, to_js

__all__ = ["App", "app", "cpp"]
_keep = []


def _js_value(value):
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return value
    return str(value)


class _Cpp:
    """Funciones de C++ marcadas con LAMEZ_EXPORT: cpp.doble(21)"""

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(name)

        def call(*args):
            return js.lamez.callCpp(name, to_js([_js_value(a) for a in args]))

        call.__name__ = name
        return call

    def __dir__(self):
        return list(js.lamez.cppNames())


cpp = _Cpp()


class App:
    def __init__(self, title=None, width=None, height=None):
        pass

    # Se leen al construir la pagina; aqui no hacen nada
    def html(self, code): pass
    def style(self, css): pass
    def style_file(self, path): pass
    def cpp(self, code): pass
    def load(self, path): pass
    def run(self): pass

    # --- Eventos ---
    def on(self, selector, event, function):
        proxy = create_proxy(lambda *a: function())
        _keep.append(proxy)
        js.lamez.on(selector, event, proxy)

    def on_click(self, selector, function):
        self.on(selector, "click", function)

    def value(self, name):
        v = js.lamez.value(name)
        return v if isinstance(v, (bool, str)) else str(v)

    # --- Cambiar la pagina ---
    def set_text(self, selector, text): js.lamez.setText(selector, str(text))
    def set_html(self, selector, code): js.lamez.setHtml(selector, str(code))
    def set_value(self, selector, value): js.lamez.setValue(selector, _js_value(value))
    def set_attr(self, selector, name, value): js.lamez.setAttr(selector, name, str(value))
    def add_class(self, selector, name): js.lamez.addClass(selector, name)
    def remove_class(self, selector, name): js.lamez.removeClass(selector, name)

    def reload(self):
        """Vuelve a leer tus archivos (CSS, HTML, codigo) y recarga la ventana."""
        js.lamez.reload()

    # --- C++ y juegos ---
    def cpp_call(self, name, *args):
        return getattr(cpp, name)(*args)

    def every_frame(self, function):
        proxy = create_proxy(lambda dt: function(dt))
        _keep.append(proxy)
        js.lamez.everyFrame(proxy)

    def key_down(self, key): return bool(js.lamez.keyDown(key))
    def clear(self, canvas, color=""): js.lamez.clear(canvas, color)
    def rect(self, canvas, x, y, w, h, color="black"): js.lamez.rect(canvas, x, y, w, h, color)
    def circle(self, canvas, x, y, r, color="black"): js.lamez.circle(canvas, x, y, r, color)
    def line(self, canvas, x1, y1, x2, y2, color="black", width=2):
        js.lamez.line(canvas, x1, y1, x2, y2, color, width)
    def text(self, canvas, x, y, text, color="black", size=20):
        js.lamez.text(canvas, x, y, str(text), color, size)


app = App()
