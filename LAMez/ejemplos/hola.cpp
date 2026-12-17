#include "lamez.hpp"

LAMEZ_WINDOW("Mi programa LAMez", 500, 400);

// language=CSS
LAMEZ_STYLE(R"(
body { font-family: system-ui, sans-serif; text-align: center; padding-top: 40px; }
button { padding: 10px 22px; border: 0; border-radius: 10px; background: tomato; color: white; }
)");

// language=HTML
LAMEZ_HTML(R"(
<h1>Hola desde LAMez UI</h1>
<button id="boton">Doblar</button>
<p id="resultado">21</p>
)");

LAMEZ_EXPORT int doble(int x) { return x * 2; }

// language=Python
LAMEZ_PYTHON(R"(
numero = 21

def doblar():
    global numero
    numero = cpp.doble(numero)
    app.set_text("#resultado", numero)

app.on_click("#boton", doblar)
)");
