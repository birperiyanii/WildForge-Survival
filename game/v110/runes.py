"""v1.1.0 rünler: 12 rün türü, 3 güç kademesi, yuvalar ve uyumluluk.

Kurallar (aşırı güçlenmeyi önler):
  * Yuva sayısı kaliteye bağlıdır (Sıradan 1 … Efsanevi/Benzersiz 3); kristal yerleştirme +1 (en çok 4).
  * Aynı rün türü bir eşyaya yalnızca bir kez takılır.
  * Bir silaha en fazla bir element rünü takılır (element çakışmaz).
  * Kuşanılan bütün eşyalardaki aynı türden rünlerin toplam katkısı RUNE_TOTAL_CAP ile sınırlıdır.
Üretim: Boş Rün Taşı (Kristal İşleme Masası) + türüne özgü malzeme. Kademe yükseltme: aynı türden 3 rün +
arıtılmış kristal (2. kademe) ya da yıldız alaşımı (3. kademe). Rün sökme rünü geri verir, 1 arıtılmış kristal
harcar."""

from .elements import ELEMS

# kademe değerleri (1, 2, 3)
RUNES = {
    "power": {"name": "Güç Rünü", "fits": ("weapon",), "w": {"dmg": (0.06, 0.10, 0.15)},
              "mat": {"ruby": 1}, "desc": "Silah hasarı artar."},
    "defense": {"name": "Savunma Rünü", "fits": ("armor", "shield"), "a": {"def": (2, 4, 6)},
                "mat": {"iron_ingot": 2}, "desc": "Savunma artar."},
    "fire": {"name": "Ateş Rünü", "fits": ("weapon", "armor", "shield"), "elem": "fire",
             "w": {"el": (3, 5, 8), "proc": ("burn", (0.08, 0.12, 0.18))}, "a": {"res_fire": (0.08, 0.12, 0.18)},
             "mat": {"ruby": 1, "coal": 2}, "desc": "Silaha ateş hasarı ve yanma; zırha ateş direnci."},
    "ice": {"name": "Buz Rünü", "fits": ("weapon", "armor", "shield"), "elem": "ice",
            "w": {"el": (3, 5, 8), "proc": ("slow", (0.12, 0.18, 0.25))}, "a": {"res_ice": (0.08, 0.12, 0.18)},
            "mat": {"sapphire": 1, "winter_berry": 2}, "desc": "Silaha buz hasarı ve yavaşlatma; zırha buz direnci."},
    "lightning": {"name": "Yıldırım Rünü", "fits": ("weapon", "armor", "shield"), "elem": "lightning",
                  "w": {"el": (3, 5, 8), "proc": ("shock", (0.1, 0.15, 0.22))},
                  "a": {"res_lightning": (0.08, 0.12, 0.18)}, "mat": {"gold_ingot": 1, "crystal_shard": 1},
                  "desc": "Silaha yıldırım hasarı ve çarpma; zırha yıldırım direnci."},
    "water": {"name": "Su Rünü", "fits": ("weapon", "armor", "shield"), "elem": "water",
              "w": {"el": (3, 5, 8), "proc": ("wet", (0.25, 0.35, 0.5))}, "a": {"res_water": (0.08, 0.12, 0.18)},
              "mat": {"bowl_water": 1, "moss": 2}, "desc": "Silaha su hasarı ve ıslatma; zırha su direnci."},
    "nature": {"name": "Doğa Rünü", "fits": ("weapon", "armor", "shield"), "elem": "nature",
               "w": {"el": (3, 5, 8), "proc": ("poison", (0.1, 0.15, 0.22))}, "a": {"res_nature": (0.08, 0.12, 0.18)},
               "mat": {"emerald": 1, "poison_herb": 1}, "desc": "Silaha doğa hasarı ve zehir; zırha doğa direnci."},
    "light": {"name": "Işık Rünü", "fits": ("weapon", "armor", "shield"), "elem": "light",
              "w": {"el": (3, 5, 8), "proc": ("blind", (0.06, 0.1, 0.14)), "vs_dark": (0.15, 0.25, 0.35)},
              "a": {"res_light": (0.08, 0.12, 0.18)}, "mat": {"diamond": 1, "glow_mushroom": 1},
              "desc": "Silaha ışık hasarı, karanlığa ek hasar; zırha ışık direnci."},
    "dark": {"name": "Karanlık Rünü", "fits": ("weapon", "armor", "shield"), "elem": "dark",
             "w": {"el": (3, 5, 8), "leech": (0.03, 0.05, 0.08)}, "a": {"res_dark": (0.08, 0.12, 0.18)},
             "mat": {"obsidian": 2, "ash": 1}, "desc": "Silaha karanlık hasarı ve can emme; zırha karanlık direnci."},
    "crystal": {"name": "Kristal Rünü", "fits": ("weapon", "armor", "shield"), "elem": "crystal",
                "w": {"el": (3, 5, 8), "crit": (0.02, 0.03, 0.05)}, "a": {"res_crystal": (0.08, 0.12, 0.18),
                                                                           "spell_power": (0.03, 0.05, 0.08)},
                "mat": {"refined_crystal": 1}, "desc": "Silaha kristal hasarı ve kritik; zırha kristal direnci."},
    "mana": {"name": "Mana Rünü", "fits": ("weapon", "armor", "shield"), "w": {"mana_hit": (1, 2, 3)},
             "a": {"mana_max": (10, 20, 30), "mana_regen": (0.1, 0.2, 0.3)}, "mat": {"amethyst": 1},
             "desc": "Silahla vurunca mana; zırhta en yüksek mana ve yenilenme."},
    "durability": {"name": "Dayanıklılık Rünü", "fits": ("weapon", "armor", "shield"),
                   "w": {"dur": (0.15, 0.25, 0.4)}, "a": {"dur": (0.15, 0.25, 0.4)}, "mat": {"steel_ingot": 1},
                   "desc": "Eşyanın en yüksek dayanıklılığı artar."},
}
TIER_NAMES = ("I", "II", "III")
RUNE_TOTAL_CAP = {"dmg": 0.35, "def": 14, "mana_max": 60, "mana_regen": 0.6, "spell_power": 0.2, "crit": 0.1,
                  "leech": 0.12, "dur": 0.6, "el": 18}
RUNE_TOTAL_CAP.update({"res_" + e: 0.35 for e in ELEMS})
SOCKETS_BY_RARITY = (1, 1, 2, 2, 3, 3)
MAX_SOCKETS = 4


def rune_item(rtype, tier):
    return "rune_%s_%d" % (rtype, tier)


def parse_rune(item_id):
    if not item_id or not item_id.startswith("rune_"):
        return None
    try:
        body, tier = item_id[5:].rsplit("_", 1)
        tier = int(tier)
    except ValueError:
        return None
    if body in RUNES and 1 <= tier <= 3:
        return body, tier
    return None


def gear_kind(info):
    if info.get("cat") == "weapon":
        return "weapon"
    if info.get("cat") == "armor":
        return "shield" if info.get("slot") == "offhand" else "armor"
    return None


def sockets(info, meta):
    if gear_kind(info) is None:
        return 0
    n = SOCKETS_BY_RARITY[max(0, min(5, meta.get("r", info.get("rarity", 0))))]
    n += int(meta.get("sock", 0)) + int(info.get("sockets", 0))
    return min(MAX_SOCKETS, n)


def can_socket(info, meta, rune_id):
    """Dönüş: 'ok' ya da sebep."""
    pr = parse_rune(rune_id)
    if pr is None:
        return "invalid"
    rtype, tier = pr
    kind = gear_kind(info)
    if kind is None:
        return "invalid"
    if kind not in RUNES[rtype]["fits"]:
        return "fit"
    have = meta.get("runes", [])
    if len(have) >= sockets(info, meta):
        return "full"
    for r in have:
        p = parse_rune(r)
        if p and p[0] == rtype:
            return "same"
        if kind == "weapon" and p and RUNES[rtype].get("elem") and RUNES[p[0]].get("elem"):
            return "element"
    return "ok"


REASONS = {"invalid": "Bu eşyaya rün takılamaz.", "fit": "Bu rün bu eşya türüne uymaz.",
           "full": "Boş rün yuvası yok.", "same": "Aynı türden rün zaten takılı.",
           "element": "Silahta zaten bir element rünü var.", "station": "Kristal İşleme Masası yakınında olmalısın.",
           "materials": "Malzemen yetersiz."}


def rune_values(rune_id, kind):
    """Bir rünün bu eşya türündeki katkıları: {anahtar: değer}, ayrıca 'proc': (etki, şans), 'elem'."""
    pr = parse_rune(rune_id)
    if pr is None:
        return {}
    rtype, tier = pr
    d = RUNES[rtype]
    table = d.get("w" if kind == "weapon" else "a", {})
    out = {}
    for k, v in table.items():
        if k == "proc":
            out["proc"] = (v[0], v[1][tier - 1])
        else:
            out[k] = v[tier - 1]
    if d.get("elem") and kind == "weapon":
        out["elem"] = d["elem"]
    return out


def combine_cost(rtype, tier):
    """tier -> tier+1 birleştirme maliyeti."""
    extra = {"refined_crystal": 1} if tier == 1 else {"star_alloy": 1}
    need = {rune_item(rtype, tier): 3}
    need.update(extra)
    return need
