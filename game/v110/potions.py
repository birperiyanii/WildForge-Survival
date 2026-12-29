"""v1.1.0 savaş destek iksirleri (Simya Masası).

Denge kuralları:
  * Süreli etkiler en fazla MAX_BUFFS (3); aynı gruptan yalnızca biri (eski kural korunur).
  * Ayrı bekleme süreleri: sağlık iksirleri ve mana iksirleri kendi aralarında bekler.
  * Zehirlilik: 40 sn içinde 4. iksir mide bulantısı verir (10 sn yavaşlama, yeni iksir içilemez).
    Zehirlilik her sn 1 azalır; her iksir 10 ekler, 30 üstü bulantı."""

def _mana(n):
    return {"glow_mushroom": n, "amethyst": n, "wooden_bowl": n}


NEW_POTIONS = {
    # 1.0.0.4.3 (kullanıcı 2026-12-29 23:12): dört mana iksiri
    "small_mana_potion": {"name": "Küçük Mana İksiri", "mana": 30, "needs": _mana(1),
                          "desc": "Anında 30 mana. 10 sn mana bekleme süresi.", "mana_cd": 10},
    "mana_potion": {"name": "Orta Mana İksiri", "mana": 60, "needs": _mana(2),
                    "desc": "Anında 60 mana. 15 sn mana bekleme süresi.", "mana_cd": 15},
    "greater_mana_potion": {"name": "Büyük Mana İksiri", "mana": 120,
                            "needs": _mana(4),
                            "desc": "Anında 120 mana. 25 sn mana bekleme süresi.", "mana_cd": 25},
    "mana_barrel": {"name": "Fıçı Mana İksiri", "mana": 180, "needs": _mana(6),
                    "desc": "Anında 180 mana. 35 sn mana bekleme süresi.", "mana_cd": 35},
    "greater_health_potion": {"name": "Büyük Sağlık İksiri", "heal": 80,
                              "needs": {"health_potion": 1, "herbal_remedy": 1, "flower": 2},
                              "desc": "Anında 80 sağlık. 30 sn içinde yeniden içilemez.", "cooldown": 30},
    "mana_tonic": {"name": "Mana Toniği", "buff": ("mana_regen", 1.2, 60), "group": "arcane",
                   "needs": {"amethyst": 1, "berry": 2, "wooden_bowl": 1}, "desc": "60 sn mana yenilenmesi x2.2."},
    "endurance_potion": {"name": "Dayanıklılık İksiri", "stamina": 100, "buff": ("stam_eff", 0.35, 90),
                         "group": "motion", "needs": {"stamina_tonic": 1, "raw_meat": 1, "wooden_bowl": 1},
                         "desc": "Enerjiyi doldurur; 90 sn saldırı, blok ve kaçınma %35 daha az enerji harcar."},
    "guard_potion": {"name": "Savunma İksiri", "buff": ("guard_buff", 0.4, 90), "group": "combat",
                     "needs": {"iron_ore": 1, "moss": 2, "wooden_bowl": 1},
                     "desc": "90 sn kalkan bloklama kapasitesi %40 fazla."},
    "speed_potion": {"name": "Hız İksiri", "buff": ("move", 0.2, 60), "group": "motion",
                     "needs": {"feather": 2, "berry": 1, "wooden_bowl": 1}, "desc": "60 sn %20 hızlı hareket."},
    "fire_ward": {"name": "Ateş Koruma İksiri", "buff": ("res_fire", 0.45, 120), "group": "ward",
                  "needs": {"ruby": 1, "winter_berry": 1, "wooden_bowl": 1}, "desc": "2 dk %45 ateş direnci."},
    "frost_ward": {"name": "Buz Koruma İksiri", "buff": ("res_ice", 0.45, 120), "group": "ward",
                   "needs": {"sapphire": 1, "coal": 1, "wooden_bowl": 1}, "desc": "2 dk %45 buz direnci."},
    "storm_ward": {"name": "Yıldırım Koruma İksiri", "buff": ("res_lightning", 0.45, 120), "group": "ward",
                   "needs": {"copper_ingot": 1, "moss": 1, "wooden_bowl": 1}, "desc": "2 dk %45 yıldırım direnci."},
    "shadow_ward": {"name": "Karanlık Koruma İksiri", "buff": ("res_dark", 0.45, 120), "group": "ward",
                    "needs": {"glow_mushroom": 2, "silver_ingot": 1, "wooden_bowl": 1},
                    "desc": "2 dk %45 karanlık direnci."},
    "prismatic_ward": {"name": "Prizma Koruma İksiri", "buff": ("res_all", 0.22, 90), "group": "ward",
                       "needs": {"refined_crystal": 1, "diamond": 1, "wooden_bowl": 1},
                       "desc": "90 sn bütün element dirençleri %22."},
    "purifying_draught": {"name": "Arındırıcı İksir", "cleanse": True, "immune": 6.0,
                          "needs": {"herbal_remedy": 1, "glow_mushroom": 1, "wooden_bowl": 1},
                          "desc": "Bütün olumsuz durum etkilerini siler; 6 sn bağışıklık."},
    "arcane_elixir": {"name": "Büyü Gücü İksiri", "buff": ("spell_power", 0.25, 90), "group": "arcane",
                      "needs": {"amethyst": 1, "crystal_shard": 2, "wooden_bowl": 1}, "desc": "90 sn +%25 büyü gücü."},
}
TOX_PER = 10.0
TOX_LIMIT = 30.0
TOX_DECAY = 1.0 / 1.333           # ~40 sn'de 3 iksirlik zehirlilik söner
NAUSEA_T = 10.0


def register():
    from .. import equipment as EQ
    from ..items import ITEMS
    if "mana_potion" in ITEMS:
        return
    for iid, pt in NEW_POTIONS.items():
        EQ.POTIONS[iid] = pt
        EQ._reg_item(iid, {"name": pt["name"], "cat": "potion", "stack": 5, "desc": pt["desc"], "potion": True,
                           "returns": "wooden_bowl", "sub": "potion", "value": 30})
        EQ._reg_recipe("p_" + iid, iid, pt["needs"], "alchemy", 4.0)
    # eski iksirlere yeni anahtarlar (davranış değişmez)
    EQ.POTIONS["strong_antidote"].setdefault("status_cure", ["poison"])
    EQ.POTIONS["cure_potion"].setdefault("status_cure", ["bleed", "weaken"])
