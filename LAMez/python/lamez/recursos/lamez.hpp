// LAMez UI para C++: HTML + CSS + Python + C++ en el mismo archivo. Licencia MIT, Jhgv049.
// Se compila a WebAssembly con: python -m lamez run archivo.cpp
#pragma once
#include <cstdlib>
#include <functional>
#include <sstream>
#include <string>
#include <type_traits>
#include <vector>

// Marca una funcion para que Python (y la pagina) la pueda usar: cpp.nombre(...)
#define LAMEZ_EXPORT extern "C" __attribute__((visibility("default")))

// Partes de otros lenguajes. LAMez las lee al construir; para C++ no hacen nada.
#define LAMEZ_HTML(...) static_assert(true, "lamez")
#define LAMEZ_STYLE(...) static_assert(true, "lamez")
#define LAMEZ_STYLE_FILE(...) static_assert(true, "lamez")
#define LAMEZ_PYTHON(...) static_assert(true, "lamez")
#define LAMEZ_WINDOW(...) static_assert(true, "lamez")

namespace lamez {
namespace js {
#define LAMEZ_IMPORT(name) extern "C" __attribute__((import_module("lamez"), import_name(#name)))
LAMEZ_IMPORT(log) void lamez_js_log(const char*, int);
LAMEZ_IMPORT(set_text) void lamez_js_set_text(const char*, int, const char*, int);
LAMEZ_IMPORT(set_html) void lamez_js_set_html(const char*, int, const char*, int);
LAMEZ_IMPORT(set_value) void lamez_js_set_value(const char*, int, const char*, int);
LAMEZ_IMPORT(set_checked) void lamez_js_set_checked(const char*, int, int);
LAMEZ_IMPORT(set_attr) void lamez_js_set_attr(const char*, int, const char*, int, const char*, int);
LAMEZ_IMPORT(add_class) void lamez_js_add_class(const char*, int, const char*, int);
LAMEZ_IMPORT(remove_class) void lamez_js_remove_class(const char*, int, const char*, int);
LAMEZ_IMPORT(value) int lamez_js_value(const char*, int);
LAMEZ_IMPORT(result_copy) void lamez_js_result_copy(char*);
LAMEZ_IMPORT(on) void lamez_js_on(const char*, int, const char*, int, int);
LAMEZ_IMPORT(every_frame) void lamez_js_every_frame(int);
LAMEZ_IMPORT(key_down) int lamez_js_key_down(const char*, int);
LAMEZ_IMPORT(clear) void lamez_js_clear(const char*, int, const char*, int);
LAMEZ_IMPORT(rect) void lamez_js_rect(const char*, int, double, double, double, double, const char*, int);
LAMEZ_IMPORT(circle) void lamez_js_circle(const char*, int, double, double, double, const char*, int);
LAMEZ_IMPORT(line) void lamez_js_line(const char*, int, double, double, double, double, const char*, int, double);
LAMEZ_IMPORT(text) void lamez_js_text(const char*, int, double, double, const char*, int, const char*, int, double);
LAMEZ_IMPORT(python) void lamez_js_python(const char*, int);
LAMEZ_IMPORT(reload) void lamez_js_reload();
#undef LAMEZ_IMPORT
}  // namespace js

inline std::vector<std::function<void(double)>>& callbacks() {
    static std::vector<std::function<void(double)>> list;
    return list;
}

inline int len(const std::string& s) { return static_cast<int>(s.size()); }

// Convierte numeros a texto sin ceros de mas (3.5 -> "3.5", 4.0 -> "4")
template <typename T>
std::string to_text(const T& v) {
    if constexpr (std::is_same_v<T, bool>) {
        return v ? "true" : "false";
    } else if constexpr (std::is_arithmetic_v<T>) {
        std::ostringstream out;
        out << v;
        return out.str();
    } else {
        return std::string(v);
    }
}

// --- Consola ---
inline void log(const std::string& t) { js::lamez_js_log(t.data(), len(t)); }

// --- Cambiar la pagina ---
template <typename T>
void set_text(const std::string& sel, const T& text) {
    std::string t = to_text(text);
    js::lamez_js_set_text(sel.data(), len(sel), t.data(), len(t));
}
inline void set_html(const std::string& sel, const std::string& h) { js::lamez_js_set_html(sel.data(), len(sel), h.data(), len(h)); }
template <typename T>
void set_value(const std::string& sel, const T& v) {
    if constexpr (std::is_same_v<T, bool>) {
        js::lamez_js_set_checked(sel.data(), len(sel), v ? 1 : 0);
    } else {
        std::string t = to_text(v);
        js::lamez_js_set_value(sel.data(), len(sel), t.data(), len(t));
    }
}
inline void set_attr(const std::string& sel, const std::string& name, const std::string& v) {
    js::lamez_js_set_attr(sel.data(), len(sel), name.data(), len(name), v.data(), len(v));
}
inline void add_class(const std::string& sel, const std::string& c) { js::lamez_js_add_class(sel.data(), len(sel), c.data(), len(c)); }
inline void remove_class(const std::string& sel, const std::string& c) { js::lamez_js_remove_class(sel.data(), len(sel), c.data(), len(c)); }

// Valor de un input por id o name. Casillas: "true" o "false".
inline std::string value(const std::string& name) {
    int n = js::lamez_js_value(name.data(), len(name));
    std::string out(static_cast<size_t>(n), '\0');
    if (n > 0) js::lamez_js_result_copy(&out[0]);
    return out;
}
inline double number(const std::string& name) { return std::atof(value(name).c_str()); }

// --- Eventos ---
inline void on(const std::string& sel, const std::string& event, std::function<void()> fn) {
    callbacks().push_back([fn](double) { fn(); });
    js::lamez_js_on(sel.data(), len(sel), event.data(), len(event), static_cast<int>(callbacks().size() - 1));
}
inline void on_click(const std::string& sel, std::function<void()> fn) { on(sel, "click", std::move(fn)); }

// --- Juegos ---
// fn recibe los segundos desde el cuadro anterior
inline void every_frame(std::function<void(double)> fn) {
    callbacks().push_back(std::move(fn));
    js::lamez_js_every_frame(static_cast<int>(callbacks().size() - 1));
}
inline bool key_down(const std::string& key) { return js::lamez_js_key_down(key.data(), len(key)) != 0; }
inline void clear(const std::string& canvas, const std::string& color = "") {
    js::lamez_js_clear(canvas.data(), len(canvas), color.data(), len(color));
}
inline void rect(const std::string& canvas, double x, double y, double w, double h, const std::string& color = "black") {
    js::lamez_js_rect(canvas.data(), len(canvas), x, y, w, h, color.data(), len(color));
}
inline void circle(const std::string& canvas, double x, double y, double r, const std::string& color = "black") {
    js::lamez_js_circle(canvas.data(), len(canvas), x, y, r, color.data(), len(color));
}
inline void line(const std::string& canvas, double x1, double y1, double x2, double y2,
                 const std::string& color = "black", double width = 2) {
    js::lamez_js_line(canvas.data(), len(canvas), x1, y1, x2, y2, color.data(), len(color), width);
}
template <typename T>
void text(const std::string& canvas, double x, double y, const T& t, const std::string& color = "black", double size = 20) {
    std::string s = to_text(t);
    js::lamez_js_text(canvas.data(), len(canvas), x, y, s.data(), len(s), color.data(), len(color), size);
}

// --- Volver a leer tus archivos y recargar la ventana ---
inline void reload() { js::lamez_js_reload(); }

// --- Python desde C++ ---
inline void python(const std::string& code) { js::lamez_js_python(code.data(), len(code)); }

}  // namespace lamez
