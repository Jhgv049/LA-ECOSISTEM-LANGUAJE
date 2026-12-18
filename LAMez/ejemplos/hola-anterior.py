import re
import webview

# ==========================================
# ARCHIVO .PY HÍBRIDO LAMez (C++ + Python + HTML)
# ==========================================
CONTENIDO_LAMEZ = """
<cpp>
// Bloque de referencia en C++ (para cuando se ejecute con motor C++ / webview)
class ContadorCpp {
public:
    int clics = 0;
    int sumar_clic() {
        clics += 1;
        return clics;
    }
};
</cpp>

<python>
class ApiLAMez:
    def __init__(self):
        self.clics = 0

    def sumar_clic(self):
        self.clics += 1
        return self.clics
</python>

<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8" />
<title>LAMez - Contador en .py</title>
  <style>
    body {
      font-family: "Segoe UI", system-ui, sans-serif;
      background: linear-gradient(135deg, #14142b, #28234a);
      color: #ffffff;
      display: grid;
      place-items: center;
      min-height: 100vh;
      margin: 0;
      user-select: none;
    }
    .tarjeta {
      background: rgba(255, 255, 255, 0.08);
      border: 1px solid rgba(255, 255, 255, 0.16);
      border-radius: 16px;
      padding: 36px 48px;
      text-align: center;
      box-shadow: 0 14px 35px rgba(0, 0, 0, 0.45);
    }
    h1 {
      margin-top: 0;
      font-size: 1.5rem;
      color: #a29bfe;
    }
    .numero {
      font-size: 3.5rem;
      font-weight: 700;
      color: #00cec9;
      margin: 18px 0;
    }
    button {
      background: #7c5cff;
      color: #ffffff;
      border: none;
      border-radius: 75px;
      padding: 12px 28px;
      font-size: 1rem;
      font-weight: 600;
      cursor: pointer;
      transition: transform 0.2s ease;
    }
    button:hover {
      background: linear-gradient(90deg, #ff0055, #ff7700, #ffee00, #00ff66, #00ccff, #9277ff, #ff0055);
      background-size: 400% 400%;
      animation: brilloRGB 3s linear infinite;
      box-shadow: 0 0 20px rgba(146, 119, 255, 0.8), 0 0 40px rgba(0, 206, 201, 0.5);
      transform: scale(1.05);
    }

    @keyframes brilloRGB {
      0% {
        background-position: 0% 50%;
      }
      50% {
        background-position: 100% 50%;
      }
      100% {
        background-position: 0% 50%;
      }
    }
  </style>

</head>
<body>
  <div class="tarjeta">
    <h1>Contador LAMez (.py)</h1>
    <div class="numero" id="contador">0</div>
    <button type="button" onclick="registrarClic()">Hacer clic</button>
  </div>

  <script>
    async function registrarClic() {
      const total = await window.pywebview.api.sumar_clic();
      document.getElementById("contador").textContent = total;
    }
  </script>
</body>
</html>
"""

# ==========================================
# MOTOR .PY CON PYWEBVIEW (SIN SERVIDOR)
# ==========================================
match_py = re.search(r"<python>(.*?)</python>", CONTENIDO_LAMEZ, re.DOTALL)
if not match_py:
    raise ValueError("No se encontró un bloque <python> en CONTENIDO_LAMEZ.")

codigo_py = match_py.group(1)
entorno = {}
exec(codigo_py, entorno)

html_limpio = re.sub(r"<cpp>.*?</cpp>", "", CONTENIDO_LAMEZ, flags=re.DOTALL)
html_limpio = re.sub(r"<python>.*?</python>", "", html_limpio, flags=re.DOTALL).strip()

api = entorno["ApiLAMez"]()
webview.create_window("LAMez - Contador", html=html_limpio, js_api=api, width=460, height=360)
webview.start()
