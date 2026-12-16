"""v0.4.0 köyler: seed ile uyumlu, biyoma özgü köy yerleşimi (dünya üretimi tarafı).

Köyler VCELL×VCELL karoluk hücrelerde deterministik olarak (seed, hücre) ile belirlenir. Bir köyün yerleşim planı
(yapılar, yollar, tarlalar, savunma) yalnızca seed'den hesaplanır; dünyaya chunk yüklenirken 'v:' kimlikli
nesneler olarak eklenir ve chunk boşalınca bellekten atılır (kayda yazılmaz, çoğalmaz, kaybolmaz).
Köyün değişen durumu (seviye, katkılar, NPC'ler, hasar) oyun tarafında (game/village_life.py) kaydedilir.
Köy seviyesi arttıkça planın min_level'ı daha yüksek yapıları da görünür olur.

Köyler yalnızca v0.4.0 (biyom revizyonu 7) ile üretilen chunk'larda kurulur; eski kayıtlarda keşfedilmiş
bölgelere sonradan köy eklenmez."""

import math
import random

from .config import TILE, CHUNK
from .biomes import (LAND_WALK, MARSH, MUD, DIRT_FLOOR, WATER, DEEP, LAVA, BIOMES)

VILLAGE_REV = 7
VCELL = 96                  # köy hücresi (karo)
V_CHANCE = 0.42             # bir hücrede köy olma olasılığı
V_RADIUS = 13               # köy alanı yarıçapı (karo)
GUARD_R = 15                # tehdit algılama yarıçapı (karo)

# Biyom -> köy tarzı
STYLE_OF = {"green_forest": "wood", "meadow": "farm", "dense_forest": "tree", "autumn_forest": "autumn",
            "desert": "oasis", "snowy_forest": "cabin", "snowy_mountains": "mountain", "swamp": "stilt",
            "rocky_mountains": "stone", "tropical_forest": "jungle", "volcanic": "ash", "mushroom_forest": "glow",
            # v0.5.1 (yalnızca rev 9 bölgelerinde)
            "savanna": "farm", "tundra": "cabin", "blossom_valley": "farm", "waterfall_valley": "wood",
            "ancient_forest": "tree", "deep_mire": "stilt", "coral_shores": "jungle", "red_canyon": "oasis",
            "starfall_fields": "farm", "luminous_forest": "glow", "ashlands": "ash", "forgotten_ruins": "stone"}
# Tarz verisi: ad, merkez yapı, meslekler (yerleşme sırası), özel topluluk
STYLES = {
    "wood": {"name": "Ahşap Köy", "center": "v_well", "profs": ["merchant", "guard", "carpenter", "hunter",
                                                                "cook", "healer", "farmer"]},
    "farm": {"name": "Tarım Köyü", "center": "v_well", "profs": ["merchant", "guard", "farmer", "cook",
                                                                 "carpenter", "healer", "crafter"], "fields": 2},
    "tree": {"name": "Ağaç Evleri Yerleşimi", "center": "v_totem", "profs": ["merchant", "guard", "hunter",
                                                                            "carpenter", "healer", "crafter"]},
    "autumn": {"name": "Sonbahar Köyü", "center": "v_well", "profs": ["merchant", "guard", "farmer", "cook",
                                                                      "healer", "crafter"], "market": "mushroom"},
    "oasis": {"name": "Vaha Kasabası", "center": "v_oasis_well", "profs": ["merchant", "guard", "crafter",
                                                                          "cook", "healer", "miner"]},
    "cabin": {"name": "Karlı Kulübeler", "center": "v_fire", "profs": ["merchant", "guard", "hunter", "cook",
                                                                       "carpenter", "healer"]},
    "mountain": {"name": "Dağ Köyü", "center": "v_fire", "profs": ["merchant", "guard", "miner", "smith",
                                                                    "cook", "healer"]},
    "stilt": {"name": "Kazıklı Köy", "center": "v_well", "profs": ["merchant", "guard", "fisher", "healer",
                                                                   "cook", "crafter"], "wet": True},
    "stone": {"name": "Taş Köy", "center": "v_well", "profs": ["merchant", "guard", "miner", "smith",
                                                                "carpenter", "cook"]},
    "jungle": {"name": "Ağaç Tepesi Yerleşimi", "center": "v_totem", "profs": ["merchant", "guard", "hunter",
                                                                              "healer", "fisher", "crafter"]},
    "ash": {"name": "Kül Gezginleri Kampı", "center": "v_brazier", "community": "ash",
            "profs": ["ash_guide", "guard", "smith", "miner", "healer"]},
    "glow": {"name": "Işık Halkı Yerleşimi", "center": "v_glowtotem", "community": "glow",
             "profs": ["glow_sage", "guard", "healer", "farmer", "crafter"]},
}
COMMUNITIES = {"ash": {"name": "Kül Gezginleri", "desc": "Volkanik bölgelerin sıcağına alışmış göçebe zanaatkârlar."},
               "glow": {"name": "Işık Halkı", "desc": "Mantar ormanlarının ışığıyla yaşayan sakin bir topluluk."}}
# Yapı türü -> (genişlik, yükseklik) karo ayak izi
FOOT = {"v_house": (3, 2), "v_barn": (3, 2), "v_tower": (2, 2), "v_well": (2, 1), "v_oasis_well": (2, 2),
        "v_stall": (2, 1), "v_board": (1, 1), "v_fire": (1, 1), "v_totem": (1, 1), "v_brazier": (1, 1),
        "v_glowtotem": (1, 1), "v_station": (1, 1), "v_crop": (1, 1), "v_fence": (1, 1), "v_lamp": (1, 1),
        "v_banner": (1, 1)}
BLOCKS = {"v_house", "v_barn", "v_tower", "v_well", "v_oasis_well", "v_stall", "v_board", "v_fire",
          "v_totem", "v_brazier", "v_glowtotem", "v_station", "v_fence", "v_lamp", "v_banner"}
V_KINDS = set(FOOT) | {"v_block"}
NAMES_A = ["Çam", "Göl", "Kaya", "Yel", "Ilgın", "Kızıl", "Ak", "Gök", "Pınar", "Sarı", "Yeşil", "Ulu", "Eski",
           "Kuzey", "Güney", "Dere", "Meşe", "Söğüt", "Kartal", "Tilki"]
NAMES_B = ["köy", "yurt", "oba", "pınar", "tepe", "dere", "ova", "yaka", "bucak", "kent"]
CENTER_SPR = {"v_well": "v_well", "v_oasis_well": "v_oasis_well", "v_fire": "campfire_lit", "v_totem": "v_totem",
              "v_brazier": "v_brazier", "v_glowtotem": "v_glowtotem"}
PROF_STATION = {"smith": ["anvil", "furnace"], "carpenter": ["workbench"], "hunter": ["leather_bench"],
                "crafter": ["loom"], "cook": ["campfire_lit"], "healer": ["alchemy"], "miner": ["minecart"],
                "fisher": ["shelf"], "farmer": [], "merchant": [], "guard": [], "ash_guide": ["furnace"],
                "glow_sage": ["alchemy"]}


def _h(seed, a, b, salt=0):
    h = (a * 374761393 + b * 668265263 + (seed + salt * 7919) * 2246822519) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967295.0


def vid_of(vx, vy):
    return "%d:%d" % (vx, vy)


def village_name(seed, vx, vy):
    a = NAMES_A[int(_h(seed, vx, vy, 3) * len(NAMES_A)) % len(NAMES_A)]
    b = NAMES_B[int(_h(seed, vx, vy, 4) * len(NAMES_B)) % len(NAMES_B)]
    return a + b


def _land_ok(world, tx, ty, wet=False):
    t = world.gen_tile(tx, ty)
    if t in LAND_WALK:
        return True
    return wet and t in (MARSH, MUD)


def _cell_rev_ok(world, cx, cy):
    """Köy alanındaki bütün chunk'lar v0.4.0 (rev 7) ile üretilmiş/üretilecek olmalı."""
    r = V_RADIUS + 3
    for ccy in range((cy - r) >> 4, ((cy + r) >> 4) + 1):
        for ccx in range((cx - r) >> 4, ((cx + r) >> 4) + 1):
            if world.chunk_rev.get((ccx, ccy), VILLAGE_REV) < VILLAGE_REV:
                return False
    return True


def _site(world, cx, cy, relaxed=False):
    """(cx, cy) köy merkezi olabilir mi? Uygunsa (biyom, tarz) döner."""
    if not _cell_rev_ok(world, cx, cy):
        return None
    biome = world.biome_at(cx, cy)
    style = STYLE_OF.get(biome)
    if style is None:
        return None
    wet = STYLES[style].get("wet", False)
    pts = [(cx + dx, cy + dy) for dy in range(-9, 10, 3) for dx in range(-9, 10, 3)]
    good = sum(1 for p in pts if _land_ok(world, p[0], p[1], wet))
    if good < len(pts) * (0.7 if relaxed else 0.8) or not _land_ok(world, cx, cy, wet):
        return None
    return biome, style


def starter_site(world):
    """Başlangıca 36–70 karo uzaklıkta garanti köy merkezi (seed'e bağlı, deterministik)."""
    if "_starter" in world.__dict__:
        return world._starter
    st = getattr(world, "spawn_tile", (0, 0))
    res = None
    if world.gen_version >= 2 and getattr(world, "depth", 0) == 0:
        a0 = _h(world.seed, st[0], st[1], 21) * math.tau
        for rr in (40, 48, 56, 36, 64, 70):
            for k in range(16):
                ang = a0 + k * math.tau / 16
                cx, cy = st[0] + int(math.cos(ang) * rr), st[1] + int(math.sin(ang) * rr)
                site = _site(world, cx, cy, relaxed=rr >= 56)
                if site:
                    res = (cx, cy)
                    break
            if res:
                break
    world._starter = res
    return res


def starter_cell(world):
    s = starter_site(world)
    if s is None:
        st = getattr(world, "spawn_tile", (0, 0))
        return (st[0] + 40) // VCELL, (st[1] + 12) // VCELL
    return s[0] // VCELL, s[1] // VCELL


def village_at(world, vx, vy):
    """(vx, vy) hücresindeki köyün özeti ya da None. Sonuç dünya nesnesinde önbelleklenir."""
    if getattr(world, "no_villages", False):       # v0.5.1 özel dünya: köyler kapalı
        return None
    cache = world.__dict__.setdefault("_vcells", {})
    key = (vx, vy)
    if key in cache:
        return cache[key]
    res = None
    if world.gen_version >= 2 and getattr(world, "depth", 0) == 0:
        seed = world.seed
        st = getattr(world, "spawn_tile", (0, 0))
        ss = starter_site(world)
        if ss is not None and (ss[0] // VCELL, ss[1] // VCELL) == key:
            site = _site(world, ss[0], ss[1], relaxed=True)
            if site:
                res = {"vid": vid_of(vx, vy), "cell": key, "cx": ss[0], "cy": ss[1], "biome": site[0],
                       "style": site[1], "name": village_name(seed, vx, vy), "starter": True}
        elif _h(seed, vx, vy, 1) < min(0.9, V_CHANCE * getattr(world, "structure_mult", 1.0)):
            cx = vx * VCELL + 22 + int(_h(seed, vx, vy, 5) * (VCELL - 44))
            cy = vy * VCELL + 22 + int(_h(seed, vx, vy, 6) * (VCELL - 44))
            far = abs(cx - st[0]) >= 26 or abs(cy - st[1]) >= 26
            clear = ss is None or (cx - ss[0]) ** 2 + (cy - ss[1]) ** 2 >= 40 ** 2   # garanti köyle çakışmasın
            site = _site(world, cx, cy) if far and clear else None
            if site:
                res = {"vid": vid_of(vx, vy), "cell": key, "cx": cx, "cy": cy, "biome": site[0], "style": site[1],
                       "name": village_name(seed, vx, vy), "starter": False}
    cache[key] = res
    return res


def villages_near_tile(world, tx, ty, r_cells=1):
    vx, vy = tx // VCELL, ty // VCELL
    out = []
    for dy in range(-r_cells, r_cells + 1):
        for dx in range(-r_cells, r_cells + 1):
            v = village_at(world, vx + dx, vy + dy)
            if v:
                out.append(v)
    return out


# ------------------------------------------------------------------------------------------ yerleşim planı
def layout(world, v):
    """Köyün tam planı (bütün seviyelerin yapıları, min_level ile). Önbelleklenir."""
    cache = world.__dict__.setdefault("_vlayouts", {})
    if v["vid"] in cache:
        return cache[v["vid"]]
    rng = random.Random(int(_h(world.seed, v["cell"][0], v["cell"][1], 11) * 2 ** 31))
    cx, cy = v["cx"], v["cy"]
    st = STYLES[v["style"]]
    wet = st.get("wet", False)
    used = set()
    items = []          # {"kind", "tx", "ty", "spr", "min", "role", "foot"}
    paths = set()

    def free(tx, ty, w, h, margin=1):
        for y in range(ty - margin, ty + h + margin):
            for x in range(tx - w // 2 - margin, tx - w // 2 + w + margin):
                if (x, y) in used or not _land_ok(world, x, y, wet):
                    return False
        return True

    def add(kind, tx, ty, spr, mn=1, role=None, margin=1, data=None):
        w, h = FOOT[kind]
        if not free(tx, ty, w, h, margin):
            return None
        foot = [(x, y) for y in range(ty, ty + h) for x in range(tx - w // 2, tx - w // 2 + w)]
        for c in foot:
            used.add(c)
        it = {"kind": kind, "tx": tx, "ty": ty, "spr": spr, "min": mn, "role": role, "foot": foot,
              "data": data or {}}
        items.append(it)
        return it

    def path_to(x1, y1):
        x, y = cx, cy - 1
        while x != x1:
            paths.add((x, y))
            x += 1 if x1 > x else -1
        while y != y1:
            paths.add((x, y))
            y += 1 if y1 > y else -1
        paths.add((x, y))

    # meydan
    for dy in range(-2, 3):
        for dx in range(-3, 4):
            if abs(dx) + abs(dy) <= 4:
                paths.add((cx + dx, cy + dy))
    center = st["center"]
    add(center, cx, cy, CENTER_SPR[center], role="center", margin=0)
    add("v_stall", cx + 3, cy + 1, "v_stall_" + ("mushroom" if st.get("market") == "mushroom" else v["style"]
                                                  if v["style"] in ("oasis", "ash", "glow") else "wood"),
        role="work:merchant", margin=0)
    add("v_board", cx - 3, cy + 1, "v_board", role="board", margin=0)
    # evler: halka üzerinde
    house_spr = "vh_" + v["style"]
    a0 = rng.uniform(0, math.tau)
    homes = []
    for i in range(10):
        if len(homes) >= 6:
            break
        ang = a0 + i * math.tau / 7.0 + rng.uniform(-0.15, 0.15)
        rr = rng.uniform(7.0, 8.5)
        tx, ty = cx + int(round(math.cos(ang) * rr * 1.15)), cy + int(round(math.sin(ang) * rr))
        mn = (1, 1, 1, 2, 3, 4)[len(homes)]
        it = add("v_house", tx, ty, house_spr, mn=mn, role="home")
        if it:
            it["data"]["door"] = (tx, ty - 1)
            homes.append(it)
            path_to(tx, ty - 1)
    # meslek atölyeleri (ikinci halka)
    profs = st["profs"]
    for k, prof in enumerate(profs):
        stations = PROF_STATION.get(prof) or []
        if not stations:
            continue
        mn = 1 if k < 3 else min(4, k - 1)
        for _ in range(8):
            ang = rng.uniform(0, math.tau)
            rr = rng.uniform(4.5, 5.5)
            tx, ty = cx + int(round(math.cos(ang) * rr * 1.2)), cy + int(round(math.sin(ang) * rr))
            if (tx, ty) in paths:
                continue
            it = add("v_station", tx, ty, stations[0], mn=mn, role="work:" + prof)
            if it:
                if len(stations) > 1:
                    add("v_station", tx + 1, ty, stations[1], mn=mn, role="work2:" + prof, margin=0)
                break
    # depo
    for _ in range(8):
        ang = rng.uniform(0, math.tau)
        tx, ty = cx + int(round(math.cos(ang) * 10.5)), cy + int(round(math.sin(ang) * 9.5))
        it = add("v_barn", tx, ty, "v_barn_" + ("stone" if v["style"] in ("stone", "mountain", "ash") else "wood"),
                 role="storage")
        if it:
            path_to(tx, ty - 1)
            break
    # tarla
    nf = st.get("fields", 1)
    for f in range(nf):
        for _ in range(10):
            ang = rng.uniform(0, math.tau)
            fx, fy = cx + int(round(math.cos(ang) * 11)), cy + int(round(math.sin(ang) * 10))
            cells = [(fx + dx, fy + dy) for dy in range(3) for dx in range(4)]
            if all((c not in used and c not in paths and _land_ok(world, c[0], c[1], wet)) for c in cells):
                crop = "v_crop_glow" if v["style"] == "glow" else ("v_crop_ash" if v["style"] == "ash" else "v_crop")
                for c in cells:
                    add("v_crop", c[0], c[1], crop, mn=1 if c[1] - fy < 2 else 2, role="field", margin=0)
                break
    # savunma: gözetleme kuleleri ve çit
    ta = rng.uniform(0, math.tau)
    for j, mn in ((0, 1), (1, 3)):
        ang = ta + j * math.pi
        for k in range(6):
            a2 = ang + k * 0.25
            tx, ty = cx + int(round(math.cos(a2) * 11.5)), cy + int(round(math.sin(a2) * 10.5))
            it = add("v_tower", tx, ty, "v_tower_" + ("stone" if v["style"] in ("stone", "mountain", "oasis", "ash")
                                                      else "wood"), mn=mn, role="tower")
            if it:
                break
    fence_spr = "v_fence_" + ("stone" if v["style"] in ("stone", "mountain", "ash") else "wood")
    for k in range(48):
        ang = k * math.tau / 48.0
        tx, ty = cx + int(round(math.cos(ang) * 14.5)), cy + int(round(math.sin(ang) * 13))
        seg = int((ang - ta) % math.tau / (math.tau / 8))
        mn = 2 if seg in (0, 1, 4, 5) else 4
        if any(abs(tx - px) + abs(ty - py) <= 1 for px, py in paths):
            continue
        if k % 6 == 3:
            continue                           # geçit
        add("v_fence", tx, ty, fence_spr, mn=mn, role="fence", margin=0)
    # süsler: sancak (2), fenerler (4)
    add("v_banner", cx, cy + 3, "v_banner_" + v["style"] if v["style"] in ("ash", "glow") else "v_banner",
        mn=2, role="deco", margin=0)
    for dx, dy in ((-4, -2), (4, -2), (-4, 3), (4, 3)):
        add("v_lamp", cx + dx, cy + dy, "lamp", mn=4, role="lamp", margin=0)
    # yollar yapı ayak izine girmesin
    paths -= used
    out = {"v": v, "items": items, "paths": paths, "homes": homes,
           "work": {it["role"][5:]: (it["tx"], it["ty"] - 1) for it in items if it["role"] and
                    it["role"].startswith("work:")},
           "plaza": (cx, cy - 2), "bbox": (cx - V_RADIUS - 3, cy - V_RADIUS - 3, cx + V_RADIUS + 3, cy + V_RADIUS + 3)}
    tiles = {}
    for it in items:
        for c in it["foot"]:
            tiles[c] = it
    out["tiles"] = tiles
    cache[v["vid"]] = out
    return out


def chunk_villages(world, cx, cy):
    """Bu chunk'ı kesen köy planları."""
    x0, y0 = cx * CHUNK, cy * CHUNK
    out = []
    for v in villages_near_tile(world, x0 + 8, y0 + 8, 1):
        lay = layout(world, v)
        bx0, by0, bx1, by1 = lay["bbox"]
        if bx1 >= x0 and bx0 < x0 + CHUNK and by1 >= y0 and by0 < y0 + CHUNK:
            out.append(lay)
    return out


def village_tile_info(lays, tx, ty, level_of):
    """(yol mu, temizlenmiş alan mı, yapı) — chunk üretiminde kullanılır."""
    for lay in lays:
        bx0, by0, bx1, by1 = lay["bbox"]
        if not (bx0 <= tx <= bx1 and by0 <= ty <= by1):
            continue
        v = lay["v"]
        it = lay["tiles"].get((tx, ty))
        if it is not None and it["min"] <= level_of(v["vid"]):
            return False, True, it
        if (tx, ty) in lay["paths"]:
            return True, True, None
        dx, dy = tx - v["cx"], ty - v["cy"]
        if dx * dx / 1.2 + dy * dy <= 9.5 ** 2:
            return False, True, None              # köy içi: ağaç/kaya yok
        return False, False, None
    return False, False, None


def make_objects(world, lay, it, level):
    """Bir yapının dünya nesneleri: çapa (görünen) + ayak izindeki görünmez engeller."""
    objs = []
    v = lay["v"]
    anchor = it["foot"][0] if it["kind"] not in ("v_house", "v_barn", "v_tower", "v_well", "v_oasis_well",
                                                  "v_stall") else (it["tx"], it["ty"])
    for c in it["foot"]:
        main = c == anchor
        objs.append({"id": "v:%d:%d" % c, "kind": it["kind"] if main else "v_block", "tx": c[0], "ty": c[1],
                     "hp": 999, "state": "", "data": {"vid": v["vid"], "spr": it["spr"], "role": it["role"],
                                                      "of": list(anchor), "lvl": level}})
    return objs


def village_contains(lay, tx, ty, r=None):
    v = lay["v"]
    r = r or V_RADIUS
    return (tx - v["cx"]) ** 2 + (ty - v["cy"]) ** 2 <= r * r
