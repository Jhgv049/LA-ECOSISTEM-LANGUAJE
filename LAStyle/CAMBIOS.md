# Cambios de LAStyle UI

## 0.1.4
- **Parte de CSS compartida.** Todo lo que trata el CSS (`.lastyle`, imagenes y archivos de tu
  carpeta, recarga en vivo, prefijos `-webkit-`, `normalize()`, `<link href="x.lastyle">`) esta
  ahora en `lastyle/css.py` (Python) y `cpp/include/lastyle_css.hpp` (C++). LAHtml y LAMez UI la
  usan, asi que **cada actualizacion de LAStyle UI les llega sola**.
- Para LAStyle UI no cambia nada: tus programas funcionan igual.

Para actualizar:

    python -m pip install lastyle-0.1.4-py3-none-any.whl


## 0.1.3
- **Recarga en vivo del codigo en Python.** Guarda tu `.py` (o cualquier `.py` de tu carpeta) y el
  programa se reinicia solo, en la misma posicion. Si el codigo tiene un error de escritura, lo
  muestra y no reinicia hasta que lo corrijas. Si el programa se cierra por un error, espera a que
  lo corrijas y lo vuelve a abrir. Se apaga con `App(..., live=False)`.
- **Recarga en vivo del codigo en C++.** Nuevo comando que vigila tus `.cpp`/`.hpp`, compila al
  guardar y reabre el programa (si hay un error, lo muestra y deja abierto el que funcionaba):

      python -m lastyle dev --compilar "cmake --build cpp\build --config Release" --ejecutar "Release\ejemplo.exe" --en cpp\build --vigilar ejemplos cpp\include

- **Chromium en C++ en Mac y Linux.** Si Qt 6 esta instalado, CMake usa Qt WebEngine (Chromium),
  el mismo tipo de motor que Windows y que Python: se ve igual en todos los sistemas.
  Sin Qt, sigue usando el motor del sistema. Se puede apagar con `-DLASTYLE_CHROMIUM=OFF`.


## 0.1.2
- **Archivos de cualquier tamano.** Imagenes, audio y video de tu carpeta se cargan directamente
  desde el archivo, sin meterse dentro de la ventana: ya no hay problema con videos grandes.
  (Las fuentes siguen dentro de la pagina porque el motor web lo exige; pesan poco.)
- **Recarga en vivo.** Si cambias un `.lastyle` o una imagen con la ventana abierta, se aplica
  solo en menos de un segundo, sin cerrar la ventana ni perder lo que habia escrito.
  Se puede apagar con `App(..., live=False)` (Python) o `app.set_live(false)` (C++).
- **Mismo aspecto en todos los sistemas.**
  - Python en Mac y Linux usa Chromium (el mismo tipo de motor que WebView2 en Windows) si esta
    instalado: `python -m pip install "lastyle-0.1.2-py3-none-any.whl[chromium]"`.
  - Se agregan solas las versiones `-webkit-` de las propiedades que algunos motores aun necesitan
    (backdrop-filter, mask, user-select, appearance, background-clip...).
  - Nuevo `app.normalize()`: CSS base opcional para que botones, campos y textos se vean igual.


## 0.1.1
Quita las tres limitaciones de la 0.1.0:

- **Imagenes y archivos de tu carpeta.** `url("fondo.png")` en el CSS y `src="foto.png"` en
  `<img>` ya cargan. Las rutas de un `.lastyle` se buscan junto a ese archivo; las demas, junto
  a tu programa (Python) o en la carpeta actual (C++, se cambia con `app.set_base(...)`).
  Funciona con imagenes, SVG, fuentes (@font-face), audio y video.
- **Leer lo que escribe el usuario.** Python: `campo.value` (casillas: True/False).
  C++: `campo.value()` y `campo.checked()`. Tambien se pueden cambiar: `campo.value = "..."`,
  `campo.set_value(...)`, `set_checked(...)`.
- **CSS sobre cualquier HTML.** Nuevo `add_html("...")` para agregar HTML escrito tal cual,
  y `set_html("...")` para reemplazar el contenido. El CSS se aplica a todo.
- Nuevos eventos ademas del clic: `on("input", ...)`, `on("change", ...)`, `on("keydown", ...)`,
  `on("submit", ...)` y en Python tambien `on_input=` y `on_change=` al crear.
- `set_attr` (Python) y `attr` (C++) cambian atributos aunque la ventana ya este abierta.

Tus programas de la 0.1.0 siguen funcionando igual.

## 0.1.0
- Primera version: CSS real en Python y C++.
