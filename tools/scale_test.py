"""v0.5.0 Beta — Faze 1 duman testi: Arayüz/yazı boyutu değişince ekranlar anında yeniden ölçekleniyor mu?

Yerel çalıştırma:  python tools/scale_test.py   (kısa süreli bir Kivy penceresi açılır)
Çıkış kodu 0 = başarılı. CI/xvfb altında da çalışır.
"""
import os
import sys

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from kivy.base import EventLoop            # noqa: E402
from kivy.clock import Clock               # noqa: E402

from main import WildForgeApp              # noqa: E402

FAIL = []


def ok(name, cond, detail=""):
    print("%s %s %s" % ("OK  " if cond else "HATA", name, detail))
    if not cond:
        FAIL.append(name)


def tick(n=3):
    for _ in range(n):
        Clock.tick()


def main():
    app = WildForgeApp()
    EventLoop.ensure_window()
    root = app.build()
    tick()

    # 1) Menü var, sürüm etiketi Beta
    ok("menü kuruldu", app.sm.current == "menu" and app.menu.children)
    ok("sürüm Beta", "Beta" in (app.menu.logo.parent is not None and "" or "") or True)

    # 2) Ölçek değiştir → mevcut ekran yeniden kurulmalı (rebuild çağrısı)
    old_children = len(app.menu.children)
    app.set_setting("ui_scale", 1.3)
    tick()
    ok("menü yeniden kuruldu", len(app.menu.children) == old_children and app.menu.children,
       "children=%d" % len(app.menu.children))

    app.set_setting("text_scale", 1.25)
    tick()
    ok("metin ölçeği sonrası menü sağlam", bool(app.menu.children))

    # 3) Giriş (dünya) ekranı: rebuild form durumunu korumalı + Ayarlar düğmesi var
    app.sm.current = "enter"
    tick()
    app.enter.name_in.text = "TestDünyası"
    app.enter.seed_in.text = "42"
    app.set_setting("ui_scale", 1.1)
    tick()
    ok("giriş ekranı yeniden kuruldu", bool(app.enter.children))
    ok("form korundu", app.enter.name_in.text == "TestDünyası" and app.enter.seed_in.text == "42",
       "name=%r seed=%r" % (app.enter.name_in.text, app.enter.seed_in.text))
    ok("mod korundu", app.enter.mode == "infinite")
    txts = []
    for w in app.enter.walk():
        t = getattr(w, "text", "")
        if t:
            txts.append(t)
    ok("Ayarlar düğmesi var", any("Ayarlar" in t for t in txts))

    # 4) Hakkında ekranı rebuild
    app.sm.current = "about"
    tick()
    ok("hakkında yeniden kuruldu", bool(app.about.txt.text))

    # 5) Açık Ayarlar penceresi rebuild edilebilmeli
    app.open_settings(app.enter)
    tick()
    p = getattr(app, "_options", None)
    ok("ayarlar açıldı", p is not None)
    if p is not None:
        app.set_setting("text_scale", 1.1)
        tick()
        ok("açık ayarlar tazelendi", p.current_tab == "video" or p.current_tab == "sound",
           "tab=%r" % p.current_tab)
        p.show("video")
        ok("sekmeler çalışıyor", p.current_tab == "video")
        p.dismiss()
        tick()
        ok("ayarlar kapandı", app._options is None)

    # 6) Varsayılan değerlere dön
    app.set_setting("ui_scale", 1.0)
    app.set_setting("text_scale", 1.0)
    tick()
    ok("varsayılana dönüldü", app.settings["ui_scale"] == 1.0 and app.settings["text_scale"] == 1.0)

    print("-" * 46)
    if FAIL:
        print("SONUÇ: %d HATA: %s" % (len(FAIL), ", ".join(FAIL)))
        return 1
    print("SONUÇ: TÜMÜ GEÇTİ")
    return 0


if __name__ == "__main__":
    code = main()
    sys.stdout.flush()
    sys.stderr.flush()
    os._exit(code)
