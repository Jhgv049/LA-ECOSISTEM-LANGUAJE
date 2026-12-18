from lamez import App

app = App("Contador arcoíris", 460, 520)

# El estilo está en contador.lastyle: cámbialo ahí (colores, border-radius, velocidad del giro...)
# y pulsa "⟳ Actualizar" en la ventana para verlo sin cerrarla.
app.style_file("contador.lastyle")

# language=HTML
app.html("""
<button class="actualizar" data-lamez="reload" title="Vuelve a leer contador.lastyle y hola.py">⟳ Actualizar</button>

<main class="tarjeta">
  <h1>Contador de clics</h1>
  <p class="total" id="total"></p>

  <button id="clic" class="arcoiris">¡Clic!</button>

  <label for="valor">Cada clic vale:</label>
  <input id="valor" type="number" value="1" step="1">

  <button id="reiniciar" class="reiniciar">Reiniciar</button>
</main>
""")

# Desde aquí, Python maneja directamente la página
from js import document, performance, requestAnimationFrame, sessionStorage
from pyodide.ffi import create_proxy

DURACION = 0.6  # segundos que tarda en subir hasta el nuevo número

total = 0           # valor real
mostrado = 0        # valor que se ve ahora mismo
desde = hasta = 0   # animación en curso
inicio = 0
animando = False
decimales = 0
caja = document.getElementById("total")


def como_texto(numero):
    # La coma separa los miles: 100000 -> 100,000
    if decimales:
        return f"{numero:,.{decimales}f}"
    return f"{round(numero):,}"


def dibujar(numero):
    """Cada cifra es una tira 0-9 que se desliza hacia arriba o hacia abajo."""
    texto = como_texto(numero)
    actual = "".join("0" if hijo.classList.contains("digito") else hijo.textContent
                     for hijo in caja.children)
    molde = "".join("0" if c.isdigit() else c for c in texto)
    if actual != molde:  # cambió la cantidad de cifras: se rehace la fila
        caja.innerHTML = "".join(
            '<span class="digito"><span class="tira">'
            + "".join(f"<span>{n}</span>" for n in range(10)) + "</span></span>"
            if c.isdigit() else f'<span class="signo">{c}</span>'
            for c in texto)
    for hijo, c in zip(caja.children, texto):
        if c.isdigit():
            hijo.firstElementChild.style.transform = f"translateY(-{int(c) * 10}%)"


def paso(ahora):
    global mostrado, animando
    t = min(1, (ahora - inicio) / 1000 / DURACION)
    suave = 1 - (1 - t) ** 3  # empieza rápido y frena al final
    mostrado = desde + (hasta - desde) * suave
    dibujar(mostrado)
    if t < 1:
        requestAnimationFrame(paso_js)
    else:
        mostrado = hasta
        dibujar(mostrado)
        animando = False


paso_js = create_proxy(paso)


def animar_hasta(objetivo):
    global desde, hasta, inicio, animando
    desde, hasta, inicio = mostrado, objetivo, performance.now()
    if not animando:
        animando = True
        requestAnimationFrame(paso_js)


def sumar():
    global total, decimales
    try:
        valor = float(app.value("valor"))
    except ValueError:
        valor = 1
    total = round(total + valor, 2)
    decimales = 0 if total == int(total) and valor == int(valor) else 2
    animar_hasta(total)
    guardar()
    caja.classList.remove("salto")
    caja.offsetWidth  # reinicia la animación de "salto"
    caja.classList.add("salto")


def reiniciar():
    global total, decimales
    total, decimales = 0, 0
    animar_hasta(0)
    guardar()


def guardar():
    # Guarda el total para no perderlo si la ventana se recarga (botón Actualizar)
    sessionStorage.setItem("total", str(total))
    sessionStorage.setItem("decimales", str(decimales))


# Si la ventana se recargó, recupera el total
guardado = sessionStorage.getItem("total")
if isinstance(guardado, str):
    total = mostrado = float(guardado)
    decimales = int(sessionStorage.getItem("decimales") or 0)

dibujar(mostrado)
app.on_click("#clic", sumar)
app.on_click("#reiniciar", reiniciar)
app.run()
