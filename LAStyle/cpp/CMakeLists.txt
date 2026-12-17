cmake_minimum_required(VERSION 3.16)
project(lastyle_ejemplo CXX)
set(CMAKE_CXX_STANDARD 17)

# En Mac y Linux, usar Chromium (Qt WebEngine) si Qt 6 esta instalado: se ve igual que en Windows.
option(LASTYLE_CHROMIUM "Usar Chromium (Qt WebEngine) en Mac y Linux si esta instalado" ON)

add_executable(ejemplo ../ejemplos/ejemplo.cpp)
target_include_directories(ejemplo PRIVATE include)

if(NOT WIN32 AND LASTYLE_CHROMIUM)
  find_package(Qt6 QUIET COMPONENTS Widgets WebEngineWidgets)
endif()

if(Qt6WebEngineWidgets_FOUND)
  message(STATUS "LAStyle UI: motor Chromium (Qt WebEngine)")
  target_compile_definitions(ejemplo PRIVATE LASTYLE_QT)
  target_link_libraries(ejemplo PRIVATE Qt6::Widgets Qt6::WebEngineWidgets)
else()
  message(STATUS "LAStyle UI: motor del sistema (WebView2 en Windows, WebKit en Mac y Linux)")
  include(FetchContent)
  FetchContent_Declare(webview GIT_REPOSITORY https://github.com/webview/webview GIT_TAG 0.12.0)
  FetchContent_MakeAvailable(webview)
  target_link_libraries(ejemplo PRIVATE webview::core)
endif()

if(MSVC)
  target_compile_options(ejemplo PRIVATE /utf-8)
endif()
configure_file(../ejemplos/estilo.lastyle estilo.lastyle COPYONLY)
configure_file(../ejemplos/estrella.svg estrella.svg COPYONLY)
