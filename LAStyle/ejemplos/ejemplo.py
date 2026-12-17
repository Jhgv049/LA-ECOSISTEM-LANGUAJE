import sys
from pathlib import Path

aqui = Path(__file__).resolve().parent
sys.path.insert(0, str(aqui.parent / "python"))
from lastyle import App

app = App("LAStyle UI en Python", 640, 480)
app.style_file(aqui / "estilo.lastyle")
tarjeta = app.add("div", class_="tarjeta")
tarjeta.add("h1", "Hola desde LAStyle UI")
contador = tarjeta.add("p", "Clics: 0")
clics = 0


def sumar():
    global clics
    clics += 1
    contador.text = f"Clics: {clics}"


tarjeta.add("button", "Haz clic", on_click=sumar)
app.run()
