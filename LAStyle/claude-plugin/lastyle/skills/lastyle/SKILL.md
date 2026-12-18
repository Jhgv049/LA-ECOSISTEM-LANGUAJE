---
name: lastyle
description: LAStyle UI. Usar al crear o editar archivos .lastyle o interfaces con la libreria LAStyle UI en C++ o Python.
---
# LAStyle UI (0.1.4)
Un archivo `.lastyle` es CSS estandar sin cambios. No inventes propiedades ni sintaxis.
La interfaz se arma con codigo y se pinta con el motor web del sistema.

## Python (`from lastyle import App`)
- `App(titulo, ancho, alto)`, `app.style(css)`, `app.style_file(ruta)`
- `el = app.add(tag, texto, class_=, id=, on_click=, on_input=, on_change=, attrs={})`; `el.add(...)` para hijos
- `app.add_html("<p>...</p>")` / `el.add_html(...)`: HTML tal cual; `el.set_html(...)` reemplaza
- `el.text = "nuevo"`; `el.value` lee input/textarea/select (casillas: True/False); `el.value = ...` lo cambia
- `el.on("input" | "change" | "keydown" | "submit" | ..., funcion)`; funciones sin argumentos
- `el.set_attr(nombre, valor)`; `app.run()` al final; `app.html()` devuelve el HTML

## C++17 (`#include "lastyle.hpp"`, espacio `lastyle`)
- `App app(titulo, ancho, alto)`, `app.style(css)`, `app.style_file(ruta)`, `app.set_base(carpeta)`
- `auto& el = app.add(tag, texto, clase, id)`; `el.add(...)`, `el.attr(k, v)`, `el.on_click(lambda)`, `el.on("input", lambda)`
- `el.add_html(...)`, `el.set_html(...)`, `el.set_text(...)`, `el.value()`, `el.checked()`, `el.set_value(...)`, `el.set_checked(...)`
- `app.run()`, `app.html()`. Compilar con `cpp/CMakeLists.txt` (descarga webview 0.12.0; MSVC con /utf-8)

## Recarga en vivo y motores (0.1.3)
- Python: guardar el .py reinicia el programa solo (si hay SyntaxError, espera). C++: `python -m lastyle dev --compilar "..." --ejecutar "..." --en carpeta --vigilar carpetas`.
- C++ en Mac/Linux: CMake usa Qt 6 WebEngine (Chromium) si esta instalado (define LASTYLE_QT); `-DLASTYLE_CHROMIUM=OFF` para no usarlo.
- Cambios en .lastyle e imagenes se aplican solos con la ventana abierta (Python `App(..., live=False)`, C++ `app.set_live(false)` para apagar).
- `app.normalize()` agrega un CSS base para que los controles se vean igual en todos los sistemas.
- Prefijos -webkit- automaticos. Python en Mac/Linux usa Chromium si esta instalado (extra `[chromium]`).

## Rutas locales
- `url()` en CSS y `src`/`href`/`poster` con rutas de la carpeta se cargan solas, sin limite de tamano (fuentes van dentro de la pagina).
- Rutas de un `.lastyle`: junto a ese archivo. Las demas: junto al programa (Python) o carpeta actual/`set_base` (C++).
- El soporte de CSS depende del motor: WebView2 (Windows), WebKit (macOS y Linux).

## Parte compartida (0.1.4)
- `lastyle.css` (Python) y `lastyle_css.hpp` (C++) contienen el manejo de CSS; LAHtml y LAMez UI los usan.
  Cambios en el CSS se hacen ahi para que lleguen a los tres.
