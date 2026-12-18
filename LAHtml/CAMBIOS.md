# Cambios de LAHtml

## 0.1.1
- **Usa la parte de CSS de LAStyle UI** (necesita LAStyle UI 0.1.4): cuando actualices LAStyle UI,
  LAHtml recibe sus mejoras sin cambiar nada. En Python se instala con pip; en C++, CMake toma
  `lastyle_css.hpp` de la carpeta LAStyle (o del repositorio de GitHub).
- **`.lastyle` enlazados en el HTML:** `<link rel="stylesheet" href="estilo.lastyle">` ya funciona.
- **Imagenes con `html()`:** las rutas relativas (`<img src="foto.png">`) se buscan junto a tu
  programa (Python) o en la carpeta actual (C++, se cambia con `app.set_base(...)`).
- De LAStyle UI: recarga en vivo de tus `.lastyle` e imagenes (se aplican solos al guardar),
  archivos de cualquier tamano, prefijos `-webkit-` automaticos y `app.normalize()`.
- Nuevo ejemplo: `ejemplos/novedades.py`.

Para actualizar (primero LAStyle UI):

    python -m pip install lastyle-0.1.4-py3-none-any.whl
    python -m pip install lahtml-0.1.1-py3-none-any.whl

## 0.1.0
- Primera version: HTML y CSS en Python y C++.
