"""1.0.0.4.3 karakter çizimi: kadın bedenine oturan kıyafet ve zırh, miğfer altında kalan saç, giyilen pelerin
(kurallar game/v1043/look43.py, çizimler tools/make_v1043_look.py)."""
from game.v1043.look43 import CAPES, UNDER_LEGS, shape

_C = {}
OV_HEAD = ("leather", "bronze", "crystal", "star", "steel")       # assets/sprites/ov_head_*.png
_TORSO = ("pc_shirt_", "pc_x_shirt_", "ov_chest")


def _rows(tex):
    """Dokunun pikselleri, ilk satır üstte (bytearray)."""
    from .v1039_blocks import up_pixels
    b, n = up_pixels(tex), tex.width * 4
    return bytearray().join(b[i:i + n] for i in range(len(b) - n, -1, -n))


def _back(px, w, h, src):
    from .v1043_blocks import _mk
    n = w * 4
    t = _mk(b"".join(bytes(px[i:i + n]) for i in range(len(px) - n, -1, -n)), (w, h))
    t.min_filter = "nearest"
    return t


def fit(tex, d, y0=0):
    """Katman kadın bedenine göre daralmış; aynı doku bir kez hesaplanır."""
    k = (id(tex), d, y0)
    r = _C.get(k)
    if r is None:
        w, h = int(tex.width), int(tex.height)
        out = tex if w != 16 else _back(shape(_rows(tex), w, h, y0, d), w, h, tex)
        r = _C[k] = (out, tex)                       # kaynak da tutulur: kimliği başka dokuya geçmesin
    return r[0]


def cut(tex, rows):
    """Saçın üst 'rows' satırı silinmiş (miğferin altında kalır)."""
    k = (id(tex), "cut", rows)
    r = _C.get(k)
    if r is None:
        w, h = int(tex.width), int(tex.height)
        px = _rows(tex)
        px[:rows * w * 4] = bytes(rows * w * 4)
        r = _C[k] = (_back(px, w, h, tex), tex)
    return r[0]


def female(look):
    return (look or {}).get("gender") == "female"


def worn(g):
    """(baş, göğüs, bacak) zırhı görünüyor mu? Baş: 0 yok, 5 kenarlı şapka, 10 kapalı miğfer (silinen saç satırı)."""
    look = getattr(g, "look", None) or {}
    eq = getattr(g, "equipment", None) or {}
    if not look.get("armor", True):
        return 0, False, False
    from game.items import ITEMS
    from .v1040_gear import has_layer
    hd = eq.get("head")
    top = 0
    if hd:
        k = hd[0]
        if has_layer(k):
            top = 5 if ITEMS.get(k, {}).get("set_key") == "leather" else 10
        elif k != "miner_lantern" and ITEMS.get(k, {}).get("material", "leather") in OV_HEAD:
            top = 5
    return top, bool(eq.get("chest")), bool(eq.get("legs") and has_layer(eq["legs"][0]))


def under(look, w):
    """Zırhın altından taşmasın: etekler pantolona, uzun üstler kısa hâline döner, şapka kalkar."""
    top, _chest, legs = w
    if not (top or legs):
        return look
    look = dict(look)
    if top:
        look["hat"] = "none"
    if legs:
        look["pants"] = "trousers"
        look["shirt"] = UNDER_LEGS.get(look.get("shirt"), look.get("shirt"))
    return look


def layer(name, tex, look, d, w=(0, False, False)):
    if w[0] and name.startswith(("pc_hair_", "pc_x_hair_")):
        tex = cut(tex, w[0])
    if female(look) and name.startswith(_TORSO):
        tex = fit(tex, d)
    return tex


def sheet_variant(name):
    """fx sayfasının "#f" (kadın bedenine oturan) ve "#g" (boya için gri) hâli; sayfa bir kez işlenir."""
    from .v1040_gear import _tex
    base, _, kinds = name.partition("#")
    src = _tex(base)
    w, h = int(src.width), int(src.height)
    px = _rows(src)
    ch, y0 = (24, 0) if base == "cape43" else (28, 4)
    first = 0 if base == "cape43" else 12                # zırh sayfasında ilk 12 sütun miğfer: daralmaz
    if "f" in kinds:
        for col in range(first, w // 16):
            d = ("down", "up", "left", "right")[col // 3 % 4]
            if base == "cape43" and d == "up":
                continue
            for row in range(h // ch):
                at = [((row * ch + y) * w + col * 16) * 4 for y in range(ch)]
                c = shape(b"".join(bytes(px[o:o + 64]) for o in at), 16, ch, y0, d)
                for y, o in enumerate(at):
                    px[o:o + 64] = c[y * 64:y * 64 + 64]
    if "g" in kinds:
        n = w * ch * 4
        for row in range(h // ch):                       # her takım kendi en açık yerine göre beyazlaşır
            o = row * n
            lum = [px[i] * 0.3 + px[i + 1] * 0.59 + px[i + 2] * 0.11 for i in range(o, o + n, 4)]
            top = sorted(v for i, v in enumerate(lum) if px[o + i * 4 + 3] > 40)
            hi = max(40.0, top[int(len(top) * 0.96)]) if top else 255.0
            for i, v in enumerate(lum):
                k = o + i * 4
                if px[k + 3]:
                    px[k] = px[k + 1] = px[k + 2] = min(255, int(255.0 * min(1.0, v / hi) ** 0.62))
    return _back(px, w, h, src)


def draw_cape(pool, g, p, f, rgba, x, by):
    """Kuşanılan pelerin: önde omuzda ve yanlarda, arkada bütün sırtta."""
    it = (getattr(g, "equipment", None) or {}).get("cape")
    if not it or it[0] not in CAPES:
        return
    from .v1037_liquids import tint, _meta_dye
    from .v1040_gear import cell, DIRS
    from .renderer import PS
    dye = _meta_dye(it)
    sheet = "cape43" + ("#f" if female(getattr(g, "look", None)) else "") + ("#g" if dye else "")
    t = cell(sheet, DIRS.get(p.dir, 0) * 3 + f, CAPES.index(it[0]), 16, 24)
    pool.draw(t, round((x - 16) / PS) * PS, by, 32, 48, tint(rgba, dye) if dye else rgba)


class Tags:
    """Köylü adları: aynı karede üst üste gelen yazı yukarı kayar."""

    def __init__(self):
        self.frame, self.rects = -1, []

    def lift(self, x, y, w, h):
        from kivy.clock import Clock
        if Clock.frames != self.frame:
            self.frame, self.rects = Clock.frames, []
        for _ in range(5):
            hit = [q for q in self.rects if x < q[0] + q[2] and q[0] < x + w and y < q[1] + q[3] and q[1] < y + h]
            if not hit:
                break
            y = max(q[1] + q[3] for q in hit) + 1
        self.rects.append((x, y, w, h))
        return y


TAGS = Tags()
