"""Abre un programa de LAMez UI en una ventana de escritorio (pywebview).

Un pequeno servidor local (solo para tu computadora) entrega la pagina, Python (Pyodide, incluido
en LAMez UI) y los archivos de tu carpeta, sin limite de tamano. La recarga en vivo aplica solos
los cambios de tus .lastyle e imagenes, y recarga la ventana si cambias el codigo o el HTML.
"""
import base64
import json
import mimetypes
import os
import re
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from .build import CACHE, PYODIDE_CDN, LamezError, Modo, construir, css_del_programa, pyodide_local

try:
    from lastyle import css as _css
except ImportError:  # pragma: no cover
    raise SystemExit("LAMez UI necesita LAStyle UI 0.1.4 o mas nueva: python -m pip install lastyle")

mimetypes.add_type("application/wasm", ".wasm")
mimetypes.add_type("text/javascript", ".mjs")
mimetypes.add_type("text/css", ".lastyle")


def _codigo(ruta):
    return base64.urlsafe_b64encode(str(ruta).encode("utf-8")).decode("ascii").rstrip("=")


def _ruta(codigo):
    return Path(base64.urlsafe_b64decode(codigo + "=" * (-len(codigo) % 4)).decode("utf-8"))


class _Servidor:
    """Servidor local: /pagina.html, /pyodide/..., /archivo/<codigo> y /carpeta/<codigo>/..."""

    def __init__(self, pagina, pyodide):
        self.pagina, self.pyodide = Path(pagina), (Path(pyodide).resolve() if pyodide else None)
        self.carpetas = set()  # carpetas de tus programas: se pueden leer sus archivos
        servidor = self

        class Manejador(BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def do_GET(self):
                servidor.responder(self)

            def do_HEAD(self):
                servidor.responder(self, solo_cabecera=True)

        self.http = ThreadingHTTPServer(("127.0.0.1", 0), Manejador)
        self.http.daemon_threads = True
        self.puerto = self.http.server_address[1]
        threading.Thread(target=self.http.serve_forever, daemon=True).start()

    def url(self, camino=""):
        return f"http://127.0.0.1:{self.puerto}/{camino}"

    def enlazar(self, ruta):
        ruta = Path(ruta).resolve()
        self.carpetas.add(ruta.parent)
        return self.url("archivo/" + _codigo(ruta)) + f"?v={ruta.stat().st_mtime_ns}"

    def base(self, carpeta):
        carpeta = Path(carpeta).resolve()
        self.carpetas.add(carpeta)
        return self.url("carpeta/" + _codigo(carpeta) + "/")

    def _permitido(self, ruta):
        ruta = ruta.resolve()
        return ruta.is_file() and any(c == ruta.parent or c in ruta.parents for c in self.carpetas)

    def archivo_pedido(self, camino):
        partes = camino.split("/", 2)
        if camino == "pagina.html":
            return self.pagina
        try:
            if partes[0] == "pyodide" and self.pyodide and len(partes) >= 2:
                ruta = (self.pyodide / "/".join(partes[1:])).resolve()
                return ruta if self.pyodide in ruta.parents and ruta.is_file() else None
            if partes[0] == "archivo" and len(partes) >= 2:
                ruta = _ruta(partes[1])
                return ruta if self._permitido(ruta) else None
            if partes[0] == "carpeta" and len(partes) == 3:
                carpeta = _ruta(partes[1]).resolve()
                ruta = (carpeta / partes[2]).resolve()
                return ruta if carpeta in self.carpetas and carpeta in ruta.parents and ruta.is_file() else None
        except (ValueError, UnicodeDecodeError, OSError):
            return None
        return None

    def responder(self, h, solo_cabecera=False):
        camino = unquote(h.path.split("?")[0].lstrip("/"))
        ruta = self.archivo_pedido(camino)
        if ruta is None:
            h.send_error(404)
            return
        tamano = ruta.stat().st_size
        inicio, fin = 0, tamano - 1
        rango = re.match(r"bytes=(\d*)-(\d*)", h.headers.get("Range", ""))
        if rango and tamano:  # para poder adelantar y retroceder videos y audios
            if rango.group(1):
                inicio = int(rango.group(1))
                if rango.group(2):
                    fin = min(int(rango.group(2)), tamano - 1)
            elif rango.group(2):
                inicio = max(0, tamano - int(rango.group(2)))
            h.send_response(206)
            h.send_header("Content-Range", f"bytes {inicio}-{fin}/{tamano}")
        else:
            h.send_response(200)
        tipo = mimetypes.guess_type(ruta.name)[0] or "application/octet-stream"
        h.send_header("Content-Type", tipo)
        h.send_header("Content-Length", str(max(0, fin - inicio + 1)))
        h.send_header("Accept-Ranges", "bytes")
        h.send_header("Cache-Control", "no-cache" if ruta == self.pagina else "max-age=3600")
        h.end_headers()
        if solo_cabecera:
            return
        try:
            with open(ruta, "rb") as f:
                f.seek(inicio)
                falta = fin - inicio + 1
                while falta > 0:
                    trozo = f.read(min(1 << 20, falta))
                    if not trozo:
                        break
                    h.wfile.write(trozo)
                    falta -= len(trozo)
        except (ConnectionError, OSError):
            pass

    def cerrar(self):
        self.http.shutdown()


class _Ventana:
    def __init__(self, archivo, servidor, url_python, pagina):
        self.archivo, self.servidor, self.url_python, self.pagina = archivo, servidor, url_python, pagina
        self.modo = Modo(enlazar=servidor.enlazar, base=servidor.base)
        self.prog = None
        self.window = None
        self.fechas_fuentes = {}

    def construir(self):
        prog, html = construir(self.archivo, self.url_python, modo=self.modo)
        Path(self.pagina).write_text(html, encoding="utf-8")
        self.prog = prog
        self.fechas_fuentes = self._fechas(prog.fuentes)
        return prog

    @staticmethod
    def _fechas(rutas):
        fechas = {}
        for r in rutas:
            try:
                fechas[r] = Path(r).stat().st_mtime_ns
            except OSError:
                fechas[r] = None
        return fechas

    def vigilados(self):
        if self.prog is None:
            return set()
        return set(self.prog.vigilar) | set(self.prog.fuentes)

    def al_cambiar(self, cambiados):
        if self.window is None or self.prog is None:
            return
        codigo = [r for r in cambiados if r in self.prog.fuentes]
        if codigo:  # cambiaste el codigo o el HTML: se reconstruye y se recarga la ventana
            nombres = ", ".join(Path(r).name for r in codigo)
            try:
                self.construir()
            except LamezError as e:
                print(f"LAMez: no se recarga todavia ({nombres}) -> {e}", flush=True)
                return
            print(f"LAMez: recargando ({nombres})", flush=True)
            self.window.evaluate_js("location.reload()")
            return
        # Solo .lastyle o imagenes: se aplican sin recargar (no se pierde nada)
        js = _css.js_actualizar_enlaces(self.prog.enlazados, self.prog.vigilar, self.modo.enlazar)
        js += ("(function(){var s=document.getElementById('lamez-css');if(s)s.textContent="
               + json.dumps(css_del_programa(self.prog, self.modo)) + ";})();")
        js += _css.js_refrescar_archivos(cambiados, self.modo.enlazar)
        self.window.evaluate_js(js)
        print("LAMez: actualizado (" + ", ".join(Path(r).name for r in cambiados) + ")", flush=True)


class _Api:
    def __init__(self, ventana):
        self._ventana = ventana

    def log(self, text):
        print(text, flush=True)

    def recargar(self):
        """Boton Actualizar: vuelve a leer tus archivos. Si solo cambio el CSS, lo aplica sin recargar."""
        v = self._ventana
        antes = v.fechas_fuentes
        try:
            prog = v.construir()
        except LamezError as e:
            return {"error": str(e)}
        except Exception as e:  # noqa: BLE001
            return {"error": f"{type(e).__name__}: {e}"}
        if v._fechas(prog.fuentes) == antes:
            return {"css": css_del_programa(prog, v.modo),
                    "js": _css.js_actualizar_enlaces(prog.enlazados, prog.vigilar, v.modo.enlazar)}
        return {"recargar": True}


def abrir(archivo, pyodide=None, live=True):
    try:
        import webview
    except ImportError:
        print("Falta el motor de ventanas. Instala con: python -m pip install pywebview")
        return 1
    carpeta = CACHE / "ventanas"
    carpeta.mkdir(parents=True, exist_ok=True)
    for vieja in carpeta.glob("ventana-*.html"):  # restos de ventanas cerradas a la fuerza
        try:
            if time.time() - vieja.stat().st_mtime > 86400:
                vieja.unlink()
        except OSError:
            pass
    pagina = carpeta / f"ventana-{os.getpid()}.html"
    if pyodide and "://" in str(pyodide):
        local, url_python = None, pyodide
    else:
        local = Path(pyodide) if pyodide else pyodide_local()
        url_python = None if local else PYODIDE_CDN
    servidor = _Servidor(pagina, local)
    url_python = url_python or servidor.url("pyodide/")
    ventana = _Ventana(archivo, servidor, url_python, pagina)
    try:
        prog = ventana.construir()
    except LamezError as e:
        print(e)
        servidor.cerrar()
        return 1
    os.environ["LAMEZ_DENTRO"] = "1"
    ventana.window = webview.create_window(prog.titulo, url=servidor.url("pagina.html"), js_api=_Api(ventana),
                                           width=prog.ancho, height=prog.alto)
    vigilante = _css.Vigilante(ventana.vigilados, ventana.al_cambiar) if live else None
    try:
        if vigilante:
            webview.start(vigilante.bucle)
        else:
            webview.start()
    finally:
        if vigilante:
            vigilante.detener()
        servidor.cerrar()
        try:
            pagina.unlink()
        except OSError:
            pass
    return 0
