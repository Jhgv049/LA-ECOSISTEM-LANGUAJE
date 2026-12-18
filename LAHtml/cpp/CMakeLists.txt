cmake_minimum_required(VERSION 3.16)
project(lahtml_ejemplo CXX)
set(CMAKE_CXX_STANDARD 17)
include(FetchContent)
FetchContent_Declare(webview GIT_REPOSITORY https://github.com/webview/webview GIT_TAG 0.12.0)
FetchContent_MakeAvailable(webview)
add_executable(ejemplo ../ejemplos/ejemplo.cpp)
target_include_directories(ejemplo PRIVATE include)

# LAHtml usa la parte de CSS de LAStyle UI (lastyle_css.hpp): asi recibe sus mejoras solo.
# 1) Si LAStyle esta al lado (mismo repositorio), se usa esa carpeta.
# 2) Si no, se descarga la ultima version del repositorio de GitHub.
set(LASTYLE_INCLUDE "${CMAKE_CURRENT_SOURCE_DIR}/../../LAStyle/cpp/include" CACHE PATH "Carpeta con lastyle_css.hpp")
if(NOT EXISTS "${LASTYLE_INCLUDE}/lastyle_css.hpp")
  FetchContent_Declare(la_ecosystem GIT_REPOSITORY https://github.com/Jhgv049/LA-ECOSISTEM-LANGUAJE GIT_TAG main
                       GIT_SHALLOW TRUE)
  FetchContent_Populate(la_ecosystem)
  set(LASTYLE_INCLUDE "${la_ecosystem_SOURCE_DIR}/LAStyle/cpp/include")
endif()
message(STATUS "LAHtml: usando LAStyle UI de ${LASTYLE_INCLUDE}")
target_include_directories(ejemplo PRIVATE "${LASTYLE_INCLUDE}")
target_link_libraries(ejemplo PRIVATE webview::core)
if(MSVC)
  target_compile_options(ejemplo PRIVATE /utf-8)
endif()
configure_file(../ejemplos/pagina.lahtml pagina.lahtml COPYONLY)
configure_file(../ejemplos/estilo.lastyle estilo.lastyle COPYONLY)
configure_file(../ejemplos/estrella.svg estrella.svg COPYONLY)
