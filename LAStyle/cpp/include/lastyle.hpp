// LAStyle UI: CSS real para interfaces escritas en C++17 (usa webview/webview).
#pragma once
#include <cstdlib>
#include <fstream>
#include <functional>
#include <map>
#include <memory>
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
        else out += static_cast<char>(c);
    }
    return out + "\"";
}

class App;

class Element {
public:
    // tag y nombres de atributos deben venir de tu codigo, no del usuario final.
    Element& add(const std::string& tag, const std::string& text = "",
                 const std::string& cls = "", const std::string& id = "");
    Element& attr(const std::string& name, const std::string& value) { attrs_[name] = value; return *this; }
    Element& on_click(std::function<void()> fn) { click_ = std::move(fn); return *this; }
    void set_text(const std::string& text);
    std::string html() const;

private:
    friend class App;
    Element(App* app, std::string tag, std::string text, int uid)
        : app_(app), tag_(std::move(tag)), text_(std::move(text)), uid_(uid) {}
    App* app_;
    std::string tag_, text_;
    int uid_;
    std::map<std::string, std::string> attrs_;
    std::function<void()> click_;
    std::vector<Element*> children_;
};

class App {
public:
    explicit App(std::string title = "LAStyle UI", int width = 800, int height = 600)
        : title_(std::move(title)), width_(width), height_(height) { create("body", ""); }
    App(const App&) = delete;
    App& operator=(const App&) = delete;

    Element& body() { return *elements_.front(); }
    Element& add(const std::string& tag, const std::string& text = "",
                 const std::string& cls = "", const std::string& id = "") {
        return body().add(tag, text, cls, id);
    }
    void style(const std::string& css) { css_ += css + "\n"; }
    void style_file(const std::string& path) {
        std::ifstream file(path, std::ios::binary);
        if (!file) throw std::runtime_error("No se pudo abrir " + path);
        std::ostringstream data;
        data << file.rdbuf();
        style(data.str());
    }
    std::string html() const {
        std::string css = css_;
        for (size_t p = css.find("</"); p != std::string::npos; p = css.find("</", p + 3))
            css.replace(p, 2, "<\\/");
        return "<!doctype html><html><head><meta charset=\"utf-8\"><title>" + escape(title_) +
               "</title><style>" + css + "</style></head>" + elements_.front()->html() + "</html>";
    }

#ifndef LASTYLE_NO_WINDOW
    void run() {
        webview::webview w(false, nullptr);
        window_ = &w;
        w.set_title(title_);
        w.set_size(width_, height_, WEBVIEW_HINT_NONE);
        w.bind("__lastyle_click", [this](const std::string& args) -> std::string {
            // args llega como "[3]"
            size_t uid = args.size() > 1 ? std::strtoul(args.c_str() + 1, nullptr, 10) : 0;
            if (uid < elements_.size() && elements_[uid]->click_) elements_[uid]->click_();
            return "";
        });
        w.set_html(html());
        w.run();
        window_ = nullptr;
    }
#endif

private:
    friend class Element;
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
    std::vector<std::unique_ptr<Element>> elements_;
#ifndef LASTYLE_NO_WINDOW
    webview::webview* window_ = nullptr;
#endif
};

inline Element& Element::add(const std::string& tag, const std::string& text,
                             const std::string& cls, const std::string& id) {
    Element& child = app_->create(tag, text);
    if (!cls.empty()) child.attrs_["class"] = cls;
    if (!id.empty()) child.attrs_["id"] = id;
    children_.push_back(&child);
    return child;
}

inline void Element::set_text(const std::string& text) {
    text_ = text;
    children_.clear();
    app_->eval("document.querySelector('[data-las=\"" + std::to_string(uid_) +
               "\"]').textContent=" + js_string(text));
}

inline std::string Element::html() const {
    std::string out = "<" + tag_;
    for (const auto& a : attrs_) out += " " + a.first + "=\"" + escape(a.second) + "\"";
    out += " data-las=\"" + std::to_string(uid_) + "\"";
    if (click_) out += " onclick=\"__lastyle_click(" + std::to_string(uid_) + ")\"";
    out += ">";
    if (tag_ == "input" || tag_ == "img" || tag_ == "br" || tag_ == "hr") return out;
    out += escape(text_);
    for (const Element* c : children_) out += c->html();
    return out + "</" + tag_ + ">";
}

}  // namespace lastyle
