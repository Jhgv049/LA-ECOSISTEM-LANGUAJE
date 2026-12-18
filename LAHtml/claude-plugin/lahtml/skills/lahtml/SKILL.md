---
name: lahtml
description: LAHtml. Usar al crear o editar archivos .lahtml o .lastyle, o programas con la libreria LAHtml en Python o C++.
---
# LAHtml
- Un archivo `.lahtml` es HTML estandar; un `.lastyle` es CSS estandar (LAStyle viene incluido).
  No inventes etiquetas, atributos ni propiedades.
- La pantalla se escribe en HTML; el codigo Python o C++ responde a eventos y cambia la pagina.
- Dale `id` a todo lo que el codigo tenga que leer o cambiar.

## Python (`from lahtml import App`)
- `app = App(titulo, ancho, alto)`
- `app.load("pagina.lahtml")` o `app.html("<h1>Hola</h1>")`
- `app.style(css)`, `app.style_file("estilo.lastyle")`
- `app.on_click("#id", funcion)`, `app.on("#id", "input", funcion)` (eventos: click, input, change, submit...)
- `app.value("id")` lee inputs, textarea y select (casillas: True/False)
- `app.set_text`, `set_html`, `set_value`, `set_attr`, `add_class`, `remove_class` (selector CSS primero)
- `app.run()` al final. Las funciones no reciben argumentos.

## C++17 (`#include "lahtml.hpp"`, espacio `lahtml`)
- Igual que Python: `load`, `html`, `style`, `style_file`, `on_click`, `on`, `value`, `set_text`,
  `set_html`, `set_value`, `set_checked`, `set_attr`, `add_class`, `remove_class`, `run`.
- `value()` devuelve `std::string`; casillas: `"true"` o `"false"`.
- Compilar con `cpp/CMakeLists.txt` (descarga webview 0.12.0). En MSVC usa `/utf-8`.

## Notas
- Rutas relativas (imagenes, .lastyle con `<link rel="stylesheet" href="x.lastyle">`) funcionan con
  `load()` (junto al archivo) y con `html()` (junto al programa; C++: carpeta actual o `app.set_base`).
- Usa la parte de CSS de LAStyle UI (instalar `lastyle` >= 0.1.4 antes): recarga en vivo de .lastyle e
  imagenes, prefijos -webkit-, `app.normalize()`. C++: incluye `lastyle_css.hpp` (CMake lo busca en ../../LAStyle).
- Soporte de CSS/HTML: WebView2 en Windows, WebKit en macOS y Linux.
