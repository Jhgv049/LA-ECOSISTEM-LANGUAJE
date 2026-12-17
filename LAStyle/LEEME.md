# LAStyle UI 0.1

CSS de verdad para interfaces en C++ y Python. Un `.lastyle` es CSS normal; el motor web
del sistema (WebView2 en Windows) lo dibuja. Comandos desde C:\Claude\LAStyle.

Para principiantes: abre MANUAL.html con doble clic (se ve en el navegador).

## Python
Instalar LAStyle UI (instala pywebview solo):
    pip install dist\lastyle-0.1.0-py3-none-any.whl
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

## Limites
- Imagenes y url() con rutas relativas locales todavia no cargan.
- Todavia no se puede leer el valor de un input desde el codigo.
- Los selectores funcionan sobre los elementos que creas con add().
