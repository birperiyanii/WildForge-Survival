"""1.0.0.4.3 köylü görünüşleri: 24 biyom x 20 meslek x kadın/erkek x yaşlı (assets/npc43, tools/figure43.py çizer).
Biyomun sayfası yalnız o biyomun köylüsü görününce yüklenir. Klasik doku paketi eski çizimleri korur."""
import json
import os

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "npc43")
_IDX, _SHEET, _REG = {}, {}, {}
STYLE = {"wood": "green_forest", "farm": "meadow", "tree": "dense_forest", "autumn": "autumn_forest", "oasis": "desert",
         "cabin": "snowy_forest", "mountain": "rocky_mountains", "stilt": "swamp", "stone": "forgotten_ruins",
         "jungle": "tropical_forest", "ash": "ashlands", "glow": "luminous_forest"}
KEEP = 4                                                    # bellekte en çok bu kadar biyom sayfası


def _index():
    if not _IDX:
        try:
            with open(os.path.join(ROOT, "index.json")) as f:
                _IDX.update(json.load(f))
        except (OSError, ValueError):
            _IDX["profs"] = []
    return _IDX


def _sheet(b):
    if b in _SHEET:
        _SHEET[b] = _SHEET.pop(b)                            # son kullanılan sona
        return _SHEET[b]
    p = os.path.join(ROOT, b + ".png")
    tex = None
    if os.path.exists(p):
        from kivy.core.image import Image as CI
        tex = CI(p, mipmap=False, nocache=True).texture
        tex.mag_filter = tex.min_filter = "nearest"
        while len([k for k in _SHEET if _SHEET[k] is not None]) >= KEEP:
            old = next(k for k in _SHEET if _SHEET[k] is not None)
            _SHEET.pop(old)
            for q in [q for q in _REG if q[0] in (old, "bust")]:
                del _REG[q]
    _SHEET[b] = tex
    return tex


def biome_of(game, n):
    """Köylünün köyünün biyomu; bulunamazsa durduğu yerinki."""
    c = game.__dict__.setdefault("_npc43", {})
    vid = n.d.get("vid") or str(n.d.get("id", "")).partition("#")[0]
    b = c.get(vid) if vid else None
    if b:
        return b
    if vid:
        for get in (lambda: (game.settlement(vid) or {}), lambda: game.lay_of(vid)["v"]):
            try:
                v = get()
            except Exception:
                continue
            q = v.get("biome") if hasattr(v, "get") else None
            if q and os.path.exists(os.path.join(ROOT, q + ".png")):
                b = q
                break
            if hasattr(v, "get") and v.get("style") in STYLE:
                b = STYLE[v["style"]]
        if b:
            c[vid] = b
            return b
    try:
        q = game.world.biome_at(int(n.x // 32), int(n.y // 32))
    except Exception:
        q = None
    return q if q and os.path.exists(os.path.join(ROOT, q + ".png")) else "green_forest"


def look(sp, biome, prof, female=False, old=False, d="down", f=0):
    """-> (doku, ayna) ya da None (Klasik paket, bilinmeyen meslek)."""
    ix = _index()
    if str(getattr(sp, "pack", "")).startswith("klasik") or prof not in ix["profs"]:
        return None
    flip = d == "left"
    d = "right" if flip else d if d in ix["dirs"] else "down"
    key = (biome, prof, bool(female), bool(old), d, f)
    t = _REG.get(key)
    if t is None:
        s = _sheet(biome)
        if s is None:
            return look(sp, "green_forest", prof, female, old, "left" if flip else d, f) if biome != "green_forest" else None
        w, h = ix["w"], ix["h"]
        x = (ix["profs"].index(prof) * 2 + bool(female)) * w
        r = bool(old) * 9 + ix["dirs"].index(d) * 3 + f % 3
        t = _REG[key] = s.get_region(x, s.height - (r + 1) * h, w, h)
    elif biome in _SHEET:
        _SHEET[biome] = _SHEET.pop(biome)
    return t, flip


def npc_look(sp, game, n, d=None, f=0):
    return look(sp, biome_of(game, n), n.prof, n.d.get("female"), n.d.get("age") == "yaşlı", d or n.dir, f)


def portrait(sp, game, n):
    """Pencerelerde köylünün önden resmi (doku) ya da None."""
    q = npc_look(sp, game, n, "down", 0)
    return q[0] if q else None


def bust(sp, game, n):
    """Konuşma penceresi için baş ve omuzlar (22x18 parça)."""
    q = npc_look(sp, game, n, "down", 0)
    if not q:
        return None
    t = q[0]
    k = ("bust", id(t))
    r = _REG.get(k)
    if r is None or r[0] is not t:
        r = _REG[k] = (t, t.get_region(0, t.height - 20, t.width, 20))
    return r[1]
