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
PYODIDE_INCLUIDO = RECURSOS / "pyodide"   # Python ya viene dentro de LAMez UI: no hace falta internet
LIBRERIAS_CPP = RECURSOS / "wasm"         # librerias de C++ ya preparadas: la 1.a compilacion es rapida
ZIG_VERSION = "0.17.1"                    # las librerias se prepararon con esta version de Zig
CACHE = Path(os.environ.get("LAMEZ_CACHE", Path.home() / ".lamez"))
# C++20 con excepciones de WebAssembly (try/throw/catch funcionan)
CPP_FLAGS = ["-target", "wasm32-wasi", "-O2", "-std=c++20", "-fwasm-exceptions", "-mexception-handling",
             "-mllvm", "-wasm-use-legacy-eh=true", "-fvisibility=hidden"]
CPP_LIBS = ["libc++.a", "libc++abi.a", "libunwind.a", "libc.a", "libzigc.a", "libcompiler_rt.a"]

try:
    from lastyle import css as _css  # la parte de CSS de LAStyle UI (se actualiza con LAStyle UI)
except ImportError:  # pragma: no cover
    raise SystemExit("LAMez UI necesita LAStyle UI 0.1.4 o mas nueva: python -m pip install lastyle")


class LamezError(Exception):
    """Error pensado para mostrarse tal cual al usuario."""


class Programa:
    def __init__(self, archivo):
        self.archivo = Path(archivo).resolve()
        self.titulo = self.archivo.stem
        self.ancho, self.alto = 900, 700
        self.documento = None      # HTML completo (si el archivo ya lo trae)
        self.html = []             # trozos de HTML para el <body>
        self.css = []              # (css, carpeta) o (None, archivo .lastyle)
        self.cpp = []              # (codigo, linea, archivo)
        self.fuentes = {self.archivo}  # archivos de codigo/HTML: si cambian, se recarga todo
        self.vigilar = set()       # .lastyle e imagenes: si cambian, se actualizan en vivo
        self.enlazados = set()     # .lastyle incluidos con <link>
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
            prog.fuentes.add(origen)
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
            prog.css.append((valor, archivo.parent))
        elif f.attr == "style_file":
            prog.css.append((None, _archivo_relativo(archivo, valor)))
        elif f.attr == "cpp":
            prog.cpp.append((valor, nodo.args[0].lineno, archivo))
        elif f.attr == "load":
            otro = _archivo_relativo(archivo, valor)
            prog.fuentes.add(otro)
            sub = Programa(otro)
            _leer_html(sub, _leer(otro), otro)
            prog.documento = sub.documento
            prog.html += sub.html
            prog.cpp += sub.cpp
            prog.python += sub.python
            prog.fuentes |= sub.fuentes
    prog.python = texto + ("\n" + prog.python if prog.python else "")
    # Otros .py de la misma carpeta, para poder hacer import
    for p in sorted(archivo.parent.glob("*.py")):
        if p != archivo and p.stat().st_size < 512_000:
            prog.extra_py.append([p.name, _leer(p)])
            prog.fuentes.add(p.resolve())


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
            prog.css.append((valor, archivo.parent))
        elif que == "STYLE_FILE":
            prog.css.append((None, _archivo_relativo(archivo, valor)))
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
def _zig(herramienta="c++"):
    try:
        import ziglang  # noqa: F401
    except ImportError:
        raise LamezError("Para usar C++ falta Zig. Instalalo con:\n"
                         f"    python -m pip install ziglang=={ZIG_VERSION}")
    return [sys.executable, "-m", "ziglang", herramienta]


def _revisar_zig():
    try:
        from importlib.metadata import version
        v = version("ziglang")
    except Exception:  # noqa: BLE001
        return
    if v != ZIG_VERSION:
        raise LamezError(f"LAMez UI necesita Zig {ZIG_VERSION} (tienes {v}). Instalalo con:\n"
                         f"    python -m pip install ziglang=={ZIG_VERSION}")


def _objeto(fuente, salida, prog):
    """Compila un archivo .cpp a un objeto de WebAssembly (sin unir todavia)."""
    cmd = _zig() + ["-c"] + CPP_FLAGS + ["-I", str(RECURSOS), "-I", str(prog.archivo.parent),
                                         str(fuente), "-o", str(salida)]
    r = subprocess.run(cmd, cwd=str(prog.archivo.parent))  # los errores salen en la terminal
    if r.returncode != 0 or not salida.is_file():
        raise LamezError("Error al compilar C++ (el detalle esta justo arriba).")


def compilar(prog, avisar=print):
    """Devuelve el WebAssembly del C++ del programa, o None si no tiene C++."""
    if not prog.cpp and not prog.cpp_archivo:
        return None
    _revisar_zig()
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
                  _leer(RECURSOS / "lamez_runtime.cpp"), str(prog.archivo.parent), ZIG_VERSION):
        clave.update(parte.encode("utf-8"))
    nombre = clave.hexdigest()[:24]
    salida = trabajo / (nombre + ".wasm")
    if salida.is_file() and not prog.cpp_archivo:
        return salida.read_bytes()
    if fuente is None:
        fuente = trabajo / (nombre + ".cpp")
        fuente.write_text(contenido, encoding="utf-8")
    avisar("Compilando C++...")
    inicio = time.time()
    # La parte fija de LAMez se compila una sola vez
    fija = trabajo / ("lamez_runtime-" + hashlib.sha256((_leer(RECURSOS / "lamez_runtime.cpp") +
                      _leer(RECURSOS / "lamez.hpp") + " ".join(CPP_FLAGS)).encode()).hexdigest()[:16] + ".o")
    if not fija.is_file():
        _objeto(RECURSOS / "lamez_runtime.cpp", fija, prog)
    objeto = trabajo / (nombre + ".o")
    _objeto(fuente, objeto, prog)
    # Unir con las librerias de C++ ya preparadas (no hace falta construirlas)
    libs = [str(LIBRERIAS_CPP / n) for n in CPP_LIBS]
    cmd = _zig("wasm-ld") + [str(LIBRERIAS_CPP / "crt1-reactor.o"), str(objeto), str(fija)] + libs + \
        ["--export-dynamic", "-s", "--no-entry", "-o", str(salida)]
    r = subprocess.run(cmd, cwd=str(prog.archivo.parent))
    if r.returncode != 0 or not salida.is_file():
        raise LamezError("Error al unir el C++ (el detalle esta justo arriba).")
    avisar(f"C++ listo en {time.time() - inicio:.1f} s")
    return salida.read_bytes()


# ---------------------------------------------------------------- pagina
def _json_script(valor):
    return json.dumps(valor, ensure_ascii=False).replace("</", "<\\/").replace("<!--", "<\\!--")


class Modo:
    """Como se enlazan las imagenes y archivos de tu carpeta.
    Ventana: por un servidor local (enlazar y base). Pagina web: todo dentro (incrustar=True)."""

    def __init__(self, incrustar=False, enlazar=None, base=None):
        self.incrustar, self.enlazar, self.base = incrustar, enlazar, base


def css_del_programa(prog, modo):
    partes = []
    for texto, extra in prog.css:
        if texto is None:  # archivo .lastyle (se vuelve a leer: recarga en vivo)
            try:
                partes.append(_css.css_de_archivo(extra, prog.vigilar, modo.incrustar, modo.enlazar))
            except OSError:
                pass
        else:
            partes.append(_css.procesar_css(texto, extra, prog.vigilar, modo.incrustar, modo.enlazar))
    return _css.para_style("\n".join(partes))


def pagina(prog, wasm=None, pyodide=PYODIDE_CDN, modo=None, paquetes=PYODIDE_CDN):
    modo = modo or Modo()
    carpeta = prog.archivo.parent
    estilo = f"<style id=\"lamez-css\">\n{css_del_programa(prog, modo)}\n</style>\n"
    if prog.documento is not None:
        doc = prog.documento
        if prog.html:
            extra = "\n".join(prog.html)
            doc = re.sub(r"</body\s*>", lambda m: extra + "\n" + m.group(0), doc, count=1, flags=re.I) \
                if re.search(r"</body\s*>", doc, re.I) else doc + extra
        doc = re.sub(r"</head\s*>", lambda m: estilo + m.group(0), doc, count=1, flags=re.I) \
            if re.search(r"</head\s*>", doc, re.I) else estilo + doc
    else:
        cuerpo = "\n".join(prog.html)
        doc = ("<!doctype html>\n<html>\n<head>\n<meta charset=\"utf-8\">\n"
               f"<title>{htmlmod.escape(prog.titulo)}</title>\n{estilo}</head>\n<body>\n{cuerpo}\n</body>\n</html>\n")
    # <link rel="stylesheet" href="x.lastyle"> y las imagenes del HTML (parte de CSS de LAStyle UI)
    doc = _css.incluir_enlaces(doc, carpeta, prog.vigilar, modo.incrustar, modo.enlazar)
    prog.enlazados = _css.enlaces_incluidos(doc)
    prog.vigilar |= _css.archivos_en_html(doc, carpeta)
    if modo.base:
        doc = _css.con_base(doc, carpeta, modo.base(carpeta))
    cfg = {"name": prog.archivo.name, "pyodide": pyodide, "paquetes": paquetes}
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


def construir(archivo, pyodide=PYODIDE_CDN, avisar=print, modo=None):
    prog = leer(archivo)
    wasm = compilar(prog, avisar)
    return prog, pagina(prog, wasm, pyodide, modo)


# ---------------------------------------------------------------- Pyodide guardado en tu computadora
PYODIDE_ARCHIVOS = ["pyodide.js", "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm",
                    "python_stdlib.zip", "pyodide-lock.json"]


def pyodide_local(avisar=print):
    """Descarga Pyodide una sola vez y lo guarda. Devuelve la carpeta, o None si no se pudo."""
    import urllib.request
    if (PYODIDE_INCLUIDO / "pyodide.js").is_file():
        return PYODIDE_INCLUIDO  # viene dentro de LAMez UI
    carpeta = CACHE / "pyodide" / PYODIDE_VERSION
    if all((carpeta / n).is_file() for n in PYODIDE_ARCHIVOS):
        return carpeta
    carpeta.mkdir(parents=True, exist_ok=True)
    avisar("Descargando Python para las ventanas (solo esta vez, unos 13 MB)...")
    try:
        for n in PYODIDE_ARCHIVOS:
            destino = carpeta / n
            if destino.is_file():
                continue
            temporal = destino.with_suffix(destino.suffix + ".parcial")
            with urllib.request.urlopen(PYODIDE_CDN + n, timeout=60) as r, open(temporal, "wb") as f:
                shutil.copyfileobj(r, f)
            temporal.replace(destino)
    except Exception as e:  # noqa: BLE001
        avisar(f"No se pudo descargar Python ({e}). Se intentara cargar desde internet.")
        return None
    avisar("Listo: Python guardado, ya no hace falta internet.")
    return carpeta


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
    marca = copia / ".origen"
    if not (copia / "pyodide.js").is_file() or not marca.is_file() or marca.read_text() != str(origen):
        shutil.copytree(origen, copia, dirs_exist_ok=True)
        marca.write_text(str(origen))
    return "pyodide/"
