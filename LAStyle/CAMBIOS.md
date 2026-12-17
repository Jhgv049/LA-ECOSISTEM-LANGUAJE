# Cambios de LAStyle UI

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

Para actualizar:

    python -m pip install lastyle-0.1.1-py3-none-any.whl

## 0.1.0
- Primera version: CSS real en Python y C++.
