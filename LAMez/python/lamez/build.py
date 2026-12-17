"""LAMez UI: lee un archivo .html, .py o .cpp y construye una pagina con HTML + CSS + Python + C++."""
import ast
import base64
import hashlib
import html as htmlmod
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from pathlib import Path

PYODIDE_VERSION = "314.0.8"
PYODIDE_CDN = f"https://cdn.jsdelivr.net/pyodide/v{PYODIDE_VERSION}/full/"
RECURSOS = Path(__file__).resolve().parent / "recursos"
CACHE = Path(os.environ.get("LAMEZ_CACHE", Path.home() / ".lamez"))
CPP_FLAGS = ["-target", "wasm32-wasi", "-O2", "-std=c++17", "-mexec-model=reactor",
             "-fno-exceptions", "-fvisibility=hidden",
             "-Wl,--export-dynamic", "-s"]


class LamezError(Exception):
    """Error pensado para mostrarse tal cual al usuario."""


class Programa:
    def __init__(self, archivo):
        self.archivo = Path(archivo).resolve()
        self.titulo = self.archivo.stem
        self.ancho, self.alto = 900, 700
        self.documento = None      # HTML completo (si el archivo ya lo trae)
        self.html = []             # trozos de HTML para el <body>
        self.css = []
        self.cpp = []              # (codigo, linea, archivo)
        self.cpp_archivo = None    # el propio .cpp
        self.python = ""
        self.extra_py = []         # otros .py de la carpeta, para poder importarlos


# ---------------------------------------------------------------- utilidades
def _leer(path):
    return Path(path).read_text(encoding="utf-8-sig")


def _linea(texto, pos):
    return texto.count("\n", 0, pos) + 1


def _rellenar(bloques, total_lineas):
    """Junta bloques de Python respetando su numero de linea original."""
    lineas = [""] * total_lineas
    for codigo, inicio in bloques:
        for i, l in enumerate(textwrap.dedent(codigo).split("\n")):
            idx = inicio - 1 + i
            if idx < len(lineas):
                lineas[idx] = l
            else:
                lineas.append(l)
    return "\n".join(lineas).rstrip() + "\n"


def _archivo_relativo(base, nombre):
    p = (base.parent / nombre).resolve()
    if not p.is_file():
        raise LamezError(f"No existe el archivo {nombre} (buscado en {p})")
    return p


_ATTR = re.compile(r'''([\w:-]+)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+))''')


def _atributos(texto):
    return {m.group(1).lower(): next(g for g in m.groups()[2:] if g is not None) for m in _ATTR.finditer(texto)}


def _inline_lastyle(doc, base):
    """<link rel="stylesheet" href="x.lastyle"> -> <style>...</style>"""
    def cambiar(m):
        a = _atributos(m.group(1))
        href = a.get("href", "")
        if href.lower().endswith(".lastyle") and "://" not in href:
            return "<style>\n" + _leer(_archivo_relativo(base, href)) + "\n</style>"
        return m.group(0)
    return re.sub(r"<link\b([^>]*)>", cambiar, doc, flags=re.I)


# ---------------------------------------------------------------- .html
_SCRIPT = re.compile(r"<script\b([^>]*)>(.*?)</script\s*>", re.I | re.S)


def _leer_html(prog, texto, archivo):
    bloques_py = []

    def quitar(m):
        a = _atributos(m.group(1))
        tipo = a.get("type", "").lower()
        if tipo not in ("lamez/python", "lamez/cpp", "lamez/c++"):
            return m.group(0)
        codigo, linea, origen = m.group(2), _linea(texto, m.start(2)), archivo
        if "src" in a:
            origen = _archivo_relativo(archivo, a["src"])
            codigo, linea = _leer(origen), 1
        if tipo == "lamez/python":
            if origen == archivo:
                bloques_py.append((codigo, linea))
            else:
                prog.python += "\n" + _leer(origen)
        else:
            prog.cpp.append((codigo, linea, origen))
        return "\n" * m.group(0).count("\n")  # conserva las lineas del resto

    limpio = _SCRIPT.sub(quitar, texto)
    if bloques_py:
        prog.python = _rellenar(bloques_py, texto.count("\n") + 1) + prog.python
    limpio = _inline_lastyle(limpio, archivo)

    t = re.search(r"<title[^>]*>(.*?)</title>", limpio, re.I | re.S)
    if t:
        prog.titulo = htmlmod.unescape(t.group(1).strip()) or prog.titulo
    m = re.search(r'<meta\b[^>]*name\s*=\s*["\']lamez-window["\'][^>]*>', limpio, re.I)
    if m:
        tam = re.search(r"(\d+)\s*[xX]\s*(\d+)", _atributos(m.group(0)).get("content", ""))
        if tam:
            prog.ancho, prog.alto = int(tam.group(1)), int(tam.group(2))
    if re.search(r"<html\b|<body\b", limpio, re.I):
        prog.documento = limpio
    else:
        prog.html.append(limpio)


# ---------------------------------------------------------------- .py
def _texto_fijo(nodo, archivo, que):
    if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
        return nodo.value
    raise LamezError(f"{archivo.name}, linea {nodo.lineno}: {que} necesita texto escrito "
                     f"directamente entre comillas (no variables ni f-strings).")


def _leer_py(prog, texto):
    archivo = prog.archivo
    try:
        arbol = ast.parse(texto, filename=str(archivo))
    except SyntaxError as e:
        raise LamezError(f"Error de Python en {archivo.name}, linea {e.lineno}: {e.msg}")
    for nodo in ast.walk(arbol):
        if not isinstance(nodo, ast.Call):
            continue
        f = nodo.func
        if isinstance(f, ast.Name) and f.id == "App":
            args = list(nodo.args)
            kw = {k.arg: k.value for k in nodo.keywords}
            for i, nombre in enumerate(("title", "width", "height")):
                v = args[i] if i < len(args) else kw.get(nombre)
                if isinstance(v, ast.Constant) and v.value is not None:
                    if nombre == "title":
                        prog.titulo = str(v.value)
                    elif nombre == "width":
                        prog.ancho = int(v.value)
                    else:
                        prog.alto = int(v.value)
            continue
        if not (isinstance(f, ast.Attribute) and f.attr in ("html", "style", "style_file", "cpp", "load")
                and isinstance(f.value, ast.Name) and f.value.id != "cpp"):
            continue
        if not nodo.args:
            continue
        valor = _texto_fijo(nodo.args[0], archivo, f"app.{f.attr}()")
        if f.attr == "html":
            prog.html.append(valor)
        elif f.attr == "style":
            prog.css.append(valor)
        elif f.attr == "style_file":
            prog.css.append(_leer(_archivo_relativo(archivo, valor)))
        elif f.attr == "cpp":
            prog.cpp.append((valor, nodo.args[0].lineno, archivo))
        elif f.attr == "load":
            otro = _archivo_relativo(archivo, valor)
            sub = Programa(otro)
            _leer_html(sub, _leer(otro), otro)
            prog.documento = sub.documento
            prog.html += sub.html
            prog.cpp += sub.cpp
            prog.python += sub.python
    prog.python = texto + ("\n" + prog.python if prog.python else "")
    # Otros .py de la misma carpeta, para poder hacer import
    for p in sorted(archivo.parent.glob("*.py")):
        if p != archivo and p.stat().st_size < 512_000:
            prog.extra_py.append([p.name, _leer(p)])


# ---------------------------------------------------------------- .cpp
_CPP_TEXTO = r'''(?:R"(?P<d>[^()\\\s]{0,16})\((?P<raw>.*?)\)(?P=d)"|"(?P<str>(?:[^"\\\n]|\\.)*)")'''
_CPP_BLOQUE = re.compile(r"\bLAMEZ_(?P<que>HTML|STYLE_FILE|STYLE|PYTHON)\s*\(\s*" + _CPP_TEXTO + r"\s*\)", re.S)
_CPP_VENTANA = re.compile(r'\bLAMEZ_WINDOW\s*\(\s*"((?:[^"\\]|\\.)*)"\s*,\s*(\d+)\s*,\s*(\d+)\s*\)')


def _cadena_cpp(m):
    if m.group("raw") is not None:
        return m.group("raw")
    try:
        return ast.literal_eval('"' + m.group("str") + '"')
    except Exception:
        return m.group("str")


def _leer_cpp(prog, texto):
    archivo = prog.archivo
    bloques_py = []
    for m in _CPP_BLOQUE.finditer(texto):
        valor, que = _cadena_cpp(m), m.group("que")
        if que == "HTML":
            prog.html.append(valor)
        elif que == "STYLE":
            prog.css.append(valor)
        elif que == "STYLE_FILE":
            prog.css.append(_leer(_archivo_relativo(archivo, valor)))
        else:
            inicio = m.start("raw") if m.group("raw") is not None else m.start("str")
            bloques_py.append((valor, _linea(texto, inicio)))
    v = _CPP_VENTANA.search(texto)
    if v:
        prog.titulo, prog.ancho, prog.alto = v.group(1), int(v.group(2)), int(v.group(3))
    if bloques_py:
        prog.python = _rellenar(bloques_py, texto.count("\n") + 1)
    prog.cpp_archivo = archivo


# ---------------------------------------------------------------- leer
def leer(archivo):
    archivo = Path(archivo)
    if not archivo.is_file():
        raise LamezError(f"No existe el archivo: {archivo}")
    prog = Programa(archivo)
    texto = _leer(archivo)
    ext = archivo.suffix.lower()
    if ext in (".html", ".htm", ".lahtml"):
        _leer_html(prog, texto, prog.archivo)
    elif ext == ".py":
        _leer_py(prog, texto)
    elif ext in (".cpp", ".cc", ".cxx", ".c++"):
        _leer_cpp(prog, texto)
    else:
        raise LamezError("LAMez UI usa archivos .html, .py o .cpp")
    return prog


# ---------------------------------------------------------------- C++ -> WebAssembly
def _zig():
    try:
        import ziglang  # noqa: F401
    except ImportError:
        raise LamezError("Para usar C++ falta Zig. Instalalo con:\n    python -m pip install ziglang")
    return [sys.executable, "-m", "ziglang", "c++"]


def compilar(prog, avisar=print):
    """Devuelve el WebAssembly del C++ del programa, o None si no tiene C++."""
    if not prog.cpp and not prog.cpp_archivo:
        return None
    trabajo = CACHE / "cpp"
    trabajo.mkdir(parents=True, exist_ok=True)
    if prog.cpp_archivo:
        fuente = prog.cpp_archivo
        contenido = _leer(fuente)
    else:
        partes = ['#include "lamez.hpp"']
        for codigo, linea, origen in prog.cpp:
            ruta = str(origen).replace("\\", "/").replace('"', '\\"')
            partes.append(f'#line {linea} "{ruta}"\n{codigo}')
        contenido = "\n".join(partes) + "\n"
        fuente = None
    clave = hashlib.sha256()
    for parte in (contenido, " ".join(CPP_FLAGS), _leer(RECURSOS / "lamez.hpp"),
                  _leer(RECURSOS / "lamez_runtime.cpp"), str(prog.archivo.parent)):
        clave.update(parte.encode("utf-8"))
    salida = trabajo / (clave.hexdigest()[:24] + ".wasm")
    if salida.is_file() and not prog.cpp_archivo:
        return salida.read_bytes()
    if fuente is None:
        fuente = trabajo / (clave.hexdigest()[:24] + ".cpp")
        fuente.write_text(contenido, encoding="utf-8")
    primera = not (CACHE / "cpp" / ".preparado").is_file()
    if primera:
        avisar("Compilando C++ por primera vez: se preparan las librerias de C++.\n"
               "Puede tardar varios minutos (mas si el antivirus revisa los archivos).\n"
               "Veras el progreso abajo; no cierres la ventana. Las siguientes veces sera rapido.")
    else:
        avisar("Compilando C++...")
    cmd = _zig() + CPP_FLAGS + ["-I", str(RECURSOS), "-I", str(prog.archivo.parent),
                                str(fuente), str(RECURSOS / "lamez_runtime.cpp"), "-o", str(salida)]
    inicio = time.time()
    r = subprocess.run(cmd, cwd=str(prog.archivo.parent))  # el progreso y los errores salen en la terminal
    if r.returncode != 0 or not salida.is_file():
        raise LamezError("Error al compilar C++ (el detalle esta justo arriba).")
    (CACHE / "cpp" / ".preparado").write_text("ok", encoding="utf-8")
    if primera:
        avisar(f"C++ listo en {time.time() - inicio:.0f} segundos.")
    return salida.read_bytes()


# ---------------------------------------------------------------- pagina
def _json_script(valor):
    return json.dumps(valor, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


def pagina(prog, wasm=None, pyodide=PYODIDE_CDN):
    css = "\n".join(prog.css)
    estilo = f"<style>\n{css}\n</style>\n" if css.strip() else ""
    if prog.documento is not None:
        doc = prog.documento
        if prog.html:
            extra = "\n".join(prog.html)
            doc = re.sub(r"</body\s*>", lambda m: extra + "\n" + m.group(0), doc, count=1, flags=re.I) \
                if re.search(r"</body\s*>", doc, re.I) else doc + extra
        if estilo:
            doc = re.sub(r"</head\s*>", lambda m: estilo + m.group(0), doc, count=1, flags=re.I) \
                if re.search(r"</head\s*>", doc, re.I) else estilo + doc
    else:
        cuerpo = "\n".join(prog.html)
        doc = ("<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
               f"<title>{htmlmod.escape(prog.titulo)}</title>\n{estilo}</head>\n<body>\n{cuerpo}\n</body>\n</html>\n")
    cfg = {"name": prog.archivo.name, "pyodide": pyodide}
    if wasm:
        cfg["wasm"] = base64.b64encode(wasm).decode("ascii")
    if prog.python.strip():
        cfg["python"] = prog.python
        cfg["module"] = _leer(RECURSOS / "web.py")
        cfg["files"] = prog.extra_py
    motor = ("<script>\n" + _leer(RECURSOS / "runtime.js") + "\n</script>\n"
             "<script>lamez.start(" + _json_script(cfg) + ");</script>\n")
    if wasm:  # avisos de licencia de las partes de C++ que van dentro de la pagina
        avisos = "<!--\n" + _leer(RECURSOS / "avisos-cpp.txt").replace("--", "- -") + "\n-->\n"
        m = re.match(r"\s*<!doctype[^>]*>\s*", doc, re.I)
        doc = doc[:m.end()] + avisos + doc[m.end():] if m else avisos + doc
    if re.search(r"</body\s*>", doc, re.I):
        return re.sub(r"</body\s*>", lambda m: motor + m.group(0), doc, count=1, flags=re.I)
    return doc + motor


def construir(archivo, pyodide=PYODIDE_CDN, avisar=print):
    prog = leer(archivo)
    wasm = compilar(prog, avisar)
    return prog, pagina(prog, wasm, pyodide)


# ---------------------------------------------------------------- Pyodide local (sin internet)
def preparar_pyodide(opcion, destino):
    """opcion: None (internet), una URL, o una carpeta con pyodide.js. Devuelve la URL a usar."""
    if not opcion:
        return PYODIDE_CDN
    if "://" in opcion:
        return opcion
    origen = Path(opcion).resolve()
    if not (origen / "pyodide.js").is_file():
        raise LamezError(f"La carpeta {origen} no tiene pyodide.js")
    copia = Path(destino) / "pyodide"
    if not (copia / "pyodide.js").is_file():
        shutil.copytree(origen, copia, dirs_exist_ok=True)
    return "pyodide/"
