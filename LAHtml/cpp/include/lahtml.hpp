// LAHtml: HTML y CSS (LAStyle incluido) para programas en C++17 (usa webview/webview).
#pragma once
#include <cctype>
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <system_error>
#include <atomic>
#include <cstdint>
#include <mutex>
#include <regex>
#include <chrono>
#include <set>
#include <thread>
#include <vector>
#include "lastyle_css.hpp"  // la parte de CSS de LAStyle UI (se actualiza con LAStyle UI)
#ifndef LAHTML_NO_WINDOW
#include "webview/webview.h"
#endif

namespace lahtml {
namespace detail {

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

inline std::string read_file(const std::filesystem::path& p) {
    std::ifstream file(p, std::ios::binary);
    if (!file) throw std::runtime_error("No se pudo abrir " + p.u8string());
    std::ostringstream data;
    data << file.rdbuf();
    std::string s = data.str();
    if (s.rfind("\xEF\xBB\xBF", 0) == 0) s.erase(0, 3);
    return s;
}

inline std::string file_url(const std::filesystem::path& p) {
    std::string path = std::filesystem::absolute(p).generic_u8string();
    static const char* hex = "0123456789ABCDEF";
    std::string out;
    for (unsigned char c : path) {
        if (std::isalnum(c) || c == '/' || c == '-' || c == '_' || c == '.' || c == '~' || c == ':')
            out += static_cast<char>(c);
        else { out += '%'; out += hex[c >> 4]; out += hex[c & 15]; }
    }
    return (out.rfind("/", 0) == 0 ? "file://" : "file:///") + out;
}

// Lee el mensaje de un evento: [indice, {"clave": "valor" | true | false, ...}]
class EventParser {
public:
    explicit EventParser(const std::string& s) : s_(s) {}
    bool parse(size_t& index, std::map<std::string, std::string>& values) {
        if (!eat('[')) return false;
        ws();
        size_t start = i_;
        while (i_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[i_]))) ++i_;
        if (start == i_) return false;
        index = std::stoul(s_.substr(start, i_ - start));
        if (!eat(',') || !eat('{')) return false;
        values.clear();
        if (eat('}')) return eat(']');
        do {
            std::string key, value;
            if (!str(key) || !eat(':')) return false;
            ws();
            if (s_.compare(i_, 4, "true") == 0) { value = "true"; i_ += 4; }
            else if (s_.compare(i_, 5, "false") == 0) { value = "false"; i_ += 5; }
            else if (!str(value)) return false;
            values[key] = value;
        } while (eat(','));
        return eat('}') && eat(']');
    }

private:
    void ws() { while (i_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[i_]))) ++i_; }
    bool eat(char c) { ws(); if (i_ < s_.size() && s_[i_] == c) { ++i_; return true; } return false; }
    static void utf8(std::string& out, unsigned cp) {
        if (cp < 0x80) out += static_cast<char>(cp);
        else if (cp < 0x800) { out += static_cast<char>(0xC0 | (cp >> 6)); out += static_cast<char>(0x80 | (cp & 63)); }
        else if (cp < 0x10000) { out += static_cast<char>(0xE0 | (cp >> 12)); out += static_cast<char>(0x80 | ((cp >> 6) & 63)); out += static_cast<char>(0x80 | (cp & 63)); }
        else { out += static_cast<char>(0xF0 | (cp >> 18)); out += static_cast<char>(0x80 | ((cp >> 12) & 63)); out += static_cast<char>(0x80 | ((cp >> 6) & 63)); out += static_cast<char>(0x80 | (cp & 63)); }
    }
    bool hex4(unsigned& v) {
        if (i_ + 4 > s_.size()) return false;
        v = std::stoul(s_.substr(i_, 4), nullptr, 16);
        i_ += 4;
        return true;
    }
    bool str(std::string& out) {
        if (!eat('"')) return false;
        while (i_ < s_.size()) {
            char c = s_[i_++];
            if (c == '"') return true;
            if (c != '\\') { out += c; continue; }
            if (i_ >= s_.size()) return false;
            char e = s_[i_++];
            switch (e) {
                case 'n': out += '\n'; break;
                case 't': out += '\t'; break;
                case 'r': out += '\r'; break;
                case 'b': out += '\b'; break;
                case 'f': out += '\f'; break;
                case 'u': {
                    unsigned cp;
                    if (!hex4(cp)) return false;
                    if (cp >= 0xD800 && cp < 0xDC00 && s_.compare(i_, 2, "\\u") == 0) {
                        i_ += 2;
                        unsigned lo;
                        if (!hex4(lo)) return false;
                        cp = 0x10000 + ((cp - 0xD800) << 10) + (lo - 0xDC00);
                    }
                    utf8(out, cp);
                    break;
                }
                default: out += e;
            }
        }
        return false;
    }
    const std::string& s_;
    size_t i_ = 0;
};

inline const char* script_template() {
    return R"LAHTML((function () {
  if (window.__lahtml_ok) return;
  window.__lahtml_ok = true;
  window.__lahtml_all = function (s) {
    return Array.prototype.slice.call(document.querySelectorAll(s));
  };
  function valores() {
    var o = {};
    window.__lahtml_all('input,textarea,select').forEach(function (e) {
      if (e.type === 'radio') {
        if (e.name && (e.checked || !(e.name in o))) o[e.name] = e.checked ? e.value : '';
        if (e.id) o[e.id] = e.checked;
        return;
      }
      var k = e.id || e.name;
      if (!k) return;
      o[k] = e.type === 'checkbox' ? e.checked : e.value;
    });
    return o;
  }
  var css = __STYLES__;
  if (css) {
    var poner = function () {
      var st = document.createElement('style');
      st.setAttribute('data-lahtml', '');
      st.textContent = css;
      (document.head || document.documentElement).appendChild(st);
    };
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', poner);
    else poner();
  }
  var h = __HANDLERS__;
  h.forEach(function (x, i) {
    document.addEventListener(x[1], function (ev) {
      var t = ev.target && ev.target.closest ? ev.target.closest(x[0]) : null;
      if (!t) return;
      if (x[1] === 'submit') ev.preventDefault();
      __SEND__(i, valores());
    }, true);
  });
})();
)LAHTML";
}

inline std::string replace(std::string s, const std::string& from, const std::string& to) {
    size_t p = s.find(from);
    if (p != std::string::npos) s.replace(p, from.size(), to);
    return s;
}

}  // namespace detail

class App {
public:
    explicit App(std::string title = "LAHtml", int width = 800, int height = 600)
        : title_(std::move(title)), width_(width), height_(height), base_(std::filesystem::current_path()) {}
    App(const App&) = delete;
    App& operator=(const App&) = delete;

    // --- Contenido ---
    // Carga un archivo .lahtml o .html; imagenes, CSS y JS con rutas relativas funcionan.
    void load(const std::string& path) {
        std::filesystem::path p = std::filesystem::absolute(std::filesystem::u8path(path));
        if (!std::filesystem::is_regular_file(p)) throw std::runtime_error("No existe el archivo: " + path);
        path_ = p;
        code_.clear();
    }
    // HTML escrito en el codigo. Las imagenes y archivos con rutas relativas se buscan en la
    // carpeta actual (o la que pongas con set_base).
    void html(const std::string& code) { path_.clear(); code_ = code; }
    void set_base(const std::string& folder) { base_ = std::filesystem::absolute(std::filesystem::u8path(folder)); }

    // --- CSS (LAStyle UI incluido) ---
    // Tambien puedes enlazar un .lastyle en el HTML: <link rel="stylesheet" href="estilo.lastyle">
    void style(const std::string& css) { styles_.push_back({"", css}); }
    void style_file(const std::string& path) {
        std::filesystem::path p = std::filesystem::u8path(path);
        if (!std::filesystem::is_regular_file(p)) p = (path_.empty() ? base_ : path_.parent_path()) / p;
        p = std::filesystem::absolute(p);
        detail::read_file(p);  // avisa ya si no existe
        styles_.push_back({p, ""});
    }
    // CSS base opcional para que botones, campos y textos se vean igual en todos los sistemas.
    void normalize() { styles_.insert(styles_.begin(), {"", lastyle::css::normalize_css()}); }
    // Recarga en vivo de tus .lastyle e imagenes (activada por defecto).
    void set_live(bool on) { live_ = on; }

    std::string css() {
        std::string all;
        for (const auto& st : styles_) {
            if (st.file.empty()) {
                all += lastyle::css::process_css(st.css, base_, &watch_) + "\n";
                continue;
            }
            watch_.insert(st.file);
            std::string text;
            try {
                text = detail::read_file(st.file);
            } catch (const std::exception&) {
                continue;
            }
            if (text.rfind("\xEF\xBB\xBF", 0) == 0) text.erase(0, 3);
            all += lastyle::css::process_css(text, st.file.parent_path(), &watch_) + "\n";
        }
        for (size_t q = all.find("</"); q != std::string::npos; q = all.find("</", q + 3)) all.replace(q, 2, "<\\/");
        return all;
    }

    // La pagina completa, ya preparada (enlaces .lastyle incluidos, CSS y rutas de tu carpeta).
    std::string page() {
        std::filesystem::path folder = path_.empty() ? base_ : path_.parent_path();
        std::string doc = path_.empty() ? code_ : detail::read_file(path_);
        doc = lastyle::css::include_links(doc, folder, &watch_);
        std::string style = "<style id=\"lahtml-css\">\n" + css() + "\n</style>";
        std::string low = doc;
        for (auto& c : low) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
        size_t head = low.find("</head>");
        doc = head == std::string::npos ? style + doc : doc.substr(0, head) + style + doc.substr(head);
        links_.clear();
        static const std::regex mark(R"re(<style data-lastyle="([^"]+)")re");
        for (auto it = std::sregex_iterator(doc.begin(), doc.end(), mark); it != std::sregex_iterator(); ++it)
            links_.insert(std::filesystem::u8path(unescape((*it)[1].str())));
        for (const auto& f : lastyle::css::files_in_html(doc, folder)) watch_.insert(f);
        return lastyle::css::with_base(doc, folder);
    }

    // --- Eventos ---
    void on(const std::string& selector, const std::string& event, std::function<void()> fn) {
        handlers_.push_back({selector, event, std::move(fn)});
    }
    void on_click(const std::string& selector, std::function<void()> fn) { on(selector, "click", std::move(fn)); }
    // Valor de un input por id o name. Casillas: "true" o "false".
    std::string value(const std::string& name) const {
        auto it = values_.find(key(name));
        return it == values_.end() ? "" : it->second;
    }

    // --- Cambiar la pagina ---
    void set_text(const std::string& sel, const std::string& text) { each(sel, "e.textContent=" + detail::js_string(text)); }
    void set_html(const std::string& sel, const std::string& code) { each(sel, "e.innerHTML=" + detail::js_string(code)); }
    void set_value(const std::string& sel, const std::string& v) { values_[key(sel)] = v; each(sel, "e.value=" + detail::js_string(v)); }
    void set_checked(const std::string& sel, bool v) { values_[key(sel)] = v ? "true" : "false"; each(sel, std::string("e.checked=") + (v ? "true" : "false")); }
    void set_attr(const std::string& sel, const std::string& name, const std::string& v) { each(sel, "e.setAttribute(" + detail::js_string(name) + "," + detail::js_string(v) + ")"); }
    void add_class(const std::string& sel, const std::string& name) { each(sel, "e.classList.add(" + detail::js_string(name) + ")"); }
    void remove_class(const std::string& sel, const std::string& name) { each(sel, "e.classList.remove(" + detail::js_string(name) + ")"); }

    std::string script() const {
        std::string handlers = "[";
        for (size_t i = 0; i < handlers_.size(); ++i) {
            if (i) handlers += ",";
            handlers += "[" + detail::js_string(handlers_[i].selector) + "," + detail::js_string(handlers_[i].event) + "]";
        }
        handlers += "]";
        std::string s = detail::script_template();
        s = detail::replace(s, "__STYLES__", "\"\"");  // el CSS ya va dentro de la pagina
        s = detail::replace(s, "__HANDLERS__", handlers);
        s = detail::replace(s, "__SEND__", "window.__lahtml_event");
        std::string pending;
        for (const auto& js : pending_) pending += js + ";";
        if (!pending.empty())
            s += "document.addEventListener('DOMContentLoaded',function(){" + pending + "});";
        return s;
    }

    // Para pruebas: procesa un mensaje como si viniera de la ventana.
    void handle_event(const std::string& message) {
        size_t index = 0;
        std::map<std::string, std::string> values;
        if (!detail::EventParser(message).parse(index, values)) return;
        values_ = values;
        if (index < handlers_.size() && handlers_[index].fn) handlers_[index].fn();
    }

#ifndef LAHTML_NO_WINDOW
    void run() {
        webview::webview w(false, nullptr);
        w.set_title(title_);
        w.set_size(width_, height_, WEBVIEW_HINT_NONE);
        w.bind("__lahtml_event", [this](const std::string& req) -> std::string {
            handle_event(req);
            return "";
        });
        w.init(script());
        // La pagina se guarda en un archivo temporal: asi las rutas relativas de tu carpeta funcionan.
        std::filesystem::path temp = std::filesystem::temp_directory_path() /
                                     ("lahtml-" + std::to_string(reinterpret_cast<std::uintptr_t>(this)) + ".html");
        {
            std::ofstream out(temp, std::ios::binary);
            out << page();
        }
        w.navigate(lastyle::css::file_url(temp));
        window_ = &w;
        pending_.clear();
        std::atomic<bool> open{true};
        std::thread watcher;
        if (live_) {
            watcher = std::thread([this, &w, &open] {
                auto before = lastyle::css::dates(watch_copy());
                while (open) {
                    std::this_thread::sleep_for(std::chrono::milliseconds(400));
                    auto now = lastyle::css::dates(watch_copy());
                    if (now == before) continue;
                    std::set<std::filesystem::path> changed;
                    for (const auto& kv : now)
                        if (before.find(kv.first) == before.end() || before[kv.first] != kv.second) changed.insert(kv.first);
                    before = now;
                    w.dispatch([this, changed] {
                        std::lock_guard<std::recursive_mutex> lock(mutex_);
                        std::string js = lastyle::css::js_update_links(links_, &watch_);
                        js += "(function(){var s=document.getElementById('lahtml-css');if(s)s.textContent=" +
                              detail::js_string(css()) + ";})();";
                        js += lastyle::css::js_refresh_files(changed);
                        if (window_) window_->eval(js);
                    });
                }
            });
        }
        w.run();
        open = false;
        if (watcher.joinable()) watcher.join();
        window_ = nullptr;
        std::error_code ec;
        std::filesystem::remove(temp, ec);
    }
#endif

private:
    struct Handler {
        std::string selector, event;
        std::function<void()> fn;
    };
    static std::string key(const std::string& name) { return !name.empty() && name[0] == '#' ? name.substr(1) : name; }
    void each(const std::string& sel, const std::string& action) {
        run_js("window.__lahtml_all(" + detail::js_string(sel) + ").forEach(function(e){" + action + "})");
    }
    void run_js(const std::string& js) {
#ifndef LAHTML_NO_WINDOW
        if (window_) { window_->eval(js); return; }
#endif
        pending_.push_back(js);
    }

    struct Style {
        std::filesystem::path file;
        std::string css;
    };
    static std::string unescape(std::string s) {
        const std::pair<const char*, const char*> r[] = {{"&quot;", "\""}, {"&lt;", "<"}, {"&gt;", ">"}, {"&amp;", "&"}};
        for (const auto& kv : r)
            for (size_t p = s.find(kv.first); p != std::string::npos; p = s.find(kv.first, p + 1))
                s.replace(p, std::string(kv.first).size(), kv.second);
        return s;
    }
    std::set<std::filesystem::path> watch_copy() {
        std::lock_guard<std::recursive_mutex> lock(mutex_);
        return watch_;
    }

    std::string title_, code_;
    int width_, height_;
    std::filesystem::path base_;
    bool live_ = true;
    std::vector<Style> styles_;
    std::set<std::filesystem::path> watch_, links_;
    std::recursive_mutex mutex_;
    std::filesystem::path path_;
    std::vector<Handler> handlers_;
    std::vector<std::string> pending_;
    std::map<std::string, std::string> values_;
#ifndef LAHTML_NO_WINDOW
    webview::webview* window_ = nullptr;
#endif
};

}  // namespace lahtml
