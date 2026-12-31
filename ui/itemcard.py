"""v1.0.0.3.5 (v1.0.1 PDF §5 Envanter: eşya detayları, eşya karşılaştırması, kategori filtreleri).

* Eşya kartı: büyük simge, ad ve nadirlik rengi, kategori, açıklama, bütün değerler (hasar, hız, kritik, menzil,
  savunma, dayanıklılık, besin, su, nitelikler, geliştirme seviyesi).
* Karşılaştırma: kuşanılabilir bir eşya seçiliyse, o yuvada takılı olanla yan yana; farklar yeşil (daha iyi) ya da
  kırmızı (daha kötü) gösterilir.
* Kategori filtresi: çanta ızgarasında yalnız seçilen kategoriyi parlak bırakır (eşyaların yeri değişmez)."""

from kivy.graphics import Color, Rectangle
from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.label import Label
from kivy.uix.modalview import ModalView
from kivy.uix.widget import Widget

from ui.hud import panel_bg, PANEL_BORDER
from ui.sprites import ui_path
from ui.theme import CREAM, GOLD, MUTED, TITLE_TXT, IconButton, title

FILTERS = (("all", "Tümü"), ("tool", "Aletler"), ("weapon", "Silahlar"), ("armor", "Zırh"),
           ("accessory", "Takılar"), ("food", "Yiyecek"), ("medical", "Şifa"), ("resource", "Kaynak"),
           ("material", "Malzeme"), ("placeable", "Yapı"))


def matches(item_id, flt):
    from game.items import ITEMS
    if flt == "all" or not item_id:
        return True
    cat = ITEMS.get(item_id, {}).get("cat")
    if flt == "food":
        return cat in ("food", "drink")
    return cat == flt


def stats_of(slot):
    """[(anahtar, ad, değer, metin, büyük daha iyi mi)]"""
    from game.items import ITEMS
    from game.equipment import meta_of, weapon_stats, armor_value, max_dur, RARITY, TRAITS
    it = slot[0]
    d = ITEMS[it]
    meta = meta_of(slot)
    out = []
    if d.get("cat") == "weapon" or d.get("damage"):
        ws = weapon_stats(it, meta)
        out.append(("dmg", "Hasar", ws["damage"], "%.1f" % ws["damage"], True))
        out.append(("cd", "Saldırı arası", ws["cd"], "%.2f sn" % ws["cd"], False))
        out.append(("crit", "Kritik", ws["crit"], "%%%d" % int(ws["crit"] * 100), True))
        rng = ws.get("range") or ws.get("reach") or 0
        if rng:
            out.append(("rng", "Menzil", rng, "%d" % rng, True))
        if d.get("sub") == "staff" or d.get("mana"):                     # v1.0.0.3.5: büyülü silah mana harcar
            mc = float(d.get("mana", 10.0))
            out.append(("mana", "Mana / atış", mc, "%d" % mc, False))
        if d.get("ranged") or d.get("thrown") or d.get("sub") in ("bow", "crossbow", "staff", "thrown"):
            out.append(("aim", "Hedef", 1, "otomatik", True))
    if d.get("defense") or d.get("cat") == "armor":
        av = armor_value(it, meta)
        out.append(("def", "Savunma", av, "%.1f" % av, True))
    if d.get("durability"):
        md = meta.get("md") or max_dur(it, meta)
        cur = slot[2] if len(slot) > 2 else md
        out.append(("dur", "Dayanıklılık", cur, "%d / %d" % (cur, md), True))
    for k, nm in (("food", "Açlık"), ("water", "Susuzluk")):
        if d.get(k):
            out.append((k, nm, d[k], "+%d" % d[k], True))
    from game.v1040.gear24_reg import OWNER
    from game.v1040.gear_fx import prop_text, card24, COUNTS
    own = it in OWNER                                          # 1.0.0.4 diyar ekipmanı: açık adlar ve etkileri
    for k, v in (d.get("props") or {}).items():
        if own:
            tx = prop_text(k, v)
            i = max(tx.rfind("+"), tx.rfind(" -")) if any(ch.isdigit() for ch in tx) else len(tx)
            out.append(("p_" + k, tx[:i].strip(), v, tx[i:].strip() or "var", True))
            continue
        out.append(("p_" + k, TRAITS.get(k, {}).get("name", k), v, ("%%%d" % int(v * 100)) if isinstance(v, float) and v < 1
                    else "%s" % v, True))
    for k, v in (meta.get("tr") or {}).items():
        out.append(("t_" + k, "Nitelik: " + TRAITS.get(k, {}).get("name", k), v, "+%%%d" % int(v * 100), True))
    if own:
        from kivy.app import App
        scr = getattr(App.get_running_app(), "game_screen", None)
        for nm, tx in card24(it, getattr(scr, "game", None)):
            if not (nm == "Etki" and d.get("props")):
                out.append(("c_" + nm, nm, None, tx, True))
    if meta.get("lvl"):
        out.append(("lvl", "Geliştirme", meta["lvl"], "+%d" % meta["lvl"], True))
    return out


class ItemDetailPanel(ModalView):
    def __init__(self, screen, slot, equipped=None, **kw):
        from game.items import ITEMS, CATEGORY_NAMES
        from game.equipment import meta_of, RARITY
        # v1.0.0.3.7 (kullanıcı): kartın boyu içeriğe göre (basit eşyada küçük, ekipmanda gerektiği kadar)
        kw.setdefault("size_hint", (0.62, None))
        from ui.v1044_zoom import enter
        super().__init__(auto_dismiss=True, background=ui_path("ui_panel_wood"), border=PANEL_BORDER,
                         background_color=(1, 1, 1, 1), overlay_color=(0, 0, 0, 0.5), **kw)
        enter(self)                                        # 1.0.0.4.4 Pencere içi boyutu
        it = slot[0]
        d = ITEMS[it]
        if d.get("cat") not in ("weapon", "armor", "accessory"):
            equipped = None                              # "Takılı" karşılaştırması yalnız ekipmanda
        r = meta_of(slot).get("r", d.get("rarity", 0))
        rar = RARITY[max(0, min(len(RARITY) - 1, r))]
        root = BoxLayout(orientation="vertical", padding=(dp(20), dp(12), dp(20), dp(14)), spacing=dp(8))
        head = BoxLayout(size_hint_y=None, height=dp(72), spacing=dp(12))
        ic = Widget(size_hint=(None, None), size=(dp(64), dp(64)))
        tex = screen.sprites.icon(it)
        with ic.canvas:
            Color(*rar["color"][:3], 0.35)
            bg = Rectangle()
            Color(1, 1, 1, 1)
            fg = Rectangle(texture=tex)
        def _lay(w, v):                                  # v1.0.0.3.7: konum ve boy birlikte (ikon kaymaz)
            bg.pos, bg.size = w.pos, w.size
            fg.pos, fg.size = (w.x + dp(4), w.y + dp(4)), (w.width - dp(8), w.height - dp(8))
        ic.bind(pos=_lay, size=_lay)
        _lay(ic, None)
        head.add_widget(ic)
        col = "%02x%02x%02x" % tuple(int(c * 255) for c in rar["color"][:3])
        from ui.theme import adapt_markup
        # ad temanın başlık renginde (okunur); nadirlik adı kendi renginde
        nm = Label(text=adapt_markup("[b]%s[/b]\n[size=%d][color=%s]%s[/color] · %s[/size]" % (
            d["name"], int(sp(14)), col, rar["name"], CATEGORY_NAMES.get(d.get("cat"), ""))), markup=True,
            color=TITLE_TXT, font_size=sp(22), halign="left", valign="middle")
        nm.bind(size=lambda l, s: setattr(l, "text_size", s))
        head.add_widget(nm)
        from .sidepanel import close_button
        close = close_button(self.dismiss, 46)
        close.pos_hint = {"top": 1}
        head.add_widget(close)
        root.add_widget(head)
        if d.get("desc"):
            ds = Label(text=d["desc"], color=MUTED, font_size=sp(14), size_hint_y=None, halign="left", valign="top")
            ds.bind(width=lambda l, w: setattr(l, "text_size", (w, None)),
                    texture_size=lambda l, s: setattr(l, "height", s[1] + dp(4)))
            root.add_widget(ds)
        body = BoxLayout(orientation="vertical", spacing=dp(2), padding=(dp(10), dp(8)), size_hint_y=None)
        body.bind(minimum_height=body.setter("height"))
        panel_bg(body, "ui_panel_dark")
        mine = stats_of(slot)
        other = {k: (v, txt) for k, _, v, txt, _ in stats_of(equipped)} if equipped else {}
        hdr = "[b]Değer[/b]" + ("          [b]Takılı: %s[/b]" % ITEMS[equipped[0]]["name"] if equipped else "")
        body.add_widget(self._line("[b]Özellik[/b]", hdr, GOLD))
        if not mine:
            body.add_widget(self._line("—", "Bu eşyanın savaş ya da tüketim değeri yok.", MUTED))
        for k, name, v, txt, up in mine:
            cmp_ = ""
            if k in other:
                ov, otxt = other[k]
                if isinstance(v, (int, float)) and isinstance(ov, (int, float)) and abs(v - ov) > 1e-6:
                    better = (v > ov) == up
                    diff = v - ov
                    dtxt = ("%+.2f" % diff) if abs(diff) < 1 and isinstance(diff, float) else ("%+.1f" % diff)
                    cmp_ = "   [color=%s]%s %s[/color]  (%s)" % ("a8f0a0" if better else "ff9a88", dtxt,
                                                                "daha iyi" if better else "daha kötü", otxt)
                else:
                    cmp_ = "   [color=c8c0b0]= (%s)[/color]" % otxt
            body.add_widget(self._line(name, txt + cmp_, CREAM))
        from kivy.uix.scrollview import ScrollView
        sv = ScrollView(do_scroll_x=False, bar_width=dp(4), size_hint_y=None)   # çok uzunsa kart kayar
        sv.add_widget(body)
        root.add_widget(sv)
        if equipped is None and screen.game.equip_slot_for(it) is not None:
            root.add_widget(Label(text="O yuvada takılı bir eşya yok: kuşanınca bütün değerleri eklenir.",
                                  color=MUTED, font_size=sp(13), size_hint_y=None, height=dp(22)))
        self.add_widget(root)

        def fit(*a):
            from kivy.core.window import Window as _W
            maxh = _W.height * 0.92
            rest = sum(c.height for c in root.children if c is not sv) + root.spacing * (len(root.children) - 1) \
                + root.padding[1] + root.padding[3]
            sv.height = max(dp(60), min(body.height, maxh - rest))
            self.height = rest + sv.height + dp(4)
        body.bind(height=fit)
        root.bind(minimum_height=fit)
        fit()

    @staticmethod
    def _line(a, b, color):
        row = BoxLayout(size_hint_y=None, height=dp(30), spacing=dp(8))
        la = Label(text=a, markup=True, color=color, font_size=sp(15), halign="left", valign="middle", size_hint_x=0.42)
        lb = Label(text=b, markup=True, color=color, font_size=sp(15), halign="left", valign="middle")
        from ui.v1044_zoom import zk
        for lbl in (la, lb):
            lbl.bind(size=lambda l, s: setattr(l, "text_size", s))
            if zk() > 1:
                from ui.theme import fit_label
                fit_label(lbl, 0.7)
        if len(a) > 17 and "[" not in a:
            row.height = dp(46)
        if len(b) > 46 and "[" not in b:                   # 1.0.0.4: uzun etki yazısı birkaç satıra iner
            row.height = max(row.height, dp(30) + dp(19) * (len(b) // 46))
        row.add_widget(la)
        row.add_widget(lb)
        return row
