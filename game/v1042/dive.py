"""1.0.0.4.2 su altı ganimetleri (kullanıcı: "Su altındaki sandıklar, batık kalıntılar, nadir malzemeler ve özel su
altı keşif alanları.").

Yüzerek üstüne gelinir, eylem düğmesiyle dalınır: her dalış nefes harcar (100 üzerinden 30; Deniz Nefesi Bilekliği
varsa harcamaz, Küçük Çapa yarıya indirir). Beş alan: Batık Gemi, Batık Sandıklar, İnci Yatağı, Batık Tapınak,
Mercan Bahçesi. Su altı dünyası ve deniz biyomları 1.0.0.4.4'te. Saf Python."""

import math
import random

from ..config import TILE
from ..items import ITEMS
from ..world import hash2
from . import sites as S
from .layouts import Sketch

W_CELL, W_CHANCE = 72, 0.85
COST = 30.0
SPOTS = {
    "gemi": ("Batık Gemi", "wreck_compass"), "sandik": ("Batık Sandıklar", "anchor_charm"),
    "inci": ("İnci Yatağı", "pearl_flask"), "tapinak": ("Batık Tapınak", "conch_horn"),
    "mercan": ("Mercan Bahçesi", "coral_lure"),
}
LOOT = (("coin", 10, 40), ("ancient_coin", 1, 4), ("pearl", 1, 1), ("coral", 1, 3), ("gold_ingot", 1, 2),
        ("silver_ingot", 1, 3), ("relic", 1, 1), ("glass", 1, 3), ("sapphire", 1, 1), ("rope", 1, 3), ("starfish", 1, 2),
        ("seashell", 1, 3))


def _sk(r, k):
    s = Sketch(r)
    if k == "gemi":
        s.put(0, 1, "wreckship")
        s.put(-4, -1, "sunkchest", prize=SPOTS[k][1])
        s.put(3, -2, "sunkchest")
        s.put(5, 1, "anchor")
        for x, y in ((-3, 3), (4, 3), (0, -3)):
            s.put(x, y, "coral")
    elif k == "sandik":
        s.put(0, 0, "sunkchest", prize=SPOTS[k][1])
        for x, y in ((-3, 1), (3, 2), (1, -3)):
            s.put(x, y, "sunkchest")
        s.put(-2, -2, "anchor")
        s.put(4, -1, "coral")
    elif k == "inci":
        s.put(0, 0, "clam", prize=SPOTS[k][1])
        for x, y in ((-3, 1), (3, 1), (-2, -2), (2, -2), (0, 3)):
            s.put(x, y, "clam")
        for x, y in ((-5, -1), (5, -1)):
            s.put(x, y, "shell")
    elif k == "tapinak":
        for x in (-4, 4):
            for y in (-2, 2):
                s.put(x, y, "pillar")
        s.put(0, 3, "statue")
        s.put(0, 0, "sunkchest", prize=SPOTS[k][1])
        s.put(-2, -2, "pillar_low")
        s.put(2, -3, "sunkchest")
        s.put(-3, 0, "coral")
    else:
        s.put(0, 0, "clam", prize=SPOTS[k][1])
        for i in range(7):
            a = i * math.tau / 7
            s.put(int(round(math.cos(a) * 4)), int(round(math.sin(a) * 3)), ("coral", "coral", "star")[i % 3])
        s.put(5, 3, "shell")
    s.clear = set()
    return s


def water_plan(w, cx, cy):
    s = S._seed(w) + 13000
    if getattr(w, "depth", 0) or hash2(s, cx, cy) >= W_CHANCE:
        return None
    k = tuple(SPOTS)[int(hash2(s + 2, cx, cy) * 5) % 5]
    for n in range(26):
        x = cx * W_CELL + 15 + int(hash2(s + 11 + n, cx, cy) * (W_CELL - 30))
        y = cy * W_CELL + 15 + int(hash2(s + 41 + n, cx, cy) * (W_CELL - 30))
        from ..biomes import DEEP
        from .temples import _clash
        if w.gen_tile(x, y) != DEEP:
            continue
        sk = _sk(random.Random(int(hash2(s + 71, cx, cy) * 2 ** 31)), k)
        bb = sk.bbox()
        bb = (x + bb[0], y + bb[1], x + bb[2], y + bb[3])
        if S.surface_ok(w, bb, 0.82, water=True) and not _clash(w, "water", bb):
            return S.make_plan(sk, x, y, "coral_shores", SPOTS[k][0], "water", water=True, spot=k)
    return None


S.PROVIDERS.insert([q[0] for q in S.PROVIDERS].index("struct"), ("water", W_CELL, water_plan))    # biyom yapısından önce


def dive(g, o, p):
    """Batık sandık, istiridye ve kalıntı: nefesle dalınır."""
    d, pl = o["data"], g.player
    from ..biomes import LAND_WALK
    k = o["kind"][4:]
    x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    pl.action_cd = 0.7
    if d.get("open"):
        g.msg("Burası boş.", 1.4)
        return None
    if g.world.tile_at(o["tx"], o["ty"]) not in LAND_WALK:
        if g.boat is not None:
            g.msg("Dalmak için tekneden in.", 1.8)
            return None
        need = 0.0 if g.stat("water_breath") > 0 or g.rules.get("creative") else COST * (0.5 if g.inventory.count("anchor_charm") else 1)
        br = getattr(pl, "breath", 100.0)
        if br < need:
            g.msg("Nefesin yetmiyor: kıyıda ya da teknede nefeslen.", 2.2)
            return None
        pl.breath = br - need
        g.sound("splash")
        g.burst(x, y + 10, (0.7, 0.9, 1.0), 14)
        g.health.wet = 100.0
    S_mark(g, o, p)
    out = {}
    if k == "clam":
        out["pearl" if g.rng.random() < 0.45 or d.get("prize") else "seashell"] = 1
    else:
        for _ in range(3):
            i, a, z = LOOT[g.rng.randrange(len(LOOT))]
            if i in ITEMS:
                out[i] = out.get(i, 0) + g.rng.randint(a, z)
    iid = d.get("prize")
    if iid in ITEMS:
        out[iid] = 1
        g.msg("Benzersiz eşya buldun: %s!" % ITEMS[iid]["name"], 4.0)
        g._journal_mark("uniq42", iid)
        g.sound("achievement")
    n = {i: q for i, q in out.items()}
    if not g.give(n, x, y + 30):
        g.drop_items(n, pl.x, pl.y)
    g.add_xp(12)
    g.stat_add("dives42", 1)
    return True


def S_mark(g, o, p):
    o["data"]["open"] = 1
    g.world.mark_changed(o)
    if p is not None and o["data"].get("prize"):
        g.__dict__.setdefault("dived42", set()).add("water:%s" % p["id"])


def install(Game):
    from . import mechanics  # noqa: F401
    from .. import world as W
    from ..nature import NATURE

    def land_or(fn):
        def f(g, o, p):
            if p is not None and p.get("water"):
                return dive(g, o, p)
            return fn(g, o, p) if fn else S.NO
        return f
    S.HANDLERS["sunkchest"] = lambda g, o, p: dive(g, o, p) if p is not None and p.get("water") else \
        mechanics.treasure(g, o, p)
    S.HANDLERS["clam"] = dive
    for k in ("wreckship", "anchor", "statue", "shell", "star"):
        S.HANDLERS[k] = land_or(None)

    def tip(g, o):
        p = S.at(g.world, o["tx"], o["ty"])
        if o["data"].get("open"):
            return "Boş", "b8b8b8"
        if p is not None and p.get("water"):
            return "Dal", "8fdcff"
        e = S.DOES.get(o["kind"][4:])
        u = o["data"].get("used")
        return ("Boş", "b8b8b8") if u else (S.HINT[e] if e else "Aç", "a8f0a0")
    for k in ("sunkchest", "clam", "wreckship", "anchor", "statue", "shell", "star"):
        S.TIPS[k] = tip
    for k in ("sunkchest", "clam", "coral"):                      # suda üstüne yüzülür
        for t in (NATURE["s42_" + k], W.OBJ_SPECS["s42_" + k]):
            t["block"] = False
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        d["dived42"] = sorted(self.__dict__.get("dived42", ()))
        return d

    def from_save(cls, data):
        g = _fs(cls, data)
        g.dived42 = {str(k) for k in data.get("dived42", ())}
        return g
    Game._to_save, Game.from_save = _to_save, classmethod(from_save)
