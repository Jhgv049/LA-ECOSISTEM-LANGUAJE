#include <algorithm>
#include <cctype>
#include <string>
#include "lahtml.hpp"

int main() {
    lahtml::App app("LAHtml en C++", 520, 620);
    app.load("pagina.lahtml");
    app.style_file("estilo.lastyle");
    int clics = 0;

    app.on_click("#saludar", [&] {
        std::string nombre = app.value("nombre");
        if (nombre.empty()) {
            app.set_text("#saludo", "Escribe tu nombre primero");
            app.add_class("#saludo", "vacio");
            return;
        }
        std::string texto = "¡Hola, " + nombre + "!";
        if (app.value("mayusculas") == "true")
            std::transform(texto.begin(), texto.end(), texto.begin(),
                           [](unsigned char c) { return static_cast<char>(std::toupper(c)); });
        app.remove_class("#saludo", "vacio");
        app.set_text("#saludo", texto);
    });

    app.on_click("#sumar", [&] { app.set_text("#contador", std::to_string(++clics)); });
    app.run();
}
