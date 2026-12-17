// Parte fija de LAMez UI que se compila junto a tu C++. Licencia MIT, Jhgv049.
#include <cstdlib>
#include "lamez.hpp"

// Tu main(), si lo tienes, se ejecuta al abrir la pagina.
extern "C" int lamez_main_simple() __asm__("main") __attribute__((weak));
extern "C" int __main_argc_argv(int, char**) __attribute__((weak));

LAMEZ_EXPORT void lamez_start() {
    static char nombre[] = "lamez";
    char* args[] = {nombre, nullptr};
    if (__main_argc_argv) __main_argc_argv(1, args);
    else if (lamez_main_simple) lamez_main_simple();
}

LAMEZ_EXPORT void lamez_callback(int id, double arg) {
    auto& list = lamez::callbacks();
    if (id >= 0 && static_cast<size_t>(id) < list.size() && list[id]) list[id](arg);
}

LAMEZ_EXPORT void* lamez_alloc(int size) { return std::malloc(static_cast<size_t>(size)); }
LAMEZ_EXPORT void lamez_free(void* p) { std::free(p); }
