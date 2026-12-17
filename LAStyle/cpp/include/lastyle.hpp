// LAStyle UI 0.1.1: CSS real para interfaces escritas en C++17 (usa webview/webview).
// Licencia MIT, Copyright (c) 2026 Jhgv049.
#pragma once
#include <cctype>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <functional>
#include <map>
#include <memory>
#include <regex>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>
#ifndef LASTYLE_NO_WINDOW
#include "webview/webview.h"
#endif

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

namespace detail {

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

// Convierte una ruta local (relativa o absoluta) en datos dentro de la pagina.
inline std::string data_uri(const std::string& value, const std::filesystem::path& base) {
    std::string v = value;
    while (!v.empty() && std::isspace(static_cast<unsigned char>(v.front()))) v.erase(0, 1);
    while (!v.empty() && std::isspace(static_cast<unsigned char>(v.back()))) v.pop_back();
    if (v.empty() || v[0] == '#' || v.rfind("data:", 0) == 0 || v.rfind("//", 0) == 0) return value;
    static const std::regex scheme("^[a-zA-Z][a-zA-Z0-9+.-]*:(?![\\\\/])");
    if (std::regex_search(v, scheme)) return value;  // https:, mailto:...
    std::string clean = v.substr(0, v.find_first_of("?#"));
    std::filesystem::path p = std::filesystem::u8path(clean);
    if (p.is_relative()) p = base / p;
    std::error_code ec;
    if (!std::filesystem::is_regular_file(p, ec)) return value;
    return "data:" + mime(p.extension().u8string()) + ";base64," + base64(read_file(p));
}

inline std::string css_with_images(const std::string& css, const std::filesystem::path& base) {
    static const std::regex url(R"(url\(\s*(['"]?)([^'")]+)\1\s*\))", std::regex::icase);
    std::string out;
    auto begin = std::sregex_iterator(css.begin(), css.end(), url);
    size_t last = 0;
    for (auto it = begin; it != std::sregex_iterator(); ++it) {
        out += css.substr(last, it->position() - last);
        out += "url(\"" + data_uri((*it)[2].str(), base) + "\")";
        last = it->position() + it->length();
    }
    return out + css.substr(last);
}

// Lee el mensaje de un evento: [uid, "evento", {"uid": "valor" | true | false, ...}]
class EventParser {
public:
    explicit EventParser(const std::string& s) : s_(s) {}
    bool parse(size_t& uid, std::string& event, std::map<std::string, std::string>& values) {
        if (!eat('[')) return false;
        ws();
        size_t start = i_;
        while (i_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[i_]))) ++i_;
        if (start == i_) return false;
        uid = std::stoul(s_.substr(start, i_ - start));
        if (!eat(',') || !str(event)) return false;
        values.clear();
        if (!eat(',')) return eat(']');
        if (!eat('{')) return false;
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
        v = static_cast<unsigned>(std::stoul(s_.substr(i_, 4), nullptr, 16));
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

inline bool valid_name(const std::string& n) {
    static const std::regex re("^[A-Za-z_][A-Za-z0-9_:-]*$");
    return std::regex_match(n, re);
}

inline bool is_path_attr(std::string n) {
    for (auto& c : n) c = static_cast<char>(std::tolower(static_cast<unsigned char>(c)));
    return n == "src" || n == "href" || n == "poster";
}

}  // namespace detail

class App;

class Element {
public:
    // Agrega un elemento hijo. tag y nombres de atributos deben venir de tu codigo.
    Element& add(const std::string& tag, const std::string& text = "",
                 const std::string& cls = "", const std::string& id = "");
    // Agrega HTML escrito tal cual dentro de este elemento (el CSS tambien se le aplica).
    Element& add_html(const std::string& html);
    // Atributo; si es src/href/poster con una ruta de tu carpeta, la imagen se carga sola.
    Element& attr(const std::string& name, const std::string& value);
    // Eventos: "click", "input", "change", "keydown", "submit"...
    Element& on(const std::string& event, std::function<void()> fn);
    Element& on_click(std::function<void()> fn) { return on("click", std::move(fn)); }

    void set_text(const std::string& text);
    void set_html(const std::string& html);
    // Lo que el usuario escribio (input, textarea, select). Casillas: "true" o "false".
    std::string value() const;
    bool checked() const { return value() == "true"; }
    void set_value(const std::string& v);
    void set_checked(bool v);
    std::string html() const;

private:
    friend class App;
    struct Child {
        Element* element;
        std::string html;
    };
    Element(App* app, std::string tag, std::string text, int uid)
        : app_(app), tag_(std::move(tag)), text_(std::move(text)), uid_(uid) {}
    std::string sel() const { return "document.querySelector('[data-las=\"" + std::to_string(uid_) + "\"]')"; }
    std::string attr_value(const std::string& name, const std::string& value) const;
    App* app_;
    std::string tag_, text_;
    int uid_;
    std::map<std::string, std::string> attrs_;
    std::map<std::string, std::function<void()>> events_;
    std::vector<Child> children_;
};

class App {
public:
    explicit App(std::string title = "LAStyle UI", int width = 800, int height = 600)
        : title_(std::move(title)), width_(width), height_(height), base_(std::filesystem::current_path()) {
        create("body", "");
    }
    App(const App&) = delete;
    App& operator=(const App&) = delete;

    Element& body() { return *elements_.front(); }
    Element& add(const std::string& tag, const std::string& text = "",
                 const std::string& cls = "", const std::string& id = "") {
        return body().add(tag, text, cls, id);
    }
    Element& add_html(const std::string& html) { return body().add_html(html); }

    // Carpeta donde se buscan las imagenes y archivos con ruta relativa (por defecto, la actual).
    void set_base(const std::string& folder) { base_ = std::filesystem::absolute(std::filesystem::u8path(folder)); }
    const std::filesystem::path& base() const { return base_; }

    // CSS tal cual. Las url() con rutas de tu carpeta se cargan solas.
    void style(const std::string& css) {
        std::string c = detail::css_with_images(css, base_);
        css_ += c + "\n";
        eval("(function(){var s=document.createElement('style');s.textContent=" + js_string(c) +
             ";document.head.appendChild(s)})()");
    }
    // Archivo .lastyle o .css. Sus url() se buscan junto a ese archivo.
    void style_file(const std::string& path) {
        std::filesystem::path p = std::filesystem::u8path(path);
        if (p.is_relative() && !std::filesystem::is_regular_file(p)) p = base_ / p;
        std::string text = detail::read_file(p);
        if (text.rfind("\xEF\xBB\xBF", 0) == 0) text.erase(0, 3);
        css_ += detail::css_with_images(text, std::filesystem::absolute(p).parent_path()) + "\n";
    }

    std::string html() const {
        std::string css = css_;
        for (size_t p = css.find("</"); p != std::string::npos; p = css.find("</", p + 3))
            css.replace(p, 2, "<\\/");
        return "<!doctype html><html><head><meta charset=\"utf-8\"><title>" + escape(title_) +
               "</title><style>" + css + "</style><script>" + script() + "</script></head>" +
               elements_.front()->html() + "</html>";
    }

    // Para pruebas: procesa un mensaje como si viniera de la ventana.
    void handle_event(const std::string& message) {
        size_t uid = 0;
        std::string event;
        std::map<std::string, std::string> values;
        if (!detail::EventParser(message).parse(uid, event, values)) return;
        for (auto& kv : values) values_[kv.first] = kv.second;
        if (uid < elements_.size()) {
            auto it = elements_[uid]->events_.find(event);
            if (it != elements_[uid]->events_.end() && it->second) it->second();
        }
    }

#ifndef LASTYLE_NO_WINDOW
    void run() {
        webview::webview w(false, nullptr);
        window_ = &w;
        w.set_title(title_);
        w.set_size(width_, height_, WEBVIEW_HINT_NONE);
        w.bind("__lastyle_event", [this](const std::string& args) -> std::string {
            handle_event(args);
            return "";
        });
        w.set_html(html());
        w.run();
        window_ = nullptr;
    }
#endif

private:
    friend class Element;
    static std::string script() {
        return "function __lasVals(){var o={};document.querySelectorAll('input[data-las],textarea[data-las],"
               "select[data-las]').forEach(function(e){o[e.getAttribute('data-las')]=(e.type==='checkbox'||"
               "e.type==='radio')?e.checked:e.value;});return o;}"
               "function __las(uid,ev,e){if(ev==='submit'&&e)e.preventDefault();"
               "__lastyle_event(uid,ev,__lasVals());}";
    }
    Element& create(const std::string& tag, const std::string& text) {
        elements_.emplace_back(new Element(this, tag, text, static_cast<int>(elements_.size())));
        return *elements_.back();
    }
    void eval(const std::string& js) {
#ifndef LASTYLE_NO_WINDOW
        if (window_) window_->eval(js);
#else
        (void)js;
#endif
    }
    std::string title_, css_;
    int width_, height_;
    std::filesystem::path base_;
    std::vector<std::unique_ptr<Element>> elements_;
    std::map<std::string, std::string> values_;
#ifndef LASTYLE_NO_WINDOW
    webview::webview* window_ = nullptr;
#endif
};

inline Element& Element::add(const std::string& tag, const std::string& text,
                             const std::string& cls, const std::string& id) {
    if (!detail::valid_name(tag)) throw std::invalid_argument("nombre de etiqueta no valido: " + tag);
    Element& child = app_->create(tag, text);
    if (!cls.empty()) child.attrs_["class"] = cls;
    if (!id.empty()) child.attrs_["id"] = id;
    children_.push_back({&child, ""});
    app_->eval(sel() + ".insertAdjacentHTML('beforeend'," + js_string(child.html()) + ")");
    return child;
}

inline Element& Element::add_html(const std::string& html) {
    children_.push_back({nullptr, html});
    app_->eval(sel() + ".insertAdjacentHTML('beforeend'," + js_string(html) + ")");
    return *this;
}

inline std::string Element::attr_value(const std::string& name, const std::string& value) const {
    return detail::is_path_attr(name) ? detail::data_uri(value, app_->base_) : value;
}

inline Element& Element::attr(const std::string& name, const std::string& value) {
    if (!detail::valid_name(name)) throw std::invalid_argument("nombre de atributo no valido: " + name);
    attrs_[name] = value;
    app_->eval(sel() + ".setAttribute(" + js_string(name) + "," + js_string(attr_value(name, value)) + ")");
    return *this;
}

inline Element& Element::on(const std::string& event, std::function<void()> fn) {
    for (char c : event)
        if (c < 'a' || c > 'z') throw std::invalid_argument("evento no valido: " + event);
    events_[event] = std::move(fn);
    std::string handler = "__las(" + std::to_string(uid_) + ",'" + event + "',event)";
    app_->eval(sel() + ".setAttribute('on" + event + "'," + js_string(handler) + ")");
    return *this;
}

inline void Element::set_text(const std::string& text) {
    text_ = text;
    children_.clear();
    app_->eval(sel() + ".textContent=" + js_string(text));
}

inline void Element::set_html(const std::string& html) {
    text_.clear();
    children_.clear();
    children_.push_back({nullptr, html});
    app_->eval(sel() + ".innerHTML=" + js_string(html));
}

inline std::string Element::value() const {
    auto it = app_->values_.find(std::to_string(uid_));
    if (it != app_->values_.end()) return it->second;
    auto type = attrs_.find("type");
    if (type != attrs_.end() && (type->second == "checkbox" || type->second == "radio"))
        return attrs_.count("checked") ? "true" : "false";
    auto v = attrs_.find("value");
    if (v != attrs_.end()) return v->second;
    return tag_ == "textarea" ? text_ : "";
}

inline void Element::set_value(const std::string& v) {
    app_->values_[std::to_string(uid_)] = v;
    attrs_["value"] = v;
    app_->eval(sel() + ".value=" + js_string(v));
}

inline void Element::set_checked(bool v) {
    app_->values_[std::to_string(uid_)] = v ? "true" : "false";
    if (v) attrs_["checked"] = "";
    else attrs_.erase("checked");
    app_->eval(sel() + std::string(".checked=") + (v ? "true" : "false"));
}

inline std::string Element::html() const {
    std::string out = "<" + tag_;
    for (const auto& a : attrs_) out += " " + a.first + "=\"" + escape(attr_value(a.first, a.second)) + "\"";
    out += " data-las=\"" + std::to_string(uid_) + "\"";
    for (const auto& e : events_)
        out += " on" + e.first + "=\"__las(" + std::to_string(uid_) + ",'" + e.first + "',event)\"";
    out += ">";
    static const char* empty[] = {"input", "img", "br", "hr", "source", "meta", "link", "wbr"};
    for (const char* t : empty)
        if (tag_ == t) return out;
    out += escape(text_);
    for (const auto& c : children_) out += c.element ? c.element->html() : c.html;
    return out + "</" + tag_ + ">";
}

}  // namespace lastyle
