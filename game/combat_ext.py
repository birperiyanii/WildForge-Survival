"""v1.1.0 Silah ve Savunma — Aşama A: hasar türleri, dirençler, durum etkileri, kalite, yeni silahlar,
mühimmat, kalkanlar, zırh sınıfları ve set bonusları.

Mevcut v0.3.0 savaş sistemi (game/combat.py, game/equipment.py) korunur ve genişletilir:
- Eski hasar türleri (kesici, delici, ezici) fiziksel gruptadır; eski "enerji" (asa) kristal hasarı sayılır.
- Eski çevresel dirençler (soğuk, sıcak, zehir) yeni element dirençlerine yarım katkı verir.
- Dirençler -%50 ile +%75 arasında sınırlıdır (sınırsız birikmez).

Durum etkileri hem oyuncuya hem düşmanlara (canlılar, bosslar) uygulanır. Kurallar:
- Aynı etki üst üste binmez: süre yenilenir (en uzunu), güç en yükseği alınır. Yalnız Zehirlenme ve Kanama
  en çok 3 kez yığılır.
- Direnç, etkinin süresini kısaltır; %75 direnç kontrol etkilerini (donma, sersemleme, bağlanma) engeller.
- Karşıt etkiler birbirini söndürür (Yanma ↔ Donma, Islak söndürür Yanma'yı); temizlenme yolları STATUS'ta."""

import math

from .items import ITEMS, CATEGORY_NAMES, CATEGORY_ORDER
from .recipes import RECIPES, RECIPE_BY_ID
from . import equipment as EQ

# ================================================================ hasar türleri ve dirençler
DTYPES = {
    "physical": "Fiziksel", "slash": "Kesici", "pierce": "Delici", "blunt": "Ezici", "fire": "Ateş", "ice": "Buz",
    "lightning": "Yıldırım", "water": "Su", "nature": "Doğa", "light": "Işık", "dark": "Karanlık",
    "crystal": "Kristal",
}
PHYS = ("physical", "slash", "pierce", "blunt")
ALIAS = {"energy": "crystal"}                       # eski asa hasarı
RES_KEYS = ("res_phys", "res_fire", "res_ice", "res_lightning", "res_water", "res_nature", "res_light",
            "res_dark", "res_crystal")
RES_NAMES = {"res_phys": "Fiziksel direnç", "res_fire": "Ateş direnci", "res_ice": "Buz direnci",
             "res_lightning": "Yıldırım direnci", "res_water": "Su direnci", "res_nature": "Doğa direnci",
             "res_light": "Işık direnci", "res_dark": "Karanlık direnci", "res_crystal": "Kristal direnci"}
LEGACY_RES = {"res_fire": "res_heat", "res_ice": "res_cold", "res_nature": "res_poison"}
RES_CAP, RES_FLOOR = 0.75, -0.5


def norm_dtype(d):
    d = ALIAS.get(d, d or "physical")
    return d if d in DTYPES else "physical"


def res_key(dtype):
    d = norm_dtype(dtype)
    return "res_phys" if d in PHYS else "res_" + d


def clamp_res(v):
    return max(RES_FLOOR, min(RES_CAP, v))


# ================================================================ durum etkileri
# dur: varsayılan süre · dtype: hangi direnç kısaltır · dps/hps: saniyelik hasar/iyileşme · stop: hareket yok ·
# noact: saldırı yok · slow: hız çarpanı · miss: ıska ihtimali · dmg: verdiği hasar çarpanı · res: direnç değişimi ·
# heal: aldığı iyileşme çarpanı · stack: en çok yığın · cleanse: bu etki gelince silinenler · cure: temizleyen eşya
STATUS = {
    "burn": {"name": "Yanma", "dur": 4.0, "dtype": "fire", "dps": 3.0, "cleanse": ("freeze", "slow"),
             "cure": ("water_flask",), "kind": "dot", "color": (1.0, 0.45, 0.15)},
    "freeze": {"name": "Donma", "dur": 1.6, "dtype": "ice", "stop": True, "noact": True, "cleanse": ("burn",),
               "kind": "cc", "color": (0.6, 0.85, 1.0)},
    "slow": {"name": "Yavaşlama", "dur": 3.0, "dtype": "ice", "slow": 0.55, "kind": "cc", "color": (0.55, 0.7, 1.0)},
    "poison": {"name": "Zehirlenme", "dur": 6.0, "dtype": "nature", "dps": 1.6, "stack": 3,
               "cure": ("antidote", "strong_antidote"), "kind": "dot", "color": (0.45, 0.85, 0.3)},
    "stun": {"name": "Sersemleme", "dur": 1.0, "dtype": "physical", "stop": True, "noact": True, "kind": "cc",
             "color": (1.0, 0.95, 0.5)},
    "shock": {"name": "Elektrik Çarpması", "dur": 2.0, "dtype": "lightning", "dps": 2.5, "noact_p": 0.3,
              "kind": "dot", "color": (0.95, 0.95, 0.4)},
    "root": {"name": "Köklerle Bağlanma", "dur": 2.5, "dtype": "nature", "stop": True, "kind": "cc",
             "cleanse": (), "color": (0.4, 0.6, 0.25)},
    "blind": {"name": "Körlük", "dur": 3.0, "dtype": "light", "miss": 0.5, "kind": "debuff",
              "color": (0.9, 0.9, 0.8)},
    "weaken": {"name": "Zayıflama", "dur": 6.0, "dtype": "dark", "dmg": 0.7, "kind": "debuff",
               "color": (0.55, 0.4, 0.7)},
    "bleed": {"name": "Kanama", "dur": 5.0, "dtype": "physical", "dps": 1.2, "stack": 3, "moving": 1.8,
              "cure": ("bandage",), "kind": "dot", "color": (0.85, 0.15, 0.15)},
    "curse": {"name": "Lanetlenme", "dur": 10.0, "dtype": "dark", "res": -0.15, "heal": 0.5,
              "cleanse": ("bless",), "kind": "debuff", "color": (0.4, 0.2, 0.5)},
    "bless": {"name": "Kutsanma", "dur": 12.0, "res": 0.1, "regen": 1.5, "cleanse": ("curse", "blind", "weaken"),
              "kind": "buff", "color": (1.0, 0.95, 0.7)},
    "regen": {"name": "İyileştirme", "dur": 6.0, "hps": 3.0, "kind": "buff", "color": (0.5, 1.0, 0.6),
              "cleanse": ("bleed",)},
    "drain": {"name": "Enerji Emilimi", "dur": 4.0, "dtype": "dark", "dps": 1.0, "stamina": 4.0, "mana": 4.0,
              "kind": "dot", "color": (0.5, 0.3, 0.6)},
    "wet": {"name": "Islak", "dur": 6.0, "dtype": "water", "amp": {"lightning": 1.5}, "cleanse": ("burn",),
            "kind": "debuff", "color": (0.4, 0.6, 1.0)},
}
OPPOSED = {("burn", "freeze"), ("freeze", "burn")}       # karşılaşınca ikisi de söner (ısı değişimi)
CC = ("freeze", "stun", "root")


def apply_status(sts, sid, dur=None, power=1.0, res=0.0, boss=False):
    """sts: {etki: [kalan, güç, yığın]}. Döner: "on" | "refresh" | "stack" | "neutral" | "resisted"."""
    sp = STATUS[sid]
    if sp["kind"] != "buff":
        if res >= RES_CAP - 1e-6 and sid in CC:
            return "resisted"
        dur = (dur or sp["dur"]) * max(0.0, 1.0 - max(0.0, res))
        if boss and sid in CC:
            dur *= 0.4                                    # bosslar kontrol etkilerinden çabuk kurtulur
        if dur < 0.15:
            return "resisted"
    else:
        dur = dur or sp["dur"]
    for other in list(sts):
        if (sid, other) in OPPOSED:
            del sts[other]
            return "neutral"
    for c in sp.get("cleanse", ()):
        sts.pop(c, None)
    cur = sts.get(sid)
    if cur is None:
        sts[sid] = [dur, power, 1]
        return "on"
    cur[0] = max(cur[0], dur)
    if sp.get("stack", 1) > 1 and cur[2] < sp["stack"]:
        cur[2] += 1
        cur[1] = max(cur[1], power)
        return "stack"
    cur[1] = max(cur[1], power)
    return "refresh"


def tick_status(sts, dt, moving=False):
    """Süreleri düşürür; bu karede verilecek hasar/iyileşme/emme: {"dmg": {dtype: n}, "heal": n, ...}."""
    out = {"dmg": {}, "heal": 0.0, "stamina": 0.0, "mana": 0.0}
    for sid in list(sts):
        t, pw, n = sts[sid]
        sp = STATUS[sid]
        step = min(dt, t)
        if sp.get("dps"):
            k = sp["dps"] * pw * n * step * (sp.get("moving", 1.0) if moving else 1.0)
            d = sp.get("dtype", "physical")
            out["dmg"][d] = out["dmg"].get(d, 0.0) + k
        if sp.get("hps"):
            out["heal"] += sp["hps"] * pw * step
        out["stamina"] += sp.get("stamina", 0.0) * step
        out["mana"] += sp.get("mana", 0.0) * step
        t -= dt
        if t <= 0:
            del sts[sid]
        else:
            sts[sid][0] = t
    return out


def status_mods(sts, rng=None):
    """Etkilerin toplu sonucu (hareket, saldırı, ıska, hasar, direnç, iyileşme)."""
    m = {"stop": False, "noact": False, "slow": 1.0, "miss": 0.0, "dmg": 1.0, "res": 0.0, "heal": 1.0,
         "regen": 1.0, "amp": {}}
    for sid, (t, pw, n) in sts.items():
        sp = STATUS[sid]
        if sp.get("stop"):
            m["stop"] = True
        if sp.get("noact"):
            m["noact"] = True
        if sp.get("noact_p") and rng is not None and rng.random() < sp["noact_p"] * 0.1:
            m["noact"] = True
        if sp.get("slow"):
            m["slow"] = min(m["slow"], sp["slow"])
        m["miss"] = max(m["miss"], sp.get("miss", 0.0))
        if sp.get("dmg"):
            m["dmg"] *= sp["dmg"]
        m["res"] += sp.get("res", 0.0)
        if sp.get("heal"):
            m["heal"] *= sp["heal"]
        if sp.get("regen"):
            m["regen"] *= sp["regen"]
        for k, v in sp.get("amp", {}).items():
            m["amp"][k] = max(m["amp"].get(k, 1.0), v)
    return m


def status_line(sts):
    return ", ".join("%s%s" % (STATUS[s]["name"], " ×%d" % v[2] if v[2] > 1 else "") for s, v in sts.items())


# ================================================================ düşman element profilleri
# res: dirençler · weak: ek zayıflık · atk: saldırı hasar türü · status: saldırının etkisi (etki, ihtimal)
ENEMY_PROFILE = {
    "ember_lizard": {"res": {"res_fire": 0.7}, "weak": {"ice": 1.5, "water": 1.5}, "atk": "fire",
                     "status": ("burn", 0.25)},
    "lava_crab": {"res": {"res_fire": 0.75}, "weak": {"ice": 1.4, "water": 1.6}, "atk": "fire",
                  "status": ("burn", 0.3)},
    "ice_beetle": {"res": {"res_ice": 0.7}, "weak": {"fire": 1.6}, "atk": "ice", "status": ("slow", 0.3)},
    "crystal_crawler": {"res": {"res_crystal": 0.6, "res_light": 0.2}, "weak": {"lightning": 1.4, "blunt": 1.0},
                        "atk": "crystal"},
    "cave_lurker": {"res": {"res_dark": 0.6}, "weak": {"light": 1.6, "fire": 1.2}, "atk": "dark",
                    "status": ("blind", 0.15)},
    "cave_spider": {"res": {"res_nature": 0.4}, "weak": {"fire": 1.4}, "atk": "pierce", "status": ("poison", 0.3)},
    "snake": {"res": {"res_nature": 0.5}, "weak": {"ice": 1.3}, "atk": "pierce", "status": ("poison", 0.35)},
    "scorpion": {"res": {"res_nature": 0.5, "res_fire": 0.3}, "weak": {"ice": 1.4, "water": 1.2}, "atk": "pierce",
                 "status": ("poison", 0.4)},
    "clockwork_beetle": {"res": {"res_nature": 0.8, "res_dark": 0.5}, "weak": {"lightning": 1.7, "water": 1.3},
                         "atk": "blunt"},
    "wolf": {"weak": {"fire": 1.2}, "atk": "slash", "status": ("bleed", 0.15)},
    "jaguar": {"atk": "slash", "status": ("bleed", 0.2)},
    "bear": {"res": {"res_ice": 0.3}, "weak": {"fire": 1.2}, "atk": "slash", "status": ("bleed", 0.2)},
    "boar": {"atk": "pierce"},
    "crocodile": {"res": {"res_water": 0.6}, "weak": {"lightning": 1.4}, "atk": "pierce", "status": ("bleed", 0.25)},
    # bosslar (eski zayıflık tablosu korunur; element profili eklenir)
    "stone_golem": {"res": {"res_nature": 0.5, "res_fire": 0.3, "res_lightning": 0.2},
                    "weak": {"water": 1.4, "crystal": 1.2}, "atk": "blunt"},
    "spider_queen": {"res": {"res_nature": 0.6, "res_dark": 0.3}, "weak": {"fire": 1.5, "light": 1.25},
                     "atk": "pierce", "status": ("poison", 0.3)},
    "ember_wyrm": {"res": {"res_fire": 0.8}, "weak": {"ice": 1.6, "water": 1.4}, "atk": "fire",
                   "status": ("burn", 0.35)},
}


def enemy_multiplier(spec, kind, dtype):
    """Silah/büyü hasarının düşmana çarpanı: eski zayıflık tablosu × element direnci × ek zayıflık."""
    d = norm_dtype(dtype)
    weak = spec.get("weak") or {}
    k = weak.get(dtype, weak.get(d, 1.0))
    prof = ENEMY_PROFILE.get(kind) or spec.get("profile") or {}
    k *= 1.0 - clamp_res(prof.get("res", {}).get(res_key(d), 0.0))
    k *= prof.get("weak", {}).get(d, 1.0)
    return k


def enemy_res(spec, kind, dtype):
    prof = ENEMY_PROFILE.get(kind) or spec.get("profile") or {}
    return clamp_res(prof.get("res", {}).get(res_key(dtype), 0.0))


# ================================================================ kalite
UNIQUE = {"name": "Benzersiz", "color": (1.0, 0.35, 0.35), "stat": 1.5, "dur": 2.0, "traits": 3}

# ================================================================ yeni silah türleri
# crit_mult: kritik çarpanı · weight: ağırlık (kg) · two: iki elli (kalkan kullanılamaz) · special: özel saldırı
NEW_WEAPON_TYPES = {
    "heavy_sword": {"name": "Ağır Kılıç", "mult": 1.55, "cd": 0.85, "reach": 18, "crit": 0.06, "dtype": "slash",
                    "ingots": 4, "two": True, "weight": 6.0, "crit_mult": 2.0, "special": "cleave",
                    "desc": "İki elli. Yavaş ama geniş yaylı güçlü vuruş."},
    "dual_daggers": {"name": "Çift Hançer", "mult": 0.5, "cd": 0.16, "reach": 4, "crit": 0.2, "dtype": "pierce",
                     "ingots": 2, "two": True, "weight": 1.6, "crit_mult": 1.9, "special": "flurry",
                     "desc": "İki elde hançer: çok hızlı seri saldırı, kanama açar."},
    "great_axe": {"name": "Çift Elli Balta", "mult": 1.75, "cd": 0.95, "reach": 14, "crit": 0.07, "dtype": "slash",
                  "ingots": 4, "two": True, "weight": 7.0, "crit_mult": 2.1, "special": "sunder",
                  "desc": "İki elli. Kalkan ve zırh parçalar (zırhı yok sayar)."},
    "long_spear": {"name": "Uzun Mızrak", "mult": 1.05, "cd": 0.7, "reach": 52, "crit": 0.08, "dtype": "pierce",
                   "ingots": 2, "two": True, "weight": 4.0, "crit_mult": 1.8, "special": "lunge",
                   "desc": "İki elli. Çok uzun erişim; hamle saldırısı."},
    "light_hammer": {"name": "Hafif Çekiç", "mult": 1.15, "cd": 0.55, "reach": 10, "crit": 0.06, "dtype": "blunt",
                     "ingots": 2, "weight": 2.5, "crit_mult": 1.8, "special": "daze",
                     "desc": "Tek elli. Zırhlılara etkili; kısa sersemletme ihtimali."},
}
OLD_TYPE_EXTRA = {
    "sword": {"weight": 3.0, "crit_mult": 1.8, "special": "riposte"},
    "war_axe": {"weight": 4.5, "crit_mult": 2.0, "special": "sunder"},
    "dagger": {"weight": 1.0, "crit_mult": 2.0, "special": "backstab"},
    "spear": {"weight": 2.8, "crit_mult": 1.8, "special": "lunge"},
    "hammer": {"weight": 6.0, "crit_mult": 1.7, "special": "daze", "two": True},
    "bow": {"weight": 1.5, "crit_mult": 1.9, "special": "charged", "two": True},
    "crossbow": {"weight": 4.0, "crit_mult": 2.0, "special": "pierce_shot", "two": True},
    "staff": {"weight": 2.0, "crit_mult": 1.6, "special": "channel", "two": True},
}
# uzak dövüş: (ad, tür, hasar, menzil, bekleme, dayanıklılık, tarif, istasyon, nadirlik, malzeme, mühimmat grubu)
NEW_RANGED = {
    "short_bow": ("Kısa Yay", 6, 210, 0.5, 100, {"wood": 3, "rope": 2}, "weapon_bench", 0, "wood", "arrow"),
    "long_bow": ("Uzun Yay", 11, 330, 0.95, 160, {"wood": 6, "rope": 3, "leather": 1}, "weapon_bench", 1, "wood",
                 "arrow"),
    "light_crossbow": ("Hafif Arbalet", 12, 280, 1.05, 200, {"iron_ingot": 2, "wood": 3, "rope": 1},
                       "weapon_bench", 0, "steel", "bolt"),
    "heavy_crossbow": ("Ağır Arbalet", 24, 360, 1.9, 300, {"steel_ingot": 4, "gear": 2, "spring": 2, "wood": 2},
                       "weapon_bench", 2, "steel", "bolt"),
    "repeater": ("Mekanik Fırlatıcı", 7, 260, 0.32, 240, {"steel_ingot": 3, "gear": 3, "spring": 3},
                 "mechanic", 2, "steel", "bolt"),
}
# fırlatılabilir silahlar (yığın; atılınca harcanır, isabette %60 geri alınabilir)
THROWN = {
    "throwing_knife": {"name": "Fırlatma Bıçağı", "damage": 7, "range": 220, "cd": 0.35, "dtype": "pierce",
                       "needs": {"iron_ingot": 1}, "n": 4, "status": ("bleed", 0.25)},
    "throwing_axe": {"name": "Fırlatma Baltası", "damage": 13, "range": 180, "cd": 0.7, "dtype": "slash",
                     "needs": {"iron_ingot": 1, "wood": 1}, "n": 2, "status": None},
}
# özel biyom silahları
BIOME_WEAPONS = {
    "desert_scimitar": {"name": "Çöl Palası", "sub": "sword", "damage": 13, "cd": 0.42, "reach": 16, "crit": 0.12,
                        "dtype": "slash", "props": {"res_fire": 0.1}, "status": ("bleed", 0.2),
                        "needs": {"steel_ingot": 2, "cactus_flesh": 3, "leather": 1}, "desc": "Çöl demircilerinin "
                        "eğri kılıcı: kanama açar, sıcağa dayanıklı kabza."},
    "frost_spear": {"name": "Ayaz Mızrağı", "sub": "spear", "damage": 13, "cd": 0.6, "reach": 38, "crit": 0.08,
                    "dtype": "ice", "status": ("slow", 0.35), "needs": {"steel_ingot": 2, "ice_crystal": 2},
                    "desc": "Buz hasarı; düşmanı yavaşlatır."},
    "jungle_machete": {"name": "Orman Palası", "sub": "sword", "damage": 11, "cd": 0.36, "reach": 12, "crit": 0.1,
                       "dtype": "nature", "status": ("poison", 0.25), "needs": {"iron_ingot": 2, "poison_herb": 2},
                       "desc": "Doğa hasarı; zehirler. Sarmaşık da keser."},
    "magma_maul": {"name": "Magma Gürzü", "sub": "hammer", "damage": 30, "cd": 1.0, "reach": 12, "crit": 0.05,
                   "dtype": "fire", "status": ("burn", 0.4), "needs": {"steel_ingot": 3, "obsidian": 3, "coal": 4},
                   "desc": "Ateş hasarı; yakar. Buz canlılarına karşı çok etkili."},
}
# kristal ve rünlü silahlar (aşama D'de rün yuvalarıyla genişler)
SPECIAL_MELEE = {
    "crystal_blade": {"name": "Kristal Pala", "sub": "sword", "damage": 17, "cd": 0.42, "reach": 16, "crit": 0.14,
                      "dtype": "crystal", "needs": {"crystal_alloy": 3, "refined_crystal": 2},
                      "st": "crystal_table", "rarity": 3, "desc": "Kristal hasarı; ışığı kırar."},
    "rune_sword": {"name": "Rünlü Kılıç", "sub": "sword", "damage": 18, "cd": 0.44, "reach": 16, "crit": 0.12,
                   "dtype": "light", "needs": {"star_alloy": 1, "refined_crystal": 2, "steel_ingot": 2},
                   "st": "crystal_table", "rarity": 3, "sockets": 2,
                   "desc": "Işık hasarı; karanlık canlılara karşı güçlü. 2 rün yuvası."},
}

# ================================================================ mühimmat
# grup, ad, hasar çarpanı, menzil çarpanı, hasar türü (None: silahınki), etki, zırh delme, tarif, adet
AMMO = {
    "arrow": ("arrow", "Ok", 1.0, 1.0, None, None, 0.0, None, 0),
    "arrow_pierce": ("arrow", "Delici Ok", 1.0, 1.1, "pierce", None, 0.6,
                     {"wood": 1, "iron_ingot": 1, "fiber": 1}, 8),
    "arrow_heavy": ("arrow", "Ağır Ok", 1.45, 0.8, "blunt", ("stun", 0.12), 0.2,
                    {"wood": 1, "stone": 2, "fiber": 1}, 6),
    "arrow_fire": ("arrow", "Ateş Oku", 1.1, 1.0, "fire", ("burn", 0.6), 0.0,
                   {"wood": 1, "coal": 1, "fiber": 1}, 6),
    "arrow_ice": ("arrow", "Buz Oku", 1.05, 1.0, "ice", ("slow", 0.6), 0.0,
                  {"wood": 1, "ice_crystal": 1, "fiber": 1}, 6),
    "arrow_poison": ("arrow", "Zehirli Ok", 0.9, 1.0, "nature", ("poison", 0.7), 0.0,
                     {"wood": 1, "poison_herb": 1, "fiber": 1}, 6),
    "arrow_shock": ("arrow", "Yıldırım Oku", 1.05, 1.0, "lightning", ("shock", 0.45), 0.0,
                    {"wood": 1, "copper_ingot": 1, "fiber": 1}, 6),
    "arrow_crystal": ("arrow", "Kristal Ok", 1.35, 1.15, "crystal", None, 0.4,
                      {"wood": 1, "refined_crystal": 1}, 6),
    "arrow_rune": ("arrow", "Rünlü Ok", 1.5, 1.2, "light", ("blind", 0.25), 0.3,
                   {"wood": 1, "refined_crystal": 1, "gold_ingot": 1}, 4),
    "bolt": ("bolt", "Cıvata", 1.0, 1.0, None, None, 0.0, None, 0),
    "bolt_pierce": ("bolt", "Delici Cıvata", 1.0, 1.1, "pierce", None, 0.7, {"steel_ingot": 1, "wood": 1}, 6),
    "bolt_fire": ("bolt", "Ateş Cıvatası", 1.1, 1.0, "fire", ("burn", 0.6), 0.0,
                  {"iron_ingot": 1, "coal": 1, "wood": 1}, 5),
    "bolt_ice": ("bolt", "Buz Cıvatası", 1.05, 1.0, "ice", ("freeze", 0.25), 0.0,
                 {"iron_ingot": 1, "ice_crystal": 1, "wood": 1}, 5),
}

# ================================================================ kalkanlar
# blok: hasar azaltma · cap: blok kapasitesi (dayanıklılık maliyetini azaltır) · weight · special
NEW_SHIELDS = {
    "leather_shield": {"name": "Deri Destekli Kalkan", "block": 0.55, "cap": 0.2, "dur": 120, "weight": 2.5,
                       "needs": {"wood": 4, "leather": 2}, "st": "leather_bench", "mat": "leather", "special": None},
    "copper_shield": {"name": "Bakır Kalkan", "block": 0.58, "cap": 0.25, "dur": 140, "weight": 3.5,
                      "needs": {"copper_ingot": 3, "wood": 2}, "st": "armor_bench", "special": "shock_guard"},
    "iron_shield": {"name": "Demir Kalkan", "block": 0.68, "cap": 0.35, "dur": 220, "weight": 5.0,
                    "needs": {"iron_ingot": 4, "wood": 2}, "st": "armor_bench", "special": None},
    "silver_shield": {"name": "Gümüş Kalkan", "block": 0.7, "cap": 0.4, "dur": 230, "weight": 4.0,
                      "needs": {"silver_alloy": 3, "leather": 1}, "st": "armor_bench", "special": "dark_ward",
                      "mat": "silver"},
    "gold_shield": {"name": "Altın Kalkan", "block": 0.66, "cap": 0.35, "dur": 180, "weight": 5.5,
                    "needs": {"gold_alloy": 3, "leather": 1}, "st": "armor_bench", "special": "light_ward",
                    "mat": "gold"},
    "obsidian_shield": {"name": "Obsidyen Kalkan", "block": 0.8, "cap": 0.5, "dur": 300, "weight": 7.0,
                        "needs": {"polished_obsidian": 4, "steel_ingot": 1}, "st": "armor_bench",
                        "special": "fire_ward"},
    "rune_shield": {"name": "Rünlü Kalkan", "block": 0.82, "cap": 0.55, "dur": 340, "weight": 5.0,
                    "needs": {"star_alloy": 1, "refined_crystal": 2, "steel_ingot": 2}, "st": "crystal_table",
                    "special": "reflect", "mat": "star", "sockets": 1},
    "flame_shield": {"name": "Alev Kalkanı", "block": 0.7, "cap": 0.4, "dur": 240, "weight": 5.0,
                     "needs": {"steel_ingot": 3, "coal": 4, "ruby": 1}, "st": "armor_bench", "special": "fire_ward"},
    "frost_shield": {"name": "Ayaz Kalkanı", "block": 0.7, "cap": 0.4, "dur": 240, "weight": 5.0,
                     "needs": {"steel_ingot": 3, "ice_crystal": 3, "sapphire": 1}, "st": "armor_bench",
                     "special": "frost_counter"},
    "desert_buckler": {"name": "Çöl Kalkanı", "block": 0.6, "cap": 0.45, "dur": 180, "weight": 2.5,
                       "needs": {"leather": 2, "cactus_flesh": 2, "bronze_ingot": 1}, "st": "leather_bench",
                       "special": "parry_plus"},
}
OLD_SHIELD_EXTRA = {"wood_shield": {"cap": 0.15, "weight": 3.0}, "bronze_shield": {"cap": 0.3, "weight": 4.5},
                    "steel_shield": {"cap": 0.45, "weight": 6.0},
                    "crystal_shield": {"cap": 0.5, "weight": 4.0, "special": "reflect"}}
SHIELD_SPECIALS = {
    None: "",
    "shock_guard": "Bloklanan yıldırım hasarı tamamen söner.",
    "dark_ward": "Karanlık hasarına +%40 blok.",
    "light_ward": "Işık hasarına +%40 blok; bloklayınca kısa Kutsanma.",
    "fire_ward": "Ateş hasarına +%40 blok; yanmayı engeller.",
    "reflect": "Kusursuz savunmada hasarın %40'ı saldırana döner.",
    "frost_counter": "Bloklayınca saldıranı yavaşlatır.",
    "parry_plus": "Kusursuz savunma penceresi daha geniş.",
}

# ================================================================ zırh sınıfları ve setler
# malzeme: (ad, savunma, dayanıklılık, külçe, sınıf, kademe, nadirlik, özellikler)
NEW_ARMOR_MATERIALS = {
    "copper": ("Bakır", 1.6, 120, "copper_ingot", "medium", 0, 0, {"res_lightning": 0.04}),
    "iron": ("Demir", 2.4, 180, "iron_ingot", "heavy", 1, 0, {"res_phys": 0.02}),
    "silver": ("Gümüş", 2.6, 170, "silver_alloy", "medium", 2, 1, {"res_dark": 0.06}),
    "gold": ("Altın", 2.3, 150, "gold_alloy", "light", 2, 1, {"res_light": 0.06}),
    "diamond": ("Elmas", 4.6, 320, "diamond", "heavy", 3, 2, {"res_phys": 0.04}),
    "emerald": ("Zümrüt", 3.4, 240, "emerald", "medium", 3, 2, {"res_nature": 0.08}),
    "ruby": ("Yakut", 3.4, 240, "ruby", "medium", 3, 2, {"res_fire": 0.08}),
    "sapphire": ("Safir", 3.4, 240, "sapphire", "medium", 3, 2, {"res_ice": 0.08, "res_water": 0.04}),
    "amethyst": ("Ametist", 3.0, 220, "amethyst", "mage", 3, 2, {"res_crystal": 0.06, "res_dark": 0.04}),
    "obsidian": ("Obsidyen", 4.2, 300, "polished_obsidian", "heavy", 3, 2, {"res_fire": 0.06}),
}
OLD_ARMOR_CLASS = {"leather": "light", "bronze": "medium", "steel": "heavy", "crystal": "mage", "star": "heavy"}
ARMOR_CLASS = {
    "light": {"name": "Hafif", "move": 0.03, "weight": 0.6},
    "medium": {"name": "Orta", "move": 0.0, "weight": 1.0},
    "heavy": {"name": "Ağır", "move": -0.03, "weight": 1.6, "res_phys": 0.02},
    "mage": {"name": "Büyücü", "move": 0.0, "weight": 0.8, "mana": 6, "spell": 0.03},
}
# tam set (5 parça aynı malzeme) bonusları; sınıf setleri ve element setleri
SET_PIECES = ("helmet", "chest", "gloves", "pants", "boots")
CLASS_SET_BONUS = {
    "light": ({"move": 0.08, "dodge_cost": -0.25}, "Tam hafif set: +%8 hareket, kaçınma %25 daha az yorar"),
    "medium": ({"res_phys": 0.05, "res_ice": 0.05, "res_fire": 0.05}, "Tam orta set: +%5 fiziksel, ateş, buz direnci"),
    "heavy": ({"res_phys": 0.12, "def": 4}, "Tam ağır set: +%12 fiziksel direnç, +4 savunma"),
    "mage": ({"mana": 30, "spell": 0.1, "mana_regen": 0.3}, "Tam büyücü seti: +30 mana, +%10 büyü gücü, mana yenilenmesi"),
}
ELEMENT_SET_BONUS = {
    "ruby": ({"res_fire": 0.25}, "Tam ateş (yakut) seti: +%25 ateş direnci, yanmaz"),
    "sapphire": ({"res_ice": 0.25}, "Tam buz (safir) seti: +%25 soğuk/buz direnci"),
    "crystal": ({"res_crystal": 0.2, "spell_crystal": 0.25}, "Tam kristal seti: kristal büyüleri %25 güçlü"),
    "emerald": ({"res_nature": 0.25}, "Tam doğa (zümrüt) seti: +%25 doğa direnci, zehre dayanıklı"),
    "obsidian": ({"res_fire": 0.15, "res_phys": 0.05}, "Tam obsidyen seti: +%15 ateş, +%5 fiziksel direnç"),
}


def armor_class_of(item_id):
    info = ITEMS.get(item_id, {})
    return info.get("aclass") or OLD_ARMOR_CLASS.get(info.get("material"), "medium")


def set_bonuses(equipment):
    """Kuşanılmış zırhtan tam set bonusları: [(özellikler, açıklama)] ve parça sayıları {malzeme: n}."""
    counts = {}
    for s in ("head", "chest", "hands", "legs", "feet"):
        it = equipment.get(s)
        if it and ITEMS[it[0]].get("cat") == "armor" and ITEMS[it[0]].get("sub") in SET_PIECES and \
                (len(it) < 3 or it[2] > 0):
            m = ITEMS[it[0]].get("material")
            counts[m] = counts.get(m, 0) + 1
    out = []
    for m, n in counts.items():
        if n >= 5:
            cls = armor_class_of("%s_chest" % m) if "%s_chest" % m in ITEMS else "medium"
            out.append(CLASS_SET_BONUS[cls])
            if m in ELEMENT_SET_BONUS:
                out.append(ELEMENT_SET_BONUS[m])
    return out, counts


# ================================================================ kayıt
def _reg_item(iid, data):
    if iid not in ITEMS:
        data.setdefault("stack", 1)
        data.setdefault("price", data.get("value", 20))
        ITEMS[iid] = data


def _reg_recipe(rid, out, needs, station, t=4.0, n=1, hidden=False):
    if rid in RECIPE_BY_ID:
        return
    r = {"id": rid, "out": out, "n": n, "needs": needs, "station": station, "time": t}
    if hidden:
        r["hidden"] = True
        r["tier"] = 4 if "star" in rid else 3            # parşömenle öğrenme sırası (equipment ile aynı)
    RECIPES.append(r)                                    # v1.0.1 düzeltme: üretim penceresi RECIPES listesini gezer;
    RECIPE_BY_ID[rid] = r                                # yalnız RECIPE_BY_ID'ye eklenen tarifler menüde görünmüyordu


def register():
    if "heavy_crossbow" in ITEMS:
        return
    try:                                                # buz böceği buz kristali düşürür
        from .entities import SPECS
        SPECS["ice_beetle"].setdefault("drops", {}).setdefault("ice_crystal", 1)
    except ImportError:
        pass
    if len(EQ.RARITY) < 6:
        EQ.RARITY.append(UNIQUE)
    CATEGORY_NAMES.setdefault("ammo", "Mühimmat")
    for iid in ("ice_crystal",):                        # buz kristali (buzul biyomlarında ve Buz Böceğinden)
        if iid not in ITEMS:
            _reg_item(iid, {"name": "Buz Kristali", "cat": "material", "stack": 30, "material": True,
                            "desc": "Hiç erimeyen buz. Buz okları ve ayaz ekipmanında.", "value": 12})
            _reg_recipe("ice_crystal", "ice_crystal", {"winter_berry": 2, "crystal_shard": 1}, "crystal_table", 3.0)
    # eski silah türlerine yeni alanlar
    for wt, ex in OLD_TYPE_EXTRA.items():
        EQ.WEAPON_TYPES[wt].update(ex)
    for iid, info in ITEMS.items():
        if info.get("cat") == "weapon" and info.get("sub") in OLD_TYPE_EXTRA:
            ex = OLD_TYPE_EXTRA[info["sub"]]
            info.setdefault("weight", ex["weight"])
            info.setdefault("crit_mult", ex["crit_mult"])
            info.setdefault("special", ex["special"])
            if ex.get("two"):
                info.setdefault("two", True)
    # yeni yakın dövüş türleri × malzeme
    EQ.WEAPON_TYPES.update(NEW_WEAPON_TYPES)
    for mat in EQ.MELEE_MATERIALS:
        m = EQ.MATERIALS[mat]
        for wt, w in NEW_WEAPON_TYPES.items():
            iid = "%s_%s" % (mat, wt)
            _reg_item(iid, {"name": "%s %s" % (m["name"], w["name"]), "cat": "weapon", "sub": wt, "hold": True,
                            "damage": round(m["dmg"] * w["mult"], 1), "cd": w["cd"], "reach": w["reach"],
                            "crit": w["crit"], "crit_mult": w["crit_mult"], "dtype": w["dtype"],
                            "durability": m["dur"], "material": mat, "upgrade": 2 + m["tier"] // 2,
                            "repair": {m["ingot"]: 1}, "rarity": m["rarity"], "weight": w["weight"],
                            "two": w.get("two", False), "special": w["special"],
                            "value": 10 * (m["tier"] + 1) * w["ingots"], "desc": w["desc"],
                            "status": ("bleed", 0.2) if wt == "dual_daggers" else
                            (("stun", 0.12) if wt == "light_hammer" else None),
                            "pierce_armor": 1.0 if wt == "great_axe" else 0.0})
            needs = {m["ingot"]: w["ingots"], "wood": 1 if wt != "dual_daggers" else 0}
            needs = {k: v for k, v in needs.items() if v}
            if mat in ("crystal", "star"):
                needs["leather"] = 1
            _reg_recipe("w_" + iid, iid, needs, "weapon_bench", 5.0 + 2 * m["tier"], hidden=(mat == "star"))
    # uzak dövüş
    for iid, (nm, dmg, rng, cd, dur, needs, st, rar, mat, ammo) in NEW_RANGED.items():
        wt = "bow" if ammo == "arrow" else "crossbow"
        _reg_item(iid, {"name": nm, "cat": "weapon", "sub": wt, "hold": True, "damage": dmg, "cd": cd, "range": rng,
                        "crit": 0.1, "crit_mult": 2.0 if wt == "crossbow" else 1.9, "dtype": "pierce", "ammo": ammo,
                        "durability": dur, "material": mat, "upgrade": 3, "rarity": rar, "two": True,
                        "weight": {"short_bow": 1.0, "long_bow": 2.0, "light_crossbow": 3.0,
                                   "heavy_crossbow": 6.0, "repeater": 5.0}[iid],
                        "special": "charged" if wt == "bow" else "pierce_shot",
                        "repair": {"wood": 1} if mat == "wood" else {"steel_ingot": 1},
                        "value": 20 + dmg * 3, "ranged": True,
                        "desc": {"short_bow": "Hızlı ve hafif; kısa menzil.",
                                 "long_bow": "Yavaş çekiş, uzun menzil ve güçlü atış.",
                                 "light_crossbow": "Kolay kurulur; orta güç.",
                                 "heavy_crossbow": "Çok güçlü, çok yavaş; zırh deler.",
                                 "repeater": "Mekanik: çok hızlı art arda cıvata atar."}[iid]})
        _reg_recipe("w_" + iid, iid, needs, st, 6.0)
    for iid, t in THROWN.items():
        _reg_item(iid, {"name": t["name"], "cat": "weapon", "sub": "thrown", "hold": True, "stack": 20,
                        "damage": t["damage"], "range": t["range"], "cd": t["cd"], "crit": 0.12, "crit_mult": 1.8,
                        "dtype": t["dtype"], "thrown": True, "ranged": True, "status": t["status"], "weight": 0.3,
                        "value": 6, "desc": "Fırlatılır; isabet edince çoğu zaman yerden geri alınabilir."})
        _reg_recipe("w_" + iid, iid, t["needs"], "weapon_bench", 3.0, n=t["n"])
    for iid, w in BIOME_WEAPONS.items():
        _reg_item(iid, {"name": w["name"], "cat": "weapon", "sub": w["sub"], "hold": True, "damage": w["damage"],
                        "cd": w["cd"], "reach": w["reach"], "crit": w["crit"], "crit_mult": 1.9,
                        "dtype": w["dtype"], "durability": 260, "material": "steel", "upgrade": 3,
                        "repair": {"steel_ingot": 1}, "rarity": 2, "weight": 3.5, "props": w.get("props", {}),
                        "status": w.get("status"), "special": "biome", "value": 120, "desc": w["desc"],
                        "two": w["sub"] == "hammer"})
        _reg_recipe("w_" + iid, iid, w["needs"], "weapon_bench", 7.0)
    for iid, w in SPECIAL_MELEE.items():
        _reg_item(iid, {"name": w["name"], "cat": "weapon", "sub": w["sub"], "hold": True, "damage": w["damage"],
                        "cd": w["cd"], "reach": w["reach"], "crit": w["crit"], "crit_mult": 2.0, "dtype": w["dtype"],
                        "durability": 380, "material": "crystal", "upgrade": 4, "repair": {"refined_crystal": 1},
                        "rarity": w["rarity"], "weight": 3.0, "sockets": w.get("sockets", 0), "special": "riposte",
                        "value": 300, "desc": w["desc"]})
        _reg_recipe("w_" + iid, iid, w["needs"], w["st"], 9.0)
    # mühimmat
    for iid, (grp, nm, mult, rmult, dt, stt, pa, needs, n) in AMMO.items():
        _reg_item(iid, {"name": nm, "cat": "ammo", "stack": 60 if grp == "arrow" else 40, "sub": "ammo",
                        "ammo_group": grp, "ammo_mult": mult, "range_mult": rmult, "ammo_dtype": dt,
                        "status": stt, "pierce_armor": pa, "value": 2,
                        "desc": "%s için mühimmat.%s%s" % ("Yay" if grp == "arrow" else "Arbalet",
                                                          " %s hasarı." % DTYPES[dt] if dt else "",
                                                          " Etki: %s." % STATUS[stt[0]]["name"] if stt else "")})
        ITEMS[iid].setdefault("ammo_group", grp)
        ITEMS[iid].setdefault("ammo_mult", mult)
        ITEMS[iid].setdefault("range_mult", rmult)
        if needs:
            _reg_recipe("am_" + iid, iid, needs, "weapon_bench", 2.5, n=n)
    # kalkanlar
    for iid, ex in OLD_SHIELD_EXTRA.items():
        if iid in ITEMS:
            for k, v in ex.items():
                ITEMS[iid].setdefault(k, v)
    for iid, s in NEW_SHIELDS.items():
        _reg_item(iid, {"name": s["name"], "cat": "armor", "sub": "shield", "slot": "offhand", "block": s["block"],
                        "block_cap": s["cap"], "cap": s["cap"], "weight": s["weight"], "special": s["special"],
                        "defense": round(s["block"] * 4, 1), "durability": s["dur"],
                        "material": s.get("mat", "iron"), "upgrade": 3, "sockets": s.get("sockets", 0),
                        "repair": {next(iter(s["needs"])): 1}, "rarity": 1 if s["special"] else 0,
                        "value": 30 + int(s["block"] * 60),
                        "desc": "Blok %%%d, kapasite %%%d. %s" % (int(s["block"] * 100), int(s["cap"] * 100),
                                                                 SHIELD_SPECIALS.get(s["special"], ""))})
        _reg_recipe("a_" + iid, iid, s["needs"], s["st"], 5.0)
    # zırh: yeni malzemeler × 5 parça
    for mat, (nm, dfn, dur, ingot, cls, tier, rar, props) in NEW_ARMOR_MATERIALS.items():
        for pk, pc in EQ.ARMOR_PIECES.items():
            iid = "%s_%s" % (mat, pk)
            pr = dict(props)
            ac = ARMOR_CLASS[cls]
            if ac.get("mana"):
                pr["mana"] = ac["mana"]
                pr["spell"] = ac["spell"]
            _reg_item(iid, {"name": "%s %s" % (nm, pc["name"]), "cat": "armor", "sub": pk, "slot": pc["slot"],
                            "defense": round(pc["def"] * dfn, 1), "durability": dur, "material": mat,
                            "aclass": cls, "weight": round(pc["share"] * 1.2 * ac["weight"], 1),
                            "upgrade": 2 + tier // 2, "props": pr, "repair": {ingot: 1}, "rarity": rar,
                            "value": 10 * (tier + 1) * pc["share"],
                            "desc": "%s zırh parçası. 5 parça tam set bonusu verir." % ac["name"]})
            needs = {ingot: pc["share"] if ingot not in ("diamond", "emerald", "ruby", "sapphire", "amethyst")
                     else max(1, pc["share"] - 1)}
            if ingot in ("diamond", "emerald", "ruby", "sapphire", "amethyst"):
                needs["steel_ingot"] = 1
            needs["cloth" if cls == "mage" else "leather"] = 1
            _reg_recipe("a_" + iid, iid, needs, "armor_bench", 4.0 + 2 * tier)
    for mat, cls in OLD_ARMOR_CLASS.items():             # eski zırhlara sınıf ve ağırlık
        ac = ARMOR_CLASS[cls]
        for pk, pc in EQ.ARMOR_PIECES.items():
            iid = "%s_%s" % (mat, pk)
            if iid in ITEMS:
                ITEMS[iid].setdefault("aclass", cls)
                ITEMS[iid].setdefault("weight", round(pc["share"] * 1.2 * ac["weight"], 1))
                if ac.get("mana"):
                    ITEMS[iid].setdefault("props", {}).setdefault("mana", ac["mana"])
                    ITEMS[iid]["props"].setdefault("spell", ac["spell"])


register()


# ================================================================ oyun karışımı
class CombatExtMixin:
    """v1.1.0 Aşama A: oyuncu durum etkileri, element dirençleri, mühimmat seçimi, ağırlık, set bonusları."""

    def _init_combat_ext(self, data=None):
        data = data or {}
        self.pstatus = {k: list(v) for k, v in (data.get("pstatus") or {}).items() if k in STATUS}
        self.ammo_sel = dict(data.get("ammo_sel") or {})

    def combat_ext_dump(self):
        return {"pstatus": self.pstatus, "ammo_sel": self.ammo_sel}

    # -------------------------------------------------- dirençler
    def set_stat(self, key):
        bon, _ = set_bonuses(self.equipment)
        return sum(b[0].get(key, 0.0) for b in bon)

    def resist_type(self, dtype):
        key = res_key(dtype)
        v = self.stat(key) + self.set_stat(key)
        if key in LEGACY_RES:
            v += 0.5 * self.stat(LEGACY_RES[key])
        v += status_mods(self.pstatus)["res"]
        if hasattr(self, "buff_value"):
            v += self.buff_value(key)                            # büyü kalkanları / zırhları
        if key == "res_phys" and hasattr(self, "spec_bonus"):
            v += self.spec_bonus("res_phys")                     # Savunma uzmanlığı
        return clamp_res(v)

    def resist_table(self):
        return {k: self.resist_type("physical" if k == "res_phys" else k[4:]) for k in RES_KEYS}

    # -------------------------------------------------- ağırlık ve hareket
    def gear_weight(self):
        w = 0.0
        for s, it in self.equipment.items():
            if it and s not in EQ.SPARE_SLOTS:
                w += ITEMS[it[0]].get("weight", 0.0)
        it, _ = self.weapon()
        if it:
            w += ITEMS[it].get("weight", 0.0)
        return w

    def ext_move_bonus(self):
        """Hafif zırh hızlandırır, yük 12 kg üstünde yavaşlatır; durum etkileri."""
        m = 0.0
        for s in ("head", "chest", "hands", "legs", "feet"):
            it = self.equipment.get(s)
            if it:
                m += ARMOR_CLASS.get(armor_class_of(it[0]), {}).get("move", 0.0) / 5.0
        m += self.set_stat("move")
        m -= max(0.0, self.gear_weight() - 12.0) * 0.012
        sm = status_mods(self.pstatus)
        if sm["stop"]:
            return -1.0
        if sm["slow"] < 1.0:
            m -= 1.0 - sm["slow"]
        return m

    def two_handed(self):
        it, _ = self.weapon()
        return bool(it and ITEMS[it].get("two"))

    def can_act(self):
        """Donma / sersemleme sırasında saldırı ve eşya kullanımı yok."""
        if status_mods(self.pstatus, self.rng)["noact"]:
            self.floater(self.player.x, self.player.y + 36, "Hareket edemiyorsun!")
            return False
        return True

    # -------------------------------------------------- durum etkileri (oyuncu)
    def add_status(self, sid, dur=None, power=1.0, source=None):
        sp = STATUS[sid]
        res = self.resist_type(sp["dtype"]) if sp.get("dtype") else 0.0
        if sid == "burn" and self._shield_special() == "fire_ward" and self.blocking:
            return "resisted"
        r = apply_status(self.pstatus, sid, dur, power, res)
        if r in ("on", "stack"):
            self.floater(self.player.x, self.player.y + 46, sp["name"])
        return r

    def cure_by_item(self, item_id):
        """İksir/bandaj/panzehir durum etkilerini de temizler (STATUS["cure"])."""
        done = [s for s in list(self.pstatus) if item_id in STATUS[s].get("cure", ())]
        for s in done:
            del self.pstatus[s]
        if item_id in ("cure_potion", "purify_potion"):
            self.cure_status(kind="debuff")
            for s in ("poison", "burn", "bleed", "shock", "drain"):
                self.pstatus.pop(s, None)
        return done

    def cure_status(self, sid=None, kind=None):
        for s in list(self.pstatus):
            if (sid is None or s == sid) and (kind is None or STATUS[s]["kind"] == kind):
                del self.pstatus[s]

    def status_tick_player(self, dt):
        if not self.pstatus:
            return
        p = self.player
        moving = bool(getattr(p, "moving", False))
        out = tick_status(self.pstatus, dt, moving)
        for d, n in out["dmg"].items():
            if n > 0 and p.health > 0:
                p.health = max(0.0, p.health - n)
                p.last_damage = DTYPES.get(d, d) + " etkisi"
        if out["heal"] > 0:
            p.health = min(p.max_health, p.health + out["heal"] * status_mods(self.pstatus)["heal"])
        if out["stamina"] > 0:
            self.health.stamina = max(0.0, self.health.stamina - out["stamina"])
        if out["mana"] > 0 and hasattr(self, "mana"):
            self.mana = max(0.0, self.mana - out["mana"])

    def _shield_special(self):
        sh = self.equipment.get("offhand")
        return ITEMS[sh[0]].get("special") if sh and ITEMS[sh[0]].get("sub") == "shield" else None

    # -------------------------------------------------- mühimmat
    def ammo_group_items(self, group):
        return [iid for iid, a in AMMO.items() if a[0] == group and self.inventory.count(iid) > 0]

    def pick_ammo(self, group):
        sel = self.ammo_sel.get(group)
        if sel and self.inventory.count(sel) > 0:
            return sel
        have = self.ammo_group_items(group)
        return have[0] if have else None

    def cycle_ammo(self, group):
        have = self.ammo_group_items(group)
        if not have:
            self.msg("Mühimmat yok.", 1.5)
            return None
        cur = self.pick_ammo(group)
        i = (have.index(cur) + 1) % len(have) if cur in have else 0
        self.ammo_sel[group] = have[i]
        self.msg("Mühimmat: %s (%d)" % (ITEMS[have[i]]["name"], self.inventory.count(have[i])), 1.8)
        return have[i]

    # -------------------------------------------------- düşmana etki
    def apply_enemy_status(self, tgt, sid, chance=1.0, power=1.0, dur=None):
        if sid is None or self.rng.random() >= chance:
            return None
        sts = tgt.__dict__.setdefault("st", {})
        res = enemy_res(tgt.spec, getattr(tgt, "kind", ""), STATUS[sid].get("dtype", "physical")) \
            if STATUS[sid].get("dtype") else 0.0
        r = apply_status(sts, sid, dur, power, res, boss=getattr(tgt, "is_boss", False))
        if r in ("on", "stack", "neutral"):
            self.floater(tgt.x, tgt.y + 44, STATUS[sid]["name"] if r != "neutral" else "Isı değişimi!")
        return r

    def enemy_status_tick(self, a, dt):
        """Canlı/boss üzerindeki etkiler: süreli hasar ve hareket kısıtı. True: öldü."""
        sts = a.__dict__.get("st")
        if not sts:
            return False
        out = tick_status(sts, dt, abs(getattr(a, "vx", 0)) + abs(getattr(a, "vy", 0)) > 1)
        dmg = sum(n * max(0.0, 1.0 - enemy_res(a.spec, getattr(a, "kind", ""), d)) for d, n in out["dmg"].items())
        if dmg > 0:
            a.hp -= dmg
            if a.hp <= 0:
                return True
        if out["heal"] > 0:
            a.hp += out["heal"]
        return False


def enemy_move_mods(a):
    sts = a.__dict__.get("st")
    if not sts:
        return None
    return status_mods(sts)
