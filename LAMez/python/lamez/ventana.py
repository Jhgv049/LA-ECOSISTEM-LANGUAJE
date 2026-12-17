"""Abre un programa de LAMez UI en una ventana de escritorio (pywebview)."""
import os
import re
from pathlib import Path

from .build import CACHE, LamezError, construir, preparar_pyodide


class _Api:
    def log(self, text):
        print(text, flush=True)


def abrir(archivo, pyodide=None):
    try:
        import webview
    except ImportError:
        print("Falta el motor de ventanas. Instala con: python -m pip install pywebview")
        return 1
    try:
        carpeta = CACHE / "ventanas"
        carpeta.mkdir(parents=True, exist_ok=True)
        url_py = preparar_pyodide(pyodide, carpeta)
        prog, html = construir(archivo, url_py)
    except LamezError as e:
        print(e)
        return 1
    nombre = re.sub(r"[^\w.-]", "_", Path(archivo).stem) + ".html"
    pagina = carpeta / nombre
    pagina.write_text(html, encoding="utf-8")
    os.environ["LAMEZ_DENTRO"] = "1"
    webview.create_window(prog.titulo, url=str(pagina), js_api=_Api(),
                          width=prog.ancho, height=prog.alto)
    webview.start(http_server=True)
    return 0
