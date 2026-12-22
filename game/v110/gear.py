"""v1.1.0 kalite kademeleri ve ekipman geliştirme yolları.

Kalite: Sıradan · İyi · Nadir · Destansı · Efsanevi · Benzersiz. Benzersiz eşyalar sabit özelliklidir, yalnızca
boss ilk zaferinde düşer, kalite yükseltilemez; seviye, rün ve tamir alır.

Geliştirme (oyuncu her adımda neyi geliştireceğini seçer):
  level      — mevcut sistem (Örs): seviye + seçilen nitelik
  material   — malzeme yükseltmesi: bronz → çelik → kristal → yıldız (gümüş → kristal); seviye/nitelik/rün korunur
  infuse     — element kazandırma (Kristal İşleme Masası): silaha element hasarı, zırha element direnci
  socket     — kristal yerleştirme: +1 rün yuvası (en çok 4)
  special    — özel özellik açma: seviye 3+, Nadir+ eşyada türüne uygun özellik
  quality    — kalite yükseltme: Efsanevi'ye kadar; yeni nitelik hakkı verir (oyuncu seçer)
  repair     — mevcut sistem"""

from ..items import ITEMS

UNIQUE = {"name": "Benzersiz", "color": (1.0, 0.36, 0.36), "stat": 1.5, "dur": 2.0, "traits": 2}
NEW_TRAITS = {
    "res_fire": {"name": "Ateş Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 ateş direnci"},
    "res_ice": {"name": "Buz Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 buz direnci"},
    "res_lightning": {"name": "Yıldırım Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 yıldırım direnci"},
    "res_dark": {"name": "Karanlık Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 karanlık direnci"},
    "res_light": {"name": "Işık Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 ışık direnci"},
    "res_nature": {"name": "Doğa Direnci", "step": 0.06, "for": ("armor",), "desc": "+%6 doğa direnci"},
    "spell_power": {"name": "Büyü Gücü", "step": 0.04, "for": ("armor", "weapon"), "desc": "+%4 büyü gücü"},
    "mana_max": {"name": "Mana", "step": 8, "for": ("armor",), "desc": "+8 en yüksek mana"},
    "crit_mult": {"name": "Kritik Hasarı", "step": 0.12, "for": ("weapon",), "desc": "+%12 kritik çarpanı"},
    "pen": {"name": "Zırh Delme", "step": 1.0, "for": ("weapon",), "desc": "+1 zırh delme"},
    "guard": {"name": "Blok Gücü", "step": 0.12, "for": ("armor",), "desc": "+%12 kalkan bloklama kapasitesi"},
}
MATERIAL_PATH = {"bronze": "steel", "steel": "crystal", "silver": "crystal", "crystal": "star", "copper": "iron",
                 "iron": "steel"}
INFUSE_COST = {"fire": {"ruby": 1}, "ice": {"sapphire": 1}, "lightning": {"gold_ingot": 2},
               "water": {"bowl_water": 2, "moss": 1}, "nature": {"emerald": 1}, "light": {"diamond": 1},
               "dark": {"obsidian": 3}, "crystal": {"crystal_shard": 3}}
WEAPON_SPECIALS = {   # özel özellik havuzu: tür -> [(id, ad, açıklama)]
    "blade": [("bleed_edge", "Kanatan Kenar", "Vuruşlar %20 kanatır."), ("swift", "Çevik", "-%10 bekleme, +%5 kritik.")],
    "pierce": [("armor_break", "Zırh Kıran", "+4 zırh delme."), ("lunge", "Atılgan", "+12 erişim.")],
    "blunt": [("concuss", "Sarsıcı", "Vuruşlar %15 sersemletir."), ("crusher", "Ezici", "Donmuş/zırhlı hedefe +%30.")],
    "ranged": [("multishot", "Çoklu Ok", "%20 ihtimalle ikinci mermi."), ("eagle", "Kartal Gözü", "+%25 menzil, +%8 kritik.")],
    "magic": [("arcane_flow", "Gizem Akışı", "Vuruşlar 2 mana verir."), ("focus", "Odak", "+%12 büyü gücü.")],
    "armor": [("thorns", "Dikenli", "Yakın saldırgana %15 hasar yansır."), ("second_wind", "İkinci Nefes",
                                                                                "Can %25 altına inince 8 sn yenilenme (90 sn'de bir).")],
    "shield": [("bulwark", "Siper", "+%20 blok kapasitesi."), ("riposte", "Karşılık", "Kusursuz bloktan sonra karşı saldırı %30 güçlü.")],
}
SPECIAL_FX = {sid: (nm, desc) for lst in WEAPON_SPECIALS.values() for sid, nm, desc in lst}


def register():
    from .. import equipment as EQ
    if len(EQ.RARITY) < 6:
        EQ.RARITY.append(dict(UNIQUE))
        EQ.RARITY[1]["name"] = "İyi"           # v1.1.0 kalite adı (PDF): Sıradan, İyi, Nadir, Destansı, Efsanevi
    for k, v in NEW_TRAITS.items():
        EQ.TRAITS.setdefault(k, v)


def special_pool(info):
    cat = info.get("cat")
    if cat == "armor":
        return WEAPON_SPECIALS["shield" if info.get("slot") == "offhand" else "armor"]
    sub = info.get("sub")
    if info.get("ranged") and sub != "staff":
        return WEAPON_SPECIALS["ranged"]
    if sub in ("staff",):
        return WEAPON_SPECIALS["magic"]
    if info.get("dtype") == "blunt":
        return WEAPON_SPECIALS["blunt"]
    if info.get("dtype") == "pierce":
        return WEAPON_SPECIALS["pierce"]
    return WEAPON_SPECIALS["blade"]


def material_target(item_id):
    info = ITEMS.get(item_id, {})
    mat = info.get("material")
    nxt = MATERIAL_PATH.get(mat)
    if not nxt or info.get("unique"):
        return None
    if item_id.startswith(mat + "_"):
        cand = nxt + item_id[len(mat):]
        if cand in ITEMS and ITEMS[cand].get("cat") == info.get("cat"):
            return cand
    return None


def material_cost(item_id):
    tgt = material_target(item_id)
    if tgt is None:
        return None
    from .. import equipment as EQ
    m = EQ.MATERIALS.get(ITEMS[tgt].get("material"))
    if not m:
        return None
    return {m["ingot"]: 2 + m["tier"], "coal": 2}


def quality_cost(r):
    """r -> r+1 maliyeti (0..3 → 1..4)."""
    return [{"iron_ingot": 2, "coal": 2}, {"silver_alloy": 1, "crystal_shard": 2},
            {"gold_alloy": 1, "refined_crystal": 2, "amethyst": 1}, {"star_alloy": 1, "diamond": 1, "relic": 1}][r]


SOCKET_COST = {"crystal_alloy": 1, "refined_crystal": 2}
SPECIAL_COST = {"refined_crystal": 1, "ancient_coin": 4}
