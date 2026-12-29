"""1.0.0.4.2 doğal yapılar (kullanıcı 2026-12-23 16:57: "her biyomda köyler dışında en az 3 tane kendiliğinden oluşan
yapı" + 2026-12-24 04:23 "5" ekstra: biyom başına 8 tür · "Seed e göre random oluşacak": hangisi, nerede ve kaç tane
olacağı her dünyada başka).

* Üreticiler (PROVIDERS) öncelik sırasıyla plan verir: tapınak, devasa yapı, su altı, biyom yapısı. Büyük
  yapılar hücresinin içinde kalır; biyom yapıları rastgele dağılır (kullanıcı 2026-12-27: "Biraz sık", "Random olmalı",
  "Yapış yapış olmamalı": ortalama ~50 karoda bir, kenarları arasında en az GAP karo).
* Nesneler parça türleriyle (s42_*) üretilir; biyom data["b"]'de durur, renkler çizimde verilir.
* Köylerin, mağara girişlerinin, eski madenlerin ve gizli odaların üstüne gelmez. Yükseklik yapının altında düzleşir.
* Eski kayıtta gezilmiş bölümler değişmez: yapı yalnız hiç gezilmemiş yerde doğar (s42_old). Saf Python."""

import random
import time

from ..config import TILE
from ..items import ITEMS
from ..world import derive_seed, hash2
from .layouts import OPEN, PIECES, SOFT, build, span
from .struct_data import PAL, STRUCTS

CELL = 16                           # aday hücresi; aday hücrenin her yerine düşebilir, yapı komşu hücreye taşar
GAP_IN = 8                          # tek karoluk girişlere (mağara ağzı, kazı yeri) en az boşluk
VILLAGE_R = 18                      # köy merkezinden en uzak karosu (tests denetler)
PAD = 13                            # yapının merkezinden en uzak karosu
GAP = 16                            # iki yapının (tapınak, dev yapı, köy, giriş dahil) kenarları arasındaki en az boşluk
CHANCE = 0.58                       # yüzeyde hücre başına aday olasılığı: ortalama ~50 karoda bir yapı
CAVE_CHANCE = 0.14                  # mağarada (yer bulunamazsa hücre boş kalır)
SPAWN_CLEAR = 18
SEE_X, SEE_Y = 9, 7
DAILY = {"su", "dinlen"}            # günde bir kez yeniden kullanılır; ötekiler bir kez

NAMES = {
    "wall": "Eski Duvar", "wall_low": "Yıkık Duvar", "wall_fake": "Çatlak Duvar", "pillar": "Eski Sütun",
    "pillar_low": "Kırık Sütun", "rubble": "Moloz", "arch": "Taş Kemer", "obelisk": "Dikilitaş", "statue": "Eski Heykel",
    "head": "Dev Taş Baş", "altar": "Eski Sunak", "well": "Eski Kuyu", "sundial": "Güneş Saati", "bell": "Eski Çan",
    "totem": "Totem", "grave": "Mezar Taşı", "coffin": "Taş Lahit", "throne": "Eski Taht", "shelf": "Eski Kitaplık",
    "kiln": "Eski Ocak", "firepit": "Sönmüş Ateş", "tent": "Eski Çadır", "cart": "Terk Edilmiş Araba",
    "boat": "Eski Kayık", "pot": "Testi", "pots": "Testiler", "nest": "Dev Yuva", "hive": "Dev Kovan",
    "cocoon": "Koza", "skull": "Dev Kafatası", "ribs": "Dev Kaburga", "tusks": "Dev Dişler", "fossil": "Fosil",
    "mound": "Böcek Kulesi", "stump": "Kovuk Kütük", "bigtree": "Kovuk Ulu Ağaç", "rootarch": "Kök Kemeri",
    "bigshroom": "Dev Mantar", "bloom": "Dev Çiçek", "vines": "Sarmaşık Perde", "crystal": "Kristal Kümesi",
    "spire": "Sivri Kaya", "columns": "Bazalt Sütunlar", "geyser": "Buhar Ağzı", "coral": "Mercan", "shell": "Dev Kabuk",
    "star": "Düşen Yıldız", "rune": "Rün Taşı", "dolmen": "Dolmen", "lantern": "Eski Fener", "flags": "Yel Bayrakları",
    "cage": "Demir Kafes", "orrery": "Gök Küresi", "fountain": "Eski Çeşme", "idol": "Altın Put", "lens": "Gök Merceği",
    "webpost": "Örümcek Ağı", "gears": "Eski Çarklar", "hourglass": "Dev Kum Saati", "anchor": "Eski Çapa",
    "monolith": "Yazıt Taşı", "wreckship": "Batık Gemi", "brazier": "Sönük Mangal", "brazier_on": "Mangal",
    "crate": "Eski Kasa", "flower": "Yaban Çiçekleri", "shroomlet": "Küçük Mantarlar", "leaf": "Yaprak Öbeği",
    "ice": "Buz Kristali", "salt": "Tuz Öbeği", "ember": "Kor Taşları", "glow": "Işık Taşı", "bone": "Kemikler",
    "mooring": "İskele Babası", "barkwall": "Ağaç Duvar", "stemwall": "Mantar Duvar", "rockwall": "Kaya Duvar",
    "crystwall": "Kristal Duvar", "tchest": "Terk Edilmiş Sandık", "goldchest": "Hazine Sandığı",
    "glyphstone": "Bulmaca Yazıtı", "tdoor": "Mühürlü Kapı", "tdoor_lock": "Kilitli Kapı", "lever": "Eski Kol",
    "mirror_d": "Güneş Aynası Direği", "receiver": "Işık Alıcısı", "pushstone": "Ağır Taş", "plate": "Taş Basamak",
    "vent": "Izgara", "spikes": "Diken Yuvası", "clam": "Dev İstiridye", "sunkchest": "Eski Sandık",
}
# kırılıp / toplanıp giden parçalar: (vuruş, alet ya da None, kesin düşen, şansla düşen)
BREAK = {
    "rubble": (4, "pickaxe", {"stone": 2}, {"pottery_shard": (0.12, 1)}),
    "wall": (12, "pickaxe", {"stone": 2}, {}), "wall_low": (8, "pickaxe", {"stone": 1}, {}),
    "pillar": (14, "pickaxe", {"stone": 3}, {}), "pillar_low": (8, "pickaxe", {"stone": 2}, {}),
    "crystal": (12, "pickaxe", {"crystal_shard": 2}, {"crystal_ore": (0.2, 1)}),
    "ice": (5, "pickaxe", {"ice": 2}, {"crystal_shard": (0.15, 1)}), "salt": (4, "pickaxe", {"salt": 2}, {}),
    "spire": (12, "pickaxe", {"stone": 3}, {}), "columns": (14, "pickaxe", {"stone": 4}, {"obsidian": (0.2, 1)}),
    "ember": (3, None, {"coal": 1}, {"ash": (0.5, 1), "heatstone": (0.15, 1)}),
    "crate": (3, None, None, {}), "pot": (1, None, None, {}), "pots": (2, None, None, {}),
    "flower": (1, None, {"flower": 2}, {}), "shroomlet": (1, None, {"mushroom": 2}, {}),
    "leaf": (1, None, {"leaves": 2}, {}), "bone": (1, None, {"bone": 2}, {}), "coral": (4, "pickaxe", {"coral": 2}, {}),
    "webpost": (3, None, {"spider_silk": 1}, {"fiber": (0.6, 2)}), "stump": (6, "axe", {"wood": 3}, {"mushroom": (0.4, 1)}),
    "vines": (3, None, {"fiber": 3}, {"rope": (0.3, 1)}),
    "barkwall": (14, "axe", {"wood": 3}, {}), "stemwall": (10, "axe", {"mushroom": 2}, {}),
    "rockwall": (14, "pickaxe", {"stone": 3}, {}), "crystwall": (14, "pickaxe", {"crystal_shard": 1}, {}),
}
# baş parçaların işi
EFFECT = {
    "ara": ("statue", "head", "coffin", "grave", "skull", "ribs", "tusks", "fossil", "cage", "cart", "boat", "wreckship",
            "tent", "cocoon", "gears", "shelf", "bigtree", "mound", "shell", "anchor", "dolmen", "nest", "kiln",
            "mooring"),
    "su": ("well", "fountain"),
    "dinlen": ("throne", "firepit"),
    "kutsa": ("altar", "totem", "idol", "obelisk", "monolith", "rune", "star", "geyser", "arch", "rootarch"),
    "harita": ("bell", "orrery", "lens", "sundial", "hourglass", "flags"),
    "yemek": ("hive", "bloom", "bigshroom"),
}
DOES = {p: e for e, ps in EFFECT.items() for p in ps}
HINT = {"ara": "İçini ara", "su": "Kana kana iç", "dinlen": "Otur ve dinlen", "kutsa": "Elini koy", "harita": "İncele",
        "yemek": "Topla"}
LIGHT = {"glow": 90.0, "brazier_on": 130.0, "lantern": 80.0, "crystal": 60.0, "star": 100.0, "rune": 36.0,
         "monolith": 46.0, "altar": 40.0, "obelisk": 40.0, "ember": 46.0, "bigshroom": 50.0, "receiver_on": 90.0,
         "kiln": 46.0}
ESSENCE = dict(zip(list(PAL)[:24], (
    "forest_essence", "pollen_essence", "gloom_essence", "autumn_essence", "sun_essence", "frost_essence",
    "glacier_essence", "mire_essence", "granite_essence", "jungle_essence", "savanna_essence", "aurora_essence",
    "magma_essence", "spore_essence", "elder_essence", "glow_essence", "ash_essence", "bloom_essence", "canyon_essence",
    "tide_essence", "wraith_essence", "relic_essence", "cascade_essence", "star_essence")))
LOOT = {                              # (eşya, en az, en çok) — katman 0 = yüzey
    0: (("coin", 5, 20), ("rope", 1, 2), ("cloth", 1, 2), ("leather", 1, 2), ("bandage", 1, 2), ("copper_ingot", 1, 2),
        ("arrow", 4, 10), ("iron_ingot", 1, 2), ("ancient_coin", 1, 3), ("old_map", 1, 1), ("seed_pouch", 1, 1)),
    1: (("coin", 5, 20), ("torch", 2, 4), ("coal", 2, 5), ("copper_ingot", 1, 3), ("rope", 1, 3), ("ancient_coin", 1, 3)),
    2: (("coin", 8, 25), ("iron_ingot", 1, 3), ("silver_ore", 1, 3), ("ancient_coin", 1, 4), ("relic", 1, 1)),
    3: (("coin", 10, 30), ("silver_ingot", 1, 2), ("gold_ore", 1, 3), ("crystal_shard", 2, 4), ("relic", 1, 1)),
    4: (("coin", 15, 40), ("gold_ingot", 1, 2), ("refined_crystal", 1, 2), ("health_potion", 1, 1), ("relic", 1, 2)),
    5: (("coin", 20, 50), ("gold_ingot", 1, 3), ("starstone", 1, 1), ("greater_health_potion", 1, 1), ("diamond", 1, 1)),
}
SMALL = (("coin", 1, 6), ("seed_pouch", 1, 1), ("bone", 1, 2), ("ancient_coin", 1, 1), ("pottery_shard", 1, 2),
         ("fiber", 1, 3), ("berry", 1, 3))
BUFFS = (("move", 0.12, 180, "Adımların hafifledi"), ("dmg", 0.15, 180, "Kolların güçlendi"),
         ("def", 6, 180, "Derin sertleşti"), ("stamina_regen", 0.5, 180, "Nefesin açıldı"))
POOLS = {"volcanic": "LAVA", "magma_chambers": "LAVA", "molten_core": "LAVA", "ancient_vent": "LAVA", "ashlands": "LAVA",
         "acid_lakes": "POISON", "snowy_forest": "ICE", "snowy_mountains": "ICE", "tundra": "ICE",
         "frozen_caverns": "ICE"}
PROVIDERS = []                        # (ad, hücre boyu, fn(world, cx, cy) -> plan ya da None), öncelik sırasıyla


# ====================================================================== kayıt
def register():
    from ..nature import NATURE
    from .. import world as W
    if "s42_block" in NATURE:
        return
    for p in PIECES:
        k = "s42_" + p
        br = BREAK.get(p)
        spec = {"name": NAMES.get(p, "Eski Taş"), "type": "s42", "hp": br[0] if br else 99,
                "block": p not in SOFT and p not in OPEN}
        if p in LIGHT:
            spec["light"] = LIGHT[p]
            W.GLOW_KINDS.add(k)
        NATURE[k] = spec
        W.OBJ_SPECS[k] = {"hp": spec["hp"], "block": spec["block"]}
    NATURE["s42_block"] = {"name": "Eski Taş", "type": "s42", "hp": 99, "block": True}
    W.OBJ_SPECS["s42_block"] = {"hp": 99, "block": True}


# ====================================================================== plan
def _seed(w):
    s = w.__dict__.get("_s42s")
    if s is None:
        s = w.__dict__["_s42s"] = derive_seed(w.seed, "sites42-%d" % getattr(w, "depth", 0))
    return s


class raw(object):
    """Plan hesaplanırken dünya kendi ham hâliyle okunur (iç içe çağrı olmaz)."""

    def __init__(self, w):
        self.w = w

    def __enter__(self):
        self.was = self.w.__dict__.get("_s42_raw", False)
        self.w.__dict__["_s42_raw"] = True

    def __exit__(self, *a):
        self.w.__dict__["_s42_raw"] = self.was


def make_plan(sk, x, y, biome, name, kind, **extra):
    """Yerel taslağı dünya karolarına taşır."""
    x0, y0, x1, y1 = sk.bbox()
    p = {"kind": kind, "name": name, "b": biome, "c": (x, y), "bbox": (x + x0, y + y0, x + x1, y + y1),
         "obj": {(x + i, y + j): v for (i, j), v in sk.obj.items()},
         "block": {(x + i, y + j): (x + v[0], y + v[1], v[2]) for (i, j), v in sk.block.items()},
         "slab": {(x + i, y + j): v for (i, j), v in sk.slab.items()},
         "tile": {(x + i, y + j): v for (i, j), v in sk.tile.items()},
         "clear": {(x + i, y + j) for i, j in sk.clear}, "roof": {}}
    p.update(extra)
    return p


def _old_near(w, bb, pad=8):
    old = w.__dict__.get("s42_old") or ()
    if not old:
        return False
    return any((cx, cy) in old for cy in range((bb[1] - pad) >> 4, ((bb[3] + pad) >> 4) + 1)
               for cx in range((bb[0] - pad) >> 4, ((bb[2] + pad) >> 4) + 1))


def surface_ok(w, bb, need=0.86, water=False, gap=GAP):
    """Yüzeyde bu dikdörtgene yapı konabilir mi: kara, köy ve girişlerden uzak, gezilmemiş."""
    from ..biomes import LAND_WALK, MARSH, MUD, WATER, DEEP
    if _old_near(w, bb):
        return False
    sx, sy = w.spawn_tile
    dx, dy = max(bb[0] - sx, 0, sx - bb[2]), max(bb[1] - sy, 0, sy - bb[3])
    if max(dx, dy) < SPAWN_CLEAR:
        return False
    cx, cy = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
    r = max(bb[2] - bb[0], bb[3] - bb[1]) // 2 + gap
    e = min(gap, GAP_IN if getattr(w, "structure_mult", 1.0) <= 1.0 else GAP_IN // 2)      # "Çok": girişe daha yakın
    if any(bb[0] - e <= q[1] <= bb[2] + e and bb[1] - e <= q[2] <= bb[3] + e and _real(w, *q)
           for q in w._site_points_near(cx, cy, r + 1)) or \
            w._raw_site("cave_entrance", cx, cy) or w._raw_site("dig_site", cx, cy):
        return False
    from ..villages import villages_near_tile, layout
    for v in villages_near_tile(w, cx, cy, 1):
        if max(abs(v["cx"] - cx), abs(v["cy"] - cy)) > r + VILLAGE_R:
            continue                                             # uzak köyün yerleşimi boşuna kurulmaz
        b = layout(w, v)["bbox"]
        if _touch(b, bb, max(6, gap)):
            return False
    ok = n = 0
    good = (WATER, DEEP) if water else (MUD, MARSH)
    sx, sy = (4 if bb[2] - bb[0] > 14 else 3), (4 if bb[3] - bb[1] > 14 else 3)     # karo örneklemesi (telefonda hız)
    xs, ys = range(bb[0], bb[2] + 1, sx), range(bb[1], bb[3] + 1, sy)
    bad = (1.0 - need) * len(xs) * len(ys)
    for y in ys:
        for x in xs:
            t = w.gen_tile(x, y)
            n += 1
            ok += t in good or (not water and t in LAND_WALK)
        if n - ok > bad:
            return False
    return True


def _real(w, rank, x, y):
    """Bu aday giriş/kazı yeri gerçekten çıkıyor mu (yakınındaki öncelikli yer onu elemiş olabilir)."""
    c = w.__dict__.setdefault("_s42e", {})
    k = (rank, x, y)
    if k not in c:
        if len(c) > 4000:
            c.clear()
        g = w.SITE_GAP                                          # world.site_crowded'ın köysüz hâli: köy yerleşimi kurulmaz
        c[k] = not any((qx - x) ** 2 + (qy - y) ** 2 <= g * g and (r, qx, qy) < k for r, qx, qy in w._site_points_near(x, y, g))
    return c[k]


def cave_ok(w, bb, need=0.3):
    from ..biomes import LAND_WALK
    if _old_near(w, bb):
        return False
    cx, cy = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
    if any(w.gen_tile(cx + i, cy + j) not in LAND_WALK for i in (-1, 0, 1) for j in (-1, 0, 1)):
        return False
    ok = n = 0
    for y in range(bb[1] - 1, bb[3] + 2, 2):
        for x in range(bb[0] - 1, bb[2] + 2, 2):
            if w.mine_at(x, y) or w._secret_room(x, y)[0] is not None:
                return False
            n += 1
            ok += w.gen_tile(x, y) in LAND_WALK
    return ok >= need * n


def biome_for(w, x, y, h):
    """Yapı listesindeki biyom. Mağaranın sıradan bölgeleri o katın beş biyomundan birinin yapısını alır."""
    b = w.biome_at(x, y)
    if b in STRUCTS:
        return b
    d = getattr(w, "depth", 0)
    if d:
        from ..v1039.cavebiomes import LAYER_BIOMES
        row = [k for k in LAYER_BIOMES.get(d, ()) if k in STRUCTS]
        if row:
            return row[int(h * len(row)) % len(row)]
    return None


def pick_kind(w, b, h):
    """Her dünyada her yapı türünün bolluğu başka: ağırlıklar tohumdan."""
    s = derive_seed(w.seed, "s42w-" + b)
    ws = [0.25 + 1.75 * hash2(s, i, 7) for i in range(8)]
    h *= sum(ws)
    for i, q in enumerate(ws):
        h -= q
        if h <= 0:
            return i
    return 7


def struct_raw(w, cx, cy):
    """Hücrenin adayı (komşularla çakışmasına bakılmadan) ya da None."""
    c = w.__dict__.setdefault("_s42r", {})
    if (cx, cy) in c:
        return c[(cx, cy)]
    if len(c) > 4000:
        c.clear()
    c[(cx, cy)] = p = _struct_raw(w, cx, cy)
    return p


def _struct_raw(w, cx, cy):
    s = _seed(w)
    d = getattr(w, "depth", 0)
    k = getattr((w.surface or w) if d else w, "structure_mult", 1.0)
    p = min(0.95, (CAVE_CHANCE if d else CHANCE) * (k * k if k < 1 else k))      # "Az" ayarı belirgin seyrek olsun
    if hash2(s, cx, cy) >= p:
        return None
    for n in range(8 if d else 6):
        x = cx * CELL + int(hash2(s + 11 + n, cx, cy) * CELL)
        y = cy * CELL + int(hash2(s + 31 + n, cx, cy) * CELL)
        b = biome_for(w, x, y, hash2(s + 3, cx, cy))
        if b is None:
            continue
        i = pick_kind(w, b, hash2(s + 51 + n, cx, cy))
        nm, lay, c, e = STRUCTS[b][i]
        rng = random.Random(int(hash2(s + 71, cx, cy) * 2 ** 31))
        sk = build(rng, lay, c, e)
        extras(rng, sk, lay)
        bb = sk.bbox()
        bb = (x + bb[0], y + bb[1], x + bb[2], y + bb[3])
        if (cave_ok if d else surface_ok)(w, bb):
            for _n, cs, fn in PROVIDERS:                         # büyük yapıların üstüne gelmesin
                if fn is struct_plan:
                    break
                for qx, qy in {(q // cs, r // cs) for q in (bb[0] - GAP, bb[2] + GAP) for r in (bb[1] - GAP, bb[3] + GAP)}:
                    o = plan(w, _n, qx, qy)
                    if o and _touch(o["bbox"], bb, GAP):
                        return None
            return make_plan(sk, x, y, b, nm, "struct", idx=i, pri=hash2(s + 91, cx, cy))
    return None


def _touch(a, b, gap):
    """İki dikdörtgenin arasında gap karodan az mı boşluk var?"""
    return a[0] - gap <= b[2] and b[0] - gap <= a[2] and a[1] - gap <= b[3] and b[1] - gap <= a[3]


def struct_plan(w, cx, cy):
    """Rastgele dağılım: adaylar ızgaraya bağlı değildir. Aralarında GAP karodan az boşluk kalan iki yapıdan önceliği
    yüksek olan kalır; elenen aday başkasını elemez (sonuç yalnız tohuma bağlıdır, geziş sırasına değil)."""
    p = struct_raw(w, cx, cy)
    if p is None:
        return None
    c = w.__dict__.setdefault("_s42l", {})
    if (cx, cy) in c:
        return p if c[(cx, cy)] else None
    if len(c) > 8000:
        c.clear()
    b, near, s = p["bbox"], [], _seed(w) + 91
    for qy in range((b[1] - PAD - GAP) // CELL, (b[3] + PAD + GAP) // CELL + 1):
        for qx in range((b[0] - PAD - GAP) // CELL, (b[2] + PAD + GAP) // CELL + 1):
            if (qx, qy) != (cx, cy) and hash2(s, qx, qy) > p["pri"]:      # zayıf aday hiç hesaplanmaz
                o = struct_raw(w, qx, qy)
                if o is not None and _touch(o["bbox"], b, GAP):
                    near.append((-o["pri"], qx, qy))
    ok = not any(struct_plan(w, qx, qy) for _p, qx, qy in sorted(near))
    c[(cx, cy)] = ok
    return p if ok else None


PROVIDERS.append(("struct", CELL, struct_plan))


TRAPS = ("gas", "spike", "alarm", "sleep", "blast")


def extras(rng, sk, lay):
    """Sandıklar: bazı kasaların yerinde sandık, bazılarında tuzaklı sandık durur; evlerde duvar ardında gizli bölme."""
    for c in [c for c, v in sk.obj.items() if v[0] in ("crate", "pots")]:
        h = rng.random()
        if h < 0.13:
            sk.obj[c] = ("old_chest", {"raw": 1})
        elif h < 0.25:
            sk.obj[c] = ("tchest", {"tr": TRAPS[rng.randrange(5)]})
    if lay in ("house", "shelter") and rng.random() < 0.4:
        x = rng.choice((-2, 0, 2))
        cells = [(x + i, 4 + j) for i, j in ((-1, 0), (1, 0), (-1, 1), (0, 1), (1, 1), (-1, -1), (1, -1))]
        for q in cells + [(x, 4), (x, 3)]:
            sk.obj.pop(q, None)
        if not any(q in sk.block for q in cells + [(x, 4), (x, 3)]):
            for q in cells:
                sk.put(q[0], q[1], "wall")
            sk.put(x, 3, "wall_fake")
            sk.put(x, 4, "tchest", tr=TRAPS[rng.randrange(5)])
            sk.floor(x, 4, 0)


def plan(w, name, cx, cy):
    cache = w.__dict__.setdefault("_s42c", {})
    key = (name, cx, cy)
    if key in cache:
        return cache[key]
    if len(cache) > 1500:
        cache.clear()
    fn = next(f for n, _c, f in PROVIDERS if n == name)
    with raw(w):
        p = fn(w, cx, cy)
    if p is not None:
        p["id"] = "%s:%d:%d" % key
        _finish(w, p)
    cache[key] = p
    return p


def _finish(w, p):
    """Zemini hazırlar: yapının altındaki su, uçurum ve kaya biyomun zeminine döner."""
    from .. import biomes as B
    from ..biomes import BIOMES, LAND_WALK
    d = getattr(w, "depth", 0)
    bb = p["bbox"]
    if p.get("water"):
        p["cells"], p["over"], p["g0"] = (), {}, 0
        return
    gr = BIOMES[p["b"]].get("ground") or [B.CAVE_FLOOR]
    g0 = next((t for t in gr if t in LAND_WALK), B.DIRT_FLOOR)
    pool = getattr(B, POOLS.get(p["b"], "WATER"))
    out = {}
    cells = set(p["obj"]) | set(p["block"]) | set(p["slab"]) | p["clear"] | set(p["roof"])
    if d:                                                        # mağarada yapının çevresi de açılır
        x, y = (bb[0] + bb[2]) / 2.0, (bb[1] + bb[3]) / 2.0
        rx, ry = (bb[2] - bb[0]) / 2.0 + 1.6, (bb[3] - bb[1]) / 2.0 + 1.6
        for j in range(bb[1] - 1, bb[3] + 2):
            for i in range(bb[0] - 1, bb[2] + 2):
                if ((i - x) / rx) ** 2 + ((j - y) / ry) ** 2 <= 1.0:
                    cells.add((i, j))
    for c, v in p["tile"].items():
        out[c] = pool if v == "pool" else getattr(B, v)
    # karolar burada hesaplanmaz: gen_tile sırası gelince bakar (telefonda takılma olmasın)
    p["cells"], p["over"], p["g0"] = cells, out, g0


def ready(w):
    return "spawn_tile" in w.__dict__ and w.__dict__.get("_memo") is None and getattr(w, "gen_version", 2) >= 2 and \
        not w.__dict__.get("_s42_raw") and not w.__dict__.get("no_sites42")


def plans_in(w, x0, y0, x1, y1):
    """Dikdörtgene değen planlar."""
    if not ready(w):
        return []
    out = []
    for n, cs, _f in PROVIDERS:
        e = PAD if n == "struct" else 0                          # biyom yapısı hücresinden taşabilir
        for cy in range((y0 - e) // cs, (y1 + e) // cs + 1):
            for cx in range((x0 - e) // cs, (x1 + e) // cs + 1):
                p = plan(w, n, cx, cy)
                if p and p["bbox"][0] <= x1 and x0 <= p["bbox"][2] and p["bbox"][1] <= y1 and y0 <= p["bbox"][3]:
                    out.append(p)
    return out


def _chunk_plans(w, cx, cy):
    c = w.__dict__.setdefault("_s42ch", {})
    r = c.get((cx, cy))
    if r is None:
        if len(c) > 600:
            c.clear()
        r = c[(cx, cy)] = plans_in(w, cx * 16 - 2, cy * 16 - 2, cx * 16 + 17, cy * 16 + 17)
    return r


def prep(w, pcx, pcy):
    """Yürürken takılma olmasın: birazdan yüklenecek parçaların planı her karede küçük bir adımla önceden kurulur.
    True: bu karede bir adım işlendi."""
    if not ready(w) or w.__dict__.get("_s42pp") == (pcx, pcy):
        return False
    from ..config import CHUNK_LOAD_R as R
    done = w.__dict__.setdefault("_s42ch", {})
    cache = w.__dict__.setdefault("_s42c", {})
    m = (R + 2) * 16 + 80                                        # önce uzaktaki büyük yapılar: küçükler onlara bakarak elenir
    for n, cs, _f in sorted((q for q in PROVIDERS if q[0] in STEP), key=lambda q: q[0] != "temple"):
        e = m + (120 if n == "temple" else 0)
        for cy in range((pcy * 16 - e) // cs, (pcy * 16 + 15 + e) // cs + 1):
            for cx in range((pcx * 16 - e) // cs, (pcx * 16 + 15 + e) // cs + 1):
                if (n, cx, cy) not in cache:
                    if not STEP[n](w, cx, cy):
                        plan(w, n, cx, cy)
                    return True
    for r in (R + 1, R + 2):
        for c in [(pcx + i, pcy + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]:
            if c in done:
                continue
            x0, y0, x1, y1 = c[0] * 16 - 2, c[1] * 16 - 2, c[0] * 16 + 17, c[1] * 16 + 17
            for n, cs, _f in PROVIDERS:
                e = PAD if n == "struct" else 0
                for cy in range((y0 - e) // cs, (y1 + e) // cs + 1):
                    for cx in range((x0 - e) // cs, (x1 + e) // cs + 1):
                        if (n, cx, cy) in cache:
                            continue
                        if n in STEP and STEP[n](w, cx, cy):
                            return True
                        if n == "struct" and _raw_step(w, cx, cy):
                            return True
                        plan(w, n, cx, cy)
                        if n != "struct":
                            return True
            _chunk_plans(w, *c)
            return True
    w._s42pp = (pcx, pcy)
    return False


STEP = {}                             # büyük yapılar: tek yer denemesi yapan fn(world, cx, cy) -> deneme yapıldı mı


def _raw_step(w, cx, cy):
    """Hücrenin ve onu eleyebilecek komşularının adaylarından henüz hesaplanmamış birini hesaplar."""
    c, s = w.__dict__.setdefault("_s42r", {}), _seed(w)
    k = 2                                                        # (PAD + GAP) / CELL
    pri = None
    for q in [(cx, cy)] + [(cx + i, cy + j) for i in range(-k, k + 1) for j in range(-k, k + 1) if i or j]:
        if q in c:
            if q == (cx, cy):
                if c[q] is None:
                    return False
                pri = c[q]["pri"]
            continue
        if pri is not None and hash2(s + 91, *q) <= pri:
            continue
        with raw(w):
            if struct_raw(w, *q) is not None or q in c and hash2(s, *q) < 0.6:
                return True
        if q == (cx, cy):
            return False
    return False


def at(w, tx, ty, pad=0):
    """Bu karoyu kaplayan plan ya da None."""
    if not ready(w):
        return None
    for p in _chunk_plans(w, tx >> 4, ty >> 4):
        b = p["bbox"]
        if b[0] - pad <= tx <= b[2] + pad and b[1] - pad <= ty <= b[3] + pad:
            return p
    return None


# ====================================================================== dünya üretimine bağlama
KEEP = {"cave_hole", "spider_nest", "golem_altar", "cave_entrance", "mine_entrance", "fire_shrine", "dig_site"}


def _install_gen():
    from .. import world as W
    from .. import underground as U
    from .. import villages as V
    from ..v1039 import terrain as T
    from ..v1040 import caveheight as H
    from .. import biomes as B
    from ..biomes import LAND_WALK
    if getattr(W.World, "_s42", False):
        return
    W.World._s42 = True
    _init, _save, _var = W.World.__init__, W.World.to_save, W.World._variant

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        sv = saved or {}
        self.s42_old = {tuple(c) for c in (sv["s42_old"] if "s42_old" in sv else sv.get("explored", []))}
        _init(self, seed, gen_version, scarcity, saved, opts)

    def to_save(self):
        d = _save(self)
        d["s42_old"] = sorted(list(c) for c in self.s42_old)
        return d

    _ens = W.World.ensure_chunks

    def ensure_chunks(self, px, py, *a, **k):
        r = _ens(self, px, py, *a, **k)
        t = time.perf_counter() + (0.2 if len(r) > 9 else 0.005)    # sıradaki planları küçük adımlarla hazırla
        #                         dünya açılırken / ışınlanınca daha çok hazırlanır
        while prep(self, int(px // TILE) >> 4, int(py // TILE) >> 4) and time.perf_counter() < t:
            pass
        return r
    W.World.ensure_chunks = ensure_chunks

    def _variant(self, obj):
        k = obj["kind"]
        if not k.startswith("s42_"):
            return _var(self, obj)
        p = at(self, obj["tx"], obj["ty"])
        if p is None:
            if k == "s42_tchest":                                # mağarada tek başına duran tuzaklı sandık
                obj["data"]["tr"] = TRAPS[int(hash2(_seed(self) + 9, obj["tx"], obj["ty"]) * 5) % 5]
            return None
        c = (obj["tx"], obj["ty"])
        obj["data"]["b"] = p["b"]
        if k == "s42_block":
            v = p["block"].get(c)
            if v:
                obj["data"]["p"] = [v[0], v[1]]
        else:
            v = p["obj"].get(c)
            if v:
                obj["data"].update(v[1])
    W.World.__init__, W.World.to_save, W.World._variant = __init__, to_save, _variant

    def wrap(cls):
        _gt, _go = cls.gen_tile, cls.gen_object_kind

        def gen_tile(self, tx, ty):
            p = at(self, tx, ty, 1)
            if p is not None:
                c = (tx, ty)
                t = p["over"].get(c)
                if t is not None:
                    return t
                if c in p["cells"]:
                    t = _gt(self, tx, ty)
                    return p["g0"] if (t not in LAND_WALK and t not in (B.MUD, B.MARSH)) or t in (B.GAS_FLOOR, B.CRACKED) else t
            return _gt(self, tx, ty)

        def gen_object_kind(self, tx, ty, tile):
            p = at(self, tx, ty)
            if p is None:
                k = _go(self, tx, ty, tile)
                if k == "old_chest" and getattr(self, "depth", 0) and ready(self) and \
                        (tx >> 4, ty >> 4) not in self.s42_old and hash2(_seed(self) + 8, tx, ty) < 0.2 and \
                        not self.mine_at(tx, ty) and self._secret_room(tx, ty)[0] is None:
                    return "s42_tchest"
                return k
            c = (tx, ty)
            v = p["obj"].get(c)
            if v is not None:
                return v[0] if v[1].get("raw") else "s42_" + v[0]
            q = p["block"].get(c)
            if q is not None:
                return None if q[2] else "s42_block"
            if c in p["slab"] or c in p["clear"] or c in p["tile"] or c in p["roof"]:
                return None
            k = _go(self, tx, ty, tile)
            if k is None or k in KEEP or not W.OBJ_SPECS[k].get("block") or p.get("water"):
                return k
            return None
        cls.gen_tile, cls.gen_object_kind = gen_tile, gen_object_kind
    wrap(W.World)
    wrap(U.CaveLayer)

    _lok = V._land_ok                                       # köy yeri aramak ham dünyayı görür

    def _land_ok(world, tx, ty, wet=False):
        with raw(world):
            return _lok(world, tx, ty, wet)
    V._land_ok = _land_ok

    _lays = T.Terrain._lays                                 # yükseklik: yapının altı düz

    def _lays42(self, cx, cy):
        out = list(_lays(self, cx, cy))
        if not getattr(self.w, "depth", 0):
            x0, y0 = cx * 16 - 16, cy * 16 - 16
            out += [p["bbox"] for p in plans_in(self.w, x0, y0, x0 + 47, y0 + 47)]
        return out
    T.Terrain._lays = _lays42
    _flat = H.CaveTerrain._is_flat
    H.CaveTerrain._is_flat = lambda self, tx, ty: at(self.w, tx, ty) is not None or _flat(self, tx, ty)


# ====================================================================== oyun
def essence_of(b):
    return ESSENCE.get(b)


def loot(g, b, n=3):
    d = min(5, int(getattr(g, "depth", 0) or 0))
    t, r, out = LOOT[d], g.rng, {}
    for _ in range(n):
        i, a, z = t[r.randrange(len(t))]
        if i in ITEMS:
            out[i] = out.get(i, 0) + r.randint(a, z)
    e = essence_of(b)
    if e in ITEMS and r.random() < 0.45:
        out[e] = out.get(e, 0) + 1
    return out


def parent(w, obj):
    """Geniş parçanın yan karosuna dokunulunca parçanın kendisi."""
    q = obj["data"].get("p") if obj["kind"] == "s42_block" else None
    return w.obj_at(*q) if q else obj


def nearest_unseen(g, r=5):
    """Haritada henüz olmayan en yakın yapı."""
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    d = getattr(g, "depth", 0)
    seen = {(m["tx"], m["ty"]) for m in g.map_markers if m["layer"] == d}
    best = None
    for n, cs, _f in PROVIDERS:
        rr = r * 44 // cs + 1 if cs < 100 else 2
        for cy in range(ty // cs - rr, ty // cs + rr + 1):
            for cx in range(tx // cs - rr, tx // cs + rr + 1):
                p = plan(g.world, n, cx, cy)
                if p and p["c"] not in seen:
                    q = (p["c"][0] - tx) ** 2 + (p["c"][1] - ty) ** 2
                    if best is None or q < best[0]:
                        best = (q, p)
    return best[1] if best else None


NO = object()                         # "bu parça benim değil": sıradan iş sürer
HANDLERS = {}                         # parça -> fn(oyun, nesne, plan) (tapınak düzenekleri, tuzaklar kendi dosyalarında)


TIPS = {}                             # parça -> fn(oyun, nesne) -> (yazı, renk) (tapınak, tuzak)


def hint(g, obj):
    """Hedef yazısı: "Eski Kuyu · Kana kana iç"."""
    o = parent(g.world, obj)
    if o is None:
        return None
    k = o["kind"][4:]
    nm = NAMES.get(k, "Eski Taş")
    if k in TIPS:
        t = TIPS[k](g, o)
        return None if t is None else t if isinstance(t, str) else "%s  ·  [color=%s]%s[/color]" % ((nm,) + t[::-1])
    if k in BREAK and o["data"].get("t"):
        return nm
    if k in BREAK:
        hp, tool = BREAK[k][:2]
        return "%s  ·  %s[color=ffd27a]%s[/color]" % (
            nm, "%d  ·  " % o["hp"] if hp > 1 else "",
            {"pickaxe": "Kazma ile kırılır", "axe": "Balta ile kesilir"}.get(tool, "Kır" if hp > 1 or k == "pot" else "Elle toplanır"))
    e = DOES.get(k)
    if e is None:
        return nm
    u = o["data"].get("used")
    if u and (e not in DAILY or u == g.day):
        return "%s  ·  [color=b8b8b8]%s[/color]" % (nm, "Yarın yeniden" if e in DAILY else "Boş")
    return "%s  ·  [color=a8f0a0]%s[/color]" % (nm, HINT[e])


def install(Game):
    register()
    _install_gen()
    _nat = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        if spec.get("type") != "s42":
            return _nat(self, obj, spec, cx, cy)
        o = parent(self.world, obj)
        if o is None:
            return None
        return self.site_touch(o)
    Game._interact_nature = _interact_nature

    def site_touch(self, obj):
        k = obj["kind"][4:]
        p = at(self.world, obj["tx"], obj["ty"])
        if k in HANDLERS:
            r = HANDLERS[k](self, obj, p)
            if r is not NO:
                return r
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        if k in BREAK:
            return self._site_break(obj, k, cx, cy)
        self.player.action_cd = 0.45
        e = DOES.get(k)
        if e is None:
            self.msg(NAMES.get(k, "Eski Taş"), 1.4)
            return None
        d = obj["data"]
        if e in DAILY:
            if d.get("used") == self.day:
                self.msg("%s: bugün kullandın, yarın yeniden." % NAMES[k], 2.0)
                return None
        elif d.get("used"):
            self.msg("%s: burada işin bitti." % NAMES[k], 1.6)
            return None
        if not getattr(self, "_site_" + e)(obj, k, p, cx, cy):
            return None
        d["used"] = self.day if e in DAILY else 1
        self.world.mark_changed(obj)
        self.stat_add("sites42", 1)
        return True
    Game.site_touch = site_touch

    def _site_break(self, obj, k, cx, cy):
        hp, tool, sure, luck = BREAK[k]
        if obj["data"].get("t"):
            self.msg("%s çok sağlam, kırılmıyor." % NAMES.get(k, "Taş"), 1.6)
            self.player.action_cd = 0.5
            return None
        b = obj["data"].get("b")
        if tool:
            if not self._hit_resource(obj, tool, tool == "axe", "Bunu kırmak için kazma gerekli." if tool == "pickaxe" else
                                      "Balta ile çok daha hızlı kesersin."):
                return None
        else:
            obj["hp"] -= 1
            self.hit_fx[obj["id"]] = 0.15
            self.world.mark_changed(obj)
        self.sound("mine" if tool == "pickaxe" else "gather" if hp == 1 else "chop")
        self.burst(cx, cy, (0.6, 0.55, 0.5), 3)
        if obj["hp"] > 0:
            return None
        out = dict(sure or {})
        if k == "crate":
            out = loot(self, b, 2)
        elif k in ("pot", "pots"):
            for _ in range(1 if k == "pot" else 2):
                i, a, z = SMALL[self.rng.randrange(len(SMALL))]
                out[i] = out.get(i, 0) + self.rng.randint(a, z)
        for i, (q, n) in luck.items():
            if self.rng.random() < q:
                out[i] = out.get(i, 0) + n
        w = self.world
        for dx in range(-3, 4):                              # yan karoları da kalkar
            o = w.obj_at(obj["tx"] + dx, obj["ty"])
            if o is not None and o["kind"] == "s42_block" and o["data"].get("p") == [obj["tx"], obj["ty"]]:
                w.remove_object(o)
        w.remove_object(obj)
        self.drop_items(out, cx, cy)
        if hp > 1:
            self.sound("crumble")
            self.fx("dust", cx, cy, 0.9)
        return True
    Game._site_break = _site_break

    def _site_ara(self, obj, k, p, cx, cy):
        out = loot(self, obj["data"].get("b"), 3 if span(k) < 3 else 4)
        self.drop_items(out, cx, cy - 14)
        self.sound("open")
        self.burst(cx, cy, (0.95, 0.85, 0.4), 8)
        self.floater(cx, cy + 20, "Bir şeyler buldun!")
        return True

    def _site_su(self, obj, k, p, cx, cy):
        q = self.player
        if self.rules.get("needs"):
            q.thirst = min(100.0, q.thirst + 60)
        self.sound("drink")
        self.msg("Buz gibi su içtin.", 1.8)
        return True

    def _site_dinlen(self, obj, k, p, cx, cy):
        if any(math_d(a, self.player) < 7 * TILE for a in self.animals.animals if getattr(a, "aggro", False)):
            self.msg("Yakında düşman varken dinlenemezsin.", 2.0)
            return False
        self.health.stamina = 100.0
        self.msg("Biraz dinlendin, enerjin yerine geldi.", 2.0)
        self.sound("sfx_event_start")
        return True

    def _site_kutsa(self, obj, k, p, cx, cy):
        key, v, dur, txt = BUFFS[int(hash2(_seed(self.world) + 5, obj["tx"], obj["ty"]) * len(BUFFS)) % len(BUFFS)]
        self.buffs[key] = [max(v, self.buffs.get(key, [0])[0]), float(dur)]
        self.burst(cx, cy, (0.7, 0.9, 1.0), 14)
        self.sound("discover")
        self.msg("%s (%d dk)." % (txt, dur // 60), 2.6)
        return True

    def _site_harita(self, obj, k, p, cx, cy):
        q = nearest_unseen(self)
        if q is None:
            self.msg("Yakında bilmediğin bir yapı yok.", 2.0)
            return False
        self.add_marker(q["name"], "s42", *q["c"])
        self.sound("discover")
        self.msg("Haritana işlendi: %s" % q["name"], 3.0)
        return True

    def _site_yemek(self, obj, k, p, cx, cy):
        self.drop_items({"hive": {"honey": 3}, "bloom": {"flower": 3, "healing_herb": 1},
                         "bigshroom": {"mushroom": 4}}[k], cx, cy - 14)
        self.sound("gather")
        return True
    for f in (_site_ara, _site_su, _site_dinlen, _site_kutsa, _site_harita, _site_yemek):
        setattr(Game, f.__name__, f)

    _ctx = Game.context_action

    def context_action(self):
        c = _ctx(self)
        if c == "gather":
            o = self.find_target_object()
            if o is not None and o["kind"].startswith("s42_"):
                o = parent(self.world, o) or o
                if o["kind"][4:] in HANDLERS or o["kind"][4:] not in BREAK:
                    return "interact"
        return c
    Game.context_action = context_action

    _twa = Game.try_weapon_attack

    def try_weapon_attack(self, *a, **k):
        """Düğmede "Kullan" yazarken elde silah da olsa öndeki şey (sandık, yazıt, pano) kullanılır, boşa sallanmaz."""
        if self.context_action() == "interact" and self.find_target_object() is not None:
            return False
        return _twa(self, *a, **k)
    Game.try_weapon_attack = try_weapon_attack

    _scan = Game._scan_markers

    def _scan_markers(self):
        _scan(self)
        tx, ty = int(self.player.x // TILE), int(self.player.y // TILE)
        for p in plans_in(self.world, tx - SEE_X, ty - SEE_Y, tx + SEE_X, ty + SEE_Y):
            b = p["bbox"]
            if not (b[0] - 3 <= tx <= b[2] + 3 and b[1] - 3 <= ty <= b[3] + 3) or p.get("quiet"):
                continue
            new = self._journal_mark("sites42", "%s:%s" % (p["b"], p["name"]))
            if self.add_marker(p["name"], "s42" if p["kind"] == "struct" else "s42_big", *p["c"]):
                self.msg("%s: %s" % ("Yeni keşif" if new else "Buldun", p["name"]), 3.0)
                if new:
                    self.sound("discover")
    Game._scan_markers = _scan_markers


def math_d(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5
