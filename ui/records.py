"""v1.0.0.3.5 (v1.0.1 PDF §5): ana menüden Başarımlar ve İstatistikler, dünya yedekleri penceresi.

Pencereler v1.0.0.3.4'ün ortak SidePanel düzenini kullanır (solda sekmeler, sağda içerik, sağ üstte arama ve
küçük kırmızı Kapat). Veriler bütün kayıtlı dünyalardan toplanır (game/records.py)."""

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle

from ui.sidepanel import SidePanel, note, spacer
from ui.sprites import ui_path
from ui.theme import IconButton, CREAM, MUTED, GOLD


def _row(icon, text, sub="", ok=True, height=58):
    row = BoxLayout(size_hint_y=None, height=dp(height), spacing=dp(10), padding=(dp(6), dp(4)))
    ic = Widget(size_hint=(None, None), size=(dp(36), dp(36)))
    with ic.canvas:
        Color(1, 1, 1, 1 if ok else 0.35)
        r = Rectangle(source=ui_path("ui_ic_" + icon))
    r.size = (dp(32), dp(32))
    ic.bind(pos=lambda w, v: setattr(r, "pos", (w.x + dp(2), (w.y + w.height / 2.0) - dp(16))))
    box = BoxLayout(size_hint=(None, None), size=(dp(40), dp(height - 8)))
    box.add_widget(ic)
    row.add_widget(box)
    lb = Label(text="[b]%s[/b]%s" % (text, ("\n[size=%d]%s[/size]" % (int(sp(13)), sub)) if sub else ""),
               markup=True, color=CREAM if ok else MUTED, halign="left", valign="middle", font_size=sp(16))
    lb.bind(width=lambda l, w: setattr(l, "text_size", (w, None)))
    # v1.0.0.3.7: Fira Sans satır yüksekliği daha büyük; satır yazıya göre uzar, ilk satır kaybolmaz
    lb.bind(texture_size=lambda l, t: setattr(row, "height", max(dp(height), t[1] + dp(10))))
    row.add_widget(lb)
    row.search_text = "%s %s" % (text, sub)
    return row


class RecordsPanel(SidePanel):
    """Ana menü: Başarımlar / İstatistikler / Dünyalara Göre."""
    TITLE = "Başarımlar ve İstatistikler"
    TABS = (("ach", "Başarımlar", "trophy"), ("stats", "İstatistikler", "stats"), ("worlds", "Dünyalara Göre", "globe"))

    def __init__(self, app, tab="ach", **kw):
        from game.records import collect
        self.app = app
        try:
            self.summary = collect(app.store)
        except Exception:                              # bozuk bir kayıt pencereyi açmayı engellemesin
            self.summary = {"worlds": [], "ach": {}, "stats": {}, "per_world": {}}
        super().__init__(**kw)
        self.show(tab)

    def build_tab(self, key, add):
        from game.records import achievement_rows, stat_rows
        s = self.summary
        if not s["worlds"]:
            add(note("Henüz kayıtlı bir dünyan yok. Yeni bir dünya oluşturduğunda başarımların burada görünür."))
            return
        if key == "ach":
            rows = achievement_rows(s)
            done = sum(1 for r in rows if r[3])
            add(note("[b]%d / %d[/b] başarım açıldı (bütün dünyaların toplamı)." % (done, len(rows))))
            cat = None
            for c, name, desc, ok, where in rows:
                if c != cat:
                    cat = c
                    hd = Label(text="[b]%s[/b]" % c, markup=True, color=GOLD, size_hint_y=None, height=dp(28),
                               halign="left", valign="middle", font_size=sp(16))
                    hd.bind(size=lambda l, z: setattr(l, "text_size", z))
                    hd.search_text = c
                    add(hd)
                add(_row("trophy" if ok else "lock", name, desc + ("  ·  " + where if where else ""), ok))
        elif key == "stats":
            add(note("Bütün dünyaların toplamı; rekorlar (en uzun yaşam, keşfedilen biyom) en yüksek değeri gösterir."))
            for name, txt in stat_rows(s):
                add(_row("chart", name, txt, True, 46))
        else:
            for w in s["worlds"]:
                pw = s["per_world"].get(w["id"], {})
                st = pw.get("stats", {})
                sub = "Gün %s · %d başarım · %d km · %d dk" % (w.get("day", 1), len(pw.get("ach", {})),
                                                               int(st.get("distance", 0) / 1000),
                                                               int(st.get("play_time", 0)))
                add(_row("globe2", w["name"], sub, True))
        add(spacer(10))


class BackupPanel(SidePanel):
    """Dünya yedekleri: en yeni 5 yedek; her biri tek dokunuşla geri yüklenir (önce mevcut hâl yedeklenir)."""
    TITLE = "Yedekler"
    TABS = (("list", "Yedekler", "save"),)
    SEARCH = False
    MENU_W = 0.22

    def __init__(self, app, world, on_done=None, **kw):
        self.app = app
        self.world = world
        self.on_done = on_done
        self.status = None
        super().__init__(**kw)
        self.show("list")

    def build_tab(self, key, add):
        import time
        from game.backups import list_backups, KEEP
        add(note("[b]%s[/b]: oyun en çok 10 dakikada bir otomatik yedek alır, en yeni %d yedek saklanır. "
                 "Geri yüklemeden önce şimdiki hâli de yedeklenir." % (self.world["name"], KEEP)))
        rows = list_backups(self.app.store, self.world["id"])
        if not rows:
            add(note("Bu dünyanın henüz yedeği yok. Oynadıkça otomatik oluşur."))
        for b in rows:
            row = BoxLayout(size_hint_y=None, height=dp(56), spacing=dp(10))
            lb = Label(text="[b]%s[/b]\nGün %s" % (time.strftime("%d.%m.%Y %H:%M", time.localtime(b["time"])), b["day"]),
                       markup=True, color=CREAM, halign="left", valign="middle", font_size=sp(15))
            lb.bind(size=lambda l, z: setattr(l, "text_size", z))
            row.add_widget(lb)
            btn = IconButton("reload", "Geri Yükle", kind="green", size_hint=(None, 1), width=dp(170))
            btn.bind(on_release=lambda w, n=b["name"]: self._restore(w, n))
            row.add_widget(btn)
            add(row)
        self.status = note("")
        add(self.status)

    def _restore(self, btn, name):
        from game.backups import restore
        ok, msg = restore(self.app.store, self.world["id"], name)
        btn.flash("success" if ok else "error")
        if ok:
            self.show("list")
        if self.status is not None:
            self.status.text = msg
        if ok and self.on_done:
            self.on_done()
