"""1.0.0.4.2 Sefer Modu haritası: sefer merkezi (dünyanın ortası) ve her seferde yeni bir bölge.

* Dünyanın yüzeyinde duran tek kayıt (World.sf_rec) haritayı bütünüyle belirler: bölgenin yeri, katı, biyomu, kampı ve
  hedef yerleri. Host, misafir ve kayıt aynı kayıttan aynı haritayı üretir; başka hiçbir şey saklanmaz.
* Bölge, sıradan dünya üretiminin uzak ve hiç gezilmemiş bir parçasıdır (biyom sabitlenir). Çevresi doğal duvarla
  kapanır. Kamptan her hedefe yürünebilir bir patika açılır: her görev yürüyerek tamamlanabilir.
* Sefer bitince bölgenin kaydı bütünüyle silinir (forget), kayıt büyümez. Saf Python."""

import math
import random

from ..world import derive_seed
from . import sites as S
from .layouts import Sketch, build
from .struct_data import STRUCTS

HUB_R = 21
REG_R = 62
STEP = 400                             # bölgeler arası (karo)
HUB_BIOME = "green_forest"


def center(n):
    """n. seferin bölgesinin merkezi."""
    return 3000 + STEP * (n % 50), 3000 + STEP * (n // 50)


def record(n, seed, biome, layer, sites):
    """sites: [(kimlik, tür, ek)] — tür SITE_ART anahtarı."""
    return {"n": int(n), "seed": int(seed), "b": biome, "d": int(layer), "s": [list(s) for s in sites]}


# ====================================================================== yerleşimler
def _hub():
    s = Sketch(random.Random(42))
    for y in range(-9, 10):
        for x in range(-11, 12):
            if (x / 11.5) ** 2 + (y / 9.6) ** 2 <= 1.0:
                s.rnd_floor(x, y)
    s.put(0, 5, "sfboard")                                      # Görev Panosu
    s.put(-7, 3, "sfstand")                                     # Ekipman Alanı
    s.put(-8, -2, "sfdepo")                                     # Depo
    s.put(7, 3, "sfmap")                                        # Harita Masası
    s.put(8, -2, "sftrophy")                                    # Ödül Alanı
    for i, k in enumerate(("workbench", "furnace", "anvil", "cooking_pot")):     # Üretim Alanı
        s.put(-3 + i * 2, -6, k, raw=1)
    s.put(0, 0, "firepit")
    for x, y in ((-4, 6), (4, 6), (-10, 0), (10, 0), (-5, -7), (5, -7)):
        s.put(x, y, "lantern")
    s.put(-9, 6, "sftent")
    s.put(9, 6, "sftent")
    return s


def _base(rng):
    s = Sketch(rng)
    s.disc(4, 3, s.rnd_floor, 0.35)
    s.put(0, 1, "sfpost")
    s.put(-3, 0, "firepit")
    s.put(3, 1, "sftent")
    s.put(-2, -2, "crate")
    s.put(3, -2, "pots")
    return s


def _free(s, spots):
    for x, y in spots:
        if s.free(x, y) and (x, y) not in s.clear and s.free(x, y - 1):
            return x, y
    return None


def _ring(r0, r1):
    out = [(x, y) for y in range(-r1, r1 + 1) for x in range(-r1, r1 + 1) if r0 <= max(abs(x), abs(y)) <= r1]
    out.sort(key=lambda c: (max(abs(c[0]), abs(c[1])), c[1], abs(c[0])))
    return out


def _stage(s, piece, n=1, rmin=0, **data):
    """Görev parçasını yerleşimin güney ağzına (yolun geldiği yere) yakın boş karoya koyar."""
    bb = s.bbox()
    y0 = bb[1] - 2
    spots = [(x, y) for y in (y0, y0 - 1, y0 - 3) for x in (0, -2, 2, -4, 4, -6, 6)]
    for i in range(n):
        c = _free(s, spots)
        if c is None:
            break
        spots = [q for q in spots if abs(q[0] - c[0]) > 1 or q[1] != c[1]]
        s.put(c[0], c[1], piece, i=i, **data)


def _site(rng, biome, sid, kind, ex):
    """Bir hedef yeri: biyomun kendi yapılarından biri + görev parçası."""
    rows = STRUCTS[biome]
    nm, lay, c, e = rows[int(ex.get("i", rng.randrange(8))) % 8]
    open_lay = [r for r in rows if r[1] not in ("house", "shelter")] or rows
    if kind == "mark":                                          # keşfedilecek doğal oluşum / yapı
        s = build(rng, lay, c, e)
        _stage(s, "sfmark", sid=sid)
        return s, nm
    if kind == "vein":                                          # kaynak damarı
        s = Sketch(rng)
        ore = ex["o"] if ex.get("pl") else "ore_" + ex["o"]
        k = 0
        for x, y in _ring(1, 3):
            if k < ex.get("k", 5) and rng.random() < 0.34 and s.put(x, y, ore, raw=1):
                k += 1
        for x, y in _ring(1, 4):
            if k >= ex.get("k", 5):
                break
            k += bool(s.put(x, y, ore, raw=1))
        if ex.get("pl"):
            return s, "%s Kümesi" % ex.get("nm", "Bitki")
        s.scatter("rubble", 3, 5, 4, 3)
        return s, "%s Damarı" % ex.get("nm", "Cevher")
    if kind == "camp":                                          # kayıp ekibin kampı
        s = Sketch(rng)
        s.disc(5, 4, s.rnd_floor, 0.4)
        s.put(-3, 2, "sftent")
        s.put(3, 2, "tent")
        s.put(0, 1, "firepit")
        s.put(-4, -2, "crate")
        s.put(4, -1, "pots")
        for i in range(int(ex.get("k", 1))):
            s.put((-2, 2, 0)[i % 3], (-1, -1, -3)[i % 3], "sfsurv", sid=sid, i=i)
        if ex.get("rec"):
            s.put(4, -3, "sfbook", sid=sid)
        s.scatter("rubble", 2, 6, 5, 5)
        return s, "Kayıp Ekip Kampı"
    if kind == "track":                                         # av / boss izi
        s = Sketch(rng)
        s.put(0, 0, "sftrace", sid=sid, i=ex.get("t", 0))
        s.scatter("bone", 3, 4, 3, 1.5)
        s.scatter("rubble", 1, 4, 3, 2)
        return s, "Taze İzler"
    if kind == "den":                                           # av yeri: boş, dağınık
        s = Sketch(rng)
        s.scatter("bone", 5, 6, 5, 1)
        s.put(0, 3, "nest" if rng.random() < 0.5 else "skull")
        return s, ex.get("nm", "Av Yeri")
    if kind == "ruin":                                          # kazı alanı: 3 kazı yeri, çatlak duvar ardında eser
        s = Sketch(rng)
        for y in range(-3, 4):
            for x in range(-5, 6):
                s.rnd_floor(x, y)
        s.put(-4, 2, "pillar")
        s.put(4, 2, "pillar_low")
        for i, (x, y) in enumerate(((-3, -1), (0, -2), (3, -1))):
            s.put(x, y, "sfdig", sid=sid, i=i)
        for x, y in ((-1, 3), (1, 3), (-1, 4), (1, 4), (-1, 5), (0, 5), (1, 5)):
            s.put(x, y, "wall")
        s.put(0, 3, "sfseal", sid=sid)
        s.put(0, 4, "sfrelic", sid=sid)
        s.scatter("rubble", 3, 7, 5, 6)
        return s, "Gömülü Kalıntı"
    if kind == "fort":                                          # savunulacak kamp
        s = Sketch(rng)
        s.disc(5, 4, s.rnd_floor, 0.2)
        s.put(0, 0, "sfflag", sid=sid)
        for x, y in ((-4, 2), (4, 2)):
            s.put(x, y, "sftent")
        for x, y in ((-6, 0), (6, 0), (-3, -4), (3, -4), (-3, 5), (3, 5)):
            s.put(x, y, "sfpike")
        s.put(-3, 1, "firepit")
        s.put(3, -1, "crate")
        return s, "Kuşatılan Kamp"
    if kind == "lair":                                          # boss ini
        s = Sketch(rng)
        s.disc(7, 6, s.rnd_floor, 0.15)
        for i in range(8):
            a = i * math.tau / 8 + 0.2
            s.put(int(round(math.cos(a) * 8)), int(round(math.sin(a) * 7)), rng.choice(("pillar", "pillar_low", "skull", "spire")))
        s.put(0, 4, "sflair", sid=sid, boss=ex["boss"])
        return s, "Boss İni"
    if kind == "cache":                                         # gizli sandık
        r = open_lay[rng.randrange(len(open_lay))]
        s = build(rng, *r[1:])
        _stage(s, "sfcache", sid=sid)
        return s, "Gizli Zula"
    s = Sketch(rng)                                             # "lost": tek başına kayıp gezgin
    s.put(0, 0, "sfsurv", sid=sid, i=0)
    s.put(2, 1, "firepit")
    s.put(-2, 1, "pot")
    return s, "Yalnız Gezgin"


# ====================================================================== derleme
class SMap:
    """Bir sefer kaydından çıkan harita: planlar, patikalar, sınır."""

    def __init__(self, w, rec, hub):
        self.hub = hub
        self.rec = rec
        self.plans, self.path = [], set()
        self.sites = {}
        if hub:
            self.c, self.r, self.b = (0, 0), HUB_R, HUB_BIOME
            self._add(_hub(), 0, 0, "Sefer Merkezi", "hub")
            self.spawn = (0, -3)
            return
        self.c, self.r, self.b = center(rec["n"]), REG_R, rec["b"]
        rng = random.Random(derive_seed(rec["seed"], "sefer-%d" % rec["n"]))
        cx, cy = self.c
        a = rng.random() * math.tau
        bx, by = cx + int(math.cos(a) * 38), cy + int(math.sin(a) * 38)
        self._add(_base(rng), bx, by, "Keşif Kampı", "base")
        self.spawn = (bx, by - 2)
        used = [(bx, by)]
        for row in rec["s"]:
            sid, kind, ex = row[0], row[1], row[2] if len(row) > 2 else {}
            srng = random.Random(derive_seed(rec["seed"], "sfsite-%d-%s" % (rec["n"], sid)))
            sk, nm = _site(srng, self.b, sid, kind, ex)
            best = None
            for _ in range(80):
                q = rng.random() * math.tau
                d = math.sqrt(rng.random()) * (REG_R - 16)
                x, y = cx + int(math.cos(q) * d), cy + int(math.sin(q) * d)
                near = min(math.hypot(x - u, y - v) for u, v in used)
                if best is None or near > best[0]:
                    best = (near, x, y)
                if near >= 25:
                    break
            _n, x, y = best
            used.append((x, y))
            self._add(sk, x, y, nm, "site", sid=sid)
            self._road(rng, (bx, by - 3), (x, y))

    def _add(self, sk, x, y, nm, kind, sid=None):
        p = S.make_plan(sk, x, y, self.b, nm, "sefer", quiet=True, sf=kind, sid=sid)
        p["id"] = "sefer:%s" % (sid or kind)
        self.plans.append(p)
        if sid:
            self.sites[sid] = p
        bb = p["bbox"]                                         # yerleşimin çevresi de yürünebilir
        for j in range(bb[1] - 3, bb[3] + 2):
            for i in range(bb[0] - 1, bb[2] + 2):
                self.path.add((i, j))

    def _road(self, rng, a, b):
        """Kamptan hedefe 3 karo enli, kıvrılan patika. Hedefe güneyinden girer."""
        bb = next(p for p in self.plans if p["c"] == tuple(b))["bbox"]
        end = (b[0], bb[1] - 2)
        n = max(2, int(math.hypot(end[0] - a[0], end[1] - a[1])))
        ph, amp = rng.random() * 6.28, min(6.0, n / 8.0)
        nx, ny = -(end[1] - a[1]) / float(n), (end[0] - a[0]) / float(n)
        for i in range(2 * n + 1):
            t = i / (2.0 * n)
            o = math.sin(ph + t * 5.0) * amp * math.sin(t * math.pi)
            x, y = a[0] + (end[0] - a[0]) * t + nx * o, a[1] + (end[1] - a[1]) * t + ny * o
            x, y = int(round(x)), int(round(y))
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    self.path.add((x + di, y + dj))

    def dist(self, tx, ty):
        return math.hypot(tx - self.c[0], ty - self.c[1])


def surface_of(w):
    return w if not getattr(w, "depth", 0) else (w.surface if w.surface is not None else w)


def maps(w):
    """Bu katmandaki sefer haritaları: yüzeyde merkez (ve yüzey bölgesi), mağarada yalnız o katın bölgesi."""
    s = surface_of(w)
    rec = s.__dict__.get("sf_rec", False)
    if rec is False:
        return ()
    d = getattr(w, "depth", 0)
    c = w.__dict__.get("_sfmaps")
    key = (rec["n"], rec["b"], len(rec["s"])) if rec else None
    if c is None or c[0] != key:
        out = [] if d else [SMap(w, None, True)]
        if rec and rec["d"] == d:
            out.append(SMap(w, rec, False))
        c = w.__dict__["_sfmaps"] = (key, tuple(out))
        for m in out:
            for p in m.plans:
                S._finish(w, p)
        for k in ("_s42c", "_s42ch"):
            w.__dict__.get(k, {}).clear()
    return c[1]


def in_sefer(w):
    return "sf_rec" in surface_of(w).__dict__


def map_at(w, tx, ty):
    """Bu karonun haritası. Merkezin dışındaki her yer (bölge yoksa da) merkezin duvarı sayılır."""
    ms = maps(w)
    for m in ms:
        if m.dist(tx, ty) <= m.r + 60:
            return m
    return ms[0] if ms else None


def region(w):
    return next((m for m in maps(w) if not m.hub), None)


def set_record(w, rec):
    """Yeni bölge (ya da None). Önceki bölgeden kalan her şey unutulur."""
    s = surface_of(w)
    s.sf_rec = rec
    s.__dict__.pop("_sfmaps", None)


def forget(w):
    """Bölgenin bütün izini dünyadan siler: chunk'lar, nesneler, karolar, eşyalar, gezilmiş yerler."""
    d = getattr(w, "depth", 0)

    def far(tx, ty):
        return d or math.hypot(tx, ty) > HUB_R + 40
    for c in list(w.chunks):
        if far(c[0] * 16 + 8, c[1] * 16 + 8):
            w.unload_chunk(*c)
            w.__dict__.setdefault("dirty_chunks", set()).add(c)
    for o in [o for o in w.objects.values() if far(o["tx"], o["ty"])]:
        for lay in (w.tile_obj, w.floors, w.roofs):
            if lay.get((o["tx"], o["ty"])) == o["id"]:
                del lay[(o["tx"], o["ty"])]
        for st in (w.lit_campfires, w.lamps, w.glows, w.modified):
            st.discard(o["id"])
        w.objects.pop(o["id"], None)
    for q in [q for q in w.removed if q.startswith("g:") and far(*(int(v) for v in q.split(":")[1:3]))]:
        w.removed.discard(q)
    for q in [q for q in w.modified if q.startswith("g:") and far(*(int(v) for v in q.split(":")[1:3]))]:
        w.modified.discard(q)
    for k in [k for k in w.tile_over if far(*k)]:
        del w.tile_over[k]
    w.explored = {c for c in w.explored if not far(c[0] * 16 + 8, c[1] * 16 + 8)}
    for k in [k for k in w.chunk_rev if far(k[0] * 16 + 8, k[1] * 16 + 8)]:
        del w.chunk_rev[k]
    w.drops = [q for q in w.drops if not far(q["x"] / 32.0, q["y"] / 32.0)]
    w.regrow = [r for r in w.regrow if str(r[1]) in w.objects or
                (str(r[1]).startswith("g:") and not far(*(int(v) for v in str(r[1]).split(":")[1:3])))]
    t = w.__dict__.get("terrain")
    if t is not None and getattr(t, "over", None):
        for k in [k for k in t.over if far(*k)]:
            del t.over[k]
    for k in ("_s42c", "_s42ch", "_bcache", "_vcells", "_vlayouts"):
        w.__dict__.get(k, {}).clear()
    if t is not None:
        t.invalidate()


# ====================================================================== üretime bağlama
BAN = {"cave_entrance", "mine_entrance", "cave_hole", "cave_up", "spider_nest", "golem_altar", "fire_shrine",
       "supply_crate", "pit_rope", "elevator"}


def install():
    from .. import world as W
    from .. import underground as U
    from .. import villages as V
    from .. import biomes as B
    from ..v1039 import terrain as T
    from ..v1040 import caveheight as H
    if getattr(W.World, "_sf42", False):
        return
    W.World._sf42 = True
    _init, _save, _spawn = W.World.__init__, W.World.to_save, W.World._find_spawn

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        sv = saved or {}
        if (opts or {}).get("_sefer"):
            self.sf_rec = sv.get("sf_rec")
            self.no_villages = True
        _init(self, seed, gen_version, scarcity, saved, opts)
        if (opts or {}).get("_sefer"):
            self.no_villages = True

    def to_save(self):
        d = _save(self)
        if "sf_rec" in self.__dict__:
            d["sf_rec"] = self.sf_rec
        return d

    def _find_spawn(self):
        return (0, -3) if "sf_rec" in self.__dict__ else _spawn(self)
    W.World.__init__, W.World.to_save, W.World._find_spawn = __init__, to_save, _find_spawn

    def wrap(cls, wall, cave):
        _gt, _go, _bi, _pl = cls.gen_tile, cls.gen_object_kind, cls.biome_at, cls.planned_biome_at

        def biome_at(self, tx, ty):
            if in_sefer(self):
                m = map_at(self, tx, ty)
                if m is not None:
                    return m.b
            return _bi(self, tx, ty)

        def planned_biome_at(self, tx, ty):
            if in_sefer(self):
                m = map_at(self, tx, ty)
                if m is not None:
                    return m.b
            return _pl(self, tx, ty)

        def gen_tile(self, tx, ty):
            if not in_sefer(self):
                return _gt(self, tx, ty)
            m = map_at(self, tx, ty)
            if m is None:
                return wall
            if m.dist(tx, ty) > m.r:
                return wall
            t = _gt(self, tx, ty)
            if (m.hub or (tx, ty) in m.path) and (t not in B.LAND_WALK and t not in (B.MUD, B.MARSH) or t in (B.GAS_FLOOR, B.CRACKED)):
                p = S.at(self, tx, ty)
                if p is not None and (tx, ty) in p["tile"]:
                    return t
                gr = B.BIOMES[m.b].get("ground") or [B.CAVE_FLOOR]
                return next((q for q in gr if q in B.LAND_WALK or q in (B.MUD, B.MARSH)), B.CAVE_FLOOR if cave else B.GRASS)
            return t

        def gen_object_kind(self, tx, ty, tile):
            if not in_sefer(self):
                return _go(self, tx, ty, tile)
            m = map_at(self, tx, ty)
            if m is None or m.dist(tx, ty) > m.r:
                return None
            k = _go(self, tx, ty, tile)
            if k is None or S.at(self, tx, ty) is not None:
                return k
            if k in BAN or k.startswith("v_") or ((tx, ty) in m.path and W.OBJ_SPECS[k].get("block")):
                return None
            return k
        cls.gen_tile, cls.gen_object_kind = gen_tile, gen_object_kind
        cls.biome_at, cls.planned_biome_at = biome_at, planned_biome_at
    wrap(W.World, B.MOUNTAIN, False)
    wrap(U.CaveLayer, B.CAVE_WALL, True)

    # öteki yapılar sefer yerlerinin ve sınırın üstüne gelmez
    _plan, _pin = S.plan, S.plans_in

    def plan(w, name, cx, cy):
        p = _plan(w, name, cx, cy)
        if p is None or not in_sefer(w):
            return p
        b = p["bbox"]
        m = map_at(w, *p["c"])
        if m is None or m.hub or any(m.dist(x, y) > m.r - 3 for x in (b[0], b[2]) for y in (b[1], b[3])):
            return None
        for q in m.plans:
            o = q["bbox"]
            if o[0] - 4 <= b[2] and b[0] <= o[2] + 4 and o[1] - 5 <= b[3] and b[1] <= o[3] + 4:
                return None
        return None if any(c in m.path for c in p["obj"]) else p

    def plans_in(w, x0, y0, x1, y1):
        if not S.ready(w):
            return []
        out = []
        if in_sefer(w):
            for m in maps(w):
                out += [p for p in m.plans if p["bbox"][0] <= x1 and x0 <= p["bbox"][2] and
                        p["bbox"][1] <= y1 and y0 <= p["bbox"][3]]
        return out + _pin(w, x0, y0, x1, y1)
    S.plan, S.plans_in = plan, plans_in

    # patikalar düz: yükseklik basamağı yolu kesmez
    _nat = T.Terrain.natural

    def natural(self, tx, ty):
        w = self.w
        if in_sefer(w):
            m = map_at(w, tx, ty)
            if m is None or m.hub:
                return 0
        return _nat(self, tx, ty)
    T.Terrain.natural = natural
    _cn = H.CaveTerrain.natural

    def cnatural(self, tx, ty):
        if in_sefer(self.w) and map_at(self.w, tx, ty) is None:
            return 0
        return _cn(self, tx, ty)
    H.CaveTerrain.natural = cnatural
    return V
