"""v1.0.0.3.7 sıvı/gaz/boya arayüzü: karışım sıvılarının dokuları ve renkleri, buhar, boyalı yapı/eşya/kıyafet
rengi, fırlatılan gaz şişesi ve boyama penceresi. install() bir kez, ui.sprites yüklendikten sonra çağrılır."""

from kivy.metrics import dp, sp
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView

from game.items import ITEMS
from game.v1037 import liquids37 as Q

_DONE = []


def dye_rgb(grp):
    """Boya rengi (0..1). Karışımlar iki rengin ortası."""
    from game import liquids as L
    from game.v1043.dyes43 import rgb
    n = rgb(grp)
    if n is not None:                                # 1.0.0.4.3 boyaları
        return n
    c = L.LIQUIDS.get(grp, {}).get("color")
    if c is None:
        return None
    if grp == "shadow":
        return (0.30, 0.28, 0.38)                    # siyah boya: koyu gri (doku tamamen kararmasın)
    return tuple(min(1.0, v * 1.05) for v in c)


def tint(rgba, grp):
    c = dye_rgb(grp) if grp else None
    if c is None:
        return rgba
    r = rgba or (1, 1, 1, 1)
    return (r[0] * c[0], r[1] * c[1], r[2] * c[2], r[3] if len(r) > 3 else 1)


_GREY = {}


def grey_tex(tex):
    """Boyama için dokunun açık gri hâli: renk sonra çarpılınca boya gerçekten o renge döner."""
    if tex is None:
        return None
    k = id(tex)
    g_ = _GREY.get(k)
    if g_ is not None:
        return g_
    from kivy.graphics.texture import Texture
    try:
        px = bytearray(tex.pixels)
    except Exception:
        return tex
    for i in range(0, len(px), 4):
        if px[i + 3]:
            lum = px[i] * 0.3 + px[i + 1] * 0.59 + px[i + 2] * 0.11
            v = min(255, int(lum * 1.25 + 40))
            px[i] = px[i + 1] = px[i + 2] = v
    t = Texture.create(size=tex.size, colorfmt="rgba")
    t.blit_buffer(bytes(px), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    _GREY[k] = (t, tex)                       # kaynak doku da saklanır (id yeniden kullanılmasın)
    return _GREY[k]


def _grey(tex):
    r = grey_tex(tex)
    return r[0] if isinstance(r, tuple) else r


def _meta_dye(slot):
    if slot and len(slot) > 3 and isinstance(slot[3], dict):
        return slot[3].get("dye")
    return None


def install():
    if _DONE:
        return
    _DONE.append(True)
    from game import liquids as L
    from . import sprites as S
    # --- karışım sıvılarının karo adları, harita rengi ve derinlik tonları
    for i, (grp, (a, b)) in enumerate(Q.MIXES.items()):
        t = Q.MIX_TILE[grp]
        nm = grp + "_pool"
        S.TILE_NAMES[t] = nm
        S.LIQ_TONES[grp] = Q.MIX_TONES[grp]
        S.MAP_COLORS[t] = S.LIQ_TONES[grp][1]
        mark = (248 - i, 6 + i, 255)
        S._LIQ_MARK[nm] = mark
        S._MARK_GRP[mark] = grp
        S.LIQ_MIX_GRP[grp] = 0.93
        S.LIQ_DEPTH_GAIN[grp] = 1.75
    from . import tileblend as TB
    for grp in Q.MIXES:
        TB.BLEND_PRIO.setdefault(grp + "_pool", 0)           # kıyıya düzensiz taşsın (öteki göletler gibi)
    _dt = S._derive_tiles

    def _derive_tiles(tiles):
        tiles = _dt(tiles)
        for grp in Q.MIXES:
            nm = grp + "_pool"
            if nm not in tiles and "mana_pool" in tiles:
                tiles[nm] = tiles["mana_pool"]
        return tiles
    S._derive_tiles = _derive_tiles
    # --- boyalı yapılar: gri doku × boya rengi
    from . import renderer as R
    _dob = R.WorldView._draw_obj

    def _draw_obj(self, pool, obj):
        d = (obj.get("data") or {}).get("dye")
        if not d:
            return _dob(self, pool, obj)
        sp_ = self.sprites
        ot = sp_.obj_texture
        sp_.obj_texture = lambda o, t, _ot=ot: _grey(_ot(o, t))
        try:
            return _dob(self, pool, obj)
        finally:
            del sp_.obj_texture
    R.WorldView._draw_obj = _draw_obj
    _wt = R.wood_tint

    def wood_tint(obj):
        rgba = _wt(obj)
        d = (obj.get("data") or {}).get("dye") if isinstance(obj, dict) else None
        return tint(rgba, d) if d else rgba
    R.wood_tint = wood_tint
    # --- buhar: yoğun beyaz bulut; fırlatılan şişe
    _dgz = R.WorldView._draw_gas_zones

    def _draw_gas_zones(self, op, zones, t):
        _dgz(self, op, zones, t)
        puff = getattr(self.sprites, "puff_steps", None) or self.sprites.puff
        for zx, zy, r, kind in zones:
            if kind == "steam":
                for k in range(3):
                    rr = r * (0.7 + 0.18 * k)
                    op.draw(puff, zx - rr, zy - rr * 0.8, rr * 2, rr * 1.6, (1, 1, 1, 0.42))
    R.WorldView._draw_gas_zones = _draw_gas_zones
    # --- boyalı eşya ikonu
    from .hud import SlotView
    _set = SlotView.set

    def set_(self, slot, selected=False, highlight=False):
        _set(self, slot, selected=selected, highlight=highlight)
        d = _meta_dye(slot)
        c = dye_rgb(d) if d else None
        if slot and c is not None:
            self._icon.texture = _grey(self._icon.texture)
            self._iconc.rgba = (c[0], c[1], c[2], 1)
        elif slot:
            self._iconc.rgba = (1, 1, 1, 1)
    SlotView.set = set_


def draw_bombs(renderer, pool):
    """Havada giden gaz şişeleri."""
    g = renderer.game
    for b in g.__dict__.get("_gas_bombs") or ():
        ic = renderer.sprites.icon("gas_bomb_" + b[5])
        if ic is not None:
            pool.draw(ic, round(b[0] - 9), round(b[1] - 9), 18, 18, (1, 1, 1, 1))


# ---------------------------------------------------------------------- boyama penceresi
def open_dye_panel(screen, dye_slot):
    from .panels import BasePanel, title_label
    from .hud import SlotView, TEXT_LIGHT, flat_button
    g = screen.game
    s = g.inventory.slots[dye_slot]
    if not s:
        return None
    grp = ITEMS[s[0]].get("dye")

    class DyePanel(BasePanel):
        def __init__(self, **kw):
            kw.setdefault("size_hint", (0.8, 0.86))
            super().__init__(screen, **kw)
            self.corner_close()
            self.root_box.add_widget(title_label("Boyama · %s Boya" % Q.group_name(grp)))
            self.info = Label(text="Boyamak istediğin eşyaya ya da giydiğin kıyafete dokun. Her boyama 1 boya "
                                   "harcar.", font_size=sp(14), color=TEXT_LIGHT, size_hint_y=None, height=dp(40),
                              halign="center")
            self.info.bind(size=lambda l_, s_: setattr(l_, "text_size", s_))
            self.root_box.add_widget(self.info)
            sv = ScrollView()
            self.box = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
            self.box.bind(minimum_height=self.box.setter("height"))
            sv.add_widget(self.box)
            self.root_box.add_widget(sv)
            self.btns = {}
            self.refresh()

        def _row(self, title, items):
            if not items:
                return
            self.box.add_widget(Label(text="[b]%s[/b]" % title, markup=True, size_hint_y=None, height=dp(24),
                                      color=(0.98, 0.84, 0.42, 1)))
            gl = GridLayout(cols=9, spacing=dp(8), size_hint_y=None)
            gl.bind(minimum_height=gl.setter("height"))
            for where, it in items:
                sv_ = SlotView(screen.sprites, size_hint=(None, None), size=(dp(54), dp(54)))
                sv_.set(it)
                sv_.bind(on_release=lambda w_, wh=where: self._dye(wh))
                self.btns[where] = sv_
                gl.add_widget(sv_)
            self.box.add_widget(gl)

        def refresh(self):
            self.box.clear_widgets()
            self.btns = {}
            inv = [(("inv", i), it) for i, it in enumerate(g.inventory.slots)
                   if it and i != dye_slot and ITEMS[it[0]].get("stack", 1) <= 1 and not ITEMS[it[0]].get("liquid")]
            eq = [(("eq", k), it) for k, it in g.equipment.items() if it]
            self._row("Giydiklerin", eq)
            self._row("Çantandaki eşyalar", inv)
            if not inv and not eq:
                self.box.add_widget(Label(text="Boyanacak eşya yok.", size_hint_y=None, height=dp(30)))

        def _dye(self, where):
            if g.dye_item(dye_slot, where):
                it = g.inventory.slots[where[1]] if where[0] == "inv" else g.equipment.get(where[1])
                self.info.text = "%s boyandı." % ITEMS[it[0]]["name"]
            if not g.inventory.slots[dye_slot] or not ITEMS[g.inventory.slots[dye_slot][0]].get("dye"):
                self.dismiss()
                return
            self.refresh()

    p = DyePanel()
    if hasattr(screen, "open_panel"):
        screen.open_panel(p)
    else:
        p.open()
    return p
