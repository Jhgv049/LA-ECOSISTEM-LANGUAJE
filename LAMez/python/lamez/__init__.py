"""LAMez UI: HTML + CSS + Python + C++ en el mismo archivo (.html, .py o .cpp).

Uso:
    python -m lamez run archivo     abre el programa en una ventana
    python -m lamez web archivo     crea una pagina para el navegador
    python tu_programa.py           (si usa "from lamez import App") lo abre igual
"""
import os
import sys

__version__ = "0.1.0"
__all__ = ["App", "app", "cpp"]


class _CppNativo:
    def __getattr__(self, name):
        raise RuntimeError("cpp.* solo funciona dentro de la ventana de LAMez UI.")


cpp = _CppNativo()


def _abrir_principal():
    principal = sys.modules.get("__main__")
    archivo = getattr(principal, "__file__", None)
    if not archivo or not archivo.lower().endswith(".py") or os.environ.get("LAMEZ_DENTRO") == "1":
        return False
    from .ventana import abrir
    sys.exit(abrir(archivo))


class App:
    """Al ejecutar tu .py con Python normal, LAMez UI lo construye y lo abre en una ventana."""

    def __init__(self, title=None, width=None, height=None):
        _abrir_principal()

    def __getattr__(self, name):
        def nada(*args, **kwargs):
            return None
        return nada


app = App.__new__(App)
