import re

import re
import webview

# ==========================================
# 1. TU CÓDIGO HÍBRIDO LAHtml (Python + HTML + CSS)
# ==========================================
CODIGO_LAHTML = """
<python>
class ApiLAHtml:
    def __init__(self):
        self.clics = 0

    def sumar_clic(self):
        self.clics += 1
        return self.clics
</python>

<!DOCTYPE html>
<html lang="es">
<head>
  <meta charset="UTF-8">
  <style>
    body {
      font-family: 'Segoe UI', sans-serif;
      background: linear-gradient(135deg, #1e1e2f, #2a2a40);
      color: white;
      display: flex;
      justify-content: center;
      align-items: center;
      height: 100vh;
      margin: 0;
      user-select: none;
    }
    .tarjeta {
      background: rgba(255, 255, 255, 0.08);
      padding: 40px 60px;
      border-radius: 16px;
      text-align: center;
      box-shadow: 0 10px 30px rgba(0, 0, 0, 0.4);
      border: 1px solid rgba(255, 255, 255, 0.1);
    }
    h1 { margin-top: 0; font-size: 24px; color: #a29bfe; }
    .contador { font-size: 48px; font-weight: bold; margin: 20px 0; color: #00cec9; }
    button {
      padding: 15px 35px; font-size: 18px; font-weight: bold; color: #1e1e2f;
      background: #00cec9; border: none; border-radius: 10px; cursor: pointer;
    }
    button:hover { background: #81ecec; }
    button:active { transform: scale(0.95); }
  </style>
</head>
<body>

  <div class="tarjeta">
    <h1>LAHtml + PyWebView</h1>
    <div class="contador" id="numero">0</div>
    <button onclick="hacerClic()">¡Haz Clic!</button>
  </div>

  <script>
    async function hacerClic() {
      // Llama directamente a la clase de Python sin usar servidores
      const total = await window.pywebview.api.sumar_clic();
      document.getElementById('numero').innerText = total;
    }
  </script>

</body>
</html>
"""

# ==========================================
# 2. MOTOR PYWEBVIEW (SIN SERVIDOR)
# ==========================================
bloque_py = re.search(r"<python>(.*?)</python>", CODIGO_LAHTML, re.DOTALL).group(1)
entorno_py = {}
exec(bloque_py, entorno_py)

html_limpio = re.sub(r"<python>.*?</python>", "", CODIGO_LAHTML, flags=re.DOTALL).strip()

api = entorno_py["ApiLAHtml"]()
webview.create_window("LAStyle - LAHtml", html=html_limpio, js_api=api, width=500, height=400)
webview.start()
