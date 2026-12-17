"""v1.0.1 düzeltme: "tema değişince bazı pencereler eski temada kalıyor".

Tema değişince menü ekranları baştan kuruluyordu, ama oyun ekranındaki HUD (düğmeler, joystick, hotbar, mini harita
çerçevesi, inşa çubuğu, büyü çubuğu) ve açık kalan pencereler yalnız yeniden yerleşiyordu: kurulurken okudukları
görsel yolları ve dokular eski temada kalıyordu.

Bu modül ekrandaki bütün öğeleri gezer; arayüz görseli gösteren her yolu (source, background_normal ...) ve her
dokuyu (Rectangle.texture) yeni temanın karşılığına çevirir. Oyun durumuna ve yerleşime dokunmaz."""
import os

from .sprites import ui_path

PATH_ATTRS = ("source", "background_normal", "background_down", "background_disabled_normal",
              "background_disabled_down", "background_active", "background_disabled", "background",
              "cursor_image", "cursor_disabled_image", "background_horizontal", "background_vertical",
              "background_checkbox_normal", "background_checkbox_down", "background_radio_normal",
              "background_radio_down")


def _themed(path):
    """Bir arayüz görsel yolu ise yeni temadaki karşılığı; değilse None."""
    if not isinstance(path, str) or not path.endswith(".png"):
        return None
    stem = os.path.splitext(os.path.basename(path))[0]
    if not (stem.startswith("ui_") or stem.startswith("cube_")):
        return None
    new = ui_path(stem)
    return new if new != path else None


def _canvas_items(canvas):
    if canvas is None:
        return
    stack = [canvas]
    while stack:
        c = stack.pop()
        for ins in getattr(c, "children", ()):
            yield ins
            if hasattr(ins, "children"):
                stack.append(ins)


def retheme_widget(w, tex_map=None):
    """Tek öğe: görsel yolları ve tuval yönergeleri. Değişen öğe sayısını döndürür."""
    n = 0
    for a in PATH_ATTRS:
        v = getattr(w, a, None)
        new = _themed(v)
        if new:
            try:
                setattr(w, a, new)
                n += 1
            except Exception:
                pass
    for cv in (getattr(w, "canvas", None),):
        if cv is None:
            continue
        for part in (getattr(cv, "before", None), cv, getattr(cv, "after", None)):
            for ins in _canvas_items(part):
                src = getattr(ins, "source", None)
                new = _themed(src)
                if new:
                    try:
                        ins.source = new
                        n += 1
                    except Exception:
                        pass
                elif tex_map:
                    t = getattr(ins, "texture", None)
                    if t is not None and id(t) in tex_map:
                        ins.texture = tex_map[id(t)]
                        n += 1
    return n


def retheme_tree(root, tex_map=None):
    """root ve bütün alt öğeleri. Kivy walk() yalnız widget ağacını gezer; tuvaller retheme_widget'ta."""
    n = 0
    seen = set()
    try:
        items = list(root.walk(restrict=True))
    except Exception:
        items = [root]
    for w in items:
        if id(w) in seen:
            continue
        seen.add(id(w))
        n += retheme_widget(w, tex_map)
    return n
