# LAStyle UI 0.1.4

CSS de verdad para interfaces en C++ y Python. Un `.lastyle` es CSS normal; el motor web
del sistema (WebView2 en Windows) lo dibuja. Comandos desde C:\Claude\LAStyle.

Para principiantes: abre MANUAL.html con doble clic (se ve en el navegador).

## Python
Instalar LAStyle UI (instala pywebview solo):
    pip install dist\lastyle-0.1.4-py3-none-any.whl
O sin instalar:
    pip install pywebview
    python ejemplos\ejemplo.py

## C++ (necesita CMake, Git, compilador de C++ e internet la primera vez)
    cmake -S cpp -B cpp\build
    cmake --build cpp\build --config Release
    cd cpp\build
    Release\ejemplo.exe      (con MinGW: ejemplo.exe)

## VS Code
Extensiones > menu "..." > Install from VSIX > vscode\lastyle-0.1.0.vsix

## IntelliJ IDEA
- Ultimate / WebStorm: Settings > Plugins > engranaje > Install Plugin from Disk > intellij\lastyle-intellij.jar
- Community (solo resaltado): Settings > Editor > TextMate Bundles > + > carpeta vscode

## Claude Code
    /plugin marketplace add C:\Claude\LAStyle\claude-plugin
    /plugin install lastyle@lastyle-local
Luego: /lastyle:nuevo una calculadora en Python

## Licencia
Creado por Jhgv049.
LAStyle UI usa la licencia MIT (archivo LICENSE). Las piezas de terceros y sus
licencias estan en LICENCIAS-TERCEROS.txt.

## Novedades
- 0.1.4: la parte de CSS se comparte con LAHtml y LAMez UI: al actualizar LAStyle UI, ellos tambien.
- 0.1.3: recarga en vivo tambien del codigo (Python se reinicia solo al guardar; en C++ con
  `python -m lastyle dev`) y Chromium en C++ en Mac y Linux si Qt 6 esta instalado.
- 0.1.2: imagenes y videos de cualquier tamano, recarga en vivo al guardar tu `.lastyle`,
  mismo motor (Chromium) en Mac y Linux con Python, y prefijos `-webkit-` automaticos.
- 0.1.1: imagenes de tu carpeta, leer lo que escribe el usuario (`campo.value`),
  `add_html(...)` y mas eventos (`on("input", ...)`).
Detalles en CAMBIOS.md y MANUAL.html.

## Limites
- En C++ en Mac y Linux sin Qt 6 instalado se usa el motor del sistema (WebKit). Instala Qt 6
  (con WebEngine) para usar Chromium.
