/* LAMez UI - motor de la pagina (HTML + CSS + Python + C++). Licencia MIT, Jhgv049. */
(function () {
  "use strict";

  var lamez = (window.lamez = window.lamez || {});
  var encoder = new TextEncoder();
  var decoder = new TextDecoder();
  var keys = {};
  var pendingPython = [];
  var pyodide = null;
  var wasm = null;

  // ---------- Mensajes y errores ----------
  function log(text) {
    console.log(text);
    try {
      if (window.pywebview && window.pywebview.api && window.pywebview.api.log) {
        window.pywebview.api.log(String(text));
      }
    } catch (e) { /* sin ventana de escritorio */ }
  }
  lamez.log = log;

  function showError(title, detail) {
    log(title + "\n" + detail);
    var box = document.getElementById("lamez-error");
    if (!box) {
      box = document.createElement("pre");
      box.id = "lamez-error";
      box.style.cssText =
        "position:fixed;left:12px;right:12px;bottom:12px;max-height:45vh;overflow:auto;margin:0;" +
        "padding:12px 14px;background:#2b0b0b;color:#ffd7d7;border:2px solid #ff5c5c;border-radius:10px;" +
        "font:13px/1.45 Consolas,monospace;white-space:pre-wrap;overflow-wrap:anywhere;z-index:2147483647";
      document.body.appendChild(box);
    }
    box.textContent += (box.textContent ? "\n\n" : "") + "LAMez - " + title + "\n" + detail;
  }
  lamez.showError = showError;

  // ---------- HTML ----------
  function all(selector) {
    return Array.prototype.slice.call(document.querySelectorAll(selector));
  }
  lamez.all = all;
  lamez.setText = function (s, t) { all(s).forEach(function (e) { e.textContent = String(t); }); };
  lamez.setHtml = function (s, t) { all(s).forEach(function (e) { e.innerHTML = String(t); }); };
  lamez.setValue = function (s, v) {
    all(s).forEach(function (e) {
      if (typeof v === "boolean") e.checked = v; else e.value = String(v);
    });
  };
  lamez.setAttr = function (s, n, v) { all(s).forEach(function (e) { e.setAttribute(n, String(v)); }); };
  lamez.addClass = function (s, c) { all(s).forEach(function (e) { e.classList.add(c); }); };
  lamez.removeClass = function (s, c) { all(s).forEach(function (e) { e.classList.remove(c); }); };

  // Valor de un input, textarea o select por id o name (casillas: true/false)
  lamez.value = function (name) {
    name = String(name).replace(/^#/, "");
    var byId = document.getElementById(name);
    if (byId && "value" in byId) {
      if (byId.type === "checkbox" || byId.type === "radio") return byId.checked;
      return byId.value;
    }
    var group = document.getElementsByName(name);
    for (var i = 0; i < group.length; i++) {
      var e = group[i];
      if (e.type === "radio") { if (e.checked) return e.value; continue; }
      if (e.type === "checkbox") return e.checked;
      return e.value;
    }
    return "";
  };

  lamez.on = function (selector, event, fn) {
    document.addEventListener(event, function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest(selector) : null;
      if (!t) return;
      if (event === "submit") ev.preventDefault();
      try { fn(); } catch (e) { showError("error en un evento", String(e && e.message || e)); }
    }, true);
  };

  // ---------- Juegos: teclado, cuadros por segundo y dibujo ----------
  window.addEventListener("keydown", function (e) {
    keys[e.key] = true;
    var t = e.target && e.target.tagName;
    var typing = t === "INPUT" || t === "TEXTAREA" || t === "SELECT";
    if (!typing && (e.key.indexOf("Arrow") === 0 || e.key === " ")) e.preventDefault();
  });
  window.addEventListener("keyup", function (e) { keys[e.key] = false; });
  window.addEventListener("blur", function () { keys = {}; });
  lamez.keyDown = function (k) { return !!keys[k]; };

  lamez.everyFrame = function (fn) {
    var last = null;
    function step(now) {
      var dt = last === null ? 0 : (now - last) / 1000;
      last = now;
      try { fn(Math.min(dt, 0.1)); }
      catch (e) { showError("error en every_frame", String(e && e.message || e)); return; }
      requestAnimationFrame(step);
    }
    requestAnimationFrame(step);
  };

  function ctx(selector) {
    var c = document.querySelector(selector);
    if (!c || !c.getContext) throw new Error("No hay un <canvas> que coincida con " + selector);
    return c.getContext("2d");
  }
  lamez.clear = function (s, color) {
    var g = ctx(s), c = g.canvas;
    if (color) { g.fillStyle = color; g.fillRect(0, 0, c.width, c.height); }
    else g.clearRect(0, 0, c.width, c.height);
  };
  lamez.rect = function (s, x, y, w, h, color) {
    var g = ctx(s); g.fillStyle = color || "black"; g.fillRect(x, y, w, h);
  };
  lamez.circle = function (s, x, y, r, color) {
    var g = ctx(s); g.fillStyle = color || "black";
    g.beginPath(); g.arc(x, y, Math.max(0, r), 0, Math.PI * 2); g.fill();
  };
  lamez.line = function (s, x1, y1, x2, y2, color, width) {
    var g = ctx(s); g.strokeStyle = color || "black"; g.lineWidth = width || 2;
    g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke();
  };
  lamez.text = function (s, x, y, t, color, size) {
    var g = ctx(s); g.fillStyle = color || "black";
    g.font = (size || 20) + "px system-ui, sans-serif"; g.textBaseline = "top";
    g.fillText(String(t), x, y);
  };

  // ---------- Actualizar: vuelve a leer tus archivos y recarga ----------
  lamez.reload = function () {
    var api = window.pywebview && window.pywebview.api;
    if (!(api && api.recargar)) { location.reload(); return; }
    api.recargar().then(function (r) {
      var box = document.getElementById("lamez-error");
      if (r && r.error) { showError("no se pudo actualizar", r.error); return; }
      if (box) box.remove();
      if (r && typeof r.css === "string") {
        var st = document.getElementById("lamez-css");
        if (!st) { st = document.createElement("style"); st.id = "lamez-css"; document.head.appendChild(st); }
        st.textContent = r.css;
        if (r.js) { try { (0, eval)(r.js); } catch (e) { /* nada */ } }
      } else {
        location.reload();
      }
    });
  };

  // Cualquier elemento con data-lamez="reload" actualiza, aunque Python aun no haya cargado
  document.addEventListener("click", function (ev) {
    var t = ev.target && ev.target.closest ? ev.target.closest('[data-lamez="reload"]') : null;
    if (t) { ev.preventDefault(); lamez.reload(); }
  }, true);

  // ---------- Python (Pyodide) ----------
  function runPython(code) {
    if (!pyodide) { pendingPython.push(code); return; }
    try { pyodide.runPython(code); }
    catch (e) { showError("error de Python", String(e && e.message || e)); }
  }
  lamez.python = runPython;

  // ---------- C++ (WebAssembly) ----------
  function mem() { return new Uint8Array(wasm.exports.memory.buffer); }
  function readStr(ptr, len) { return decoder.decode(mem().subarray(ptr, ptr + len)); }
  var result = new Uint8Array(0);
  function giveResult(value) {
    result = encoder.encode(typeof value === "boolean" ? (value ? "true" : "false") : String(value));
    return result.length;
  }

  function cppImports() {
    var S = readStr;
    return {
      log: function (p, l) { log(S(p, l)); },
      set_text: function (a, b, c, d) { lamez.setText(S(a, b), S(c, d)); },
      set_html: function (a, b, c, d) { lamez.setHtml(S(a, b), S(c, d)); },
      set_value: function (a, b, c, d) { lamez.setValue(S(a, b), S(c, d)); },
      set_checked: function (a, b, v) { lamez.setValue(S(a, b), !!v); },
      set_attr: function (a, b, c, d, e, f) { lamez.setAttr(S(a, b), S(c, d), S(e, f)); },
      add_class: function (a, b, c, d) { lamez.addClass(S(a, b), S(c, d)); },
      remove_class: function (a, b, c, d) { lamez.removeClass(S(a, b), S(c, d)); },
      value: function (a, b) { return giveResult(lamez.value(S(a, b))); },
      result_copy: function (ptr) { mem().set(result, ptr); },
      on: function (a, b, c, d, id) {
        lamez.on(S(a, b), S(c, d), function () { wasm.exports.lamez_callback(id, 0); });
      },
      every_frame: function (id) {
        lamez.everyFrame(function (dt) { wasm.exports.lamez_callback(id, dt); });
      },
      key_down: function (a, b) { return lamez.keyDown(S(a, b)) ? 1 : 0; },
      clear: function (a, b, c, d) { lamez.clear(S(a, b), S(c, d)); },
      rect: function (a, b, x, y, w, h, c, d) { lamez.rect(S(a, b), x, y, w, h, S(c, d)); },
      circle: function (a, b, x, y, r, c, d) { lamez.circle(S(a, b), x, y, r, S(c, d)); },
      line: function (a, b, x1, y1, x2, y2, c, d, w) { lamez.line(S(a, b), x1, y1, x2, y2, S(c, d), w); },
      text: function (a, b, x, y, c, d, e, f, size) { lamez.text(S(a, b), x, y, S(c, d), S(e, f), size); },
      python: function (a, b) { runPython(S(a, b)); },
      reload: function () { lamez.reload(); }
    };
  }

  // Lo minimo de WASI para printf, numeros aleatorios y la hora
  function wasiImports() {
    var lines = { 1: "", 2: "" };
    function view() { return new DataView(wasm.exports.memory.buffer); }
    return {
      fd_write: function (fd, iovs, count, written) {
        var v = view(), total = 0;
        for (var i = 0; i < count; i++) {
          var p = v.getUint32(iovs + i * 8, true), l = v.getUint32(iovs + i * 8 + 4, true);
          var text = readStr(p, l);
          total += l;
          if (fd === 1 || fd === 2) {
            var parts = (lines[fd] + text).split("\n");
            lines[fd] = parts.pop();
            parts.forEach(log);
          }
        }
        v.setUint32(written, total, true);
        return 0;
      },
      fd_fdstat_get: function (fd, buf) {
        var v = view();
        for (var i = 0; i < 24; i++) v.setUint8(buf + i, 0);
        v.setUint8(buf, 2);
        return 0;
      },
      fd_close: function () { return 0; },
      fd_seek: function () { return 70; },
      fd_read: function () { return 8; },
      fd_prestat_get: function () { return 8; },
      fd_prestat_dir_name: function () { return 8; },
      environ_sizes_get: function (c, s) { var v = view(); v.setUint32(c, 0, true); v.setUint32(s, 0, true); return 0; },
      environ_get: function () { return 0; },
      args_sizes_get: function (c, s) { var v = view(); v.setUint32(c, 0, true); v.setUint32(s, 0, true); return 0; },
      args_get: function () { return 0; },
      random_get: function (buf, len) {
        var bytes = mem().subarray(buf, buf + len);
        for (var i = 0; i < len; i += 65536) crypto.getRandomValues(bytes.subarray(i, Math.min(len, i + 65536)));
        return 0;
      },
      clock_time_get: function (id, precision, out) {
        var ns = id === 0 ? BigInt(Date.now()) * 1000000n : BigInt(Math.round(performance.now() * 1e6));
        view().setBigUint64(out, ns, true);
        return 0;
      },
      clock_res_get: function (id, out) { view().setBigUint64(out, 1000n, true); return 0; },
      sched_yield: function () { return 0; },
      proc_exit: function (code) { throw new Error("El programa C++ termino con exit(" + code + ")"); }
    };
  }

  function startCpp(base64) {
    var bin = atob(base64), bytes = new Uint8Array(bin.length);
    for (var i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
    var module = new WebAssembly.Module(bytes);
    var given = { lamez: cppImports(), wasi_snapshot_preview1: wasiImports() };
    var imports = {};
    WebAssembly.Module.imports(module).forEach(function (imp) {
      var group = given[imp.module] || {};
      imports[imp.module] = imports[imp.module] || {};
      if (imp.kind === "function") {
        imports[imp.module][imp.name] = group[imp.name] || function () {
          log("LAMez: funcion del sistema no disponible: " + imp.module + "." + imp.name);
          return 52;
        };
      }
    });
    wasm = new WebAssembly.Instance(module, imports);
    if (wasm.exports._initialize) wasm.exports._initialize();
    if (wasm.exports.lamez_start) wasm.exports.lamez_start();
  }

  var internal = /^(memory|_initialize|__.*|lamez_.*|_Z.*)$/;
  lamez.cppNames = function () {
    if (!wasm) return [];
    return Object.keys(wasm.exports).filter(function (n) {
      return typeof wasm.exports[n] === "function" && !internal.test(n);
    });
  };
  lamez.callCpp = function (name, args) {
    if (!wasm || typeof wasm.exports[name] !== "function" || internal.test(name)) {
      throw new Error("No hay una funcion C++ llamada '" + name + "'. Marcala con LAMEZ_EXPORT.");
    }
    var temps = [];
    var values = Array.prototype.map.call(args || [], function (a) {
      if (typeof a === "string") {
        var b = encoder.encode(a), p = wasm.exports.lamez_alloc(b.length + 1);
        mem().set(b, p); mem()[p + b.length] = 0; temps.push(p);
        return p;
      }
      if (typeof a === "boolean") return a ? 1 : 0;
      return a;
    });
    try {
      var r = wasm.exports[name].apply(null, values);
      return typeof r === "bigint" ? Number(r) : r;
    } finally {
      temps.forEach(function (p) { wasm.exports.lamez_free(p); });
    }
  };

  // ---------- Arranque ----------
  function loadScript(src) {
    return new Promise(function (ok, fail) {
      var s = document.createElement("script");
      s.src = src; s.onload = ok;
      s.onerror = function () { fail(new Error("No se pudo cargar " + src)); };
      document.head.appendChild(s);
    });
  }

  lamez.start = function (cfg) {
    if (cfg.wasm) {
      try { startCpp(cfg.wasm); }
      catch (e) { showError("error de C++", String(e && e.message || e)); }
    }
    if (!cfg.python) return;
    var base = cfg.pyodide.replace(/\/?$/, "/");
    var aviso = document.createElement("div");
    aviso.id = "lamez-cargando";
    aviso.textContent = "Cargando Python...";
    aviso.style.cssText = "position:fixed;left:10px;bottom:10px;padding:5px 10px;border-radius:8px;" +
      "background:rgba(0,0,0,.65);color:#fff;font:12px system-ui,sans-serif;z-index:2147483646";
    document.body.appendChild(aviso);
    function quitarAviso() { if (aviso.parentNode) aviso.parentNode.removeChild(aviso); }
    loadScript(base + "pyodide.js")
      .then(function () {
        // Python viene incluido; solo los paquetes extra (numpy, pandas...) se descargan si los usas
        return window.loadPyodide({ indexURL: base, packageBaseUrl: cfg.paquetes || undefined,
                                    stdout: log, stderr: log });
      })
      .then(function (py) {
        py.FS.mkdirTree("/home/pyodide/lamez_app");
        py.FS.writeFile("/home/pyodide/lamez_app/lamez.py", cfg.module);
        (cfg.files || []).forEach(function (f) {
          py.FS.writeFile("/home/pyodide/lamez_app/" + f[0], f[1]);
        });
        py.runPython("import sys; sys.path.insert(0, '/home/pyodide/lamez_app')");
        pyodide = py;
        py.runPython("from lamez import app, cpp, App");
        return py.loadPackagesFromImports(cfg.python).catch(function (e) {
          log("LAMez: no se pudo cargar un paquete de Python (" + (e && e.message || e) + ")");
        }).then(function () {
          return py.runPythonAsync(cfg.python, { filename: cfg.name || "programa.py" });
        });
      })
      .then(function () {
        quitarAviso();
        var queued = pendingPython; pendingPython = [];
        queued.forEach(runPython);
      })
      .catch(function (e) {
        quitarAviso();
        var msg = String(e && e.message || e);
        if (/fetch|No se pudo cargar/i.test(msg)) msg += "\nNo se pudo cargar Python (Pyodide). Si es una pagina web, revisa tu internet.";
        showError("error de Python", msg);
      });
  };
})();
