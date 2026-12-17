# LAHtml 0.1

HTML y CSS de verdad para programas en Python y C++. Escribes la pantalla en un archivo
`.lahtml` (HTML normal), el estilo en un `.lastyle` (CSS normal, LAStyle viene incluido)
y el codigo responde a los clics y lee lo que escribe el usuario.

Para principiantes: abre MANUAL.html con doble clic (se ve en el navegador).

## Python
Instalar LAHtml (instala pywebview solo):
    python -m pip install dist\lahtml-0.1.0-py3-none-any.whl
Probar el ejemplo:
    python ejemplos\ejemplo.py

```python
from lahtml import App

app = App("Mi app", 500, 400)
app.load("pagina.lahtml")
app.style_file("estilo.lastyle")
app.on_click("#saludar", lambda: app.set_text("#saludo", "Hola " + app.value("nombre")))
app.run()
```

## C++ (necesita Visual Studio con C++, CMake, Git e internet la primera vez)
    cmake -S cpp -B cpp\build
    cmake --build cpp\build --config Release
    cd cpp\build
    Release\ejemplo.exe

## Plugins
- VS Code: Extensiones > "..." > Install from VSIX > vscode\lahtml-0.1.0.vsix
- IntelliJ IDEA: Settings > Plugins > engranaje > Install Plugin from Disk > intellij\lahtml-intellij.jar
- Claude Code:
      /plugin marketplace add C:\Claude\LAHtml\claude-plugin
      /plugin install lahtml@lahtml-local
  Luego: /lahtml:nuevo un formulario de registro en Python

## Licencia
Creado por Jhgv049. LAHtml usa la licencia MIT (archivo LICENSE). Las piezas de terceros y sus
licencias estan en LICENCIAS-TERCEROS.txt.

## Limites
- Con html() (HTML escrito en el codigo) las imagenes con ruta relativa no cargan; usa load().
- Los archivos .lastyle se cargan con style_file(), no con <link>.
