"""v1.0.0.3.7 (kullanıcı istekleri, 2026-12-22): renkli sıvı ve gazlarla yapılabilenler.

- Kova: renkli sıvıyı (ve suyu) kovayla toplarsın; kovadaki sıvıyı istediğin yere döküp gölet kurarsın.
  Renkli göletten alınan karo boşalır (çamur); su tükenmez.
- Sıvı karışımı: iki farklı renk yan yana gelince ikisinin karışımı yeni bir sıvı olur (6 karışım). Karışım iki
  rengin etkisini birlikte verir.
- İksir: kovadaki sıvı + o rengin gölet bitkisi + 3 kase = 3 iksir (Simya Masası). İçince sıvının etkisi 3 dakika
  sürer. Kova geri gelir.
- Gölet bitkileri: renkli göletlerin kenarında o renge özgü bitki biter (iksir malzemesi).
- Boya: kovadaki sıvıdan 4 boya (Dokuma Tezgâhı). Boyayla öndeki yapıyı boyarsın; önünde yapı yoksa boyama penceresi
  açılır, çantandaki eşyayı ya da giydiğin kıyafeti o renge boyarsın. Kullanıcı yalnız boyamayı istedi: asa şarjı,
  yakıt, büyüme hızlandırma ve gizlenme sürme YOK.
- Gaz maskesi: zararlı gazlardan korur; filtresi gazın içinde kaldıkça dolar, Gaz Filtresi ile yenilenir.
- Gaz bombası: Boş Gaz Şişesi gaz bulutunun içinde kullanılınca o gazla dolar; dolu şişe fırlatılır, düştüğü yerde
  kısa süren bir bulut olur (mor gaz düşmanların özel saldırısını keser, kırmızı kanatır, sarı yavaşlatır, siyah
  seni gözden kaybettirir, mavi ve pembe susatır / acıktırır).
- Rüzgâr: yüzeydeki gaz bulutları rüzgârla yavaşça sürüklenir; mağara ve bataklıktakiler sabit kalır.
- Gaz sızıntısı: kazmayla kazarken nadiren bir gaz cebi patlar, çevre birden gazla dolar.
- Lav suya değince taşa dönüşür ve buhar çıkar; buhar kısa süre görüşü kapatır.
Saf Python: Kivy gerektirmez."""

import math

from ..config import TILE
from ..items import ITEMS
from ..equipment import _reg_item, _reg_recipe, POTIONS, ACC_SLOTS
from .. import biomes as B
from .. import liquids as L
from .. import v1036_fluids as F

BASE = ("mana", "energy", "satiety", "shadow", "vital")          # vital: 1.0.0.4 Kırmızı Sıvı
COLOR_NAME = {"mana": "Mor", "energy": "Sarı", "satiety": "Pembe", "shadow": "Siyah", "vital": "Kırmızı",
              "water": "Su"}
MIXES = {"mix_me": ("mana", "energy"), "mix_ms": ("mana", "satiety"), "mix_mh": ("mana", "shadow"),
         "mix_es": ("energy", "satiety"), "mix_eh": ("energy", "shadow"), "mix_sh": ("satiety", "shadow"),
         "mix_mr": ("mana", "vital"), "mix_er": ("energy", "vital"), "mix_sr": ("satiety", "vital"),
         "mix_hr": ("shadow", "vital")}                            # son dördü 1.0.0.4
# karışımların kendi canlı renkleri (açık -> koyu); iki rengin ortası gri-kahve kalırdı
MIX_TONES = {"mix_me": ((255, 206, 128), (244, 146, 60), (204, 92, 36), (122, 48, 18)),
             "mix_ms": ((244, 176, 250), (218, 104, 224), (170, 52, 182), (98, 20, 110)),
             "mix_mh": ((156, 136, 206), (98, 72, 164), (60, 40, 112), (26, 16, 56)),
             "mix_es": ((255, 214, 176), (252, 164, 122), (226, 112, 90), (150, 60, 50)),
             "mix_eh": ((214, 204, 112), (164, 152, 52), (112, 102, 30), (56, 50, 16)),
             "mix_sh": ((214, 154, 184), (164, 92, 132), (112, 52, 88), (56, 20, 42)),
             # 1.0.0.4 kırmızılı karışımlar (onaylı örnek: sivi-gaz-ornek/): erik, mercan, kiraz, lal
             "mix_mr": ((236, 128, 178), (198, 48, 118), (142, 20, 88), (80, 8, 54)),
             "mix_er": ((255, 188, 156), (255, 112, 100), (224, 54, 74), (142, 18, 48)),
             "mix_sr": ((255, 196, 210), (250, 120, 156), (214, 58, 106), (138, 22, 70)),
             "mix_hr": ((200, 112, 126), (146, 48, 70), (92, 22, 40), (42, 8, 20))}
POOL_TILE = {"mana": B.MANA_POOL, "energy": B.ENERGY_POOL, "satiety": B.SATIETY_POOL, "shadow": B.SHADOW_POOL,
             "vital": B.VITAL_POOL}
MIX_TILE = {}                       # register() doldurur: karışım grubu -> karo
FIRST_MIX_TILE = 41
NEW_MIX_TILE = 60                   # 1.0.0.4: 47-58 başka zeminlerde kullanılıyor
GROUPS = BASE + tuple(MIXES)
PLANT = {"mana": "violet_lily", "energy": "gold_reed", "satiety": "rose_lotus", "shadow": "dusk_moss", "vital": "ruby_bell"}
PLANT_INFO = {   # eşya, ad, doğal nesne, sprite kaynağı, renk
    "mana": ("violet_lily", "Mor Nilüfer", "pond_violet_lily", "lily", (170, 100, 240)),
    "energy": ("gold_reed", "Altın Saz", "pond_gold_reed", "reeds", (240, 200, 50)),
    "satiety": ("rose_lotus", "Pembe Lotus", "pond_rose_lotus", "flower_red", (245, 130, 190)),
    "shadow": ("dusk_moss", "Kara Yosun", "pond_dusk_moss", "moss_patch", (60, 56, 80)),
    "vital": ("ruby_bell", "Yakut Çanı", "pond_ruby_bell", "flower_red", (220, 50, 80)),
}
POTION_TIME = 180.0                 # "birkaç dakika": 3 dk
MASK_FILTER = 240.0                 # filtre: gazın içinde 4 dk
THROWN_GAS_TIME = 12.0
LEAK_CHANCE = 0.015                 # kazmayla her vuruşta
STEAM_TIME = 6.0
FIXED_GAS_BIOMES = {"swamp", "deep_mire"}
HARMFUL = {"mana_gas", "thirst_gas", "bleed_gas", "fatigue_gas", "appetite_gas", "shadow_gas"}
_DONE = []


def parts(grp):
    return MIXES.get(grp, (grp,))


def group_name(grp):
    if grp in MIXES:
        a, b = MIXES[grp]
        return "%s-%s" % (COLOR_NAME[a], COLOR_NAME[b])
    return COLOR_NAME.get(grp, grp)


def mix_of(a, b):
    """İki grubun karışımı (aynıysa None). Karışım ile renk karışırsa karışım kalır."""
    pa = set(parts(a))
    pb = set(parts(b))
    if not pa <= set(BASE) or not pb <= set(BASE):
        return None
    u = pa | pb
    if u == pa or len(u) != 2:
        return None
    for k, v in MIXES.items():
        if set(v) == u:
            return k
    return None


def tile_of(grp):
    if grp == "water":
        return B.WATER
    return POOL_TILE.get(grp) or MIX_TILE.get(grp)


def _avg(a, b):
    return tuple(int((x + y) / 2) for x, y in zip(a, b))


def register():
    if _DONE:
        return
    _DONE.append(True)
    # --- karışım sıvıları: yeni karolar
    for i, (grp, (a, b)) in enumerate(MIXES.items()):
        t = FIRST_MIX_TILE + i if i < 6 else NEW_MIX_TILE + i - 6
        MIX_TILE[grp] = t
        B.TILE_INFO[t] = ("%s Sıvı" % group_name(grp), True, False, 1.0)
        L.GROUP[t] = grp
        la, lb = L.LIQUIDS[a], L.LIQUIDS[b]
        L.LIQUIDS[grp] = {"name": "%s Sıvı" % group_name(grp),
                          "speed": {d: min(la["speed"][d], lb["speed"][d]) for d in (1, 2, 3)}, "swim_from": 3,
                          "stamina": {d: max(la["stamina"][d], lb["stamina"][d]) for d in (1, 2, 3)},
                          "color": tuple(v / 255.0 for v in MIX_TONES[grp][1]),
                          "clarity": min(la["clarity"], lb["clarity"]),
                          "submerge": {1: 0.22, 2: 0.42, 3: 0.58}, "parts": (a, b)}
    L.LIQUID_TILES = frozenset(L.GROUP)
    from .. import world as W
    W._LIQ.update(MIX_TILE.values())
    B.BLOCKING.update(MIX_TILE.values())                # sıvı: içine girilir (yüzme), engel sayılır
    W.BLOCKING_TILES.update(MIX_TILE.values())
    # --- gazlar: buhar (görüşü kapatır, zararsız)
    F.GASES.setdefault("steam", {"name": "Buhar", "color": (0.96, 0.97, 1.0), "text": "buhar görüşünü kapatıyor"})
    # --- eşyalar
    _reg_item("bucket", {"name": "Boş Kova", "cat": "tool", "stack": 4, "use": "bucket", "value": 12,
                         "desc": "Renkli sıvıları ve suyu toplar. Önünde sıvı yoksa altındaki sıvıyı alır."})
    _reg_recipe("lq_bucket", "bucket", {"iron_ingot": 3}, "anvil", 4.0)
    for grp in ("water",) + GROUPS:
        nm = "Su Dolu Kova" if grp == "water" else "%s Sıvı Dolu Kova" % group_name(grp)
        what = "Suyu" if grp == "water" else "Sıvıyı"
        _reg_item("bucket_" + grp, {"name": nm, "cat": "tool", "stack": 1, "use": "bucket_full", "liquid": grp,
                                    "value": 20, "desc": "%s önündeki boş yere dökersin; gölet kurulur. Başka renk "
                                                         "bir sıvının yanına dökülürse karışır." % what})
    for grp in GROUPS:
        ps = parts(grp)
        eff = ", ".join({"mana": "manayı doldurur ve geçici ekstra mana verir", "energy": "enerjiyi artırır",
                         "satiety": "acıkmayı önler", "shadow": "canlılar seni görmez",
                         "vital": "canını yavaşça doldurur ve kanamayı durdurur"}[p] for p in ps)
        pid = "potion_" + grp
        POTIONS[pid] = {"name": "%s İksir" % group_name(grp), "buff": ("lq_" + grp, 1.0, POTION_TIME),
                        "needs": {}, "desc": "3 dakika boyunca %s." % eff}
        _reg_item(pid, {"name": POTIONS[pid]["name"], "cat": "potion", "stack": 5, "potion": True,
                        "returns": "wooden_bowl", "sub": "potion", "value": 35, "liquid": grp,
                        "desc": POTIONS[pid]["desc"]})
        needs = {"bucket_" + grp: 1, "wooden_bowl": 3}
        for p in ps:
            needs[PLANT[p]] = needs.get(PLANT[p], 0) + 1
        _reg_recipe("lq_potion_" + grp, pid, needs, "alchemy", 6.0, n=3)
        POTIONS[pid].update({"needs": dict(needs), "rid": "lq_potion_" + grp})
        from ..recipes import RECIPE_BY_ID
        RECIPE_BY_ID["lq_potion_" + grp]["back"] = {"bucket": 1}
        did = "dye_" + grp
        _reg_item(did, {"name": "%s Boya" % group_name(grp), "cat": "tool", "stack": 20, "use": "dye", "dye": grp,
                        "value": 6, "desc": "Öndeki yapıyı boyar. Önünde yapı yoksa boyama penceresi açılır: "
                                            "çantandaki eşyayı ya da giydiğin kıyafeti bu renge boyarsın."})
        _reg_recipe("lq_dye_" + grp, did, {"bucket_" + grp: 1}, "loom", 4.0, n=4)
        RECIPE_BY_ID["lq_dye_" + grp]["back"] = {"bucket": 1}
    # --- gölet bitkileri
    from ..nature import NATURE
    for grp, (iid, nm, kind, _src, _col) in PLANT_INFO.items():
        _reg_item(iid, {"name": nm, "cat": "resource", "stack": 30, "material": True, "value": 8,
                        "desc": "%s göletlerin kenarında biter. %s İksir'in malzemesi." % (
                            COLOR_NAME[grp], COLOR_NAME[grp])})
        NATURE.setdefault(kind, {"name": nm, "type": "pick", "hp": 1, "regrow": 480.0, "drops": {iid: 1}})
        W.OBJ_SPECS.setdefault(kind, {"hp": 1, "block": False})
        W.REGROW.setdefault(kind, 480.0)
    # --- gaz maskesi, filtre, gaz şişeleri
    ACC_SLOTS.setdefault("mask", ("accessory",))
    _reg_item("gas_mask", {"name": "Gaz Maskesi", "cat": "accessory", "sub": "mask", "slot": "mask", "stack": 1,
                           "durability": int(MASK_FILTER), "props": {}, "value": 60, "rarity": 1,
                           "desc": "Aksesuar yuvasına takılır. Zararlı gazlardan korur; filtresi gazın içinde "
                                   "kaldıkça dolar (dayanıklılık). Gaz Filtresi ile yenilenir."})
    _reg_recipe("lq_gas_mask", "gas_mask", {"leather": 2, "glass": 2, "cloth": 2, "coal": 2}, "leather_bench", 6.0)
    _reg_item("gas_filter", {"name": "Gaz Filtresi", "cat": "tool", "stack": 10, "use": "gas_filter", "value": 10,
                             "desc": "Takılı Gaz Maskesinin dolmuş filtresini yeniler."})
    _reg_recipe("lq_gas_filter", "gas_filter", {"coal": 2, "cloth": 1, "moss": 1}, "workbench", 3.0, n=2)
    _reg_item("gas_flask", {"name": "Boş Gaz Şişesi", "cat": "tool", "stack": 10, "use": "gas_flask", "value": 6,
                            "desc": "Bir gaz bulutunun içinde kullanınca o gazla dolar; dolu şişe fırlatılabilir "
                                    "gaz bombası olur."})
    _reg_recipe("lq_gas_flask", "gas_flask", {"glass": 2, "rope": 1}, "workbench", 3.0, n=2)
    for kind, g_ in F.GASES.items():
        if kind not in HARMFUL:
            continue
        _reg_item("gas_bomb_" + kind, {"name": "%s Bombası" % g_["name"], "cat": "tool", "stack": 10,
                                       "use": "gas_bomb", "gas": kind, "value": 18,
                                       "desc": "Fırlat: düştüğü yerde %d sn süren %s bulutu olur. %s" % (
                                           int(THROWN_GAS_TIME), g_["name"].lower(), BOMB_TEXT.get(kind, ""))})


BOMB_TEXT = {"mana_gas": "Düşmanların özel saldırılarını (atılma, ağır vuruş) keser.",
             "bleed_gas": "Düşmanları kanatır.", "fatigue_gas": "Düşmanları yavaşlatır.",
             "shadow_gas": "Düşmanlar seni gözden kaybeder.", "thirst_gas": "Düşmanları susatır.",
             "appetite_gas": "Düşmanları acıktırır."}


# ------------------------------------------------------------------ rüzgâr ve hareketli gaz
def wind_vec(t):
    """Yavaşça yön değiştiren rüzgâr (birim vektör × güç 0.4..1)."""
    a = t * 0.004 + math.sin(t * 0.0013) * 1.7
    s = 0.7 + 0.3 * math.sin(t * 0.021)
    return math.cos(a) * s, math.sin(a) * s


def _drifts(world, z):
    if getattr(world, "depth", 0):
        return False                                   # mağara gazları sabit
    try:
        return world.biome_at(int(z[0] // TILE), int(z[1] // TILE)) not in FIXED_GAS_BIOMES
    except Exception:
        return True


def _install_gas():
    orig = F.gas_zones
    if getattr(orig, "_v1037", False):
        return
    AMP = 3.0 * TILE

    def gas_zones(world, x0, y0, x1, y1):
        t = world.__dict__.get("_t37", 0.0)
        out = []
        wx, wy = wind_vec(t)
        for z in orig(world, x0 - AMP, y0 - AMP, x1 + AMP, y1 + AMP):
            if _drifts(world, z):
                ph = ((int(z[0]) * 7 + int(z[1]) * 13) & 255) * 0.05
                k = AMP * math.sin(t * 0.05 + ph)
                z = (z[0] + wx * k, z[1] + wy * k, z[2], z[3])
            if x0 - z[2] < z[0] < x1 + z[2] and y0 - z[2] < z[1] < y1 + z[2]:
                out.append(z)
        for d in world.__dict__.get("_dyn_gas", ()):
            if x0 - d[2] < d[0] < x1 + d[2] and y0 - d[2] < d[1] < y1 + d[2]:
                out.append((d[0], d[1], d[2] * min(1.0, 0.35 + d[4] / 2.0), d[3]))
        return out
    gas_zones._v1037 = True
    F.gas_zones = gas_zones

    def gas_at(world, x, y):
        if world.__dict__.get("_mask_on"):
            return None                                # gaz maskesi: zararlı gaz etki etmez
        for zx, zy, r, kind in gas_zones(world, x - 1, y - 1, x + 1, y + 1):
            if kind != "steam" and math.hypot(x - zx, y - zy) < r * 0.8:
                return kind
        return None
    F.gas_at = gas_at


def raw_gas_at(world, x, y, steam=False):
    for zx, zy, r, kind in F.gas_zones(world, x - 1, y - 1, x + 1, y + 1):
        if (kind == "steam") == steam and math.hypot(x - zx, y - zy) < r * 0.8:
            return kind
    return None


def add_gas(world, x, y, r, kind, ttl):
    world.__dict__.setdefault("_dyn_gas", []).append([x, y, r, kind, ttl])


# ------------------------------------------------------------------ oyun
class LiquidMixin:
    # ---------------------------------------------- kullanım
    def _lq_front(self):
        fx, fy = self.front_point(20)
        return int(fx // TILE), int(fy // TILE)

    def _lq_group_at(self, tx, ty):
        g_ = L.GROUP.get(self.world.tile_at(tx, ty))
        if g_ in ("water",) + GROUPS:
            return g_
        return None

    def _lq_swap(self, slot_idx, new_id):
        s = self.inventory.slots[slot_idx]
        if s and s[1] > 1:
            s[1] -= 1
            if self.inventory.add(new_id, 1):
                p = self.player
                self.world.spawn_drop([new_id, 1], p.x, p.y, delay=2.0)
        else:
            self.inventory.slots[slot_idx] = [new_id, 1]
        self.inventory._changed()

    def bucket_fill(self, slot_idx):
        p = self.player
        spots = [self._lq_front(), (int(p.x // TILE), int(p.y // TILE))]
        for tx, ty in spots:
            grp = self._lq_group_at(tx, ty)
            if grp is None:
                continue
            if grp != "water":                       # renkli gölet tükenir: karo çamura döner
                self.world.set_tile(tx, ty, B.CAVE_FLOOR if getattr(self.world, "depth", 0) else B.MUD)
            self._lq_swap(slot_idx, "bucket_" + grp)
            self.sound("drink")
            self.floater(p.x, p.y + 24, "%s kovaya alındı" % ("Su" if grp == "water" else
                                                             "%s sıvı" % group_name(grp)))
            return True
        self.msg("Kovayı doldurmak için bir sıvıya yaklaş ya da içine gir.", 2)
        return False

    def bucket_pour(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        grp = ITEMS[s[0]].get("liquid")
        tx, ty = self._lq_front()
        w = self.world
        here = w.tile_at(tx, ty)
        info = B.TILE_INFO.get(here)
        lav = here == B.LAVA
        if grp == "water" and lav:                    # suyu lava dökmek: taş + buhar
            self._lava_meets_water(tx, ty)
            self.inventory.slots[slot_idx] = ["bucket", 1]
            self.inventory._changed()
            return True
        if w.obj_at(tx, ty) is not None or info is None or info[1] or here in L.LIQUID_TILES or \
                here in B.CAVE_WALLS:
            self.msg("Dökmek için önünde boş bir zemin olmalı.", 2)
            return False
        w.set_tile(tx, ty, tile_of(grp))
        self.inventory.slots[slot_idx] = ["bucket", 1]
        self.inventory._changed()
        self.sound("splash") if hasattr(self, "sound") else None
        mixed = self._lq_mix_around(tx, ty)
        if grp == "water":
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if w.tile_at(tx + dx, ty + dy) == B.LAVA:
                    self._lava_meets_water(tx + dx, ty + dy)
        p = self.player
        self.floater(p.x, p.y + 24, "%s döküldü" % ("Su" if grp == "water" else "%s sıvı" % group_name(grp))
                     if not mixed else "Sıvılar karıştı: %s sıvı" % group_name(mixed))
        return True

    def _lq_mix_around(self, tx, ty):
        """Yan yana iki farklı renk: dökülen karo ve değdiği öteki renk karışıma döner."""
        w = self.world
        a = L.GROUP.get(w.tile_at(tx, ty))
        if a not in GROUPS:
            return None
        made = None
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            b = L.GROUP.get(w.tile_at(tx + dx, ty + dy))
            if b in GROUPS and b != a:
                m = mix_of(a, b)
                if m is not None:
                    made = m
                    w.set_tile(tx + dx, ty + dy, MIX_TILE[m])
        if made is not None:
            w.set_tile(tx, ty, MIX_TILE[made])
        return made

    def use_dye(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        grp = ITEMS[s[0]]["dye"]
        obj = self.find_target_object()
        from ..world import STRUCTURES
        from ..nature import NATURE
        if obj is not None and obj["kind"] not in NATURE and (obj["kind"] in STRUCTURES or
                                                                 ITEMS.get(obj["kind"], {}).get("cat") == "placeable"
                                                                 or obj["kind"].startswith(("wood_", "stone_"))):
            d = obj.setdefault("data", {})
            d["dye"] = grp
            self.world.mark_changed(obj)
            self.inventory.remove_from_slot(slot_idx, 1)
            self.inventory._changed()
            self.floater((obj["tx"] + 0.5) * TILE, obj["ty"] * TILE + 30, "%s boyandı" % group_name(grp))
            return True
        self.__dict__["_dye_panel"] = slot_idx              # arayüz: boyama penceresi açılsın
        return True

    def dye_item(self, dye_slot, where):
        """where: ('inv', i) ya da ('eq', yuva). Eşya o renge boyanır, 1 boya harcanır."""
        s = self.inventory.slots[dye_slot]
        if not s or not ITEMS[s[0]].get("dye"):
            return False
        grp = ITEMS[s[0]]["dye"]
        kind, key = where
        it = self.inventory.slots[key] if kind == "inv" else self.equipment.get(key)
        if not it or (kind == "inv" and key == dye_slot):
            return False
        if ITEMS[it[0]].get("stack", 1) > 1:
            self.msg("Yalnız tek başına duran eşyalar (alet, silah, kıyafet, takı) boyanır.", 2.4)
            return False
        while len(it) < 3:
            it.append(ITEMS[it[0]].get("durability") or 0)
        if len(it) < 4 or not isinstance(it[3], dict):
            it[3:] = [{}]
        it[3]["dye"] = grp
        self.inventory.remove_from_slot(dye_slot, 1)
        self.inventory._changed()
        self.msg("%s %s renge boyandı." % (ITEMS[it[0]]["name"], group_name(grp).lower()), 2)
        return True

    def use_gas_filter(self, slot_idx):
        m = self.equipment.get("accessory")
        if not m or m[0] != "gas_mask":
            self.msg("Önce Gaz Maskesini Aksesuar yuvasına tak.", 2)
            return False
        while len(m) < 3:
            m.append(0)
        m[2] = int(MASK_FILTER)
        self.inventory.remove_from_slot(slot_idx, 1)
        self.inventory._changed()
        self.msg("Gaz Maskesinin filtresi yenilendi.", 2)
        return True

    def use_gas_flask(self, slot_idx):
        p = self.player
        w = self.world
        w.__dict__["_mask_on"] = False
        kind = raw_gas_at(w, p.x, p.y)
        if kind is None:
            fx, fy = self.front_point(40)
            kind = raw_gas_at(w, fx, fy)
        if kind not in HARMFUL:
            self.msg("Şişeyi doldurmak için bir gaz bulutunun içine gir.", 2)
            return False
        self._lq_swap(slot_idx, "gas_bomb_" + kind)
        self.floater(p.x, p.y + 24, "%s şişeye dolduruldu" % F.GASES[kind]["name"])
        return True

    def throw_gas_bomb(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        kind = ITEMS[s[0]]["gas"]
        p = self.player
        fx, fy = getattr(p, "facing", (1.0, 0.0))
        n = math.hypot(fx, fy) or 1.0
        fx, fy = fx / n, fy / n
        self.__dict__.setdefault("_gas_bombs", []).append(
            [p.x + fx * 14, p.y + fy * 14, fx * 300.0, fy * 300.0, 0.55, kind])
        self.inventory.remove_from_slot(slot_idx, 1)
        self.inventory._changed()
        self.sound("throw") if hasattr(self, "sound") else None
        return True

    # ---------------------------------------------- her kare
    def liquids37_tick(self, dt):
        w = self.world
        w.__dict__["_t37"] = self.play_time
        p = self.player
        # dinamik gaz bulutları (bomba, sızıntı, buhar) söner
        dyn = w.__dict__.get("_dyn_gas")
        if dyn:
            for d in dyn:
                d[4] -= dt
            w.__dict__["_dyn_gas"] = [d for d in dyn if d[4] > 0]
        # fırlatılan şişeler
        bombs = self.__dict__.get("_gas_bombs")
        if bombs:
            keep = []
            for b in bombs:
                b[0] += b[2] * dt
                b[1] += b[3] * dt
                b[4] -= dt
                if b[4] <= 0 or w.collides(b[0], b[1], 4):
                    add_gas(w, b[0], b[1], 2.4 * TILE, b[5], THROWN_GAS_TIME)
                    if hasattr(self, "burst"):
                        col = F.GASES[b[5]]["color"]
                        self.burst(b[0], b[1], col, 6)
                    self.sound("glass") if hasattr(self, "sound") else None
                else:
                    keep.append(b)
            self.__dict__["_gas_bombs"] = keep
        self._lq_enemy_gas(dt)
        self.liquids37_player(dt)

    def liquids37_player(self, dt):
        """Oyuncuya özgü bölüm (çok oyunculuda her oyuncu için ayrı çalışır)."""
        w = self.world
        p = self.player
        # gaz maskesi: zararlı gaz yalnız maske yoksa ya da filtresi dolduysa etki eder
        m = self.equipment.get("accessory")
        on = bool(m and m[0] == "gas_mask" and len(m) > 2 and m[2] > 0)
        w.__dict__["_mask_on"] = False
        real = raw_gas_at(w, p.x, p.y)
        if on and real in HARMFUL:
            m[2] = max(0.0, m[2] - dt)
            if m[2] <= 0:
                self.msg("Gaz Maskesinin filtresi doldu: artık korumuyor. Gaz Filtresi ile yenile.", 3)
        w.__dict__["_mask_on"] = on and real in HARMFUL
        # buhar: görüşü kapatır
        if raw_gas_at(w, p.x, p.y, steam=True):
            if getattr(self, "steam_blind", 0.0) <= 0:
                self.msg("Buhar: görüşün kapandı.", 2)
            self.steam_blind = 0.4
        else:
            self.steam_blind = max(0.0, getattr(self, "steam_blind", 0.0) - dt)
        # karışım göletleri ve iksirler: parçaların etkisi
        li = self.liquid_here()
        grp = li[0] if li else None
        active = set(parts(grp)) if grp in MIXES else set()
        for k, v in list(self.buffs.items()):
            if k.startswith("lq_") and v[1] > 0:
                active |= set(parts(k[3:]))
        self._lq_apply(active, dt)
        # lav ve su: yakın çevrede karşılaşan lav taşa döner
        self.__dict__["_lq_scan"] = self.__dict__.get("_lq_scan", 0.0) - dt
        if self.__dict__["_lq_scan"] <= 0:
            self.__dict__["_lq_scan"] = 0.5
            self._lava_scan()
        # gölet bitkileri
        self.__dict__["_lq_plant"] = self.__dict__.get("_lq_plant", 0.0) - dt
        if self.__dict__["_lq_plant"] <= 0:
            self.__dict__["_lq_plant"] = 6.0
            self._pond_plants()

    def _lq_apply(self, active, dt):
        p = self.player
        h = self.health
        st = self.__dict__.setdefault("_lq37", {"mana_base": None})
        if "mana" in active:
            if st["mana_base"] is None:
                st["mana_base"] = p.max_mana
                p.max_mana = p.max_mana + F.MANA_BONUS
            p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + 8.0 * dt)
        elif st["mana_base"] is not None:
            if abs(p.max_mana - (st["mana_base"] + F.MANA_BONUS)) < 0.01:
                p.max_mana = st["mana_base"]
            p.mana = min(p.mana, p.max_mana)
            st["mana_base"] = None
        if "energy" in active:
            h.stamina = min(100.0, h.stamina + 10.0 * dt)
        if "satiety" in active:
            p.hunger = min(100.0, p.hunger + 0.6 * dt)
        if "vital" in active:
            self.vital_heal(1.2, dt)
        if "shadow" in active:
            self.hidden_t = max(getattr(self, "hidden_t", 0.0), 0.3)

    def _lq_enemy_gas(self, dt):
        dyn = self.world.__dict__.get("_dyn_gas")
        if not dyn:
            return
        for a in self.animals.animals:
            if a.pet or not a.alive:
                continue
            for zx, zy, r, kind, ttl in dyn:
                if math.hypot(a.x - zx, a.y - zy) > r:
                    continue
                if kind == "mana_gas":
                    a.attack_cd = max(a.attack_cd, 1.0)
                    a.windup = 0.0
                    a.charge = 0.0
                    a.charge_cd = max(a.charge_cd, 3.0)
                elif kind == "bleed_gas":
                    a.hp -= 2.5 * dt
                    if a.hp <= 0 and hasattr(self, "_attack"):
                        a.hp = 0.01
                        self._attack(a, 1.0)
                elif kind == "fatigue_gas":
                    a.vx *= 0.5
                    a.vy *= 0.5
                    a.energy = max(0.0, a.energy - 8.0 * dt)
                elif kind == "shadow_gas":
                    a.angry = 0.0
                    if a.state in ("chase", "attack", "hunt"):
                        a.state = "idle"
                elif kind == "thirst_gas":
                    a.thirst = max(0.0, a.thirst - 6.0 * dt)
                elif kind == "appetite_gas":
                    a.hunger = max(0.0, a.hunger - 6.0 * dt)
                break

    # ---------------------------------------------- lav + su
    def _lava_meets_water(self, tx, ty):
        w = self.world
        w.set_tile(tx, ty, B.BASALT)
        add_gas(w, (tx + 0.5) * TILE, (ty + 0.5) * TILE, 2.0 * TILE, "steam", STEAM_TIME)
        if hasattr(self, "burst"):
            self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.9, 0.9, 0.95), 6)
        self.sound("sfx_cook_sizzle") if hasattr(self, "sound") else None

    def _lava_scan(self, rad=9):
        w = self.world
        p = self.player
        cx, cy = int(p.x // TILE), int(p.y // TILE)
        n = 0
        for ty in range(cy - rad, cy + rad + 1):
            for tx in range(cx - rad, cx + rad + 1):
                if w.tile_at(tx, ty) != B.LAVA:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    if w.tile_at(tx + dx, ty + dy) in (B.WATER, B.DEEP):
                        self._lava_meets_water(tx, ty)
                        n += 1
                        break
                if n >= 4:                       # bir seferde en çok 4 karo: yavaş yavaş soğur
                    return

    # ---------------------------------------------- gölet bitkileri
    def _pond_plants(self, rad=14):
        w = self.world
        p = self.player
        cx, cy = int(p.x // TILE), int(p.y // TILE)
        done = w.__dict__.setdefault("_pondplant", set())
        from ..config import TILE as _T  # noqa: F401
        for ty in range(cy - rad, cy + rad + 1):
            for tx in range(cx - rad, cx + rad + 1):
                grp = L.GROUP.get(w.tile_at(tx, ty))
                if grp not in GROUPS:
                    continue
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1), (1, 1), (-1, -1), (1, -1), (-1, 1)):
                    sx, sy = tx + dx, ty + dy
                    if (sx, sy) in done:
                        continue
                    done.add((sx, sy))
                    t = w.tile_at(sx, sy)
                    info = B.TILE_INFO.get(t)
                    if info is None or info[1] or t in L.LIQUID_TILES or w.obj_at(sx, sy) is not None:
                        continue
                    h = ((sx * 73856093) ^ (sy * 19349663) ^ int(getattr(w, "seed", 0))) & 1023
                    if h > 200:                          # kenarın yaklaşık beşte biri
                        continue
                    part = parts(grp)[h % len(parts(grp))]
                    try:
                        w.place(PLANT_INFO[part][2], sx, sy)
                    except Exception:
                        pass


def install(Game):
    register()
    _install_gas()
    for k, v in LiquidMixin.__dict__.items():
        if callable(v) and not k.startswith("__"):
            setattr(Game, k, v)
    _use = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        info = ITEMS.get(it) if it else None
        u = (info or {}).get("use")
        idx = self.hotbar_index
        if u == "bucket":
            return self.bucket_fill(idx)
        if u == "bucket_full":
            return self.bucket_pour(idx)
        if u == "dye":
            return self.use_dye(idx)
        if u == "gas_filter":
            return self.use_gas_filter(idx)
        if u == "gas_flask":
            return self.use_gas_flask(idx)
        if u == "gas_bomb":
            return self.throw_gas_bomb(idx)
        return _use(self)
    Game.use_selected = use_selected
    _upd = Game.update

    def update(self, dt, *a, **k):
        r = _upd(self, dt, *a, **k)
        if not self.dead and self.player is not None:
            try:
                self.liquids37_tick(min(dt, 0.1))
            except Exception as e:                     # bir yan sistem oyunu durdurmasın
                if not self.__dict__.get("_lq_err"):
                    self.__dict__["_lq_err"] = True
                    print("liquids37:", e)
        return r
    Game.update = update
    if hasattr(Game, "station_craft"):
        _sc = Game.station_craft

        def station_craft(self, obj, rid, count=1):
            ok = _sc(self, obj, rid, count)
            r = self.recipe_by_id.get(rid) or {}
            if ok and r.get("back") and not self.rules.get("creative"):
                for i, n in r["back"].items():
                    left = self.inventory.add(i, n * max(1, int(count)))
                    if left:
                        self.world.spawn_drop([i, left], self.player.x, self.player.y, delay=2.0)
            return ok
        Game.station_craft = station_craft
    _hit = Game._hit_resource

    def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
        ok = _hit(self, obj, needed, allow_hand, wrong_msg)
        if ok and needed == "pickaxe" and self.rng.random() < LEAK_CHANCE:
            self._gas_leak((obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE)
        return ok
    Game._hit_resource = _hit_resource
    if hasattr(Game, "dig_wall"):
        _dig = Game.dig_wall

        def dig_wall(self, tx, ty):
            r = _dig(self, tx, ty)
            if r and self.rng.random() < LEAK_CHANCE * 2:
                self._gas_leak((tx + 0.5) * TILE, (ty + 0.5) * TILE)
            return r
        Game.dig_wall = dig_wall
    _dark = Game.darkness

    def darkness(self):
        d = _dark(self)
        return max(d, 0.5) if getattr(self, "steam_blind", 0.0) > 0 else d
    Game.darkness = darkness


def _gas_leak(self, x, y):
    """Kazarken patlayan gaz cebi: çevre birden gazla dolar."""
    depth = getattr(self.world, "depth", 0) or 0
    if depth >= 3:
        kinds = ("shadow_gas", "mana_gas")
    elif depth:
        kinds = ("mana_gas", "fatigue_gas", "bleed_gas")
    else:
        try:
            b = self.world.biome_at(int(x // TILE), int(y // TILE))
        except Exception:
            b = None
        kinds = F.SURFACE_GASES.get(b) or ("fatigue_gas", "thirst_gas")
    kind = kinds[int(self.rng.random() * len(kinds)) % len(kinds)]
    add_gas(self.world, x, y, 3.2 * TILE, kind, 20.0)
    self.msg("Gaz cebi patladı: %s yayılıyor! Uzaklaş ya da Gaz Maskesi tak." % F.GASES[kind]["name"].lower(), 3.5)
    if hasattr(self, "burst"):
        self.burst(x, y, F.GASES[kind]["color"], 10)


LiquidMixin._gas_leak = _gas_leak
