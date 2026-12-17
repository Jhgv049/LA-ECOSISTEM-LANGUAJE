import sys
from pathlib import Path

aqui = Path(__file__).resolve().parent
sys.path.insert(0, str(aqui.parent / "python"))  # no hace falta si instalaste LAStyle UI con pip
from lastyle import App

app = App("LAStyle UI en Python", 520, 560)
app.style_file("estilo.lastyle")              # su url("estrella.svg") se carga sola

tarjeta = app.add("div", class_="tarjeta")
tarjeta.add("div", class_="logo")
tarjeta.add("h1", "Hola desde Python")
nombre = tarjeta.add("input", attrs={"type": "text", "placeholder": "Escribe tu nombre"})
saludo = tarjeta.add("p", "")


def saludar():
    texto = nombre.value.strip()              # nuevo: leer lo que escribio el usuario
    saludo.text = f"¡Hola, {texto}!" if texto else "Escribe tu nombre primero"


tarjeta.add("button", "Saludar", on_click=saludar)
tarjeta.add_html('<p class="nota">Esto es <b>HTML escrito tal cual</b> y tambien lleva CSS.</p>')
app.run()
