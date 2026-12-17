#include <string>
#include "lastyle.hpp"

int main() {
    lastyle::App app("LAStyle UI en C++", 640, 480);
    app.style_file("estilo.lastyle");
    auto& tarjeta = app.add("div", "", "tarjeta");
    tarjeta.add("h1", "Hola desde LAStyle UI");
    auto& contador = tarjeta.add("p", "Clics: 0");
    int clics = 0;
    tarjeta.add("button", "Haz clic").on_click([&] {
        contador.set_text("Clics: " + std::to_string(++clics));
    });
    app.run();
}
