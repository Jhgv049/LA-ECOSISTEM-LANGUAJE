---
name: lastyle
description: LAStyle UI. Usar al crear o editar archivos .lastyle o interfaces con la libreria LAStyle UI en C++ o Python.
---
# LAStyle UI
Un archivo `.lastyle` es CSS estandar sin cambios. No inventes propiedades ni sintaxis.
La interfaz se arma con codigo y se pinta con el motor web del sistema.

## Python (`from lastyle import App`)
- `App(titulo, ancho, alto)`, `app.style(css)`, `app.style_file(ruta)`
- `el = app.add(tag, texto, class_=, id=, on_click=, attrs={})`; `el.add(...)` para hijos
- `el.text = "nuevo"` actualiza la ventana; `app.run()` al final; `app.html()` devuelve el HTML

## C++17 (`#include "lastyle.hpp"`, espacio `lastyle`)
- `App app(titulo, ancho, alto)`, `app.style(css)`, `app.style_file(ruta)`
- `auto& el = app.add(tag, texto, clase, id)`; `el.add(...)`, `el.attr(k, v)`, `el.on_click(lambda)`
- `el.set_text("nuevo")`, `app.run()`, `app.html()`
- Compilar con `cpp/CMakeLists.txt` (descarga webview 0.12.0)

## Limites
- Imagenes y `url()` con rutas relativas locales no cargan; usa data URI o URL completa.
- El soporte de CSS depende del motor: WebView2 (Windows), WebKit (macOS y Linux).
- Aun no hay forma de leer el valor de un `input` desde el codigo.
