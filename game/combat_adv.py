"""v1.1.0 Aşama C–F: aktif savunma, güçlü/şarjlı saldırı ve silah özel yetenekleri, hedef seçimi, rünler,
kalite yükseltme, savaş iksirleri, düşman büyüleri/kaçınması, boss savunma davranışları, savaş uzmanlaşması.

Aktif savunma (Savun düğmesi):
- Zamanlamalı blok / KUSURSUZ SAVUNMA: blok, darbeden en çok 0.25 sn önce başladıysa (Çöl Kalkanı 0.4 sn,
  Kalkan uzmanlığı her seviye +0.01 sn) hasar tamamen engellenir, dayanıklılık geri kazanılır, yakındaki saldıran
  sendeler (sersemleme) ve 1.2 sn KARŞI SALDIRI penceresi açılır (sonraki vuruş ×1.5 ve kesin kritik).
- Bloklarken Vur/Topla = KALKAN DARBESİ (geri itme, kısa sersemletme; 10 dayanıklılık, 1.2 sn bekleme).
- Bloklarken Kaçın = SIYRILMA (kısa yan adım, az dayanıklılık). Kaçın = YUVARLANMA (dokunulmazlık; eski kaçınma).
Güçlü saldırı (yeni HUD düğmesi "Güçlü"): 20 dayanıklılık, silaha özgü özel yetenek (SPECIALS), 3 sn bekleme.
Hedef seçimi (yeni HUD düğmesi "Hedef"): yakındaki düşmanlar arasında kilit değiştirir; saldırı ve büyüler kilitli
hedefe yönelir.

Denge: dayanıklılık maliyetleri, bekleme süreleri, büyü/rün sınırları; aynı rün iki kez takılamaz, bir eşyada en
çok bir element rünü."""

import math

from .items import ITEMS
from .recipes import RECIPES, RECIPE_BY_ID
from . import equipment as EQ
from .combat_ext import STATUS, DTYPES, ENEMY_PROFILE, apply_status, status_mods

PARRY_WIN = 0.25
COUNTER_WIN = 1.2
BASH_COST, BASH_CD = 10.0, 1.2
POWER_COST, POWER_CD = 20.0, 3.0
SIDESTEP_COST = 8.0

# ================================================================ silah özel yetenekleri (Güçlü düğmesi)
SPECIALS = {
    "cleave": ("Geniş Savuruş", "Öndeki yaydaki bütün düşmanlara ×1.6 hasar."),
    "flurry": ("Seri Saldırı", "4 hızlı vuruş (×0.6), kanama."),
    "sunder": ("Zırh Parçalama", "×1.8 hasar; hedefin zırhı 8 sn yarıya iner."),
    "lunge": ("Hamle", "İleri atılıp ×1.7 hasar; uzun erişim."),
    "daze": ("Sersemletme", "×1.5 hasar, kesin sersemletme."),
    "riposte": ("Karşılık", "Karşı saldırı penceresinde ×2.2, değilse ×1.6 ve kısa geri itme."),
    "backstab": ("Sırttan Bıçak", "Seni fark etmemiş hedefe ×2.5, diğerlerine ×1.5."),
    "charged": ("Şarjlı Atış", "×2 hasar, %30 daha uzun menzil, hedeften geçer."),
    "pierce_shot": ("Delici Atış", "Cıvata 3 hedeften geçer, zırhı yok sayar."),
    "channel": ("Enerji Yelpazesi", "Üç enerji topu yelpaze biçiminde."),
    "biome": ("Element Patlaması", "×1.6 hasar, silahın etkisi kesin uygulanır."),
}

# ================================================================ uzmanlaşma
BRANCHES = {
    "melee": ("Yakın Dövüş", "Her seviye: yakın dövüş hasarı +%2"),
    "heavy": ("Ağır Silahlar", "Her seviye: ağır silah (≥4 kg) hasarı +%3, güçlü saldırı daha az yorar"),
    "light": ("Hafif Silahlar", "Her seviye: hafif silah (≤2 kg) saldırı hızı +%3"),
    "ranged": ("Uzak Dövüş", "Her seviye: yay/arbalet/fırlatma hasarı +%3"),
    "defense": ("Savunma", "Her seviye: fiziksel direnç +%1.5"),
    "shield": ("Kalkan Kullanımı", "Her seviye: blok +%2, kusursuz savunma penceresi +0.01 sn"),
    "elemental": ("Element Büyüleri", "Her seviye: saldırı büyüleri +%3"),
    "support": ("Destek Büyüleri", "Her seviye: iyileştirme ve kalkan büyüleri +%3"),
    "enchanted": ("Büyülü Silah", "Her seviye: element/rünlü silah hasarı +%3, etki ihtimali +%2"),
}
BR_MAX = 10
BR_XP = (0, 10, 25, 45, 70, 100, 140, 190, 250, 320, 400)       # seviye için toplam deneyim

# ================================================================ rünler
# rün: (ad, renk, silah etkisi, zırh etkisi) — etki değerleri seviye I, II, III
RUNES = {
    "power": ("Güç Rünü", (0.9, 0.3, 0.2), {"dmg": (0.08, 0.14, 0.20)}, None),
    "defense": ("Savunma Rünü", (0.55, 0.6, 0.7), None, {"def": (1.5, 3.0, 4.5)}),
    "fire": ("Ateş Rünü", (1.0, 0.45, 0.15), {"el": "fire", "st": (0.15, 0.25, 0.35)}, {"res_fire": (0.06, 0.1, 0.14)}),
    "ice": ("Buz Rünü", (0.6, 0.85, 1.0), {"el": "ice", "st": (0.15, 0.25, 0.35)}, {"res_ice": (0.06, 0.1, 0.14)}),
    "lightning": ("Yıldırım Rünü", (1.0, 0.95, 0.35), {"el": "lightning", "st": (0.15, 0.25, 0.35)},
                  {"res_lightning": (0.06, 0.1, 0.14)}),
    "water": ("Su Rünü", (0.35, 0.6, 1.0), {"el": "water", "st": (0.2, 0.3, 0.4)}, {"res_water": (0.06, 0.1, 0.14)}),
    "nature": ("Doğa Rünü", (0.4, 0.85, 0.35), {"el": "nature", "st": (0.15, 0.25, 0.35)},
               {"res_nature": (0.06, 0.1, 0.14)}),
    "light": ("Işık Rünü", (1.0, 0.97, 0.75), {"el": "light", "st": (0.1, 0.18, 0.25)},
              {"res_light": (0.06, 0.1, 0.14)}),
    "dark": ("Karanlık Rünü", (0.55, 0.3, 0.75), {"el": "dark", "st": (0.12, 0.2, 0.28)},
             {"res_dark": (0.06, 0.1, 0.14)}),
    "crystal": ("Kristal Rünü", (0.75, 0.55, 1.0), {"el": "crystal", "dmg": (0.05, 0.08, 0.12)},
                {"res_crystal": (0.06, 0.1, 0.14)}),
    "mana": ("Mana Rünü", (0.3, 0.5, 1.0), {"spell": (0.05, 0.08, 0.12)}, {"mana": (8, 14, 20)}),
    "durability": ("Dayanıklılık Rünü", (0.7, 0.55, 0.35), {"dur": (0.2, 0.35, 0.5)}, {"dur": (0.2, 0.35, 0.5)}),
}
EL_RUNES = ("fire", "ice", "lightning", "water", "nature", "light", "dark", "crystal")
RUNE_STATUS = {"fire": "burn", "ice": "slow", "lightning": "shock", "water": "wet", "nature": "poison",
               "light": "blind", "dark": "weaken", "crystal": None}
RUNE_NEEDS = {"power": {"ruby": 1}, "defense": {"iron_ingot": 2}, "fire": {"coal": 3}, "ice": {"ice_crystal": 2},
              "lightning": {"copper_ingot": 2}, "water": {"bowl_water": 2}, "nature": {"healing_herb": 2},
              "light": {"gold_ingot": 1}, "dark": {"obsidian": 2}, "crystal": {"refined_crystal": 1},
              "mana": {"amethyst": 1}, "durability": {"steel_ingot": 1}}
ROMAN = ("I", "II", "III")


def rune_id(kind, lvl):
    return "rune_%s" % kind if lvl == 1 else "rune_%s_%d" % (kind, lvl)


def parse_rune(iid):
    if not iid.startswith("rune_"):
        return None, 0
    body = iid[5:]
    if body[-2:] in ("_2", "_3"):
        return body[:-2], int(body[-1])
    return body, 1


def sockets_of(item_id, meta):
    info = ITEMS[item_id]
    if info.get("sockets"):
        return info["sockets"]
    r = meta.get("r", 0)
    return 2 if r >= 3 else (1 if r >= 1 else 0)


def can_socket(item_id, meta, rune_iid):
    """Rün bu eşyaya takılabilir mi? None = evet, değilse neden."""
    info = ITEMS[item_id]
    kind, lvl = parse_rune(rune_iid)
    if kind is None:
        return "Bu bir rün değil."
    cat = "weapon" if info["cat"] == "weapon" else ("armor" if info["cat"] == "armor" else None)
    if cat is None:
        return "Rün yalnız silah ve zırha takılır."
    if (RUNES[kind][2] if cat == "weapon" else RUNES[kind][3]) is None:
        return "%s %s için uygun değil." % (RUNES[kind][0], "silah" if cat == "weapon" else "zırh")
    sk = meta.get("sk", [])
    if len(sk) >= sockets_of(item_id, meta):
        return "Boş rün yuvası yok (%d yuva)." % sockets_of(item_id, meta)
    if any(parse_rune(r)[0] == kind for r in sk):
        return "Aynı rün bir eşyaya iki kez takılamaz."
    if kind in EL_RUNES and any(parse_rune(r)[0] in EL_RUNES for r in sk):
        return "Bir eşyada en çok bir element rünü olabilir."
    return None


def rune_effects(item_id, meta):
    """Takılı rünlerin toplam etkisi: {anahtar: değer}, silahta "el"/"st"."""
    info = ITEMS[item_id]
    cat = "weapon" if info["cat"] == "weapon" else "armor"
    out = {}
    for r in meta.get("sk", []):
        kind, lvl = parse_rune(r)
        if kind not in RUNES:
            continue
        eff = RUNES[kind][2] if cat == "weapon" else RUNES[kind][3]
        for k, v in (eff or {}).items():
            if k == "el":
                out["el"] = v
            elif isinstance(v, tuple):
                if k == "st":
                    out["st"] = (RUNE_STATUS.get(kind), v[lvl - 1])
                else:
                    out[k] = out.get(k, 0) + v[lvl - 1]
    return out


# ================================================================ savaş iksirleri
COMBAT_POTIONS = {
    "swift_potion": {"name": "Hız İksiri", "buff": ("move", 0.15, 60), "group": "speed",
                     "needs": {"feather": 1, "berry": 2, "wooden_bowl": 1}, "desc": "60 sn %15 daha hızlı hareket."},
    "fire_resist_potion": {"name": "Ateş Direnci İksiri", "buff": ("res_fire", 0.3, 120), "group": "eres_fire",
                           "needs": {"winter_berry": 2, "coal": 1, "wooden_bowl": 1},
                           "desc": "2 dk +%30 ateş direnci."},
    "frost_resist_potion": {"name": "Buz Direnci İksiri", "buff": ("res_ice", 0.3, 120), "group": "eres_ice",
                            "needs": {"cactus_flesh": 1, "berry": 2, "wooden_bowl": 1},
                            "desc": "2 dk +%30 buz direnci."},
    "storm_resist_potion": {"name": "Yıldırım Direnci İksiri", "buff": ("res_lightning", 0.3, 120),
                            "group": "eres_lightning", "needs": {"copper_ingot": 1, "moss": 2, "wooden_bowl": 1},
                            "desc": "2 dk +%30 yıldırım direnci."},
    "shadow_resist_potion": {"name": "Karanlık Direnci İksiri", "buff": ("res_dark", 0.3, 120),
                             "group": "eres_dark", "needs": {"glow_mushroom": 2, "wooden_bowl": 1},
                             "desc": "2 dk +%30 karanlık direnci."},
    "purify_potion": {"name": "Arınma İksiri", "cure": ["poison", "stomach"], "cleanse_status": True,
                      "needs": {"healing_herb": 1, "crystal_shard": 1, "wooden_bowl": 1},
                      "desc": "Bütün olumsuz savaş etkilerini (yanma, zehir, kanama, lanet...) temizler."},
    "endurance_potion": {"name": "Dayanıklılık İksiri", "stamina": 60, "buff": ("stamina_regen", 1.0, 45),
                         "needs": {"mushroom": 2, "berry": 2, "wooden_bowl": 1},
                         "desc": "60 enerji; 45 sn çok hızlı toparlanma."},
}


def register():
    if "rune_power" in ITEMS:
        return
    for kind, (nm, colr, we, ae) in RUNES.items():
        for lvl in (1, 2, 3):
            iid = rune_id(kind, lvl)
            where = "silah ve zırh" if we and ae else ("silah" if we else "zırh")
            ITEMS[iid] = {"name": "%s %s" % (nm, ROMAN[lvl - 1]), "cat": "magic", "stack": 10, "rune": kind,
                          "rune_lvl": lvl, "price": 40 * lvl * lvl, "rarity": lvl,
                          "desc": "Rün yuvasına takılır (%s). Kristal Masada 3 tanesi bir üst seviyeye birleşir." %
                                  where}
        needs = dict(RUNE_NEEDS[kind])
        needs["stone_brick"] = 1
        needs["crystal_shard"] = needs.get("crystal_shard", 0) + 1
        RECIPES.append({"id": "rn_" + kind, "out": rune_id(kind, 1), "n": 1, "needs": needs,
                        "station": "crystal_table", "time": 5.0})
        RECIPE_BY_ID["rn_" + kind] = RECIPES[-1]
        for lvl in (2, 3):
            rid = "rn_%s_%d" % (kind, lvl)
            RECIPES.append({"id": rid, "out": rune_id(kind, lvl), "n": 1,
                            "needs": {rune_id(kind, lvl - 1): 3, "refined_crystal": lvl - 1},
                            "station": "crystal_table", "time": 6.0 + 2 * lvl})
            RECIPE_BY_ID[rid] = RECIPES[-1]
    for iid, pt in COMBAT_POTIONS.items():
        EQ.POTIONS[iid] = pt
        ITEMS[iid] = {"name": pt["name"], "cat": "potion", "stack": 5, "desc": pt["desc"], "potion": True,
                      "returns": "wooden_bowl", "sub": "potion", "value": 30, "price": 30}
        RECIPES.append({"id": "p_" + iid, "out": iid, "n": 1, "needs": pt["needs"], "station": "alchemy",
                        "time": 4.0})
        RECIPE_BY_ID["p_" + iid] = RECIPES[-1]
    if "feather" not in ITEMS:
        COMBAT_POTIONS["swift_potion"]["needs"] = {"glow_mushroom": 1, "berry": 2, "wooden_bowl": 1}
        RECIPE_BY_ID["p_swift_potion"]["needs"] = COMBAT_POTIONS["swift_potion"]["needs"]
    # kullanım gereksinimleri (uzmanlık seviyesi; karşılanmazsa -%25 hasar)
    for iid, info in ITEMS.items():
        if info.get("cat") != "weapon":
            continue
        sub = info.get("sub")
        if sub in ("heavy_sword", "great_axe"):
            info.setdefault("req", ("heavy", 2))
        elif sub == "dual_daggers":
            info.setdefault("req", ("light", 2))
        elif sub == "long_spear":
            info.setdefault("req", ("melee", 2))
        elif iid in ("heavy_crossbow", "repeater"):
            info.setdefault("req", ("ranged", 3))
        if info.get("material") == "star" and "req" not in info:
            info["req"] = ("melee" if not info.get("ranged") else "ranged", 4)


register()


# ================================================================ boss savunma davranışları
BOSS_DEFENSE = {
    "stone_golem": {"name": "Taş Kabuk", "desc": "Her aşama değişiminde 5 sn: ezici ve su dışındaki hasar %80 azalır.",
                    "dur": 5.0, "pass": ("blunt", "water")},
    "spider_queen": {"name": "Kaçış Sıçraması", "desc": "Üst üste 3 vuruş alınca geri sıçrar ve ağ bırakır.",
                     "hits": 3},
    "ember_wyrm": {"name": "Alev Zırhı", "desc": "Yakın saldıranı yakar; buz veya su vuruşu zırhı 6 sn söndürür.",
                   "douse": ("ice", "water")},
}
# düşman büyüleri / menzilli saldırıları ve kaçınma
ENEMY_CAST = {
    "ember_lizard": ("Kor Tükürüğü", "fire", 6, ("burn", 0.5), 3.5, 200),
    "ice_beetle": ("Buz Tükürüğü", "ice", 5, ("slow", 0.6), 4.0, 180),
    "cave_lurker": ("Gölge Oku", "dark", 9, ("blind", 0.3), 4.5, 240),
    "crystal_crawler": ("Kristal Kıymığı", "crystal", 7, None, 3.5, 220),
    "lava_crab": ("Lav Fışkırtma", "fire", 8, ("burn", 0.6), 5.0, 160),
}
ENEMY_EVADE = {"wolf": 0.2, "jaguar": 0.3, "cave_spider": 0.2, "snake": 0.15}
ENEMY_COUNTER = {"bear": 0.5, "boar": 0.4, "crocodile": 0.4, "cave_lurker": 0.3}


class CombatAdvMixin:
    def _init_combat_adv(self, data=None):
        d = data or {}
        self.spec_xp = {k: int(v) for k, v in (d.get("spec_xp") or {}).items() if k in BRANCHES}
        self._block_t0 = -9.0
        self._counter_t = 0.0
        self.bash_cd = 0.0
        self.power_cd = 0.0
        self.lock_uid = None

    def combat_adv_dump(self):
        return {"spec_xp": self.spec_xp}

    def _now(self):
        return getattr(self, "play_time", 0.0)

    # ------------------------------------------------ uzmanlaşma
    def spec_level(self, br):
        xp = self.spec_xp.get(br, 0)
        lvl = 0
        while lvl < BR_MAX and xp >= BR_XP[lvl + 1]:
            lvl += 1
        return lvl

    def spec_gain(self, br, n=1):
        if br not in BRANCHES:
            return
        before = self.spec_level(br)
        self.spec_xp[br] = self.spec_xp.get(br, 0) + n
        after = self.spec_level(br)
        if after > before:
            self.msg("%s uzmanlığı %d. seviye! (%s)" % (BRANCHES[br][0], after, BRANCHES[br][1]), 3)
            self.sound("achievement")

    def spec_bonus(self, key, it=None):
        """Uzmanlık bonusları: "dmg" (silaha göre), "spell", "support", "block", "parry", "res_phys"."""
        L = self.spec_level
        if key == "dmg":
            if not it:
                return 0.02 * L("melee")
            info = ITEMS[it]
            if info.get("ranged") or info.get("thrown"):
                k = 0.03 * L("ranged")
            else:
                k = 0.02 * L("melee")
                if info.get("weight", 0) >= 4:
                    k += 0.03 * L("heavy")
            if self.buff_value("weapon_el", None) or self._weapon_runes():
                k += 0.03 * L("enchanted")
            req = info.get("req")
            if req and L(req[0]) < req[1]:
                k -= 0.25                                  # kullanım gereksinimi karşılanmadı
            return k
        if key == "spell":
            return 0.03 * L("elemental")
        if key == "support":
            return 0.03 * L("support")
        if key == "block":
            return 0.02 * L("shield")
        if key == "parry":
            return 0.01 * L("shield")
        if key == "res_phys":
            return 0.015 * L("defense")
        if key == "speed":
            it, _ = self.weapon()
            if it and ITEMS[it].get("weight", 9) <= 2:
                return 0.03 * L("light")
        return 0.0

    def req_note(self, it):
        req = ITEMS[it].get("req")
        if req and self.spec_level(req[0]) < req[1]:
            return "%s %d gerekir (şu an %d): -%%25 hasar" % (BRANCHES[req[0]][0], req[1], self.spec_level(req[0]))
        return ""

    # ------------------------------------------------ rünler
    def _weapon_runes(self):
        it, s = self.weapon()
        if not it or not s or len(s) < 4 or not isinstance(s[3], dict):
            return {}
        return rune_effects(it, s[3])

    def rune_stat(self, key):
        v = 0.0
        for slot, it in self.equipment.items():
            if it and slot not in EQ.SPARE_SLOTS and len(it) > 3 and isinstance(it[3], dict) and it[3].get("sk") \
                    and ITEMS[it[0]]["cat"] == "armor":
                v += rune_effects(it[0], it[3]).get(key, 0.0)
        return v

    def socket_rune(self, where, rune_slot_idx):
        s = self._gear_ref(where)
        rs = self.inventory.slots[rune_slot_idx]
        if not s or not rs:
            return "Eşya yok."
        meta = self._ensure_meta(s)
        err = can_socket(s[0], meta, rs[0])
        if err:
            self.msg(err, 2)
            return err
        meta.setdefault("sk", []).append(rs[0])
        self.inventory.remove_from_slot(rune_slot_idx, 1)
        eff = rune_effects(s[0], meta)
        if eff.get("dur"):
            old = meta.get("md") or ITEMS[s[0]].get("durability", 0)
            meta["md"] = int(round((ITEMS[s[0]].get("durability") or 0) * EQ.RARITY[meta.get("r", 0)]["dur"] *
                                   (1 + meta.get("tr", {}).get("dur", 0) + eff["dur"])))
            if len(s) > 2 and s[2] is not None:
                s[2] = min(meta["md"], s[2] + max(0, meta["md"] - old))
        self.msg("%s takıldı: %s" % (ITEMS[rs[0]]["name"], ITEMS[s[0]]["name"]), 2.5)
        self.sound("crystal")
        self.inventory.version += 1
        return None

    def unsocket_rune(self, where, i):
        s = self._gear_ref(where)
        meta = self._ensure_meta(s)
        sk = meta.get("sk", [])
        if not (0 <= i < len(sk)):
            return False
        r = sk.pop(i)
        if not self.inventory.add(r, 1):
            self.world.spawn_drop([r, 1], self.player.x, self.player.y)
        self.msg("%s çıkarıldı." % ITEMS[r]["name"], 2)
        self.inventory.version += 1
        return True

    # ------------------------------------------------ kalite yükseltme
    def quality_cost(self, item_id, meta):
        r = meta.get("r", 0)
        if r >= 4:
            return None
        mat = next(iter(ITEMS[item_id].get("repair") or {"stone": 1}))
        return {mat: 3 + 2 * r, "refined_crystal": 1 + r, "ancient_coin": 2 * (r + 1)}

    def upgrade_quality(self, where):
        s = self._gear_ref(where)
        if not s:
            return False
        meta = self._ensure_meta(s)
        cost = self.quality_cost(s[0], meta)
        if cost is None:
            self.msg("Bu eşya en yüksek kalitede (Benzersiz yalnız bosslardan).", 2.5)
            return False
        if not self.rules.get("creative") and any(self.inventory.count(k) < n for k, n in cost.items()):
            self.msg("Malzeme eksik: " + ", ".join("%s ×%d" % (ITEMS[k]["name"], n) for k, n in cost.items()), 3)
            return False
        if not self.rules.get("creative"):
            for k, n in cost.items():
                self.inventory.remove(k, n)
        meta["r"] = meta.get("r", 0) + 1
        old = meta.get("md") or ITEMS[s[0]].get("durability") or 0
        meta["md"] = EQ.max_dur(s[0], meta)
        if len(s) > 2 and s[2] is not None:
            s[2] = min(meta["md"], s[2] + max(0, meta["md"] - old))
        self.msg("%s kalitesi yükseldi: %s" % (ITEMS[s[0]]["name"], EQ.RARITY[meta["r"]]["name"]), 3)
        self.sound("anvil")
        self.inventory.version += 1
        return True

    # ------------------------------------------------ aktif savunma
    def on_block_start(self):
        self._block_t0 = self._now()

    def parry_window(self):
        if not self.blocking:
            return False
        win = PARRY_WIN + self.spec_bonus("parry")
        if self._shield_special() == "parry_plus":
            win += 0.15
        return self._now() - self._block_t0 <= win

    def on_block(self, parry, dtype, special):
        p = self.player
        self.spec_gain("shield" if parry else "defense")
        near = self.nearest_hostile(70)
        if parry:
            self.health.stamina = min(100.0, self.health.stamina + 8.0)
            self._counter_t = COUNTER_WIN
            if near is not None:
                self.apply_enemy_status(near, "stun", 1.0, dur=0.9)
                if special == "reflect" and near.alive:
                    near.hp -= 6.0
            self.burst(p.x, p.y + 10, (1, 0.95, 0.5), 8)
        if near is not None and special == "frost_counter":
            self.apply_enemy_status(near, "slow", 1.0)
        if special == "light_ward" and dtype == "light":
            apply_status(self.pstatus, "bless", 4.0)

    def nearest_hostile(self, r):
        p = self.player
        best, bd = None, r * r
        for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
            if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", None):
                continue
            d = (a.x - p.x) ** 2 + (a.y - p.y) ** 2
            if d < bd and (getattr(a, "is_boss", False) or getattr(a, "angry", 0) > 0 or
                           a.spec.get("ai") in ("aggressive", "predator", "hunter")):
                best, bd = a, d
        return best

    def shield_bash(self):
        p = self.player
        if self.bash_cd > 0:
            return False
        if self.health.stamina < BASH_COST and self.rules["needs"]:
            self.msg("Kalkan darbesi için enerjin yok.", 1.2)
            return False
        self.health.spend(BASH_COST)
        self.bash_cd = BASH_CD
        p.action_cd = 0.45
        tgt = self.melee_target(10)
        self.sound("block")
        if tgt is None:
            return True
        st = {"damage": 4.0 + self.defense() * 0.3, "crit": 0.0, "dtype": "blunt", "status": ("stun", 0.5)}
        self.hit_target(tgt, st)
        if not getattr(tgt, "is_boss", False) and tgt.alive:
            self._knockback(tgt, 40)
        self.spec_gain("shield")
        return True

    def sidestep(self, mx, my):
        p = self.player
        if self.dodge_cd > 0:
            return False
        if self.health.stamina < SIDESTEP_COST and self.rules["needs"]:
            return False
        L = math.hypot(mx, my)
        fx, fy = p.facing
        dx, dy = (mx / L, my / L) if L > 0.2 else (-fy, fx)
        self.health.spend(SIDESTEP_COST)
        self.dodge_t = 0.14
        self.dodge_cd = 0.5
        self._dodge_v = (dx * 48 / 0.14, dy * 48 / 0.14)
        self.sound("dodge")
        return True

    # ------------------------------------------------ hedef seçimi
    def lock_target(self):
        return next((a for a in self.animals.animals + list(getattr(self, "bosses", []))
                     if a.alive and getattr(a, "uid", id(a)) == self.lock_uid), None)

    def cycle_target(self):
        p = self.player
        cands = []
        for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
            if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", None):
                continue
            d = math.hypot(a.x - p.x, a.y - p.y)
            if d < 320:
                cands.append((d, a))
        if not cands:
            self.lock_uid = None
            self.msg("Yakında hedef yok.", 1.2)
            return None
        cands.sort(key=lambda c: c[0])
        uids = [getattr(a, "uid", id(a)) for _, a in cands]
        i = (uids.index(self.lock_uid) + 1) % len(uids) if self.lock_uid in uids else 0
        self.lock_uid = uids[i]
        a = cands[i][1]
        self.msg("Hedef: %s" % a.spec.get("name", "?"), 1.2)
        return a

    def face_lock(self):
        a = self.lock_target()
        if a is None:
            return
        p = self.player
        dx, dy = a.x - p.x, a.y - p.y
        L = math.hypot(dx, dy)
        if 1 < L < 360:
            p.facing = (dx / L, dy / L)
            p.dir = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("up" if dy > 0 else "down")

    # ------------------------------------------------ güçlü saldırı
    def power_attack(self):
        if getattr(self.player, "ghost", False) and self.ghost_blocked():   # v1.1.1 hayalet/seyirci
            return False
        p = self.player
        it, s = self.weapon()
        if not it:
            self.msg("Güçlü saldırı için bir silah tut.", 1.5)
            return False
        if self.power_cd > 0:
            self.msg("Güçlü saldırı %d sn sonra hazır." % (self.power_cd + 0.99), 1.2)
            return False
        cost = POWER_COST * (1 - 0.04 * self.spec_level("heavy"))
        if self.health.stamina < cost and self.rules["needs"]:
            self.msg("Güçlü saldırı için enerjin yok.", 1.2)
            return False
        if not self.can_act():
            return False
        self.face_lock()
        info = ITEMS[it]
        sp_ = info.get("special") or "cleave"
        st = self.attack_stats()
        self.health.spend(cost)
        self.power_cd = POWER_CD
        p.action_cd = max(0.4, st["cd"] * 1.4)
        self.attack_anim = 0.25
        name = SPECIALS.get(sp_, ("Güçlü Saldırı", ""))[0]
        self.floater(p.x, p.y + 48, name + "!")
        if info.get("ranged") or info.get("thrown"):
            if sp_ == "channel":
                fx, fy = p.facing
                ang = math.atan2(fy, fx)
                ok = False
                for da in (-0.25, 0.0, 0.25):
                    p.facing = (math.cos(ang + da), math.sin(ang + da))
                    ok = self.fire(it, s, dict(st, damage=st["damage"] * 0.9)) or ok
                p.facing = (fx, fy)
                return ok
            st2 = dict(st, damage=st["damage"] * (2.0 if sp_ == "charged" else 1.4),
                       range=st["range"] * (1.3 if sp_ == "charged" else 1.0),
                       pierce_armor=1.0 if sp_ == "pierce_shot" else st.get("pierce_armor", 0.0))
            n0 = len(self.projectiles)
            r = self.fire(it, s, st2)
            for pr in self.projectiles[n0:]:
                pr["pierce"] = 3 if sp_ in ("charged", "pierce_shot") else 0
            self.spec_gain("ranged", 2)
            return r
        mult = {"cleave": 1.6, "flurry": 0.6, "sunder": 1.8, "lunge": 1.7, "daze": 1.5, "riposte": 1.6,
                "backstab": 1.5, "biome": 1.6}.get(sp_, 1.5)
        if sp_ == "lunge":
            fx, fy = p.facing
            for _ in range(6):
                nx, ny = p.x + fx * 10, p.y + fy * 10
                if self.world.collides(nx, ny, p.radius):
                    break
                p.x, p.y = nx, ny
        targets = []
        if sp_ == "cleave":
            fx, fy = p.facing
            for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
                if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", None):
                    continue
                dx, dy = a.x - p.x, a.y - p.y
                d = math.hypot(dx, dy)
                if d <= 40 + st["reach"] + a.radius and (d < 10 or (dx * fx + dy * fy) / d > -0.1):
                    targets.append(a)
        else:
            t = self.melee_target(st["reach"] + (30 if sp_ == "lunge" else 0))
            if t is not None:
                targets = [t]
        if not targets:
            self.sound("swing")
            return True
        for t in targets:
            m = mult
            if sp_ == "riposte" and self._counter_t > 0:
                m = 2.2
            if sp_ == "backstab" and not getattr(t, "is_boss", False) and getattr(t, "angry", 0) <= 0:
                m = 2.5
            hits = 4 if sp_ == "flurry" else 1
            for _ in range(hits):
                st2 = dict(st, damage=st["damage"] * m)
                if sp_ == "flurry":
                    st2["status"] = ("bleed", 0.5)
                if sp_ == "daze":
                    st2["status"] = ("stun", 1.0)
                if sp_ == "biome" and st.get("status"):
                    st2["status"] = (st["status"][0], 1.0)
                if sp_ == "sunder":
                    st2["pierce_armor"] = 1.0
                if not t.alive:
                    break
                self.hit_target(t, st2, info.get("fx"))
            if sp_ == "sunder" and t.alive:
                t.__dict__["sunder_t"] = 8.0
                self.apply_enemy_status(t, "weaken", 1.0, dur=8.0)
            if sp_ in ("riposte", "daze") and t.alive and not getattr(t, "is_boss", False):
                self._knockback(t, 24)
        self.inventory.use_durability(self.hotbar_index)
        self.spec_gain("heavy" if info.get("weight", 0) >= 4 else ("light" if info.get("weight", 9) <= 2
                                                                   else "melee"), 2)
        return True

    # ------------------------------------------------ zamanlayıcılar
    def combat_adv_tick(self, dt):
        self._counter_t = max(0.0, self._counter_t - dt)
        self.bash_cd = max(0.0, self.bash_cd - dt)
        self.power_cd = max(0.0, self.power_cd - dt)
        if self.lock_uid is not None:
            a = self.lock_target()
            if a is None or math.hypot(a.x - self.player.x, a.y - self.player.y) > 420:
                self.lock_uid = None

    # ------------------------------------------------ düşman büyüleri, kaçınma, karşı saldırı
    def enemy_magic_tick(self, dt):
        p = self.player
        for a in self.animals.animals:
            if not a.alive or a.ambient or a.pet or a.kind not in ENEMY_CAST:
                continue
            em = a.__dict__.get("st")
            if em and status_mods(em)["noact"]:
                continue
            a.__dict__["cast_cd"] = a.__dict__.get("cast_cd", 2.0) - dt
            if a.cast_cd > 0 or getattr(a, "angry", 0) <= 0:
                continue
            nm, el, dmg, stt, cd, rng_ = ENEMY_CAST[a.kind]
            d = math.hypot(p.x - a.x, p.y - a.y)
            if 70 < d < rng_:
                a.cast_cd = cd
                self.enemy_projectile(a.x, a.y, p.x, p.y, dmg * self.rules["enemy_dmg"], "staff", nm, speed=240.0,
                                      rng=rng_ + 40)
                pr = self.projectiles[-1]
                pr["dtype"] = el
                pr["status"] = stt[0] if stt and self.rng.random() < stt[1] else None
                from .magic import ELEMENTS
                pr["tint"] = ELEMENTS[el][1]

    def enemy_evades(self, a):
        ch = ENEMY_EVADE.get(getattr(a, "kind", ""), 0.0)
        if ch and self.rng.random() < ch and not (a.__dict__.get("st") and status_mods(a.st)["stop"]):
            ang = self.rng.uniform(0, math.tau)
            nx, ny = a.x + math.cos(ang) * 24, a.y + math.sin(ang) * 24
            if not self.world.collides(nx, ny, a.radius):
                a.x, a.y = nx, ny
            self.floater(a.x, a.y + 30, "Kaçındı")
            return True
        return False

    def enemy_counter(self, a):
        ch = ENEMY_COUNTER.get(getattr(a, "kind", ""), 0.0)
        if ch and a.alive and self.rng.random() < ch * 0.5:
            a.attack_cd = min(a.attack_cd, 0.15)            # karşı saldırı: hemen vurur

    # ------------------------------------------------ boss savunma
    def boss_defense_mult(self, boss, dtype):
        d = BOSS_DEFENSE.get(boss.bid)
        if not d:
            return 1.0
        if boss.bid == "stone_golem" and boss.__dict__.get("shell_t", 0) > 0 and dtype not in d["pass"]:
            return 0.2
        return 1.0
