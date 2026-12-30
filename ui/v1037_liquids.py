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
    from . import v1039_blocks as V39
    try:
        px = bytearray(V39.up_pixels(tex))               # alt satır önce: doğrudan tex.pixels görüntüyü ters çevirirdi
    except Exception:
        return tex
    top = sorted(px[i] * 0.3 + px[i + 1] * 0.59 + px[i + 2] * 0.11 for i in range(0, len(px), 4) if px[i + 3] > 40)
    hi = max(40.0, top[int(len(top) * 0.96)]) if top else 255.0      # en açık yeri beyaza çek, dokusu kalsın
    tab = [255.0 * min(1.0, v / hi) ** 0.62 for v in range(256)]
    for i in range(0, len(px), 4):
        if px[i + 3]:
            v = min(255, int(tab[int(px[i] * 0.3 + px[i + 1] * 0.59 + px[i + 2] * 0.11)]))
            px[i] = px[i + 1] = px[i + 2] = v
    from .v1043_blocks import _mk
    t = _mk(px, tex.size, tex)
    t.min_filter = tex.min_filter or "nearest"           # sayfa parçasının (region) süzgeci boş olabilir
    _GREY[k] = (t, tex)                       # kaynak doku da saklanır (id yeniden kullanılmasın)
    return _GREY[k]


def _grey(tex):
    r = grey_tex(tex)
    return r[0] if isinstance(r, tuple) else r


def dyed_body(tex, grp):
    """Boyalı araç: yalnız renkli gövde boyanır; metal, tekerlek ve dış çizgi kalır."""
    from game.v1043 import dye_data as DD
    if tex is None or grp not in DD.DYES:
        return tex
    k = (id(tex), grp)
    hit = _GREY.get(k)
    if hit is not None:
        return hit
    from . import v1039_blocks as V39
    base = V39.up_pixels(tex)
    out = bytearray(base)
    c = DD.DYES[grp][1]
    ids = []
    for i in range(0, len(base), 4):
        r, g, b = base[i], base[i + 1], base[i + 2]
        if base[i + 3] < 40 or max(r, g, b) < 56:
            continue
        if max(r, g, b) - min(r, g, b) > 0.17 * max(r, g, b) + 4:
            ids.append(i)
    if ids:
        lum = [0.3 * base[i] + 0.59 * base[i + 1] + 0.11 * base[i + 2] for i in ids]
        hi = max(1.0, sorted(lum)[int(len(lum) * 0.8)])
        for i, v in zip(ids, lum):
            f = v / hi
            for j in range(3):
                out[i + j] = int(min(255, c[j] * f if f <= 1 else c[j] + (255 - c[j]) * min(1.0, (f - 1) * 1.2)))
    from .v1043_blocks import _mk
    hit = _GREY[k] = _mk(out, tex.size, tex)
    return hit


_NECK = {}


def neck(tex):
    """Hayvan dokusunda (sağa bakar) boyun: (sütun, üst kenarın alttan yüksekliği, tasma boyu) doku pikseliyle."""
    k = id(tex)
    if k not in _NECK:
        from . import v1039_blocks as V39
        px, w, h = V39.up_pixels(tex), tex.width, tex.height
        x = int(w * 0.69)
        best, run = (0, 0), 0
        for y in range(h + 1):
            if y < h and px[(y * w + x) * 4 + 3] > 90:
                run += 1
            else:
                if run >= best[1]:
                    best = (y, run)                 # en uzun dolu bölüm: gövde ile boyun (boynuz değil)
                run = 0
        _NECK[k] = (x + 0.5, best[0] - 1, max(2.0, min(best[1] * 0.62, h * 0.3)), tex)
    return _NECK[k][:3]


def new_dye(o):
    """Bu nesnenin 1.0.0.4.3 boyası (eski boya ya da boyasızsa None)."""
    from game.v1043.dye_data import DYES
    d = ((o or {}).get("data") or {}).get("dye")
    return d if d in DYES else None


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
        if new_dye(obj):                             # araç gövdesi ya da yatak örtüsü; üstüne renk çarpılmaz
            if obj["kind"] == "bed":                 # örtüyü v1043_blocks.soft_skin boyar
                return _dob(self, pool, obj)
            t0 = sp_.obj_texture
            sp_.obj_texture = lambda o, t, _ot=t0: dyed_body(_ot(o, t), d)
            obj = dict(obj, data={k: v for k, v in obj["data"].items() if k != "dye"})
            try:
                return _dob(self, pool, obj)
            finally:
                del sp_.obj_texture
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
        return tint(rgba, d) if d and not new_dye(obj) else rgba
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
    from game.v1043.dyes43 import dyeable_item, item_dye, plaster, DYES
    g = screen.game
    s = g.inventory.slots[dye_slot]
    if not s:
        return None
    grp = ITEMS[s[0]].get("dye")

    class DyePanel(BasePanel):
        wash = False

        def __init__(self, **kw):
            kw.setdefault("size_hint", (0.8, 0.86))
            super().__init__(screen, **kw)
            self.corner_close()
            self.root_box.add_widget(title_label("Boyama · %s Boya" % Q.group_name(grp)))
            top = BoxLayout(size_hint_y=None, height=dp(46), spacing=dp(10))
            self.info = Label(text="", font_size=sp(14), color=TEXT_LIGHT, halign="center", valign="middle")
            self.info.bind(size=lambda l_, s_: setattr(l_, "text_size", s_))
            top.add_widget(self.info)
            self.btn_wash = flat_button("Boyayı Çıkar", style="blue", size_hint_x=None, width=dp(150), on_release=self._mode)
            top.add_widget(self.btn_wash)
            self.root_box.add_widget(top)
            sv = ScrollView()
            self.box = GridLayout(cols=1, spacing=dp(8), size_hint_y=None)
            self.box.bind(minimum_height=self.box.setter("height"))
            sv.add_widget(self.box)
            self.root_box.add_widget(sv)
            self.btns = {}
            self.refresh()

        def _mode(self, *a):
            self.wash = not self.wash
            self.btn_wash.text = "Boyamaya Dön" if self.wash else "Boyayı Çıkar"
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

        def _left(self):
            return sum(q[1] for q in g.inventory.slots if q and q[0] == "dye_" + grp)

        def refresh(self, *a):
            self.box.clear_widgets()
            self.btns = {}
            # yıkarken eski kayıtta boyanmış her eşya görünür; boyarken yalnız boyanabilenler
            ok = (lambda it: bool(item_dye(it))) if self.wash else \
                (lambda it: item_dye(it) != grp and (plaster(it[0]) or dyeable_item(it[0])))
            inv = [(("inv", i), it) for i, it in enumerate(g.inventory.slots) if it and not ITEMS[it[0]].get("dye") and ok(it)]
            self._row("Giydiklerin", [(("eq", k), it) for k, it in g.equipment.items() if it and ok(it)])
            self._row("Sıva Blokları", [q for q in inv if plaster(q[1][0])])
            self._row("Çantandaki eşyalar", [q for q in inv if not plaster(q[1][0])])
            if not self.btns:
                self.box.add_widget(Label(text="Boyası çıkarılacak eşya yok." if self.wash else "Boyanacak eşya yok.",
                                          size_hint_y=None, height=dp(30)))
            n = g.inventory.count("bucket_water")
            self.info.text = ("Dokunduğun eşyanın boyası çıkar. Bir kova su bir eşyaya ya da 8 Sıva Bloğu'na yeter. Su kovan: %d" % n) \
                if self.wash else ("Dokunduğun eşya boyanır. 1 boya bir eşyaya ya da 8 Sıva Bloğu'na yeter. Kalan boya: %d" % self._left())

        def _dye(self, where):
            i = next((i for i, q in enumerate(g.inventory.slots) if q and q[0] == "dye_" + grp), -1)
            if not self.wash and i < 0:
                self.dismiss()
                return
            g.do43("dye43", -1 if self.wash else i, where[0], where[1])
            if getattr(g, "is_client", False):
                from kivy.clock import Clock
                Clock.schedule_once(self.refresh, 0.35)
            elif not self.wash and not self._left():
                self.dismiss()
                return
            self.refresh()

    p = DyePanel()
    if hasattr(screen, "open_panel"):
        screen.open_panel(p)
    else:
        p.open()
    return p
