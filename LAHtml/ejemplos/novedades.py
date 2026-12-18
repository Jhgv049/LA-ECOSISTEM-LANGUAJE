import sys
from pathlib import Path

aqui = Path(__file__).resolve().parent
sys.path.insert(0, str(aqui.parent / "python"))  # no hace falta si instalaste LAHtml con pip
from lahtml import App

app = App("Novedades de LAHtml 0.1.1", 520, 560)

# HTML escrito aqui mismo: la imagen y el .lastyle se buscan junto a este archivo
app.html("""
<!doctype html>
<html>
<head>
  <meta charset="utf-8">
  <link rel="stylesheet" href="estilo.lastyle">
</head>
<body>
  <main class="tarjeta">
    <img src="estrella.svg" alt="" class="logo">
    <h1>LAHtml 0.1.1</h1>
    <p>Imagen y estilo enlazados directamente en el HTML.</p>
    <input id="nombre" placeholder="Escribe tu nombre">
    <button id="saludar">Saludar</button>
    <p id="saludo" class="saludo"></p>
  </main>
</body>
</html>
""")

app.on_click("#saludar", lambda: app.set_text("#saludo", "¡Hola, " + (app.value("nombre") or "mundo") + "!"))
app.run()
