"""1.0.0.4.3 blok ve odun çeşitlerinin çizimi ve Malzeme Penceresi. Karo: assets/sprites/mat43_<malzeme>.png, biçim: parçanın
etkin doku paketindeki dokusu (game/v1043/skin43.compose). Her birleşim bir kez üretilir ve saklanır."""

from kivy.graphics.texture import Texture

from game.v1039.blocks import WOOD_PAL, STONE_PAL, BLOCK
from game.v1043 import blocks43 as B43, skin43 as K
from game.v1043.blocks_data import MAT
from game.v1043.woods_data import FURNITURE
from . import v1039_blocks as V39

_CACHE = {}
_ICONS = {}
NEWP = (B43.WINDOW, B43.PILLAR, B43.STEP, B43.GATE)


def is43(mat):
    return mat in MAT or mat in B43.MATV


def _mk(px, size, src=None):
    t = Texture.create(size=size, colorfmt="rgba")
    t.blit_buffer(bytes(px), colorfmt="rgba", bufferfmt="ubyte")
    t.mag_filter = "nearest"
    if src is not None:
        t.min_filter = src.min_filter or "nearest"
        sp = V39._SP[0]
        if sp is not None and id(src) in sp.hd:
            sp.hd[id(t)] = sp.hd[id(src)]
    return t


def skin(texd, name, mat):
    """Parça dokusu 'name', malzeme karosuyla kaplanmış. Karo ya da biçim yoksa None."""
    key = (name, mat)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    tile = texd.get("mat43_" + mat)
    base = None if name in K.WOODMASK else texd.get(name + "__stone") or (
        texd.get("floor_inner__stone") if name == "wood_floor" else None)
    base = base or texd.get(name)
    if tile is None or base is None:
        return None
    w, h = base.size
    out = _mk(K.compose(name, V39.up_pixels(base), w, h, V39.up_pixels(tile), tile.width, tile.height, K.alpha_of(mat), top_first=False),
              base.size, base)
    _CACHE[key] = out
    return out


def dyed_cloth(tex, wood, color):
    """Boyalı yatak: örtü boyanın renginde, tahta kendi odununda."""
    from game.v1043.dye_data import DYES
    key = (id(tex), "d:%s:%s" % (wood, color))
    hit = _CACHE.get(key)
    if hit is None:
        raw = V39.up_pixels(tex)
        out = bytearray(V39.up_pixels(soft_skin(tex, wood)))
        c = DYES[color][1]
        ids = [i for i in range(0, len(raw), 4) if raw[i + 3] and K._cloth_px(raw[i], raw[i + 1], raw[i + 2])]
        lum = [0.3 * raw[i] + 0.59 * raw[i + 1] + 0.11 * raw[i + 2] for i in ids]
        mid = max(1.0, sorted(lum)[int(len(lum) * 0.6)]) if lum else 1.0
        for i, v in zip(ids, lum):
            f = v / mid
            for j in range(3):
                out[i + j] = int(min(255, c[j] * max(0.5, f) if f <= 1 else c[j] + (255 - c[j]) * min(1.0, (f - 1) * 1.4)))
        hit = _CACHE[key] = _mk(out, tex.size, tex)
    return hit


def soft_skin(tex, wood):
    """Yatak ve hayvan yatağı: tahta odunun renginde, örtü ve minder o odunun kumaş renginde (Meşe'de de)."""
    key = (id(tex), "y:%s" % (wood or "wood"))
    hit = _CACHE.get(key)
    if hit is None:
        px = K.recolor_cloth(V39.up_pixels(tex), wood or "wood")
        if wood not in (None, "wood") and wood in WOOD_PAL:
            w = K.recolor_wood(V39.up_pixels(tex), list(WOOD_PAL[wood][1]))
            b = V39.up_pixels(tex)
            for i in range(0, len(b), 4):                       # tahta pikselleri: örtü sayılmayan ve boyanan
                if w[i:i + 3] != b[i:i + 3] and not K._cloth_px(b[i], b[i + 1], b[i + 2]):
                    px[i:i + 3] = w[i:i + 3]
        hit = _CACHE[key] = _mk(px, tex.size, tex)
    return hit


SOFT = ("bed", "pet_bed")


def wood_skin(tex, wood):
    """Mobilya ve yeni parçalar: yalnız ahşap pikseller o odunun rengine boyanır."""
    if wood in (None, "wood") or wood not in WOOD_PAL:
        return tex
    key = (id(tex), wood)
    hit = _CACHE.get(key)
    if hit is None:
        hit = _CACHE[key] = _mk(K.recolor_wood(V39.up_pixels(tex), list(WOOD_PAL[wood][1])), tex.size, tex)
    return hit


def stone_new(texd, name, mat):
    """Yeni parçaların bugünkü 7 taştan görünüşü (karosu olmayanlar): taşın zemin dokusu karo olarak kullanılır."""
    key = (name, "s:" + mat)
    hit = _CACHE.get(key)
    if hit is None:
        tile = V39.mat_texture(texd, "floor_inner", mat)
        base = texd.get(name)
        if tile is None or base is None:
            return base
        hit = _CACHE[key] = _mk(K.compose(name, V39.up_pixels(base), base.width, base.height, V39.up_pixels(tile), tile.width, tile.height,
                                          top_first=False), base.size, base)
    return hit


def new_piece(texd, name, mat):
    base = texd.get(name)
    if base is None:
        return None
    if mat in (None, "wood"):
        return base
    if mat in WOOD_PAL:
        return wood_skin(base, mat)
    if is43(mat):
        return skin(texd, name, mat) or base
    return stone_new(texd, name, mat) or base


ICON_BASE = {"wood_wall": "icon_wood_wall", BLOCK: "icon_block_wall"}


def piece_icon(sp, piece, mat):
    """İnşa çubuğu ve Malzeme Penceresi için parça ikonu, seçilen malzemeyle."""
    if mat is None or mat == "wood":
        return sp.icon(piece)
    t = sp.icons.get("%s__%s" % (piece, mat))
    if t is not None:
        return t
    key = (piece, mat)
    hit = _ICONS.get(key)
    if hit is None:
        ic = sp.icon(piece)
        tile = sp.tex.get("mat43_" + mat) if is43(mat) else V39.mat_texture(sp.tex, "floor_inner", mat)
        if ic is None or tile is None:
            return ic
        nm = piece if piece in K.WOODMASK else "icon"
        hit = _ICONS[key] = _mk(K.compose(nm, V39.up_pixels(ic), ic.width, ic.height, V39.up_pixels(tile), tile.width, tile.height,
                                          K.alpha_of(mat) if is43(mat) else 1.0, top_first=False), ic.size, ic)
    return hit


def gate_name(g, o):
    l, r, d, u = g.world.fence_mask(o["tx"], o["ty"])
    vert = (u or d) and not (l or r) if (l or r or u or d) else o.get("rot", 0) == 1
    return "garden_gate" + ("_v" if vert else "") + ("_open" if o.get("state") == "open" else "")


def install():
    from . import renderer as R, sprites as S, build as BB
    if getattr(R, "_v1043_blocks", False):
        return
    R._v1043_blocks = True
    _load = S.Sprites.load

    def load(self, pack):
        _CACHE.clear()
        _ICONS.clear()
        return _load(self, pack)
    S.Sprites.load = load

    # zemin, duvar, çit, çatı: 1.0.0.3.9 yolu yeni malzemeleri de tanır
    _h, _mt = V39.handled, V39.mat_texture
    V39.handled = lambda m: _h(m) or is43(m)

    def mat_texture(texd, name, mat, fallback=None):
        if is43(mat):
            t = skin(texd, name, mat)
            return t if t is not None else fallback if fallback is not None else texd.get(name)
        return _mt(texd, name, mat, fallback)
    V39.mat_texture = mat_texture

    _ot = S.Sprites.obj_texture

    def obj_texture(self, obj, t=0.0):
        k = obj["kind"]
        m = (obj.get("data") or {}).get("wood")
        if k in NEWP and k != B43.GATE:
            return new_piece(self.tex, k, m)
        tex = _ot(self, obj, t)
        if k in SOFT and tex is not None:
            from .v1037_liquids import new_dye
            c = new_dye(obj) if k == "bed" else None
            return dyed_cloth(tex, m, c) if c else soft_skin(tex, m)
        if k in FURNITURE and m and tex is not None:
            return wood_skin(tex, m)
        if k == BLOCK and is43(m):
            return skin(self.tex, BLOCK, m) or tex
        return tex
    S.Sprites.obj_texture = obj_texture

    _do = R.WorldView._draw_obj

    def _draw_obj(self, pool, obj):
        if obj["kind"] == B43.GATE:
            tex = new_piece(self.sprites.tex, gate_name(self.game, obj), (obj.get("data") or {}).get("wood"))
            self._put(pool, tex, (obj["tx"] + 0.5) * R.TILE, obj["ty"] * R.TILE + 2)
            return
        return _do(self, pool, obj)
    R.WorldView._draw_obj = _draw_obj

    _pt = R.WorldView._piece_tex

    def _piece_tex(self, kind, tx, ty, rot, state=""):
        if kind in NEWP:
            g = self.game
            m = g.build_wood() if getattr(g, "build", None) else None
            nm = gate_name(g, {"tx": tx, "ty": ty, "rot": rot, "state": state}) if kind == B43.GATE else kind
            return new_piece(self.sprites.tex, nm, m)
        return _pt(self, kind, tx, ty, rot, state)
    R.WorldView._piece_tex = _piece_tex

    _tint = R.wood_tint

    def wood_tint(obj):
        d = obj.get("data") if isinstance(obj, dict) else None
        if d and d.get("wood") and (obj["kind"] in FURNITURE or obj["kind"] in NEWP):
            return _tint({**obj, "data": {k: v for k, v in d.items() if k != "wood"}})
        return _tint(obj)
    R.wood_tint = wood_tint

    _upd = BB.BuildBar.update

    def update(self):
        _upd(self)
        g = self._game()
        b = getattr(g, "build", None)
        if b is None or getattr(self, "_v43_icm", 0) == b.get("wood"):
            return
        m = self._v43_icm = b.get("wood")
        sp = self.screen.app.sprites
        for it, s in self.slots.items():
            s._ic.texture = piece_icon(sp, it, m if m and g.build_uses_wood(it) and B43.allowed(it, m) else None)
    BB.BuildBar.update = update
