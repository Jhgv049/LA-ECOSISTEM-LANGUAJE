"""LAStyle UI: recarga en vivo para programas en C++.

    python -m lastyle dev --compilar "COMANDO" --ejecutar "PROGRAMA" [--en CARPETA] [--vigilar CARPETAS...]

Vigila tus .cpp y .hpp. Cada vez que guardas, compila; si compila bien, cierra el programa
anterior y abre el nuevo. Si hay un error, lo muestra y deja abierto el programa que funcionaba.
"""
import argparse
import os
import shlex
import subprocess
import sys
import time
from pathlib import Path

EXTENSIONES = {".cpp", ".cc", ".cxx", ".c++", ".hpp", ".hh", ".h", ".hxx"}
IGNORAR = {"build", "_deps", ".git", "node_modules", "__pycache__", "CMakeFiles"}


def _fechas(carpetas):
    fechas = {}
    for carpeta in carpetas:
        for raiz, dirs, archivos in os.walk(carpeta):
            dirs[:] = [d for d in dirs if d not in IGNORAR and not d.startswith("cmake-build")]
            for nombre in archivos:
                ruta = Path(raiz) / nombre
                if ruta.suffix.lower() in EXTENSIONES:
                    try:
                        fechas[ruta] = ruta.stat().st_mtime_ns
                    except OSError:
                        pass
    return fechas


def _compilar(comando, carpeta):
    print(f"LAStyle UI: compilando -> {comando}", flush=True)
    inicio = time.time()
    r = subprocess.run(comando, shell=True, cwd=carpeta)
    if r.returncode == 0:
        print(f"LAStyle UI: compilado en {time.time() - inicio:.1f} s", flush=True)
        return True
    print("LAStyle UI: error al compilar (el detalle esta arriba). Corrigelo y guarda.", flush=True)
    return False


def _abrir(programa, carpeta):
    partes = shlex.split(programa, posix=os.name != "nt")
    if os.name == "nt":
        partes = [p.strip('"') for p in partes]
    ruta = Path(partes[0])
    if not ruta.is_absolute():
        ruta = (Path(carpeta) / ruta).resolve()
    partes[0] = str(ruta)
    print(f"LAStyle UI: abriendo {ruta.name}", flush=True)
    return subprocess.Popen(partes, cwd=carpeta)


def _cerrar(proceso):
    if proceso is not None and proceso.poll() is None:
        proceso.terminate()
        try:
            proceso.wait(5)
        except subprocess.TimeoutExpired:
            proceso.kill()


def dev(compilar, ejecutar, en, vigilar):
    carpeta = str(Path(en).resolve())
    vigiladas = [str(Path(v).resolve()) for v in (vigilar or ["."])]
    print("LAStyle UI: recarga en vivo para C++. Guarda tus .cpp/.hpp y el programa se recompila y "
          "reinicia solo (Ctrl+C para salir).", flush=True)
    proceso = _abrir(ejecutar, carpeta) if _compilar(compilar, carpeta) else None
    antes = _fechas(vigiladas)
    caido = False
    try:
        while True:
            time.sleep(0.5)
            ahora = _fechas(vigiladas)
            if ahora != antes:
                cambiados = [r.name for r in ahora if ahora[r] != antes.get(r)]
                antes = ahora
                print("LAStyle UI: cambio en " + ", ".join(cambiados or ["archivos"]), flush=True)
                if _compilar(compilar, carpeta):
                    _cerrar(proceso)
                    proceso = _abrir(ejecutar, carpeta)
                    caido = False
                continue
            if proceso is not None and not caido and proceso.poll() is not None:
                if proceso.returncode == 0:
                    print("LAStyle UI: cerraste el programa. Fin.", flush=True)
                    return 0
                print("LAStyle UI: el programa se cerro con un error. Corrigelo y guarda.", flush=True)
                caido = True
    except KeyboardInterrupt:
        _cerrar(proceso)
        return 0


def main(argv=None):
    p = argparse.ArgumentParser(prog="python -m lastyle", description="Herramientas de LAStyle UI")
    sub = p.add_subparsers(dest="orden", required=True)
    d = sub.add_parser("dev", help="recarga en vivo para programas en C++")
    d.add_argument("--compilar", required=True, help='comando para compilar, p. ej. "cmake --build build"')
    d.add_argument("--ejecutar", required=True, help="programa a abrir, p. ej. build\\Release\\app.exe")
    d.add_argument("--en", default=".", help="carpeta donde se compila y se abre el programa")
    d.add_argument("--vigilar", nargs="*", help="carpetas con tu codigo (por defecto, la actual)")
    a = p.parse_args(argv)
    if a.orden == "dev":
        return dev(a.compilar, a.ejecutar, a.en, a.vigilar)
    return 0


if __name__ == "__main__":
    sys.exit(main())
