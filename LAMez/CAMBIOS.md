# Cambios de LAMez UI

## 0.1.3
- **Sin internet.** Python (Pyodide) viene dentro de LAMez UI: las ventanas nunca necesitan
  internet. Para paginas web sin internet: `python -m lamez web archivo --sin-internet` crea una
  carpeta con la pagina y Python incluido (pruebala con `python -m lamez servir carpeta`).
  Solo los paquetes extra de Python (numpy, pandas...) se descargan, y solo si los usas.
- **C++ rapido desde la primera vez.** Las librerias de C++ ya vienen preparadas: compilar tarda
  unos segundos tambien la primera vez (antes, un minuto o mas).
- **Excepciones de C++.** `try`, `throw` y `catch` funcionan, tambien las de la libreria estandar
  (`std::stoi`, `v.at()`...). C++20.
- **Usa la parte de CSS de LAStyle UI** (necesita LAStyle UI 0.1.4): al actualizar LAStyle UI,
  LAMez recibe sus mejoras. Ya trae: recarga en vivo de `.lastyle` e imagenes, archivos de cualquier
  tamano (videos incluidos), prefijos `-webkit-` automaticos y `<link href="x.lastyle">`.
- **Recarga en vivo del codigo:** si cambias tu .html, .py o .cpp con la ventana abierta, se
  reconstruye y se recarga sola.

Para actualizar (primero LAStyle UI):

    python -m pip install lastyle-0.1.4-py3-none-any.whl
    python -m pip install lamez-0.1.3-py3-none-any.whl


## 0.1.2
- Python ya no se descarga cada vez: la primera vez que abres una ventana se guarda en tu
  computadora (unos 13 MB) y despues funciona sin internet y carga mas rapido.
- Boton Actualizar mas rapido: si solo cambiaste el CSS (.lastyle), se aplica al instante,
  sin recargar la ventana ni perder lo que tenias.
- Nuevo `data-lamez="reload"`: cualquier boton con ese atributo actualiza la ventana, aunque
  Python todavia este cargando o haya fallado.
- Aviso "Cargando Python..." mientras carga, y mensajes de error mas claros si falla la descarga.

## 0.1.1
- Nuevo: `app.reload()` (Python) y `lamez::reload()` (C++). Vuelve a leer tus archivos
  (.py, .html, .cpp, .lastyle) y recarga la ventana sin cerrarla. Ideal para un boton "Actualizar".
- Al compilar C++ ahora se ve el progreso y cuanto tardo; los errores salen directamente en la terminal.
- Ejemplo `hola.py`: contador con boton arcoiris, efecto de cuentakilometros y boton Actualizar.

Tus programas de la 0.1.0 siguen funcionando igual.

## 0.1.0
- Primera version: HTML + CSS + Python + C++ en el mismo archivo (.html, .py o .cpp).
