// LAStyle UI - parte compartida de CSS (.lastyle) para C++.
// La usan LAStyle UI y LAHtml: al actualizar LAStyle UI, los dos reciben las mejoras.
// Licencia MIT, Copyright (c) 2026 Jhgv049.
#pragma once
#include <cctype>
#include <filesystem>
#include <fstream>
#include <map>
#include <regex>
#include <set>
#include <sstream>
#include <stdexcept>
#include <string>

namespace lastyle {

inline std::string escape(const std::string& s) {
    std::string out;
    for (char c : s) {
        if (c == '&') out += "&amp;";
        else if (c == '<') out += "&lt;";
        else if (c == '>') out += "&gt;";
        else if (c == '"') out += "&quot;";
        else out += c;
    }
    return out;
}

inline std::string js_string(const std::string& s) {
    static const char* hex = "0123456789abcdef";
    std::string out = "\"";
    for (unsigned char c : s) {
        if (c == '"' || c == '\\') { out += '\\'; out += static_cast<char>(c); }
        else if (c < 32) { out += "\\u00"; out += hex[c >> 4]; out += hex[c & 15]; }
        else if (c == '<') out += "\\u003c";
        else out += static_cast<char>(c);
    }
    return out + "\"";
}

namespace css {


inline std::string read_file(const std::filesystem::path& p) {
    std::ifstream file(p, std::ios::binary);
    if (!file) throw std::runtime_error("No se pudo abrir " + p.u8string());
    std::ostringstream data;
    data << file.rdbuf();
    return data.str();
}

inline std::string base64(const std::string& in) {
    static const char* t = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
    std::string out;
    size_t i = 0;
    for (; i + 2 < in.size(); i += 3) {
        unsigned n = (unsigned char)in[i] << 16 | (unsigned char)in[i + 1] << 8 | (unsigned char)in[i + 2];
        out += t[n >> 18]; out += t[(n >> 12) & 63]; out += t[(n >> 6) & 63]; out += t[n & 63];
    }
    if (i + 1 == in.size()) {
        unsigned n = (unsigned char)in[i] << 16;
        out += t[n >> 18]; out += t[(n >> 12) & 63]; out += "==";
    } else if (i + 2 == in.size()) {
        unsigned n = (unsigned char)in[i] << 16 | (unsigned char)in[i + 1] << 8;
        out += t[n >> 18]; out += t[(n >> 12) & 63]; out += t[(n >> 6) & 63]; out += '=';
    }
    return out;
}

inline std::string mime(std::string ext) {
    for (auto& c : ext) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    static const std::map<std::string, std::string> tipos = {
        {".png", "image/png"}, {".jpg", "image/jpeg"}, {".jpeg", "image/jpeg"}, {".gif", "image/gif"},
        {".svg", "image/svg+xml"}, {".webp", "image/webp"}, {".bmp", "image/bmp"}, {".ico", "image/x-icon"},
        {".woff", "font/woff"}, {".woff2", "font/woff2"}, {".ttf", "font/ttf"}, {".otf", "font/otf"},
        {".mp3", "audio/mpeg"}, {".wav", "audio/wav"}, {".ogg", "audio/ogg"}, {".mp4", "video/mp4"},
        {".css", "text/css"}, {".lastyle", "text/css"}};
    auto it = tipos.find(ext);
    return it == tipos.end() ? "application/octet-stream" : it->second;
}

// Si valor es una ruta de tu computadora que existe, devuelve la ruta completa; si no, vacio.
inline std::filesystem::path local_path(const std::string& value, const std::filesystem::path& base) {
    std::string v = value;
    while (!v.empty() && std::isspace(static_cast<unsigned char>(v.front()))) v.erase(0, 1);
    while (!v.empty() && std::isspace(static_cast<unsigned char>(v.back()))) v.pop_back();
    if (v.empty() || v[0] == '#' || v.rfind("data:", 0) == 0 || v.rfind("//", 0) == 0) return {};
    static const std::regex scheme("^[a-zA-Z][a-zA-Z0-9+.-]*:(?![\\\\/])");
    if (std::regex_search(v, scheme)) return {};  // https:, mailto:...
    std::filesystem::path p = std::filesystem::u8path(v.substr(0, v.find_first_of("?#")));
    if (p.is_relative()) p = base / p;
    std::error_code ec;
    if (!std::filesystem::is_regular_file(p, ec)) return {};
    return std::filesystem::weakly_canonical(p, ec);
}

inline std::string file_url(const std::filesystem::path& p) {
    std::string path = p.generic_u8string();
    static const char* hex = "0123456789ABCDEF";
    std::string out;
    for (unsigned char c : path) {
        if (std::isalnum(c) || c == '/' || c == '-' || c == '_' || c == '.' || c == '~' || c == ':') out += static_cast<char>(c);
        else { out += '%'; out += hex[c >> 4]; out += hex[c & 15]; }
    }
    return (out.rfind("/", 0) == 0 ? "file://" : "file:///") + out;
}

inline long long mtime(const std::filesystem::path& p) {
    std::error_code ec;
    auto t = std::filesystem::last_write_time(p, ec);
    return ec ? -1 : static_cast<long long>(t.time_since_epoch().count());
}

inline bool is_font(std::string ext) {
    for (auto& c : ext) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return ext == ".woff" || ext == ".woff2" || ext == ".ttf" || ext == ".otf" || ext == ".eot";
}

// Imagenes, audio y video: enlace directo al archivo (sin limite de tamano).
// Fuentes: dentro de la pagina (el motor no deja cargarlas de otra carpeta).
inline std::string link(const std::string& value, const std::filesystem::path& base,
                        std::set<std::filesystem::path>* watch = nullptr) {
    std::filesystem::path p = local_path(value, base);
    if (p.empty()) return value;
    if (watch) watch->insert(p);
    if (is_font(p.extension().u8string()))
        return "data:" + mime(p.extension().u8string()) + ";base64," + base64(read_file(p));
    return file_url(p) + "?v=" + std::to_string(mtime(p));
}

// Agrega la version -webkit- de las propiedades que algunos motores aun necesitan.
inline std::string prefixes(const std::string& css) {
    static const std::regex re(
        R"((^|[;{\s])(backdrop-filter|mask-image|mask-size|mask-position|mask-repeat|mask|user-select|appearance|background-clip|text-size-adjust|box-decoration-break|text-stroke|text-fill-color|line-clamp)(\s*:\s*)([^;}]+))");
    return std::regex_replace(css, re, "$1-webkit-$2$3$4; $2$3$4");
}

inline std::string process_css(const std::string& css, const std::filesystem::path& base,
                               std::set<std::filesystem::path>* watch = nullptr) {
    static const std::regex url(R"(url\(\s*(['"]?)([^'")]+)\1\s*\))", std::regex::icase);
    std::string out;
    size_t last = 0;
    for (auto it = std::sregex_iterator(css.begin(), css.end(), url); it != std::sregex_iterator(); ++it) {
        out += css.substr(last, it->position() - last);
        out += "url(\"" + link((*it)[2].str(), base, watch) + "\")";
        last = it->position() + it->length();
    }
    return prefixes(out + css.substr(last));
}

// CSS opcional (app.normalize()) para que los controles se vean igual en todos los sistemas
inline const char* normalize_css() {
    return "*,*::before,*::after{box-sizing:border-box}"
           "html{-webkit-text-size-adjust:100%;text-size-adjust:100%}"
           "body{margin:0;-webkit-font-smoothing:antialiased}"
           "button,input,select,textarea{font:inherit;color:inherit;margin:0}"
           "img,video,canvas,svg{display:block;max-width:100%}";
}

// <link rel="stylesheet" href="estilo.lastyle"> (o .css) de tu carpeta -> <style> con su CSS.
inline std::string include_links(const std::string& doc, const std::filesystem::path& folder,
                                 std::set<std::filesystem::path>* watch = nullptr) {
    static const std::regex tag(R"(<link\b[^>]*>)", std::regex::icase);
    static const std::regex attr(R"re(([\w:-]+)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+)))re");
    std::string out;
    size_t last = 0;
    for (auto it = std::sregex_iterator(doc.begin(), doc.end(), tag); it != std::sregex_iterator(); ++it) {
        std::string t = it->str(), rel, href;
        for (auto a = std::sregex_iterator(t.begin(), t.end(), attr); a != std::sregex_iterator(); ++a) {
            std::string name = (*a)[1].str();
            for (auto& c : name) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
            std::string v = (*a)[3].matched ? (*a)[3].str() : (*a)[4].matched ? (*a)[4].str() : (*a)[5].str();
            if (name == "rel") rel = v;
            if (name == "href") href = v;
        }
        std::string low = href.substr(0, href.find('?'));
        for (auto& c : low) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        for (auto& c : rel) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        bool sheet = rel.find("stylesheet") != std::string::npos &&
                     ((low.size() > 8 && low.compare(low.size() - 8, 8, ".lastyle") == 0) ||
                      (low.size() > 4 && low.compare(low.size() - 4, 4, ".css") == 0));
        std::filesystem::path p = sheet ? local_path(href, folder) : std::filesystem::path();
        out += doc.substr(last, it->position() - last);
        if (p.empty()) {
            out += t;
        } else {
            if (watch) watch->insert(p);
            std::string text = read_file(p);
            if (text.rfind("\xEF\xBB\xBF", 0) == 0) text.erase(0, 3);
            std::string c = process_css(text, p.parent_path(), watch);
            for (size_t q = c.find("</"); q != std::string::npos; q = c.find("</", q + 3)) c.replace(q, 2, "<\\/");
            out += "<style data-lastyle=\"" + escape(p.u8string()) + "\">\n" + c + "\n</style>";
        }
        last = it->position() + it->length();
    }
    return out + doc.substr(last);
}

// Agrega <base> para que las rutas relativas del HTML se busquen en 'folder'.
inline std::string with_base(const std::string& doc, const std::filesystem::path& folder) {
    static const std::regex has_base(R"(<base\b)", std::regex::icase);
    if (std::regex_search(doc, has_base)) return doc;
    std::string tag = "<base href=\"" + escape(file_url(std::filesystem::absolute(folder))) + "/\">";
    static const std::regex head(R"(<head\b[^>]*>)", std::regex::icase);
    std::smatch m;
    if (std::regex_search(doc, m, head)) {
        size_t pos = static_cast<size_t>(m.position()) + m.length();
        return doc.substr(0, pos) + tag + doc.substr(pos);
    }
    return tag + doc;
}

// Archivos de tu carpeta usados por imagenes, audios y videos del HTML (para vigilarlos).
inline std::set<std::filesystem::path> files_in_html(const std::string& doc, const std::filesystem::path& folder) {
    static const std::regex tag(R"(<(?:img|video|audio|source|embed|track)\b[^>]*>)", std::regex::icase);
    static const std::regex attr(R"re(\b(src|poster)\s*=\s*("([^"]*)"|'([^']*)'|([^\s>]+)))re", std::regex::icase);
    std::set<std::filesystem::path> out;
    for (auto it = std::sregex_iterator(doc.begin(), doc.end(), tag); it != std::sregex_iterator(); ++it) {
        std::string t = it->str();
        for (auto a = std::sregex_iterator(t.begin(), t.end(), attr); a != std::sregex_iterator(); ++a) {
            std::string v = (*a)[3].matched ? (*a)[3].str() : (*a)[4].matched ? (*a)[4].str() : (*a)[5].str();
            std::filesystem::path p = local_path(v, folder);
            if (!p.empty()) out.insert(p);
        }
    }
    return out;
}

// Ultima fecha de cambio de cada archivo (para la recarga en vivo).
inline std::map<std::filesystem::path, long long> dates(const std::set<std::filesystem::path>& files) {
    std::map<std::filesystem::path, long long> out;
    for (const auto& p : files) out[p] = mtime(p);
    return out;
}

// JavaScript que vuelve a poner el CSS de cada <style data-lastyle="ruta"> (recarga en vivo).
inline std::string js_update_links(const std::set<std::filesystem::path>& files,
                                   std::set<std::filesystem::path>* watch = nullptr) {
    std::string js;
    for (const auto& p : files) {
        std::string text;
        try {
            text = read_file(p);
        } catch (const std::exception&) {
            continue;
        }
        if (text.rfind("\xEF\xBB\xBF", 0) == 0) text.erase(0, 3);
        std::string c = process_css(text, p.parent_path(), watch);
        js += "document.querySelectorAll('style[data-lastyle]').forEach(function(s){if(s.getAttribute('data-lastyle')===" +
              js_string(p.u8string()) + ")s.textContent=" + js_string(c) + ";});";
    }
    return js;
}

// JavaScript que vuelve a cargar las imagenes, audios y videos que usan esos archivos.
inline std::string js_refresh_files(const std::set<std::filesystem::path>& files) {
    std::string list = "[";
    for (const auto& p : files) list += (list.size() > 1 ? "," : "") + js_string(file_url(p));
    list += "]";
    return "(function(u){var t=Date.now();document.querySelectorAll('img[src],video[src],audio[src],source[src],"
           "video[poster]').forEach(function(e){['src','poster'].forEach(function(a){var v=e.getAttribute(a);"
           "if(!v)return;var abs=new URL(v,document.baseURI).href.split('?')[0];if(u.indexOf(abs)>=0)"
           "e.setAttribute(a,abs+'?v='+t);});});})(" + list + ");";
}

}  // namespace css
}  // namespace lastyle
