"""v1.1.0 Aşama B: mana ve aktif büyü sistemi.

- Mana: en çok 60 (+ekipman "mana", büyücü seti), saniyede 2.5 yenilenir (+"mana_regen"). Her büyünün mana
  maliyeti ve bekleme süresi var; mana sınırlı olduğu için sürekli büyü yapılamaz.
- 8 element × 6 büyü = 48 büyü (SPELLS). Başlangıçta hiçbiri bilinmez.
- Öğrenme: element büyü kitapları (üretim, köy tüccarı, görev ödülü), Eski Büyü Parşömeni (kazı ve harabe
  ganimeti), boss ganimeti, büyü araştırması (Kristal Masa), Gizemli Sunak (keşif alanı). Öğrenilen büyü kalıcıdır.
- Gelişim: her büyü kullanıldıkça deneyim kazanır (en çok 5. seviye). Her seviyede oyuncu SUNULAN İKİ
  geliştirmeden birini seçer (uzmanlaşma: hepsi alınamaz). Element ustalığı (öğrenilen seviyelerin toplamı) o
  elementin büyülerini güçlendirir.
- Kombinasyonlar (STATUS etkileşimleriyle, çarpan en çok ×1.5): Su+Yıldırım (ıslak hedefe ×1.5),
  Su+Buz (ıslak hedef kesin donar, süre ×1.5), Doğa+Ateş (köklü/zehirli hedef ×1.4 yanar), Ateş↔Buz (söner),
  Işık↔Karanlık (lanetli hedefe ışık ×1.4 ve lanet kalkar; kutsanmış hedefe karanlık ×0.7),
  Kristal + herhangi bir element etkisi (etkisi olan hedefe kristal ×1.25)."""

import math

from .items import ITEMS, CATEGORY_NAMES
from .recipes import RECIPES, RECIPE_BY_ID
from .combat_ext import STATUS, DTYPES, apply_status, status_mods, enemy_multiplier

ELEMENTS = {
    "fire": ("Ateş", (1.0, 0.45, 0.15)), "ice": ("Buz", (0.6, 0.85, 1.0)),
    "lightning": ("Yıldırım", (1.0, 0.95, 0.35)), "water": ("Su", (0.35, 0.6, 1.0)),
    "nature": ("Doğa", (0.4, 0.85, 0.35)), "light": ("Işık", (1.0, 0.97, 0.75)),
    "dark": ("Karanlık", (0.55, 0.3, 0.75)), "crystal": ("Kristal", (0.75, 0.55, 1.0)),
}
EL_ORDER = ("fire", "ice", "lightning", "water", "nature", "light", "dark", "crystal")

# tür: bolt (mermi), cone (ön koni), ring (çevre çemberi), area (hedef noktada alan), zone (kalıcı alan),
#      heal, ward (hasar emen kalkan), buff (süreli güçlendirme), cleanse, chain (zincir), drain (can emme mermisi)
# dmg · cost · cd · rng (menzil) · r (yarıçap/uzunluk) · dur (etki/alan süresi) · st: (etki, ihtimal) · tier (öğrenme)
SPELLS = {
    # ---- Ateş
    "fireball": ("fire", "Ateş Topu", "bolt", {"dmg": 14, "cost": 12, "cd": 1.0, "rng": 300, "st": ("burn", 0.5),
                                               "tier": 1}),
    "flame_wave": ("fire", "Alev Dalgası", "cone", {"dmg": 12, "cost": 18, "cd": 3.0, "r": 120, "st": ("burn", 0.6),
                                                    "tier": 1}),
    "fire_ring": ("fire", "Ateş Çemberi", "ring", {"dmg": 16, "cost": 22, "cd": 5.0, "r": 90, "st": ("burn", 0.7),
                                                   "tier": 2}),
    "flaming_weapon": ("fire", "Alevli Silah", "buff", {"cost": 20, "cd": 20.0, "dur": 30.0,
                                                        "buff": {"weapon_el": "fire", "weapon_st": ("burn", 0.35)},
                                                        "tier": 2}),
    "fire_shield": ("fire", "Ateş Kalkanı", "ward", {"cost": 24, "cd": 18.0, "dur": 12.0, "ward": 30,
                                                     "buff": {"res_fire": 0.3, "thorns": ("burn", 1.0)}, "tier": 3}),
    "flame_burst": ("fire", "Alev Patlaması", "area", {"dmg": 30, "cost": 34, "cd": 8.0, "rng": 240, "r": 70,
                                                       "st": ("burn", 0.9), "tier": 3}),
    # ---- Buz
    "ice_bolt": ("ice", "Buz Oku", "bolt", {"dmg": 11, "cost": 10, "cd": 0.9, "rng": 300, "st": ("slow", 0.6),
                                            "tier": 1}),
    "ice_lance": ("ice", "Buz Mızrağı", "bolt", {"dmg": 24, "cost": 20, "cd": 2.6, "rng": 340, "pierce": 2,
                                                 "st": ("slow", 0.5), "tier": 2}),
    "frost_wave": ("ice", "Donma Dalgası", "cone", {"dmg": 10, "cost": 20, "cd": 4.0, "r": 120,
                                                    "st": ("freeze", 0.45), "tier": 2}),
    "ice_shield": ("ice", "Buz Kalkanı", "ward", {"cost": 20, "cd": 16.0, "dur": 12.0, "ward": 35,
                                                  "buff": {"res_ice": 0.3, "thorns": ("slow", 1.0)}, "tier": 1}),
    "freezing_field": ("ice", "Dondurucu Alan", "zone", {"dmg": 4, "cost": 30, "cd": 10.0, "rng": 220, "r": 80,
                                                         "dur": 5.0, "st": ("slow", 1.0), "tier": 3}),
    "ice_armor": ("ice", "Buz Zırhı", "buff", {"cost": 26, "cd": 25.0, "dur": 30.0,
                                               "buff": {"def": 6, "res_ice": 0.2, "res_fire": -0.1}, "tier": 3}),
    # ---- Yıldırım
    "spark": ("lightning", "Elektrik Oku", "bolt", {"dmg": 10, "cost": 9, "cd": 0.7, "rng": 320,
                                                    "st": ("shock", 0.5), "tier": 1}),
    "thunder_strike": ("lightning", "Yıldırım Darbesi", "area", {"dmg": 26, "cost": 28, "cd": 6.0, "rng": 260,
                                                                 "r": 50, "st": ("stun", 0.5), "tier": 2}),
    "chain_lightning": ("lightning", "Zincirleme Yıldırım", "chain", {"dmg": 16, "cost": 26, "cd": 4.0, "rng": 260,
                                                                     "jumps": 3, "st": ("shock", 0.6), "tier": 3}),
    "electric_field": ("lightning", "Elektrik Alanı", "zone", {"dmg": 6, "cost": 28, "cd": 10.0, "rng": 200,
                                                               "r": 75, "dur": 5.0, "st": ("shock", 0.4),
                                                               "tier": 2}),
    "lightning_shield": ("lightning", "Yıldırım Kalkanı", "ward", {"cost": 22, "cd": 16.0, "dur": 12.0, "ward": 25,
                                                                   "buff": {"res_lightning": 0.3,
                                                                            "thorns": ("shock", 1.0)}, "tier": 1}),
    "storm_strike": ("lightning", "Hızlandırılmış Elektrik Saldırısı", "buff",
                     {"cost": 24, "cd": 22.0, "dur": 20.0, "buff": {"atk_speed": 0.25, "weapon_el": "lightning",
                                                                   "weapon_st": ("shock", 0.3)}, "tier": 3}),
    # ---- Su
    "water_blast": ("water", "Su Darbesi", "cone", {"dmg": 8, "cost": 12, "cd": 2.0, "r": 100, "st": ("wet", 1.0),
                                                    "push": 40, "tier": 1}),
    "water_bolt": ("water", "Su Oku", "bolt", {"dmg": 11, "cost": 9, "cd": 0.8, "rng": 300, "st": ("wet", 0.9),
                                               "tier": 1}),
    "tidal_wave": ("water", "Su Dalgası", "cone", {"dmg": 18, "cost": 28, "cd": 6.0, "r": 160, "st": ("wet", 1.0),
                                                   "push": 70, "tier": 3}),
    "water_shield": ("water", "Su Kalkanı", "ward", {"cost": 20, "cd": 16.0, "dur": 12.0, "ward": 30,
                                                     "buff": {"res_fire": 0.25, "res_water": 0.3}, "tier": 2}),
    "healing_water": ("water", "İyileştirici Su", "heal", {"heal": 28, "cost": 24, "cd": 10.0, "cleanse": ("burn",),
                                                           "tier": 2}),
    "pressure_jet": ("water", "Basınçlı Su", "bolt", {"dmg": 26, "cost": 24, "cd": 3.0, "rng": 220, "pierce": 3,
                                                      "st": ("wet", 1.0), "tier": 3}),
    # ---- Doğa
    "root_bind": ("nature", "Kök Bağlama", "area", {"dmg": 4, "cost": 16, "cd": 6.0, "rng": 240, "r": 45,
                                                    "st": ("root", 1.0), "tier": 1}),
    "vine_lash": ("nature", "Sarmaşık Saldırısı", "cone", {"dmg": 12, "cost": 14, "cd": 2.0, "r": 110,
                                                           "st": ("poison", 0.5), "tier": 1}),
    "natural_heal": ("nature", "Doğal İyileştirme", "heal", {"heal": 10, "cost": 18, "cd": 12.0,
                                                             "self_st": ("regen", 8.0), "tier": 2}),
    "bark_shield": ("nature", "Bitki Kalkanı", "ward", {"cost": 20, "cd": 16.0, "dur": 14.0, "ward": 40,
                                                        "buff": {"res_nature": 0.3, "res_phys": 0.08}, "tier": 2}),
    "thorn_field": ("nature", "Dikenli Alan", "zone", {"dmg": 5, "cost": 26, "cd": 10.0, "rng": 200, "r": 80,
                                                       "dur": 6.0, "st": ("bleed", 0.5), "tier": 3}),
    "nature_weapon": ("nature", "Doğanın Gücü", "buff", {"cost": 20, "cd": 20.0, "dur": 30.0,
                                                         "buff": {"weapon_el": "nature", "weapon_st": ("poison", 0.35),
                                                                  "dmg": 0.1}, "tier": 3}),
    # ---- Işık
    "light_bolt": ("light", "Işık Oku", "bolt", {"dmg": 12, "cost": 10, "cd": 0.9, "rng": 320, "tier": 1}),
    "light_burst": ("light", "Işık Patlaması", "ring", {"dmg": 12, "cost": 20, "cd": 6.0, "r": 110,
                                                        "st": ("blind", 0.7), "tier": 2}),
    "light_shield": ("light", "Koruyucu Işık Kalkanı", "ward", {"cost": 24, "cd": 18.0, "dur": 12.0, "ward": 35,
                                                                "self_st": ("bless", 12.0),
                                                                "buff": {"res_dark": 0.3}, "tier": 2}),
    "purify": ("light", "Arındırma", "cleanse", {"cost": 18, "cd": 12.0, "tier": 1}),
    "holy_heal": ("light", "İyileştirme", "heal", {"heal": 35, "cost": 30, "cd": 14.0, "tier": 2}),
    "smite": ("light", "Kutsal Darbe", "bolt", {"dmg": 18, "cost": 20, "cd": 2.5, "rng": 300, "vs_dark": 2.0,
                                                "tier": 3}),
    # ---- Karanlık
    "shadow_bolt": ("dark", "Gölge Oku", "bolt", {"dmg": 13, "cost": 11, "cd": 1.0, "rng": 300,
                                                  "st": ("weaken", 0.5), "tier": 1}),
    "dark_wave": ("dark", "Karanlık Dalga", "cone", {"dmg": 14, "cost": 20, "cd": 4.0, "r": 130,
                                                     "st": ("curse", 0.6), "tier": 2}),
    "shadow_field": ("dark", "Gölge Alanı", "zone", {"dmg": 5, "cost": 28, "cd": 10.0, "rng": 200, "r": 80,
                                                     "dur": 6.0, "st": ("drain", 0.6), "tier": 3}),
    "life_drain": ("dark", "Enerji Emme", "drain", {"dmg": 12, "cost": 16, "cd": 3.0, "rng": 260, "leech": 0.5,
                                                    "tier": 2}),
    "dark_shield": ("dark", "Karanlık Kalkan", "ward", {"cost": 22, "cd": 16.0, "dur": 12.0, "ward": 30,
                                                        "buff": {"res_light": 0.3, "res_dark": 0.2,
                                                                 "thorns": ("weaken", 1.0)}, "tier": 1}),
    "dark_bind": ("dark", "Karanlık Bağlama", "area", {"dmg": 8, "cost": 24, "cd": 8.0, "rng": 240, "r": 45,
                                                       "st": ("root", 1.0), "st2": ("weaken", 1.0), "tier": 3}),
    # ---- Kristal
    "crystal_shard": ("crystal", "Kristal Mermi", "bolt", {"dmg": 13, "cost": 11, "cd": 0.9, "rng": 320,
                                                           "tier": 1}),
    "crystal_spikes": ("crystal", "Kristal Dikenler", "area", {"dmg": 20, "cost": 22, "cd": 5.0, "rng": 240,
                                                               "r": 60, "st": ("bleed", 0.5), "tier": 2}),
    "crystal_shield": ("crystal", "Kristal Kalkan", "ward", {"cost": 24, "cd": 18.0, "dur": 14.0, "ward": 45,
                                                             "buff": {"res_crystal": 0.3}, "tier": 2}),
    "crystal_armor": ("crystal", "Kristal Zırh", "buff", {"cost": 28, "cd": 25.0, "dur": 30.0,
                                                          "buff": {"def": 8, "res_phys": 0.1}, "tier": 3}),
    "energy_reflect": ("crystal", "Enerji Yansıtma", "buff", {"cost": 26, "cd": 20.0, "dur": 8.0,
                                                              "buff": {"reflect": 0.4}, "tier": 3}),
    "crystal_burst": ("crystal", "Kristal Patlaması", "ring", {"dmg": 24, "cost": 32, "cd": 8.0, "r": 120,
                                                               "tier": 3}),
}
MAX_LEVEL = 5
XP_PER_LEVEL = (0, 6, 16, 30, 50)            # seviye 2..5 için gereken toplam kullanım
# geliştirme seçenekleri: (kimlik, ad, uygun türler)
UPGRADES = {
    "dmg": ("Hasar +%20", ("bolt", "cone", "ring", "area", "zone", "chain", "drain")),
    "cost": ("Mana maliyeti -%15", None),
    "rng": ("Menzil +%25", ("bolt", "area", "zone", "chain", "drain")),
    "area": ("Etki alanı +%20", ("cone", "ring", "area", "zone")),
    "dur": ("Etki süresi +%30", ("ward", "buff", "zone")),
    "cd": ("Bekleme süresi -%15", None),
    "extra": ("Ek etki (+%20 etki ihtimali / ek sıçrama)", ("bolt", "cone", "ring", "area", "zone", "chain")),
    "def": ("Kalkan gücü +%30", ("ward",)),
    "heal": ("İyileştirme +%25", ("heal",)),
}
QUICK_SLOTS = 4
BASE_MANA = 60.0
BASE_MANA_REGEN = 2.5


def spell_el(sid):
    return SPELLS[sid][0]


def upgrade_choices(sid, level):
    """Bu seviyede sunulan iki seçenek (deterministik)."""
    typ = SPELLS[sid][2]
    pool = [u for u, (_, types) in UPGRADES.items() if types is None or typ in types]
    seed = sum(ord(c) for c in sid) * 7 + level * 13
    a = pool[seed % len(pool)]
    b = pool[(seed // 3 + 1) % len(pool)]
    if b == a:
        b = pool[(pool.index(a) + 1) % len(pool)]
    return [a, b]


def spell_value(sid, key, ups, mastery=0):
    """Geliştirmelerle birlikte büyünün bir değeri."""
    d = SPELLS[sid][3]
    v = d.get(key, 0)
    n = ups.count
    if key == "dmg":
        v *= (1 + 0.2 * n("dmg")) * (1 + 0.03 * mastery)
    elif key == "cost":
        v *= 0.85 ** n("cost")
    elif key == "rng":
        v *= 1 + 0.25 * n("rng")
    elif key == "r":
        v *= 1 + 0.2 * n("area")
    elif key == "dur":
        v *= 1 + 0.3 * n("dur")
    elif key == "cd":
        v *= 0.85 ** n("cd")
    elif key == "ward":
        v *= (1 + 0.3 * n("def")) * (1 + 0.03 * mastery)
    elif key == "heal":
        v *= (1 + 0.25 * n("heal")) * (1 + 0.03 * mastery)
    elif key == "jumps":
        v += n("extra")
    return v


# ---------------------------------------------------------------- öğrenme eşyaları
BOOK_NAMES = {el: "%s Büyü Kitabı" % nm for el, (nm, _) in ELEMENTS.items()}
BOOK_NEEDS = {"fire": {"paper": 3, "coal": 2, "ruby": 1}, "ice": {"paper": 3, "ice_crystal": 2, "sapphire": 1},
              "lightning": {"paper": 3, "copper_ingot": 2, "gold_ingot": 1},
              "water": {"paper": 3, "bowl_water": 2, "sapphire": 1},
              "nature": {"paper": 3, "healing_herb": 2, "emerald": 1},
              "light": {"paper": 3, "glow_mushroom": 2, "gold_ingot": 1},
              "dark": {"paper": 3, "obsidian": 2, "amethyst": 1},
              "crystal": {"paper": 3, "refined_crystal": 2, "amethyst": 1}}
MANA_POTIONS = {
    "mana_potion": {"name": "Mana İksiri", "mana": 50, "needs": {"glow_mushroom": 1, "crystal_shard": 1,
                                                              "wooden_bowl": 1},
                    "desc": "Anında 50 mana. Mana iksirleri 15 sn arayla içilebilir."},
    "greater_mana_potion": {"name": "Büyük Mana İksiri", "mana": 110, "needs": {"refined_crystal": 1,
                                                                              "glow_mushroom": 2, "wooden_bowl": 1},
                            "desc": "Anında 110 mana."},
    "arcane_potion": {"name": "Büyü Gücü İksiri", "buff": ("spell", 0.25, 60), "group": "combat",
                      "needs": {"amethyst": 1, "glow_mushroom": 1, "wooden_bowl": 1},
                      "desc": "60 sn büyüler %25 daha güçlü."},
}


def register():
    if "spellbook_fire" in ITEMS:
        return
    from . import equipment as EQ
    CATEGORY_NAMES.setdefault("magic", "Büyü")
    if "paper" not in ITEMS:
        ITEMS["paper"] = {"name": "Kâğıt", "cat": "material", "stack": 50, "material": True, "price": 3,
                          "desc": "Lif ve sudan yapılır. Büyü kitaplarında."}
        RECIPES.append({"id": "paper", "out": "paper", "n": 3, "needs": {"fiber": 3, "bowl_water": 1},
                        "station": "workbench", "time": 2.0})
        RECIPE_BY_ID["paper"] = RECIPES[-1]
    for el, nm in BOOK_NAMES.items():
        iid = "spellbook_" + el
        ITEMS[iid] = {"name": nm, "cat": "magic", "stack": 5, "price": 80, "spellbook": el, "rarity": 2,
                      "desc": "Okuyunca %s büyülerinden henüz bilmediğin birini öğrenirsin (önce temel "
                              "büyüler)." % ELEMENTS[el][0]}
        r = {"id": "sb_" + el, "out": iid, "n": 1, "needs": BOOK_NEEDS[el], "station": "alchemy", "time": 6.0}
        RECIPES.append(r)
        RECIPE_BY_ID[r["id"]] = r
    ITEMS["spell_scroll"] = {"name": "Eski Büyü Parşömeni", "cat": "magic", "stack": 10, "price": 60,
                             "spellscroll": True, "rarity": 2,
                             "desc": "Antik bir büyü yazılı. Okuyunca rastgele bir elementten temel ya da orta "
                                     "seviye bir büyü öğrenirsin."}
    ITEMS["arcane_tome"] = {"name": "Kadim Büyü Cildi", "cat": "magic", "stack": 1, "price": 300, "spelltome": True,
                            "rarity": 4, "desc": "Boss ganimeti. Bilmediğin en ileri büyülerden birini öğretir."}
    for iid, pt in MANA_POTIONS.items():
        EQ.POTIONS[iid] = pt
        ITEMS[iid] = {"name": pt["name"], "cat": "potion", "stack": 5, "desc": pt["desc"], "potion": True,
                      "returns": "wooden_bowl", "sub": "potion", "value": 30, "price": 30}
        r = {"id": "p_" + iid, "out": iid, "n": 1, "needs": pt["needs"], "station": "alchemy", "time": 4.0}
        RECIPES.append(r)
        RECIPE_BY_ID[r["id"]] = r
    # büyü araştırması: Kristal Masada mana kristali + kâğıt → bir sonraki büyü (parşömen olarak)
    r = {"id": "research_spell", "out": "spell_scroll", "n": 1,
         "needs": {"refined_crystal": 2, "paper": 4, "glow_mushroom": 2}, "station": "crystal_table", "time": 10.0}
    RECIPES.append(r)
    RECIPE_BY_ID[r["id"]] = r


register()


def combo_mult(sts, el):
    """Element kombinasyonları: hedefin üzerindeki etkilere göre çarpan (en çok ×1.5) ve yan etkiler."""
    k = 1.0
    if not sts:
        return k
    if el == "lightning" and "wet" in sts:
        k *= 1.5
    if el == "fire" and ("root" in sts or "poison" in sts):
        k *= 1.4
    if el == "light" and "curse" in sts:
        k *= 1.4
    if el == "dark" and "bless" in sts:
        k *= 0.7
    if el == "crystal" and any(s in sts for s in ("burn", "freeze", "slow", "shock", "wet", "poison", "curse")):
        k *= 1.25
    return min(1.5, k)


class MagicMixin:
    """Mana, öğrenilen büyüler, büyü seviyeleri ve geliştirmeleri, hızlı yuvalar, aktif kalkan/güçlendirme."""

    def _init_magic(self, data=None):
        d = data or {}
        self.mana = float(d.get("mana", BASE_MANA))
        self.spells = {k: {"lvl": int(v.get("lvl", 1)), "xp": int(v.get("xp", 0)),
                           "ups": list(v.get("ups", [])), "pending": int(v.get("pending", 0))}
                       for k, v in (d.get("spells") or {}).items() if k in SPELLS}
        self.quick = [q if q in self.spells else None for q in (d.get("quick") or [None] * QUICK_SLOTS)]
        self.quick += [None] * (QUICK_SLOTS - len(self.quick))
        self.spell_cd = {}
        self.ward = [0.0, 0.0]                      # [kalan emme, kalan süre]
        self.spell_buffs = {}                       # büyü kimliği -> [kalan süre, etkiler]
        self.spell_zones = []
        self.mana_cd = 0.0

    def magic_dump(self):
        return {"mana": round(self.mana, 1), "spells": self.spells, "quick": self.quick}

    # ------------------------------------------------ mana
    def max_mana(self):
        from .combat_ext import set_bonuses
        bon, _ = set_bonuses(self.equipment)
        return BASE_MANA + self.stat("mana") + sum(b[0].get("mana", 0) for b in bon) + \
            4 * self.mastery_total() / 5.0

    def mana_regen(self):
        from .combat_ext import set_bonuses
        bon, _ = set_bonuses(self.equipment)
        return BASE_MANA_REGEN * (1 + self.stat("mana_regen") + sum(b[0].get("mana_regen", 0) for b in bon))

    def spell_power(self, el):
        from .combat_ext import set_bonuses
        bon, _ = set_bonuses(self.equipment)
        k = 1 + self.stat("spell") + self.stat("spell_" + el) + sum(b[0].get("spell", 0) + b[0].get("spell_" + el, 0)
                                                                     for b in bon)
        it, _ = self.weapon()
        if it and ITEMS[it].get("sub") == "staff":
            k += 0.15                               # asa: büyülü silah kullanımı
        if hasattr(self, "_weapon_runes"):
            k += self._weapon_runes().get("spell", 0.0)            # Mana rünü (silah)
        return k

    def magic_tick(self, dt):
        mm = self.max_mana()
        self.mana = min(mm, self.mana + self.mana_regen() * dt)
        self.mana_cd = max(0.0, self.mana_cd - dt)
        for k in list(self.spell_cd):
            self.spell_cd[k] -= dt
            if self.spell_cd[k] <= 0:
                del self.spell_cd[k]
        if self.ward[1] > 0:
            self.ward[1] -= dt
            if self.ward[1] <= 0:
                self.ward = [0.0, 0.0]
        for k in list(self.spell_buffs):
            self.spell_buffs[k][0] -= dt
            if self.spell_buffs[k][0] <= 0:
                del self.spell_buffs[k]
                self.msg("%s sona erdi." % SPELLS[k][1], 1.5)

    def buff_value(self, key, default=0.0):
        v = default
        for t, fx in self.spell_buffs.values():
            if key in fx:
                x = fx[key]
                if isinstance(x, (int, float)):
                    v += x
                else:
                    v = x
        return v

    # ------------------------------------------------ öğrenme
    def mastery(self, el):
        return sum(s["lvl"] for k, s in self.spells.items() if spell_el(k) == el)

    def mastery_total(self):
        return sum(s["lvl"] for s in self.spells.values())

    def learn_spell(self, sid, source=""):
        if sid not in SPELLS or sid in self.spells:
            return False
        self.spells[sid] = {"lvl": 1, "xp": 0, "ups": [], "pending": 0}
        if None in self.quick:
            self.quick[self.quick.index(None)] = sid
        self.msg("Yeni büyü öğrendin: %s (%s)%s" % (SPELLS[sid][1], ELEMENTS[spell_el(sid)][0],
                                                   " — " + source if source else ""), 3.5)
        if hasattr(self, "journal_event"):
            self.journal_event("Büyü öğrenildi: %s" % SPELLS[sid][1])
        self.sound("discover")
        return True

    def next_spell(self, el=None, max_tier=3, highest=False):
        cand = [k for k, v in SPELLS.items() if k not in self.spells and (el is None or v[0] == el)
                and v[3]["tier"] <= max_tier]
        if not cand:
            return None
        t = (max if highest else min)(SPELLS[k][3]["tier"] for k in cand)
        cand = [k for k in cand if SPELLS[k][3]["tier"] == t]
        return cand[self.rng.randrange(len(cand))]

    def read_magic_item(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        info = ITEMS[s[0]]
        if info.get("spellbook"):
            sid = self.next_spell(info["spellbook"])
            src = info["name"]
        elif info.get("spellscroll"):
            sid = self.next_spell(None, max_tier=2)
            src = info["name"]
        elif info.get("spelltome"):
            sid = self.next_spell(None, max_tier=3, highest=True)
            src = info["name"]
        else:
            return False
        if sid is None:
            self.msg("Bu kaynaktaki bütün büyüleri zaten biliyorsun.", 2.5)
            return False
        self.inventory.remove_from_slot(slot_idx, 1)
        return self.learn_spell(sid, src)

    # ------------------------------------------------ gelişim
    def gain_spell_xp(self, sid):
        s = self.spells.get(sid)
        if not s or s["lvl"] >= MAX_LEVEL:
            return
        s["xp"] += 1
        while s["lvl"] < MAX_LEVEL and s["xp"] >= XP_PER_LEVEL[s["lvl"]]:
            s["lvl"] += 1
            s["pending"] += 1
            self.msg("%s %d. seviyeye çıktı! Büyü Kitabı'ndan bir geliştirme seç." % (SPELLS[sid][1], s["lvl"]), 3)

    def choose_upgrade(self, sid, up):
        s = self.spells.get(sid)
        if not s or s["pending"] <= 0:
            return False
        if up not in upgrade_choices(sid, s["lvl"] - s["pending"] + 1):
            return False
        s["ups"].append(up)
        s["pending"] -= 1
        return True

    def sv(self, sid, key):
        s = self.spells.get(sid, {"ups": []})
        return spell_value(sid, key, s["ups"], self.mastery(spell_el(sid)))

    def set_quick(self, slot, sid):
        if 0 <= slot < QUICK_SLOTS and (sid is None or sid in self.spells):
            if sid in self.quick:
                self.quick[self.quick.index(sid)] = None
            self.quick[slot] = sid
            return True
        return False

    # ------------------------------------------------ büyü kullanımı
    def cast_check(self, sid):
        if sid not in self.spells:
            return "Bu büyüyü bilmiyorsun."
        if self.dead:
            return "Ölüyken büyü yapılamaz."
        if self.spell_cd.get(sid, 0) > 0:
            return "%s %d sn sonra hazır." % (SPELLS[sid][1], self.spell_cd[sid] + 0.99)
        if self.mana < self.sv(sid, "cost") and not self.rules.get("creative"):
            return "Mana yetersiz (%d/%d)." % (self.mana, self.sv(sid, "cost"))
        if status_mods(self.pstatus)["noact"]:
            return "Hareket edemezken büyü yapılamaz."
        return None

    def cast_spell(self, sid, tx=None, ty=None):
        if getattr(self.player, "ghost", False) and self.ghost_blocked():   # v1.1.1 hayalet/seyirci
            return False
        err = self.cast_check(sid)
        if err:
            self.msg(err, 1.5)
            return False
        el, name, typ, d = SPELLS[sid]
        p = self.player
        if not self.rules.get("creative"):
            self.mana -= self.sv(sid, "cost")
        self.spell_cd[sid] = max(0.3, self.sv(sid, "cd"))
        fx, fy = p.facing
        rng_ = self.sv(sid, "rng") or 200
        if tx is None:
            tgt = self.spell_target(rng_)
            tx, ty = (tgt.x, tgt.y) if tgt is not None else (p.x + fx * min(rng_, 140), p.y + fy * min(rng_, 140))
        pw = self.spell_power(el)
        if hasattr(self, "spec_bonus"):                            # uzmanlık: saldırı / destek büyüleri
            pw += self.spec_bonus("support" if typ in ("heal", "ward", "buff", "cleanse") else "spell")
        dmg = self.sv(sid, "dmg") * pw
        st = d.get("st")
        if st and "extra" in self.spells[sid]["ups"]:
            st = (st[0], min(1.0, st[1] + 0.2 * self.spells[sid]["ups"].count("extra")))
        col = ELEMENTS[el][1]
        if typ in ("bolt", "drain"):
            L = math.hypot(tx - p.x, ty - p.y) or 1
            sp = 420.0
            self.projectiles.append({"x": p.x + fx * 12, "y": p.y + fy * 12, "vx": (tx - p.x) / L * sp,
                                     "vy": (ty - p.y) / L * sp, "left": rng_, "owner": "player", "kind": "spell",
                                     "tint": col, "spell": sid,
                                     "st": {"damage": dmg, "crit": 0.05, "crit_mult": 1.6, "dtype": el,
                                            "status": st, "spell": sid},
                                     "pierce": int(d.get("pierce", 0))})
        elif typ == "chain":
            self._chain(sid, dmg, st, tx, ty)
        elif typ in ("cone", "ring", "area"):
            r = self.sv(sid, "r")
            if typ == "ring":
                cx, cy = p.x, p.y
            elif typ == "area":
                cx, cy = tx, ty
            else:
                cx, cy = p.x + fx * r * 0.5, p.y + fy * r * 0.5
            self._aoe(sid, dmg, st, cx, cy, r if typ != "cone" else r * 0.6, cone=(typ == "cone"))
            self.fx({"fire": "fire", "water": "splash", "ice": "splash"}.get(el, "magic"), cx, cy, r / 30.0)
        elif typ == "zone":
            self.spell_zones.append({"x": tx, "y": ty, "r": self.sv(sid, "r"), "t": self.sv(sid, "dur"),
                                     "dmg": dmg, "st": st, "el": el, "sid": sid, "tick": 0.0})
        elif typ == "heal":
            h = self.sv(sid, "heal") * pw * status_mods(self.pstatus)["heal"]
            p.health = min(p.max_health, p.health + h)
            for c in d.get("cleanse", ()):
                self.pstatus.pop(c, None)
            self.fx("heal", p.x, p.y + 8, 1.4)
        elif typ == "cleanse":
            for s_ in list(self.pstatus):
                if STATUS[s_]["kind"] in ("debuff", "dot", "cc"):
                    del self.pstatus[s_]
            self.health.conditions.pop("poison", None)
            self.fx("heal", p.x, p.y + 8, 1.2)
        elif typ == "ward":
            self.ward = [self.sv(sid, "ward") * pw, self.sv(sid, "dur")]
            if d.get("buff"):
                self.spell_buffs[sid] = [self.sv(sid, "dur"), dict(d["buff"])]
        elif typ == "buff":
            self.spell_buffs[sid] = [self.sv(sid, "dur"), dict(d["buff"])]
        if d.get("self_st"):
            from .combat_ext import apply_status as _ap
            _ap(self.pstatus, d["self_st"][0], d["self_st"][1])
        self.burst(p.x, p.y + 10, col, 6)
        self.sound("zap" if el in ("lightning", "crystal", "light", "dark") else "fire" if el == "fire" else "splash")
        self.gain_spell_xp(sid)
        if hasattr(self, "spec_gain"):
            self.spec_gain("elemental" if typ not in ("heal", "cleanse", "ward", "buff") else "support")
        return True

    def spell_target(self, rng_):
        p = self.player
        fx, fy = p.facing
        best, bd = None, 1e9
        for a in [b for b in getattr(self, "bosses", []) if b.alive] + self.animals.animals:
            if not a.alive or getattr(a, "ambient", False) or getattr(a, "pet", None):
                continue
            if not getattr(a, "is_boss", False) and a.spec.get("ai") not in ("aggressive", "predator", "defensive",
                                                                              "territorial", "hunter") \
                    and not getattr(a, "angry", 0):
                continue
            dx, dy = a.x - p.x, a.y - p.y
            dist = math.hypot(dx, dy)
            if dist > rng_ or dist < 1:
                continue
            score = dist - 60 * ((dx * fx + dy * fy) / dist)
            if score < bd:
                best, bd = a, score
        return best

    def _targets(self):
        return [b for b in getattr(self, "bosses", []) if b.alive] + \
            [a for a in self.animals.animals if a.alive and not a.ambient and not a.pet]

    def spell_hit(self, tgt, sid, dmg, st, mult=1.0):
        """Büyü hasarı: element çarpanı × kombinasyon × düşman direnci; etki uygular."""
        el = spell_el(sid)
        sts = tgt.__dict__.get("st", {})
        k = combo_mult(sts, el) * mult
        d = SPELLS[sid][3]
        if d.get("vs_dark") and enemy_multiplier(tgt.spec, getattr(tgt, "kind", getattr(tgt, "bid", "")),
                                                 "dark") < 0.8:
            k *= d["vs_dark"]                      # karanlık varlıklara karşı (karanlığa dirençli olanlar)
        if el == "light" and "curse" in sts:
            sts.pop("curse", None)
        ice_wet = el == "ice" and "wet" in sts
        stt = {"damage": dmg * k, "crit": 0.05, "crit_mult": 1.6, "dtype": el, "status": None}
        killed = self.hit_target(tgt, stt)
        if not killed and st:
            sid2, ch = st
            if ice_wet and sid2 in ("slow", "freeze"):
                sid2, ch = "freeze", 1.0           # Su + Buz: ıslak hedef kesin donar
            self.apply_enemy_status(tgt, sid2, ch, dur=STATUS[sid2]["dur"] * (1.5 if ice_wet else 1.0))
        if not killed and d.get("st2"):
            self.apply_enemy_status(tgt, d["st2"][0], d["st2"][1])
        if SPELLS[sid][2] == "drain":
            p = self.player
            p.health = min(p.max_health, p.health + dmg * d.get("leech", 0.5))
        return killed

    def _aoe(self, sid, dmg, st, cx, cy, r, cone=False):
        p = self.player
        fx, fy = p.facing
        push = SPELLS[sid][3].get("push", 0)
        n = 0
        for a in self._targets():
            dx, dy = a.x - cx, a.y - cy
            if dx * dx + dy * dy > (r + a.radius) ** 2:
                continue
            if cone:
                vx, vy = a.x - p.x, a.y - p.y
                L = math.hypot(vx, vy) or 1
                if (vx * fx + vy * fy) / L < 0.3:
                    continue
            self.spell_hit(a, sid, dmg, st)
            n += 1
            if push and a.alive and not getattr(a, "is_boss", False):
                self._knockback(a, push)
        return n

    def _chain(self, sid, dmg, st, tx, ty):
        jumps = int(self.sv(sid, "jumps"))
        p = self.player
        cur = None
        best = 1e9
        for a in self._targets():
            d_ = math.hypot(a.x - tx, a.y - ty)
            if d_ < best and math.hypot(a.x - p.x, a.y - p.y) <= self.sv(sid, "rng"):
                cur, best = a, d_
        hit = set()
        k = 1.0
        while cur is not None and len(hit) <= jumps:
            hit.add(id(cur))
            self.spell_hit(cur, sid, dmg * k, st)
            self.burst(cur.x, cur.y, ELEMENTS["lightning"][1], 5)
            k *= 0.75
            nxt, nd = None, 140.0
            for a in self._targets():
                if id(a) in hit:
                    continue
                d_ = math.hypot(a.x - cur.x, a.y - cur.y)
                if d_ < nd:
                    nxt, nd = a, d_
            cur = nxt
        return len(hit)

    def update_spell_zones(self, dt):
        keep = []
        for z in self.spell_zones:
            z["t"] -= dt
            z["tick"] -= dt
            if z["tick"] <= 0:
                z["tick"] = 0.5
                for a in self._targets():
                    if (a.x - z["x"]) ** 2 + (a.y - z["y"]) ** 2 <= (z["r"] + a.radius) ** 2:
                        self.spell_hit(a, z["sid"], z["dmg"] * 0.5, z["st"])
            if z["t"] > 0:
                keep.append(z)
        self.spell_zones = keep

    # ------------------------------------------------ savunmaya etkileri
    def absorb_ward(self, amount):
        """Büyü kalkanı hasarı emer; kalan hasarı döndürür."""
        if self.ward[1] <= 0 or self.ward[0] <= 0:
            return amount
        a = min(self.ward[0], amount)
        self.ward[0] -= a
        if self.ward[0] <= 0:
            self.ward = [0.0, 0.0]
            self.msg("Büyü kalkanı kırıldı.", 1.2)
        return amount - a

    def on_hurt_by(self, attacker):
        """Kalkan büyülerinin dikenleri ve enerji yansıtma (yakın saldırıda)."""
        th = self.buff_value("thorns", None)
        if th and attacker is not None and getattr(attacker, "alive", False):
            self.apply_enemy_status(attacker, th[0], th[1])
