"""1.0.0.3.9 yapı bloğu çeşitlerinin çizimi (onaylı örnek: v1.0.0.3.9/yapi-bloklari/yapi-ornek*.png).

Parçanın (zemin, duvar bloğu, ince duvar, kapı, çit, çatı, sandık, sal, tekne) etkin doku paketindeki kendi
dokusu, seçilen odunun ya da taşın 4 tonlu paletine boyanır. Odunda yalnız ahşap renkli pikseller boyanır; ip,
demir ve dış çizgi olduğu gibi kalır. Taşta taban doku (taş ya da tuğla) boyanır; Kaba Taş ve Tuğla olduğu gibi.
Meşe (Odun) bugünkü görünüşüdür. Boyanan doku bir kez üretilir ve saklanır (doku paketi değişince yeniden)."""

import colorsys

from kivy.graphics.texture import Texture

from game.v1039.blocks import WOOD_PAL, STONE_PAL, BLOCK

_CACHE = {}
_SP = [None]
OBJ_KINDS = ("chest", "raft", "boat", BLOCK, "wood_door", "wood_fence", "wood_roof", "wood_floor")


def up_pixels(tex):
    """Dokunun pikselleri, ilk satır altta. Dosyadan yüklenen doku bellekte ters durur (tex_coords çevrik); Kivy'nin pixels'i
    ham belleği verdiğinden boyanan kopyalar baş aşağı çıkıyordu (1.0.0.4.3)."""
    b, tc = tex.pixels, tex.tex_coords
    if tc[1] <= tc[5]:
        return b
    n = tex.width * 4
    return b"".join(b[i:i + n] for i in range(len(b) - n, -1, -n))


def _lum(r, g, b):
    return 0.3 * r + 0.59 * g + 0.11 * b


def _mask(r, g, b, a, stone):
    if a == 0:
        return False
    h, l, s = colorsys.rgb_to_hls(r / 255.0, g / 255.0, b / 255.0)
    if l < 0.12:
        return False
    return stone or (h <= 0.14 and s > 0.18)


def recolor_tex(tex, pal, stone=False):
    """Dokunun malzeme piksellerini palete boyar (sonuç saklanır)."""
    key = (id(tex), tuple(pal[0]), stone)
    hit = _CACHE.get(key)
    if hit is not None:
        return hit
    px = bytearray(up_pixels(tex))
    n = len(px) // 4
    idx = [i for i in range(n) if _mask(px[4 * i], px[4 * i + 1], px[4 * i + 2], px[4 * i + 3], stone)]
    if idx:
        vals = [_lum(px[4 * i], px[4 * i + 1], px[4 * i + 2]) for i in idx]
        lo, hi = min(vals), max(vals)
        span = max(1.0, hi - lo)
        for i, v in zip(idx, vals):
            t = (v - lo) / span * 3.0
            j = min(2, int(t))
            f = t - j
            a, b = pal[j], pal[j + 1]
            px[4 * i] = int(a[0] * (1 - f) + b[0] * f)
            px[4 * i + 1] = int(a[1] * (1 - f) + b[1] * f)
            px[4 * i + 2] = int(a[2] * (1 - f) + b[2] * f)
    out = Texture.create(size=tex.size, colorfmt="rgba")
    out.blit_buffer(bytes(px), colorfmt="rgba", bufferfmt="ubyte")
    out.mag_filter = "nearest"
    out.min_filter = tex.min_filter
    sp = _SP[0]
    if sp is not None and id(tex) in sp.hd:
        sp.hd[id(out)] = sp.hd[id(tex)]
    _CACHE[key] = out
    return out


def handled(mat):
    return mat in WOOD_PAL or mat in STONE_PAL


def mat_texture(tex_dict, name, mat, fallback=None):
    """Parça dokusunun malzemeye göre boyanmış hâli. name: doku adı (ör. wall_face, wood_fence)."""
    if mat in STONE_PAL:
        _n, base, pal = STONE_PAL[mat]
        bt = tex_dict.get(name + "__" + base)
        if bt is None and name == "wood_floor":
            bt = tex_dict.get("floor_inner__" + base)
        if bt is None:
            bt = fallback if fallback is not None else tex_dict.get(name)
        if bt is None:
            return None
        return bt if pal is None else recolor_tex(bt, pal, stone=True)
    bt = fallback if fallback is not None else tex_dict.get(name)
    if bt is None or mat in (None, "wood") or mat not in WOOD_PAL:
        return bt
    return recolor_tex(bt, WOOD_PAL[mat][1])


def install():
    from . import renderer as R
    from . import sprites as S
    if getattr(R, "_v1039_blocks", False):
        return
    R._v1039_blocks = True

    _load = S.Sprites.load

    def load(self, pack):
        _CACHE.clear()
        _SP[0] = self
        return _load(self, pack)
    S.Sprites.load = load

    _mt = R.mat_tex

    def mat_tex(sp, name, obj):
        m = (obj.get("data") or {}).get("wood") if obj else None
        if name == "floor_inner" and m in (None, "wood") and str(getattr(sp, "pack", "")).startswith("yenitarz"):
            return recolor_tex(sp.tex[name], WOOD_PAL["wood"][1])       # 1.0.0.4.3: Meşe zemini de kendi odununun renginde
        if handled(m):
            t = mat_texture(sp.tex, name, m)
            if t is not None:
                return t
        return _mt(sp, name, obj)
    R.mat_tex = mat_tex

    _MT = R._MatTex

    class _MatTex(_MT):
        def __getitem__(self, k):
            if handled(self.mat):
                t = mat_texture(self.tex, k, self.mat)
                if t is not None:
                    return t
            return _MT.__getitem__(self, k)
    R._MatTex = _MatTex

    _wt = R.wood_tint

    def wood_tint(obj):
        d = obj.get("data") if isinstance(obj, dict) else None
        if d and handled(d.get("wood")):
            o2 = dict(obj)
            o2["data"] = {k: v for k, v in d.items() if k != "wood"}
            return _wt(o2)                          # boya (dye) çarpanı kalır, odun rengi dokuda
        return _wt(obj)
    R.wood_tint = wood_tint

    _ot = S.Sprites.obj_texture

    def obj_texture(self, obj, t=0.0):
        tex = _ot(self, obj, t)
        k = obj.get("kind")
        m = (obj.get("data") or {}).get("wood")
        if k in ("chest", "raft", "boat", BLOCK) and handled(m) and tex is not None:
            return mat_texture(self.tex, k, m, fallback=None if m in STONE_PAL else tex) or tex
        return tex
    S.Sprites.obj_texture = obj_texture

    _pt = R.WorldView._piece_tex

    def _piece_tex(self, kind, tx, ty, rot, state=""):
        tex = _pt(self, kind, tx, ty, rot, state)
        if kind not in OBJ_KINDS:
            return tex
        g = self.game
        o = g.world.obj_at(tx, ty)
        if o is not None and o["kind"] == kind:
            m = (o.get("data") or {}).get("wood")
        else:
            m = g.build_wood() if getattr(g, "build", None) else None
        if not handled(m):
            return tex
        if m in STONE_PAL:
            return mat_texture(self.sprites.tex, kind, m) or tex
        return mat_texture(self.sprites.tex, kind, m, fallback=tex) or tex
    R.WorldView._piece_tex = _piece_tex

    from . import build as B
    _upd = B.BuildBar.update

    def update(self):
        _upd(self)
        g = self._game()
        b = getattr(g, "build", None)
        if b is None:
            return
        m = b.get("wood")
        if getattr(self, "_v39_icm", 0) == m:
            return
        self._v39_icm = m
        sp = self.screen.app.sprites if hasattr(self, "screen") else None
        if sp is None:
            return
        for it, s in self.slots.items():               # parça ikonları seçilen malzemeyle
            tex = sp.icons.get("%s__%s" % (it, m)) if m else None
            if tex is None or (m in STONE_PAL and not g.build_uses_wood(it)):
                tex = sp.icon(it)
            s._ic.texture = tex
    B.BuildBar.update = update
