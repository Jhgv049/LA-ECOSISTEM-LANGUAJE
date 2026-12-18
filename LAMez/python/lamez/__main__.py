"""Comando de LAMez UI: python -m lamez run|web|nuevo archivo"""
import argparse
import sys
from pathlib import Path

import shutil

from .build import PYODIDE_CDN, PYODIDE_INCLUIDO, LamezError, Modo, construir, preparar_pyodide

PLANTILLAS = {
    ".html": '''<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <title>Mi programa LAMez</title>
  <meta name="lamez-window" content="500x400">
  <style>
    body { font-family: system-ui, sans-serif; text-align: center; padding-top: 40px; }
    button { padding: 10px 22px; border: 0; border-radius: 10px; background: tomato; color: white; }
  </style>
</head>
<body>
  <h1>Hola desde LAMez UI</h1>
  <button id="boton">Doblar</button>
  <p id="resultado">21</p>

  <script type="lamez/cpp">
    LAMEZ_EXPORT int doble(int x) { return x * 2; }
  </script>

  <script type="lamez/python">
    numero = 21

    def doblar():
        global numero
        numero = cpp.doble(numero)
        app.set_text("#resultado", numero)

    app.on_click("#boton", doblar)
  </script>
</body>
</html>
''',
    ".py": '''from lamez import App, cpp

app = App("Mi programa LAMez", 500, 400)

# language=CSS
app.style("""
body { font-family: system-ui, sans-serif; text-align: center; padding-top: 40px; }
button { padding: 10px 22px; border: 0; border-radius: 10px; background: tomato; color: white; }
""")

# language=HTML
app.html("""
<h1>Hola desde LAMez UI</h1>
<button id="boton">Doblar</button>
<p id="resultado">21</p>
""")

# language=C++
app.cpp("""
LAMEZ_EXPORT int doble(int x) { return x * 2; }
""")

numero = 21


def doblar():
    global numero
    numero = cpp.doble(numero)
    app.set_text("#resultado", numero)


app.on_click("#boton", doblar)
app.run()
''',
    ".cpp": '''#include "lamez.hpp"

LAMEZ_WINDOW("Mi programa LAMez", 500, 400);

// language=CSS
LAMEZ_STYLE(R"(
body { font-family: system-ui, sans-serif; text-align: center; padding-top: 40px; }
button { padding: 10px 22px; border: 0; border-radius: 10px; background: tomato; color: white; }
)");

// language=HTML
LAMEZ_HTML(R"(
<h1>Hola desde LAMez UI</h1>
<button id="boton">Doblar</button>
<p id="resultado">21</p>
)");

LAMEZ_EXPORT int doble(int x) { return x * 2; }

// language=Python
LAMEZ_PYTHON(R"(
numero = 21

def doblar():
    global numero
    numero = cpp.doble(numero)
    app.set_text("#resultado", numero)

app.on_click("#boton", doblar)
)");
''',
}


def main(argv=None):
    p = argparse.ArgumentParser(prog="lamez", description="LAMez UI: HTML + CSS + Python + C++ juntos.")
    sub = p.add_subparsers(dest="orden", required=True)
    r = sub.add_parser("run", help="abre el programa en una ventana")
    r.add_argument("archivo")
    r.add_argument("--pyodide", help="otra carpeta o URL de Pyodide (normalmente no hace falta)")
    r.add_argument("--sin-vivo", action="store_true", help="no actualizar solo al guardar tus archivos")
    w = sub.add_parser("web", help="crea una pagina .html para el navegador")
    w.add_argument("archivo")
    w.add_argument("-o", "--salida", help="archivo de salida (por defecto: nombre-web.html)")
    w.add_argument("--pyodide", help="carpeta o URL de Pyodide")
    w.add_argument("--sin-internet", action="store_true",
                   help="crea una carpeta con la pagina y Python incluido (para subir a un servidor o GitHub Pages)")
    s_ = sub.add_parser("servir", help="abre en el navegador una carpeta creada con web --sin-internet")
    s_.add_argument("carpeta")
    n = sub.add_parser("nuevo", help="crea un archivo de ejemplo (.html, .py o .cpp)")
    n.add_argument("archivo")
    a = p.parse_args(argv)

    try:
        if a.orden == "run":
            from .ventana import abrir
            return abrir(a.archivo, a.pyodide, live=not a.sin_vivo)
        if a.orden == "web":
            origen = Path(a.archivo)
            if a.sin_internet:
                carpeta = Path(a.salida) if a.salida else origen.with_name(origen.stem + "-web")
                carpeta.mkdir(parents=True, exist_ok=True)
                shutil.copytree(Path(a.pyodide) if a.pyodide else PYODIDE_INCLUIDO, carpeta / "pyodide",
                                dirs_exist_ok=True)
                _, html = construir(origen, "pyodide/", modo=Modo(incrustar=True))
                (carpeta / "index.html").write_text(html, encoding="utf-8")
                print(f"Carpeta creada: {carpeta}  (index.html + Python incluido)")
                print("Subela entera a un servidor o a GitHub Pages, o pruebala con:")
                print(f"    python -m lamez servir {carpeta}")
                return 0
            salida = Path(a.salida) if a.salida else origen.with_name(origen.stem + "-web.html")
            url = preparar_pyodide(a.pyodide, salida.resolve().parent) if a.pyodide else PYODIDE_CDN
            _, html = construir(origen, url, modo=Modo(incrustar=True))
            salida.write_text(html, encoding="utf-8")
            print(f"Pagina creada: {salida}")
            print("Abrela con doble clic, o subela a internet (por ejemplo, GitHub Pages).")
            print("Si usa Python, al abrirla lo descarga de internet. Sin internet: usa --sin-internet.")
            return 0
        if a.orden == "servir":
            import functools
            import http.server
            import mimetypes
            import webbrowser
            mimetypes.add_type("application/wasm", ".wasm")
            mimetypes.add_type("text/javascript", ".mjs")
            manejador = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(Path(a.carpeta)))
            srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), manejador)
            url = f"http://127.0.0.1:{srv.server_address[1]}/"
            print(f"Sirviendo {a.carpeta} en {url}  (Ctrl+C para terminar)")
            webbrowser.open(url)
            try:
                srv.serve_forever()
            except KeyboardInterrupt:
                pass
            return 0
        if a.orden == "nuevo":
            destino = Path(a.archivo)
            plantilla = PLANTILLAS.get(destino.suffix.lower())
            if plantilla is None:
                raise LamezError("Usa un nombre terminado en .html, .py o .cpp")
            if destino.exists():
                raise LamezError(f"{destino} ya existe; elige otro nombre.")
            destino.write_text(plantilla, encoding="utf-8")
            if destino.suffix.lower() == ".cpp":
                from .build import RECURSOS
                (destino.parent / "lamez.hpp").write_text((RECURSOS / "lamez.hpp").read_text(encoding="utf-8"),
                                                          encoding="utf-8")
            print(f"Creado: {destino}\nPruebalo con: python -m lamez run {destino}")
            return 0
    except LamezError as e:
        print(e)
        return 1


if __name__ == "__main__":
    sys.exit(main())
