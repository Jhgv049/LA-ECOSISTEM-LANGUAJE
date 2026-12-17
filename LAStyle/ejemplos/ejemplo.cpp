#include <string>
#include "lastyle.hpp"

int main() {
    lastyle::App app("LAStyle UI en C++", 520, 560);
    app.style_file("estilo.lastyle");              // su url("estrella.svg") se carga sola

    auto& tarjeta = app.add("div", "", "tarjeta");
    tarjeta.add("div", "", "logo");
    tarjeta.add("h1", "Hola desde C++");
    auto& nombre = tarjeta.add("input").attr("type", "text").attr("placeholder", "Escribe tu nombre");
    auto& saludo = tarjeta.add("p");

    tarjeta.add("button", "Saludar").on_click([&] {
        std::string texto = nombre.value();         // nuevo: leer lo que escribio el usuario
        saludo.set_text(texto.empty() ? "Escribe tu nombre primero" : "¡Hola, " + texto + "!");
    });
    tarjeta.add_html("<p class=\"nota\">Esto es <b>HTML escrito tal cual</b> y tambien lleva CSS.</p>");
    app.run();
}
