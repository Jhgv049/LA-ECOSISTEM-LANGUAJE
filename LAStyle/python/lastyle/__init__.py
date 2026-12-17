"""LAStyle UI: CSS real para interfaces escritas en Python (usa el motor web del sistema)."""
import html as _html
import json
import re
from pathlib import Path

__all__ = ["App", "Element"]
_VOID = {"input", "img", "br", "hr"}
_NAME = re.compile(r"^[A-Za-z_][A-Za-z0-9_:-]*$")


class Element:
    def __init__(self, app, tag, text="", class_="", id="", on_click=None, attrs=None):
        attrs = dict(attrs or {})
        for name in [tag, *attrs]:
            if not _NAME.match(name):
                raise ValueError(f"nombre no valido: {name!r}")
        if class_:
            attrs["class"] = class_
        if id:
            attrs["id"] = id
        self.app, self.tag, self.attrs, self._text = app, tag, attrs, str(text)
        self.on_click, self.children = on_click, []
        self.uid = len(app._elements)
        app._elements.append(self)

    def add(self, tag, text="", **kw):
        child = Element(self.app, tag, text, **kw)
        self.children.append(child)
        return child

    @property
    def text(self):
        return self._text

    @text.setter
    def text(self, value):
        """Cambia el texto, tambien con la ventana abierta (reemplaza a los hijos)."""
        self._text, self.children = str(value), []
        if self.app._window:
            self.app._window.evaluate_js(
                f"document.querySelector('[data-las=\"{self.uid}\"]')"
                f".textContent={json.dumps(self._text)}")

    def html(self):
        attrs = "".join(f' {k}="{_html.escape(str(v))}"' for k, v in self.attrs.items())
        attrs += f' data-las="{self.uid}"'
        if self.on_click:
            attrs += f' onclick="pywebview.api.click({self.uid})"'
        if self.tag in _VOID:
            return f"<{self.tag}{attrs}>"
        inner = _html.escape(self._text) + "".join(c.html() for c in self.children)
        return f"<{self.tag}{attrs}>{inner}</{self.tag}>"


class _Api:
    def __init__(self, app):
        self._app = app

    def click(self, uid):
        element = self._app._elements[int(uid)]
        if element.on_click:
            element.on_click()


class App:
    def __init__(self, title="LAStyle UI", width=800, height=600):
        self.title, self.width, self.height = title, width, height
        self._elements, self._styles, self._window = [], [], None
        self.body = Element(self, "body")

    def style(self, css):
        """Agrega CSS tal cual, sin traducirlo."""
        self._styles.append(css)

    def style_file(self, path):
        self.style(Path(path).read_text(encoding="utf-8-sig"))

    def add(self, tag, text="", **kw):
        return self.body.add(tag, text, **kw)

    def html(self):
        css = re.sub(r"(?i)</(style)", r"<\\/\1", "\n".join(self._styles))
        return (f'<!doctype html><html><head><meta charset="utf-8">'
                f"<title>{_html.escape(self.title)}</title><style>{css}</style></head>"
                f"{self.body.html()}</html>")

    def run(self):
        try:
            import webview
        except ImportError:
            raise SystemExit("Falta el motor de ventanas. Instala con: pip install pywebview")
        self._window = webview.create_window(
            self.title, html=self.html(), js_api=_Api(self),
            width=self.width, height=self.height)
        webview.start()
        self._window = None
