# LAMez UI 0.1.3

HTML + CSS + Python + C++ **en el mismo archivo**, que puede ser `.html`, `.py` o `.cpp`.
Usa uno, dos, tres o los cuatro a la vez. Funciona en una ventana de escritorio y en el navegador
(sirve para hacer juegos con C++ que se juegan en una pagina web).

Para principiantes: abre MANUAL.html con doble clic.

## Instalar
Primero LAStyle UI (LAMez usa su parte de CSS), despues LAMez UI:

    python -m pip install ..\LAStyle\dist\lastyle-0.1.4-py3-none-any.whl
    python -m pip install dist\lamez-0.1.3-py3-none-any.whl

Python y las librerias de C++ ya vienen dentro: no hace falta internet para usarlo.

## Usar
    python -m lamez run ejemplos\juego.html      abre una ventana
    python -m lamez web ejemplos\juego.html      crea juego-web.html para el navegador
    python -m lamez web ejemplos\juego.html --sin-internet   carpeta con Python incluido
    python -m lamez nuevo mi_app.html            crea un ejemplo (.html, .py o .cpp)

Un `.py` que use `from lamez import App` tambien se abre con `python mi_app.py`.

## Ejemplo (.html)
```html
<style> button { background: tomato; color: white; } </style>
<button id="b">Doblar</button>
<p id="n">21</p>

<script type="lamez/cpp">
  LAMEZ_EXPORT int doble(int x) { return x * 2; }
</script>

<script type="lamez/python">
  numero = 21
  def doblar():
      global numero
      numero = cpp.doble(numero)
      app.set_text("#n", numero)
  app.on_click("#b", doblar)
</script>
```
Mas ejemplos (el mismo programa en .html, .py y .cpp, y un juego) en la carpeta `ejemplos`.

## Boton Actualizar
Pon `<button data-lamez="reload">Actualizar</button>` en tu HTML: vuelve a leer tus archivos
sin cerrar la ventana (si solo cambiaste CSS, se aplica al instante).

## Plugins
- VS Code: Extensiones > "..." > Install from VSIX > vscode\lamez-0.1.0.vsix
  (colorea HTML, CSS, Python y C++ dentro de cada archivo; clic derecho > LAMez: Ejecutar, o Ctrl+Alt+L)
- IntelliJ IDEA: Settings > Plugins > engranaje > Install Plugin from Disk > intellij\lamez-intellij.jar
- Claude Code:
      /plugin marketplace add C:\Claude\LAMez\claude-plugin
      /plugin install lamez@lamez-local
  Luego: /lamez:nuevo un juego de naves en un .html

## Licencia
Creado por Jhgv049. Licencia MIT (archivo LICENSE). Piezas de terceros en LICENCIAS-TERCEROS.txt.

## Limites
- Todo funciona dentro de un motor web: el C++ no puede usar librerias de Windows (windows.h) y
  Python no puede usar librerias que abren ventanas propias (como tkinter). Usa HTML y CSS para
  la interfaz.
- Los paquetes extra de Python (numpy, pandas...) se descargan de internet la primera vez que los usas.
