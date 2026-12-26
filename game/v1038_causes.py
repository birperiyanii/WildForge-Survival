"""v1.0.0.3.8 Hileler > Ölüm sebepleri ve durumlar (kullanıcı isteği).

Her ölüm sebebi ve ölümcül olmayan her durum için ayrı satır; her satırda 5 kademe:
Kapalı (hiç etki yok), Hafif (×0.5), Normal (×1, varsayılan), Zor (×1.5), Ölümcül (×2).
Ölüm sebeplerinde kademe verilen hasarı, ölümcül olmayan durumlarda durumun etkisini çarpar.
Ayar dünyaya kaydedilir (Game.options["cause_lv"]); yalnız Hileler açık olan dünyada (Yaratıcı ya da
dünya kurulurken hile açık) değiştirilebilir.
"""

LEVELS = (("off", "Kapalı", 0.0), ("light", "Hafif", 0.5), ("normal", "Normal", 1.0),
          ("hard", "Zor", 1.5), ("deadly", "Ölümcül", 2.0))
LEVEL_F = {k: f for k, _, f in LEVELS}

GROUPS = (("needs", "İhtiyaçlar", "drop"), ("wounds", "Yaralar ve hastalıklar", "heart"),
          ("combat", "Savaş", "sword"), ("env", "Çevre", "fire"), ("other", "Diğer", "pickaxe"),
          ("nonlethal", "Ölümcül olmayan durumlar", "thermo"))

# (kimlik, ad, grup)
ROWS = (
    ("hunger", "Açlık", "needs"),
    ("thirst", "Susuzluk", "needs"),
    ("cold_body", "Üşüme", "needs"),
    ("hypothermia", "Hipotermi", "needs"),
    ("cut", "Kesik", "wounds"),
    ("infected_wound", "Enfekte yara", "wounds"),
    ("infection", "Enfeksiyon", "wounds"),
    ("stomach", "Mide rahatsızlığı", "wounds"),
    ("poison", "Zehirlenme", "wounds"),
    ("raw_meat", "Çiğ et yemek", "wounds"),
    ("attack", "Hayvan ve düşman saldırıları", "combat"),
    ("boss", "Bosslar", "combat"),
    ("ranged", "Oklar ve büyüler", "combat"),
    ("friendly", "Dost ateşi", "combat"),
    ("fx_burn", "Yanma", "combat"),
    ("fx_poison", "Zehir etkisi", "combat"),
    ("fx_bleed", "Kanama", "combat"),
    ("fx_drain", "Enerji emilimi", "combat"),
    ("fx_shock", "Elektrik çarpması", "combat"),
    ("lava", "Lav ve lavda yanma", "env"),
    ("drown", "Boğulma", "env"),
    ("poison_water", "Zehirli su", "env"),
    ("cactus", "Kaktüs dikeni", "env"),
    ("crystal", "Keskin kristaller", "env"),
    ("wildfire", "Orman yangını", "env"),
    ("cave_in", "Mağara çökmesi", "env"),
    ("trap", "Antik tuzak", "env"),
    ("tnt", "TNT patlaması", "env"),
    ("hot_zone", "Sıcak bölge", "env"),              # 1.0.0.4.1
    ("toxic_ore", "Zehirli maden", "env"),
    ("heavy_rock", "Yorgunken ağır kaya taşımak", "other"),
    ("bruise", "Ezilme", "nonlethal"),
    ("trauma", "Travma", "nonlethal"),
    ("cold", "Soğuk algınlığı", "nonlethal"),
    ("hot", "Sıcak çarpması", "nonlethal"),
    ("malnutrition", "Yetersiz beslenme", "nonlethal"),
)
ROW_NAMES = {k: n for k, n, _ in ROWS}
NONLETHAL = frozenset(k for k, _, g in ROWS if g == "nonlethal")

# doğrudan hasarın sebep yazısı → satır
CAUSE_ROW = {
    "Çiğ et": "raw_meat", "Dost ateşi": "friendly",
    "Yanma": "fx_burn", "Zehir Etkisi": "fx_poison", "Kanama": "fx_bleed", "Enerji Emilimi": "fx_drain",
    "Elektrik Çarpması": "fx_shock",
    "Lav yanığı": "lava", "Lavda yanma": "lava", "Boğulma": "drown", "Zehirli su": "poison_water",
    "Kaktüs dikeni": "cactus", "Keskin kristaller": "crystal", "Orman yangını": "wildfire",
    "Mağara çökmesi": "cave_in", "Antik tuzak": "trap", "TNT patlaması": "tnt",
    "Sıcak bölge": "hot_zone", "Zehirli maden": "toxic_ore",
    "Yorgunken ağır kaya": "heavy_rock", "Açlık": "hunger", "Susuzluk": "thirst",
}


def _boss_names():
    try:
        from .bosses import BOSSES
        return {b["name"] for b in BOSSES.values()}
    except Exception:
        return set()


_BOSS = None


def classify(game, cause):
    """Doğrudan hasarın sebebini satır kimliğine çevirir."""
    global _BOSS
    r = CAUSE_ROW.get(cause)
    if r:
        return r
    if getattr(game, "_v1038_ranged", False):
        return "ranged"
    if _BOSS is None:
        _BOSS = _boss_names()
    if cause in _BOSS:
        return "boss"
    return "attack"


def levels(game):
    o = getattr(game, "options", None)
    off = (getattr(game, "rules", None) or {}).get("off_causes") or ()      # 1.0.0.4 Normal modu: hep kapalı
    if not o or o.get("cheats_on") not in ("on", True):
        return {r: "off" for r in off}                   # Hileler kapalı: ötekiler Normal
    out = {}
    for k, v in o.items():
        if k.startswith("cause_") and v in LEVEL_F and v != "normal":
            out[k[6:]] = v
    for r in off:
        out[r] = "off"
    return out


def level(game, row):
    return levels(game).get(row, "normal")


def factor(game, row):
    return LEVEL_F.get(level(game, row), 1.0)


def set_level(game, row, lv):
    if lv not in LEVEL_F or row not in ROW_NAMES or row in (game.rules.get("off_causes") or ()):
        return
    game.options["cause_" + row] = lv
    h = getattr(game, "health", None)
    if h is not None:
        if lv == "off" and row in getattr(h, "conditions", {}):
            h.remove(row)                         # kapatılan durum hemen geçer
        try:
            h.effects = h._effects()
        except Exception:
            pass


def dev(m, f):
    """Durum çarpanının 1'den sapmasını kademeyle ölçekler (×0 etkisiz, ×2 iki kat)."""
    return max(0.0, 1.0 - (1.0 - m) * f)


def install(Game):
    orig = Game.mitigate_damage

    def mitigate_damage(self, amount, cause):
        f = factor(self, classify(self, cause))
        if f <= 0:
            return 0.0
        return orig(self, amount * f, cause)
    Game.mitigate_damage = mitigate_damage

    orig_hit = Game._enemy_proj_hit

    def _enemy_proj_hit(self, pr):
        self._v1038_ranged = True
        try:
            return orig_hit(self, pr)
        finally:
            self._v1038_ranged = False
    Game._enemy_proj_hit = _enemy_proj_hit
