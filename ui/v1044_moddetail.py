"""1.0.0.4.4 mod ayrıntı sayfası (kullanıcı 2026-12-31: "Modların detaylı açıklaması da olmalı"). Yazılar modun kendi
açıklamasından, listeler dosyanın içinden kendiliğinden çıkar; her eşya, canlı ve köylü kendi resmiyle görünür."""
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.utils import escape_markup

from game import mods as MD
from game.items import ITEMS

from .hud import panel_bg
from .sidepanel import SidePanel
from .theme import CREAM
from .v1044_modwin import bundle, creature_tex, flow, look_tex, pic, tag, text_label

SOFT, GOLD, WARN = (0.86, 0.8, 0.68, 1), (1, 0.86, 0.45, 1), (1, 0.78, 0.5, 1)
CAT = {"resource": "Kaynak", "material": "Malzeme", "food": "Yiyecek", "other": "Eşya"}
STAT = {"damage": "Hasar", "defense": "Savunma", "durability": "Dayanıklılık", "power": "Güç", "speed": "Hız"}
FOOD = (("food", "Açlık"), ("water", "Su"), ("nutr", "Besin"), ("harm", "Zarar"))


def _x(v):
    return ("%.2f" % v).rstrip("0").rstrip(".").replace(".", ",") + " kat"


class ModDetail(SidePanel):
    MENU_W = 0.25

    def __init__(self, app, manifest, **kw):
        self.app, self.m = app, manifest
        m = manifest
        self.TITLE = m["name"]
        tabs = [("about", "Hakkında", "book")]
        for k, n, ic in (("items", "Eşyalar", "bag"), ("recipes", "Tarifler", "hammer"), ("creatures", "Canlılar", "paw"),
                         ("npcs", "Köylüler", "person"), ("windows", "Pencereler", "chat"), ("textures", "Görseller", "sparkle")):
            if m.get(k):
                tabs.append((k, n, ic))
        if m.get("rules") or m.get("behavior"):
            tabs.append(("rules", "Kurallar", "gear"))
        self.TABS = tuple(tabs)
        self.names = {"%s:%s" % (m["id"], i["id"]): i["name"] for i in m.get("items", ())}
        self.names.update({i["id"]: i["name"] for i in m.get("items", ()) if i["id"] not in ITEMS})
        sp_ = getattr(app, "sprites", None)
        if sp_ is not None:
            sp_.add_mod_art([m])                              # katalogdaki, henüz kurulmamış mod da resimli görünsün
        super().__init__(**kw)
        self.show("about")

    def show(self, key):
        super().show(key)
        n = self.m.get(key)
        if isinstance(n, list):
            self.sub.text += " (%d)" % len(n)

    # ------------------------------------------------------------ parçalar
    def _icon(self, i):
        s = self.app.sprites
        return s.icons.get(i) or s.icons.get("%s:%s" % (self.m["id"], i))

    def _row(self, tex, title, lines, extra=None, right=""):
        """Resim, ad, alt satırlar ve isteğe bağlı eşya sırası."""
        row = BoxLayout(size_hint_y=None, height=dp(64), spacing=dp(12), padding=(dp(10), dp(7)))
        panel_bg(row, "ui_panel_dark")
        if tex is not None:
            row.add_widget(pic(tex, dp(50), pos_hint={"center_y": .5}))
        col = BoxLayout(orientation="vertical", size_hint_y=None, spacing=dp(2), pos_hint={"center_y": .5})
        col.bind(minimum_height=col.setter("height"), height=lambda c, h: setattr(row, "height", max(dp(64), h + dp(16))))
        col.add_widget(text_label(title, 16, CREAM, True))
        for t in lines:
            if t:
                col.add_widget(text_label(t, 13, SOFT))
        if extra:
            col.add_widget(flow(extra, None))
        row.add_widget(col)
        if right:
            row.add_widget(Label(text=right, font_size=sp(13), bold=True, color=GOLD, size_hint_x=None, width=dp(112), halign="right"))
        row.search_text = " ".join([title] + [t for t in lines if t])
        return row

    def _head(self, text):
        lb = text_label(text, 16, GOLD, True)
        lb.search_text = text
        return lb

    def _text(self, text, color=CREAM):
        lb = text_label(text, 15, color)
        lb.search_text = text
        return lb

    def _items(self, d):
        return bundle(self.app.sprites, {i if self._icon(i) is None or i in self.app.sprites.icons else "%s:%s" % (self.m["id"], i): n
                                         for i, n in d.items()}, names=self.names)

    def _name(self, i):
        return self.names.get(i) or ITEMS.get(i, {}).get("name", i)

    # ------------------------------------------------------------ bölümler
    def build_tab(self, key, add):
        getattr(self, "_tab_" + key)(add)

    def _tab_about(self, add):
        m = self.m
        line = ["Sürüm " + m["version"]]
        if m.get("author"):
            line.append("Yapan: " + m["author"])
        line.append(MD.MOD_KINDS.get(m.get("kind", "content"), ""))
        add(self._text("  ·  ".join(line), SOFT))
        add(self._text(m.get("about") or m.get("description") or "Bu modun açıklaması yazılmamış."))
        if m.get("howto"):
            add(self._head("Nasıl oynanır?"))
            add(self._text(m["howto"]))
        else:
            tips = self._tips()
            if tips:
                add(self._head("Nasıl oynanır?"))
                add(self._text("\n".join(tips)))
        warn = self._warnings()
        if warn:
            add(self._head("Bilmen gerekenler"))
            for w in warn:
                add(self._text("•  " + w, WARN))

    def _tips(self):
        """Modu yapan yazmadıysa dosyadan çıkarılan kısa yol."""
        from game.biomes import BIOMES
        m, out = self.m, []
        for r in m.get("recipes", ())[:3]:
            if not r.get("hidden"):
                out.append("%s, %s üretilir." % (self._name(r["out"]), self._station(r)))
        for c in m.get("creatures", ())[:3]:
            out.append("%s şurada yaşar: %s." % (c["name"], ", ".join(BIOMES[b]["name"] for b in c["biomes"][:3] if b in BIOMES)))
        for w in m.get("windows", ())[:3]:
            out.append(self._opens(w))
        return ["%d. %s" % (i + 1, t) for i, t in enumerate(out)]

    def _warnings(self):
        m, out = self.m, []
        if m.get("warning"):
            out.append(m["warning"])
        if m.get("rules"):
            out.append("Açtığın dünyada %d oynanış kuralını değiştirir. Modu kapatınca eski hâline döner." % len(m["rules"]))
        if any(c.get("boss") for c in m.get("creatures", ())) or m.get("kind") == "boss":
            out.append("Güçlü bir boss ekler, hazırlıksız yaklaşma.")
        if m.get("kind") in MD.PASSIVE_KINDS:
            out.append("Görünüş paketidir, bütün dünyalarda geçerli olur.")
        else:
            out.append("Yüklenince kapalı gelir. Yeni dünyada Oynanış Ayarları, kayıtlı dünyada Dünyayı Düzenle içindeki Modlar "
                       "sekmesinden açarsın.")
            out.append("Modlu dünya şimdilik çok oyunculuya açılamaz.")
        return out

    def _station(self, r):
        from game.recipes import STATIONS
        return "elde" if not r.get("station") else "%s istasyonunda" % STATIONS[r["station"]]["name"]

    def _tab_items(self, add):
        for i in self.m["items"]:
            bits = [CAT[i["cat"]] if not i.get("base") else "%s gibi kullanılır" % ITEMS[i["base"]]["name"]]
            bits += ["%s %+d" % (n, i[k]) for k, n in FOOD if i.get(k)]
            bits += ["%s %s" % (STAT[k], _x(v)) for k, v in (i.get("mult") or {}).items() if v != 1]
            w = next((q for q in self.m.get("windows", ()) if q["open"].get("item") == "%s:%s" % (self.m["id"], i["id"])), None)
            if w:
                bits.append("Kullanınca pencere açar")
            made = any(r["out"] in (i["id"], "%s:%s" % (self.m["id"], i["id"])) for r in self.m.get("recipes", ()))
            add(self._row(self._icon("%s:%s" % (self.m["id"], i["id"])), i["name"], (i.get("desc") if i.get("desc") != i["name"] else "",
                                                                                     "  ·  ".join(bits)),
                          right="Üretilir" if made else ""))

    def _tab_recipes(self, add):
        for r in self.m["recipes"]:
            where = self._station(r)
            add(self._row(self._icon(r["out"]), self._name(r["out"]) + (" x%d" % r["n"] if r["n"] > 1 else ""),
                          ("%s, %s saniyede" % (where[:1].upper() + where[1:] if where[0] != "i" else "İ" + where[1:],
                                                ("%g" % r["time"]).replace(".", ",")),),
                          [self._items(r["needs"])], "Pencereden\nöğrenilir" if r.get("hidden") else ""))

    def _tab_creatures(self, add):
        from game.biomes import BIOMES
        from game.entities import SPECS
        for c in self.m["creatures"]:
            bits = ["%s gibi davranır" % SPECS[c["base"]]["name"]]
            bits += ["%s %s" % (n, _x(c[k])) for k, n in (("hp", "Can"), ("damage", "Hasar"), ("speed", "Hız")) if c.get(k, 1) != 1]
            ex = [tag("Düşürür"), self._items(c["drops"])] if c.get("drops") else None
            add(self._row(creature_tex(self.app.sprites, "%s:%s" % (self.m["id"], c["id"]), c["base"]), c["name"],
                          ("Yaşadığı yer: " + ", ".join(BIOMES[b]["name"] for b in c["biomes"] if b in BIOMES), "  ·  ".join(bits)),
                          ex, "Boss" if c.get("boss") or self.m.get("kind") == "boss" else ""))

    def _tab_npcs(self, add):
        from game.npcs import PROFS
        for n in self.m["npcs"]:
            add(self._row(self.app.sprites.tex.get("npc_%s_down_0" % n["prof"]), n["name"],
                          ("%s, yeni kurulan köylerde çıkabilir" % PROFS[n["prof"]]["name"], "\u201c%s\u201d" % n["line"] if n.get("line") else "")))

    def _opens(self, w):
        from game.npcs import PROFS
        o = w["open"]
        if o.get("item"):
            return "%s penceresi, %s kullanılınca açılır." % (w["name"], self._name(o["item"]))
        if o.get("prof"):
            return "%s penceresi, köydeki %s ile konuşunca açılır." % (w["name"], PROFS[o["prof"]]["name"])
        if o.get("npc"):
            return "%s penceresi, köylü %s ile konuşunca açılır." % (w["name"], o["npc"])
        if o.get("key"):
            return "%s penceresi, ekrandaki Mod tuşuyla açılır." % w["name"]
        return "%s, başka bir pencereden açılır." % w["name"]

    def _tab_windows(self, add):
        s = self.app.sprites
        for w in self.m["windows"]:
            o = w["open"]
            tex = look_tex(s, w["icon"]) or (self._icon(o["item"]) if o.get("item") else None) or \
                (s.tex.get("npc_%s_down_0" % o["prof"]) if o.get("prof") else None)
            for p in w["pages"]:
                tex = tex or look_tex(s, p["image"])
            t = self._opens(w)
            t = t.split(", ", 1)[1] if ", " in t else t
            add(self._row(tex, w["name"], (t[:1].upper().replace("I", "I") + t[1:] if t[0] != "i" else "İ" + t[1:],
                                           "Sayfalar: " + ", ".join(p["name"] for p in w["pages"]) if len(w["pages"]) > 1 else "")))

    def _tab_textures(self, add):
        for t in self.m["textures"]:
            s = self.app.sprites
            n = t["sprite"]
            add(self._row(s.tex.get(n) or s.tex.get(n + "_0") or s.icons.get(n.replace("icon_", "")), n, ("Görünüşü değişir",)))

    def _tab_rules(self, add):
        opts = MD.rule_options()
        for k, v in (self.m.get("rules") or {}).items():
            n, o = opts[k]
            add(self._row(None, n, (), right=dict(o).get(v, str(v))))
        nm = {"aggro": "Canlıların saldırganlığı", "spawn": "Canlıların çıkma sıklığı", "flee": "Canlıların kaçma mesafesi"}
        for k, v in (self.m.get("behavior") or {}).items():
            add(self._row(None, "Canlılar saldırmaz" if k == "passive" else nm[k], (), right=("Açık" if v else "Kapalı") if k == "passive" else _x(v)))
