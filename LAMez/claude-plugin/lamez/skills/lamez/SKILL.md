---
name: lamez
description: LAMez UI. Usar al crear o editar programas o juegos que mezclan HTML, CSS, Python y C++ en un mismo archivo .html, .py o .cpp con la libreria lamez.
---
# LAMez UI

Un solo archivo (.html, .py o .cpp) con HTML + CSS + Python + C++. Todo corre en un motor web:
C++ se compila a WebAssembly (Zig) y Python corre con Pyodide.

- Ejecutar en ventana: `python -m lamez run archivo`
- Crear pagina para navegador: `python -m lamez web archivo` (sale `archivo-web.html`)
- Plantilla: `python -m lamez nuevo nombre.html|.py|.cpp`
- Un .py con `from lamez import App` tambien se abre con `python archivo.py`.

## Como se mezclan
**.html**: HTML y `<style>` normales; `<script type="lamez/cpp">` y `<script type="lamez/python">`
(tambien con `src="archivo"`). `<link rel="stylesheet" href="x.lastyle">` se incluye solo.
Tamano de ventana: `<meta name="lamez-window" content="800x600">`.

**.py**: `app = App("titulo", ancho, alto)`; `app.html("""...""")`, `app.style("""...""")`,
`app.style_file("x.lastyle")`, `app.cpp("""...""")`, `app.load("pagina.html")`.
Deben ser texto literal (no variables ni f-strings). Pon `# language=HTML|CSS|C++` antes de cada uno.

**.cpp**: `#include "lamez.hpp"`; `LAMEZ_WINDOW("titulo", 800, 600);` `LAMEZ_HTML(R"(...)");`
`LAMEZ_STYLE(R"(...)");` `LAMEZ_STYLE_FILE("x.lastyle");` `LAMEZ_PYTHON(R"(...)");`
Pon `// language=HTML|CSS|Python` antes de cada uno.

## Python (variables ya listas: `app`, `cpp`)
- Eventos: `app.on_click("#id", f)`, `app.on("#id", "input", f)` (f sin argumentos)
- Leer: `app.value("id")` (casillas: True/False)
- Cambiar: `app.set_text`, `set_html`, `set_value`, `set_attr`, `add_class`, `remove_class`
- C++: `cpp.nombre(args)`; args: numeros, bool o str (str llega como `const char*`). Devuelve numeros.
- Juegos: `app.every_frame(f)` con f(dt), `app.key_down("ArrowLeft")`,
  `app.clear("#canvas", color)`, `app.rect(c,x,y,w,h,color)`, `app.circle(c,x,y,r,color)`,
  `app.line(c,x1,y1,x2,y2,color,ancho)`, `app.text(c,x,y,texto,color,tam)`
- `app.reload()` o un boton con `data-lamez="reload"` vuelve a leer los archivos (solo CSS: al instante).
- `print()` sale en la terminal (ventana) o en la consola del navegador.

## C++ (espacio `lamez`)
- `LAMEZ_EXPORT int f(int x)` hace que Python pueda llamar `cpp.f(x)`. Solo numeros/bool/`const char*`.
- `main()` (opcional) se ejecuta al abrir. Los mismos comandos que Python:
  `lamez::on_click`, `on`, `value` (std::string), `number` (double), `set_text` (acepta numeros),
  `set_html`, `set_value`, `set_attr`, `add_class`, `remove_class`, `every_frame([](double dt){})`,
  `key_down`, `clear`, `rect`, `circle`, `line`, `text`, `log`.
- `lamez::python("codigo")` ejecuta Python (por ejemplo, llamar una funcion de Python).
- C++20 con excepciones (try/throw/catch, tambien en la libreria estandar). Sin librerias del sistema (windows.h); `printf` va a la consola.

## Errores comunes
- "No hay una funcion C++ llamada X": falta `LAMEZ_EXPORT`.
- Python (Pyodide) viene incluido: sin internet en ventana. `web --sin-internet` crea carpeta con Python; `servir` la prueba. Paquetes extra (numpy) se descargan al usarlos.
- Compilar C++ tarda segundos (librerias ya preparadas, necesita ziglang==0.17.1).
- Recarga en vivo: .lastyle/imagenes al instante; cambios en el codigo recargan la ventana.
- Necesita LAStyle UI >= 0.1.4 instalado antes (usa lastyle.css).
