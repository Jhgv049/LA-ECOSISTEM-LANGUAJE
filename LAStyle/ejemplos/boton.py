import re
import json
from http.server import BaseHTTPRequestHandler, HTTPServer

# ==========================================
# TU CÓDIGO HÍBRIDO LAHtml (Python + HTML + CSS)
# ==========================================
CODIGO_LAHTML = """
<python>
clics = 0

def procesar_clic():
    global clics
    clics += 1
    return {"clics": clics}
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
    <h1>LAHtml (Sin dependencias)</h1>
    <div class="contador" id="numero">0</div>
    <button onclick="sumar()">¡Haz Clic!</button>
  </div>

  <script>
    async function sumar() {
      const respuesta = await fetch('/clic', { method: 'POST' });
      const datos = await respuesta.json();
      document.getElementById('numero').innerText = datos.clics;
    }
  </script>

</body>
</html>
"""

# ==========================================
# MOTOR NATIVO DE PYTHON
# ==========================================
bloque_py = re.search(r"<python>(.*?)</python>", CODIGO_LAHTML, re.DOTALL).group(1)
entorno_py = {}
exec(bloque_py, entorno_py)
html_limpio = re.sub(r"<python>.*?</python>", "", CODIGO_LAHTML, flags=re.DOTALL).strip()

class ServidorLAHtml(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path == "/":
            self.send_response(200)
            self.send_header("Content-type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(html_limpio.encode("utf-8"))

    def do_POST(self):
        if self.path == "/clic":
            resultado = entorno_py["procesar_clic"]()
            self.send_response(200)
            self.send_header("Content-type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(resultado).encode("utf-8"))

print("Servidor activo en: http://127.0.0.1:5000")
HTTPServer(("127.0.0.1", 5000), ServidorLAHtml).serve_forever()
