"""v1.0.0.3.5 yeraltı canlıları ve ışık tepkileri (PDF §3.4).

Mevcut yeraltı türleri (entities.SPECS: bat, cave_beetle, cave_rat, blind_salamander, cave_spider, cave_lurker,
crystal_crawler, ice_beetle; ecosystem: clockwork_beetle, lava_crab, spore_toad) korunur. Bu modül:
  * özel mağara türlerine (game/special_caves.py) uygun yeni türler ekler — pasif, nötr, agresif, nadir ve özel
    yetenekli; su altı mağarası ve kristal bölgesi türleri dahil;
  * HER yeraltı türü için bir ışık profili tanımlar (ışıktan kaçar / ışığa çekilir / ışıkta kamaşır / kendisi
    parlar / ışığı avlar / umursamaz);
  * mevcut canlı yapay zekâsının kavramlarıyla (ai: prey/predator/defensive/ambient, cat: passive/neutral/
    aggressive, aggro_r, flee_r, guard_r) çalışan SAF bir karar fonksiyonu sunar: decide().

Veri biçimi entities.SPECS ve ecosystem.ECO ile aynıdır; register() türleri bu sözlüklere ekler (bir kez).
Yeni türler için çizim (sprite) gerektiğinden register() içe aktarmada kendiliğinden çağrılmaz; kanca belgesine
bakın (docs/V1035_HOOKS_v100.md)."""

import math

from .biomes import WATER, DEEP, CRYSTAL_FLOOR, ICE, MYCEL, BASALT, ANCIENT_FLOOR, DEEP_FLOOR, CAVE_FLOOR, \
    DIRT_FLOOR, LAVA
from .world import derive_seed, hash2

# ------------------------------------------------------------------ yeni türler (entities.SPECS biçimi)
CAVE_SPECS = {
    # --- pasif
    "glow_moth": {"name": "Işıl Güve", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 42, "radius": 4,
                  "glow": True, "drops": {}},
    "frost_moth": {"name": "Kırağı Güvesi", "ai": "ambient", "habitat": "air", "hp": 1, "speed": 40, "radius": 4,
                   "drops": {}},
    "crystal_snail": {"name": "Kristal Salyangoz", "ai": "prey", "hp": 5, "speed": 14, "run": 30, "radius": 6,
                      "flee_r": 40, "drops": {"raw_meat": 1}, "bonus": {"crystal_shard": 1}, "armor": 2,
                      "glow": True},
    "cave_crayfish": {"name": "Mağara Kereviti", "ai": "prey", "hp": 4, "speed": 30, "run": 85, "radius": 6,
                      "habitat": "waterside", "flee_r": 55, "drops": {"raw_fish": 1}},
    "magma_slug": {"name": "Magma Sümüklüsü", "ai": "prey", "hp": 8, "speed": 12, "run": 26, "radius": 7,
                   "flee_r": 30, "drops": {}, "bonus": {"obsidian": 1}, "armor": 2, "glow": True},
    # --- nötr (yaklaşılırsa / saldırılırsa karşılık verir)
    "spore_shambler": {"name": "Spor Yürüyeni", "ai": "defensive", "hp": 20, "speed": 22, "run": 70, "radius": 11,
                       "guard_r": 48, "damage": 5, "attack": "Spor yürüyeni darbesi", "drops": {"mushroom": 2},
                       "bonus": {"glow_mushroom": 1}, "weak": {"slash": 1.3}, "spores": True},
    "lava_salamander": {"name": "Lav Semenderi", "ai": "defensive", "hp": 18, "speed": 36, "run": 120,
                        "radius": 9, "guard_r": 52, "damage": 7, "attack": "Lav semenderi ısırığı",
                        "drops": {"raw_meat": 1}, "armor": 3, "weak": {"blunt": 1.3},
                        "glow": True, "heat": True},
    "ruin_sentinel": {"name": "Kalıntı Bekçisi", "ai": "defensive", "hp": 46, "speed": 26, "run": 80, "radius": 13,
                      "guard_r": 44, "damage": 11, "attack": "Kalıntı bekçisi yumruğu", "drops": {"gear": 1},
                      "bonus": {"ancient_coin": 2}, "armor": 6, "weak": {"blunt": 1.6, "slash": 0.6},
                      "style": "heavy"},
    # --- agresif
    "shadow_stalker": {"name": "Gölge Avcısı", "ai": "predator", "hp": 30, "speed": 48, "run": 145, "radius": 12,
                       "aggro_r": 130, "night_aggro_r": 130, "damage": 10, "attack": "Gölge avcısı pençesi",
                       "drops": {"raw_meat": 2}, "bonus": {"amethyst": 1}, "weak": {"energy": 1.4},
                       "style": "charge"},
    "cave_eel": {"name": "Mağara Yılan Balığı", "ai": "predator", "hp": 16, "speed": 40, "run": 115, "radius": 9,
                 "habitat": "waterside", "aggro_r": 50, "night_aggro_r": 50, "damage": 7,
                 "attack": "Yılan balığı ısırığı", "drops": {"raw_fish": 2}},
    # --- nadir
    "golden_beetle": {"name": "Altın Böcek", "ai": "prey", "hp": 4, "speed": 50, "run": 190, "radius": 6,
                      "flee_r": 120, "drops": {}, "bonus": {"gold_ore": 2}, "rare": True},
    "ghost_fish": {"name": "Hayalet Balık", "ai": "ambient", "habitat": "water", "hp": 1, "speed": 26,
                   "radius": 5, "glow": True, "drops": {}, "rare": True},
    # --- özel yetenekli
    "echo_bat": {"name": "Yankı Yarasası", "ai": "ambient", "habitat": "air", "hp": 2, "speed": 90, "radius": 5,
                 "drops": {}, "ability": "echo"},
    "prism_wisp": {"name": "Prizma Işığı", "ai": "ambient", "habitat": "air", "hp": 3, "speed": 34, "radius": 5,
                   "glow": True, "drops": {}, "rare": True, "ability": "refract"},
}

# ------------------------------------------------------------------ ekolojik veri (ecosystem.ECO biçimi)
CAVE_ECO = {
    "glow_moth": {"cat": "passive", "diet": "insect", "active": "any"},
    "frost_moth": {"cat": "passive", "diet": "insect", "active": "any"},
    "crystal_snail": {"cat": "passive", "diet": "herb", "active": "any", "breed": ["glow_mushroom"], "grow": 0.8},
    "cave_crayfish": {"cat": "passive", "diet": "omni", "active": "any", "hide": True},
    "magma_slug": {"cat": "passive", "diet": "herb", "active": "any"},
    "spore_shambler": {"cat": "neutral", "diet": "fungi", "active": "any"},
    "lava_salamander": {"cat": "neutral", "diet": "insect", "active": "any", "protect": "attack",
                        "variants": [("white_hot", "Akkor Semender", 0.03, {"hp": 1.15})]},
    "ruin_sentinel": {"cat": "neutral", "diet": "none", "active": "any"},
    "shadow_stalker": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "cave_eel": {"cat": "aggressive", "diet": "carn", "active": "any"},
    "golden_beetle": {"cat": "passive", "diet": "herb", "active": "any"},
    "ghost_fish": {"cat": "passive", "diet": "insect", "active": "any"},
    "echo_bat": {"cat": "passive", "diet": "insect", "active": "any"},
    "prism_wisp": {"cat": "passive", "diet": "none", "active": "any"},
}

# ------------------------------------------------------------------ ışık profilleri
# react: photophobic (ışıktan kaçar; çok parlak ışıkta kamaşıp durur) · phototactic (ışığa çekilir, zararsız
#        çevresinde döner) · blinded (ışıkta görüşü bozulur: yavaşlar, saldırganlığı düşer) · light_hunter
#        (ışık kaynağına yönelir; ışıklı oyuncuyu daha uzaktan fark eder) · indifferent (umursamaz)
# sens: hassasiyet (0..1; eşikleri düşürür) · glow: kendi ışık yarıçapı (px; 0 = yok) · stun: kamaşma eşiği
LIGHT_PROFILE = {
    # mevcut türler
    "bat": {"react": "photophobic", "sens": 0.6, "glow": 0, "stun": None},
    "cave_rat": {"react": "photophobic", "sens": 0.4, "glow": 0, "stun": None},
    "cave_beetle": {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None},
    "blind_salamander": {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None},
    "cave_spider": {"react": "photophobic", "sens": 0.35, "glow": 0, "stun": None},
    "cave_lurker": {"react": "blinded", "sens": 0.7, "glow": 0, "stun": 0.85},
    "crystal_crawler": {"react": "indifferent", "sens": 0.0, "glow": 48, "stun": None},
    "ice_beetle": {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None},
    "glow_bug": {"react": "phototactic", "sens": 0.5, "glow": 36, "stun": None},
    "clockwork_beetle": {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None},
    "lava_crab": {"react": "indifferent", "sens": 0.0, "glow": 20, "stun": None},
    "spore_toad": {"react": "photophobic", "sens": 0.3, "glow": 0, "stun": None},
    "ember_lizard": {"react": "indifferent", "sens": 0.0, "glow": 16, "stun": None},
    # yeni türler
    "glow_moth": {"react": "phototactic", "sens": 0.9, "glow": 40, "stun": None},
    "frost_moth": {"react": "phototactic", "sens": 0.8, "glow": 0, "stun": None},
    "crystal_snail": {"react": "indifferent", "sens": 0.0, "glow": 30, "stun": None},
    "cave_crayfish": {"react": "photophobic", "sens": 0.5, "glow": 0, "stun": None},
    "magma_slug": {"react": "indifferent", "sens": 0.0, "glow": 44, "stun": None},
    "spore_shambler": {"react": "blinded", "sens": 0.4, "glow": 0, "stun": None},
    "lava_salamander": {"react": "indifferent", "sens": 0.0, "glow": 56, "stun": None},
    "ruin_sentinel": {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None},
    "shadow_stalker": {"react": "photophobic", "sens": 1.0, "glow": 0, "stun": 0.7},
    "cave_eel": {"react": "light_hunter", "sens": 0.6, "glow": 0, "stun": None},
    "golden_beetle": {"react": "photophobic", "sens": 0.7, "glow": 0, "stun": None},
    "ghost_fish": {"react": "phototactic", "sens": 0.7, "glow": 34, "stun": None},
    "echo_bat": {"react": "photophobic", "sens": 0.5, "glow": 0, "stun": None},
    "prism_wisp": {"react": "phototactic", "sens": 1.0, "glow": 70, "stun": None},
}
REACT_NAMES = {"photophobic": "Işıktan kaçar", "phototactic": "Işığa çekilir", "blinded": "Işıkta gözü kamaşır",
               "light_hunter": "Işığa yönelir", "indifferent": "Işığı umursamaz"}

# ------------------------------------------------------------------ yaşam alanı (spawn) kuralları
# tiles: üzerinde doğabileceği karolar (None = her mağara zemini) · near: yakınında olması gereken karo
HABITAT = {
    "crystal_snail": {"tiles": (CRYSTAL_FLOOR,)},
    "prism_wisp": {"tiles": (CRYSTAL_FLOOR,)},
    "frost_moth": {"tiles": (ICE,)},
    "spore_shambler": {"tiles": (MYCEL,)},
    "magma_slug": {"tiles": (BASALT,)},
    "lava_salamander": {"tiles": (BASALT,), "near": (LAVA,)},
    "cave_crayfish": {"near": (WATER, DEEP)},
    "cave_eel": {"near": (WATER, DEEP)},
    "ghost_fish": {"tiles": (WATER, DEEP)},
    "ruin_sentinel": {"tiles": (ANCIENT_FLOOR,)},
    "shadow_stalker": {"tiles": (DEEP_FLOOR,)},
}
CAVE_FLOORS = (CAVE_FLOOR, DIRT_FLOOR, DEEP_FLOOR, CRYSTAL_FLOOR, ANCIENT_FLOOR, MYCEL, ICE, BASALT)
RARE_SPAWN_P = 0.15            # nadir türün tablodaki ağırlığına ek kapı (çok sık görülmesin)
SAFE_DEPTH = {"shadow_stalker": 3, "ruin_sentinel": 3, "cave_eel": 2, "lava_salamander": 2}   # en az katman

STUN_TIME = 1.6                # parlak ışıkta kamaşma süresi (sn)
STUN_CD = 6.0                  # aynı canlı yeniden kamaşmadan önce (sn)
WARN_BAND = 1.35               # saldırgan canlı bu kat mesafede önce "sinsice izler" (uyarı)


# ================================================================== ışık hesapları
def light_level(dist, radius):
    """Bir ışık kaynağının dist uzaklıkta verdiği ışık (0..1). radius: kaynağın yarıçapı (px)."""
    if radius <= 0 or dist >= radius:
        return 0.0
    f = 1.0 - dist / float(radius)
    return f * f * (3 - 2 * f)                     # yumuşak düşüş


def light_at(x, y, sources, ambient=0.0):
    """(x, y) noktasındaki ışık: kaynaklar [(x, y, yarıçap), ...] ve ortam ışığı (0..1; 1 - mağara karanlığı)."""
    best = max(0.0, min(1.0, ambient))
    for sx, sy, r in sources:
        best = max(best, light_level(math.hypot(x - sx, y - sy), r))
    return best


def profile(kind):
    return LIGHT_PROFILE.get(kind, {"react": "indifferent", "sens": 0.0, "glow": 0, "stun": None})


def glow_radius(kind):
    """Canlının kendi saldığı ışık (renderer ışık haritasına eklenebilir)."""
    return profile(kind)["glow"]


def _spec(kind):
    if kind in CAVE_SPECS:
        return CAVE_SPECS[kind]
    from .entities import SPECS
    return SPECS[kind]


def _cat(kind):
    if kind in CAVE_ECO:
        return CAVE_ECO[kind]["cat"]
    from .ecosystem import eco
    return eco(kind)["cat"]


# ================================================================== karar
def decide(kind, light, dist, player_light=0.0, provoked=False, hp_frac=1.0, mem=None, now=0.0, bold=1.0):
    """Bir yeraltı canlısının bu anki davranışı (saf; durum yalnızca isteğe bağlı mem sözlüğünde).

    kind: tür · light: canlının bulunduğu yerdeki ışık (0..1) · dist: oyuncuya uzaklık (px) ·
    player_light: oyuncunun taşıdığı ışık yarıçapı (px) · provoked: oyuncu saldırdı mı · hp_frac: can oranı ·
    mem: canlı başına küçük sözlük (kamaşma bekleme süresi) · now: oyun zamanı (sn) · bold: karanlıkta
    cesurlaşma çarpanı (special_caves 'darkness' tehlikesi).

    Dönüş: {"action": idle|wander|flee|flee_light|approach_light|circle|stalk|attack|guard|stunned|blinded,
            "speed": hız çarpanı, "aggro": algılama çarpanı, "glow": px, "stun": sn, "msg": Türkçe ipucu ya da None}"""
    sp = _spec(kind)
    pr = profile(kind)
    cat = _cat(kind)
    ai = sp["ai"]
    react, sens = pr["react"], pr["sens"]
    out = {"action": "wander", "speed": 1.0, "aggro": 1.0, "glow": pr["glow"], "stun": 0.0, "msg": None}
    mem = mem if mem is not None else {}
    light = max(0.0, min(1.0, light))
    # ----------------------------------------------------- ışık tepkisi
    flee_light_at = 0.6 - 0.35 * sens               # hassas canlı daha loş ışıktan kaçar
    if react == "photophobic":
        stun_at = pr.get("stun")
        if stun_at is not None and light >= stun_at and now >= mem.get("stun_cd", -1e9):
            mem["stun_cd"] = now + STUN_CD
            mem["stun_until"] = now + STUN_TIME
            out.update(action="stunned", speed=0.0, aggro=0.0, stun=STUN_TIME,
                       msg="%s ışıktan gözleri kamaştı!" % sp["name"])
            return out
        if now < mem.get("stun_until", -1e9):
            out.update(action="stunned", speed=0.0, aggro=0.0, stun=mem["stun_until"] - now)
            return out
        if light >= flee_light_at:
            out.update(action="flee_light", speed=1.25, aggro=0.0,
                       msg=("%s ışıktan geri çekiliyor." % sp["name"]) if cat == "aggressive" else None)
            return out
        out["aggro"] = 1.0 - 0.6 * light            # loş ışıkta bile çekingen
    elif react == "phototactic":
        if player_light > 0 and dist < player_light * 2.2:
            orbit = 26.0 + sp.get("radius", 5) * 2
            if dist <= orbit:
                out.update(action="circle", speed=0.6, aggro=0.0)
            else:
                out.update(action="approach_light", speed=0.9, aggro=0.0)
            return out
        out["aggro"] = 0.0
    elif react == "blinded":
        if light >= 0.5 - 0.2 * sens:
            stun_at = pr.get("stun")
            if stun_at is not None and light >= stun_at and now >= mem.get("stun_cd", -1e9):
                mem["stun_cd"] = now + STUN_CD
                mem["stun_until"] = now + STUN_TIME
                out.update(action="stunned", speed=0.0, aggro=0.0, stun=STUN_TIME,
                           msg="%s ışıkta sendeledi!" % sp["name"])
                return out
            out.update(speed=0.65, aggro=0.45)
            out["blind"] = True
    elif react == "light_hunter":
        if player_light > 0:
            out["aggro"] = 1.0 + 0.5 * sens * min(1.0, player_light / 200.0)
    # ----------------------------------------------------- karanlıkta cesurlaşma (yalnızca saldırganlar)
    if cat == "aggressive" and light < 0.15:
        out["aggro"] *= bold
    # ----------------------------------------------------- temel davranış (mevcut AI kavramları)
    if ai == "ambient":
        out["action"] = "wander"
        return out
    if ai in ("prey", "hunter", "scavenger"):
        fr = sp.get("flee_r", 60)
        if dist < fr or provoked:
            out.update(action="flee", speed=max(out["speed"], 1.2))
        else:
            out["action"] = "wander" if not out.get("blind") else "blinded"
        return out
    if hp_frac < 0.25 and cat != "neutral":
        out.update(action="flee", speed=1.1, aggro=0.0, msg="%s yaralı, kaçıyor." % sp["name"])
        return out
    if ai == "defensive":
        gr = sp.get("guard_r", 50) * out["aggro"]
        if provoked or dist < gr:
            out["action"] = "attack"
        elif dist < gr * 1.6:
            out.update(action="guard", msg="%s seni uyarıyor; uzak dur." % sp["name"])
        else:
            out["action"] = "blinded" if out.get("blind") else "wander"
        return out
    # predator
    ar = sp.get("aggro_r", 100) * out["aggro"]
    if provoked or dist < ar:
        out["action"] = "attack"
    elif dist < ar * WARN_BAND:
        out.update(action="stalk", speed=0.7, msg="Karanlıkta bir şey seni izliyor..." if light < 0.3 else None)
    else:
        out["action"] = "blinded" if out.get("blind") else "wander"
    return out


# ================================================================== doğma
def habitat_ok(kind, tile, near_tiles=()):
    """Tür bu karoda doğabilir mi? near_tiles: çevredeki (8 komşu) karolar."""
    h = HABITAT.get(kind)
    sp = _spec(kind)
    if h is None:
        if sp.get("habitat") == "water":
            return tile in (WATER, DEEP)
        return tile in CAVE_FLOORS
    if "tiles" in h and tile not in h["tiles"]:
        return False
    if "tiles" not in h and tile not in CAVE_FLOORS:
        return False
    if "near" in h and not any(t in h["near"] for t in near_tiles):
        return False
    return True


def spawn_table(ctype, depth):
    """Mağara türü ve katmana göre [(tür, ağırlık)] (special_caves tablosu; güvenli derinlik kuralları uygulanır)."""
    from .special_caves import CAVE_TYPES
    out = []
    for kind, w in CAVE_TYPES[ctype]["creatures"]:
        if int(depth) < SAFE_DEPTH.get(kind, 1):
            continue
        if _spec(kind).get("rare"):
            w *= RARE_SPAWN_P
        out.append((kind, w))
    return out


def pick_species(seed, depth, ctype, tx, ty, tile, near_tiles=(), salt=0):
    """Bu karoda doğacak tür (deterministik) ya da None (yaşam alanına uyan yoksa)."""
    opts = [(k, w) for k, w in spawn_table(ctype, depth) if habitat_ok(k, tile, near_tiles)]
    if not opts:
        return None
    s = derive_seed(seed, "cave-fauna-%d-%d" % (int(depth), salt))
    r = hash2(s, tx, ty) * sum(w for _, w in opts)
    for k, w in opts:
        r -= w
        if r <= 0:
            return k
    return opts[-1][0]


def category(kind):
    """Pasif / Nötr / Agresif / Nadir / Özel yetenekli (keşif günlüğü için)."""
    sp = _spec(kind)
    if sp.get("ability"):
        return "special"
    if sp.get("rare"):
        return "rare"
    return _cat(kind)


CATEGORY_NAMES = {"passive": "Pasif", "neutral": "Nötr", "aggressive": "Agresif", "rare": "Nadir",
                  "special": "Özel yetenekli"}
ABILITY_DESC = {"echo": "Zifiri karanlıkta yankıyla yön bulur; çığlığı yakındaki canlıları kısa süre belli eder.",
                "refract": "Işığı kırar: yanında taşınan ışığın yarıçapını kısa süre büyütür."}


def ability_effect(kind, player_light=0.0):
    """Özel yeteneğin oyuncuya etkisi (kanca uygular): {"reveal_r": px} ya da {"light_bonus": px}."""
    ab = _spec(kind).get("ability")
    if ab == "echo":
        return {"reveal_r": 220.0, "duration": 4.0}
    if ab == "refract":
        return {"light_bonus": 60.0 if player_light > 0 else 30.0, "duration": 8.0}
    return {}


# ================================================================== kayıt
def register():
    """Yeni türleri entities.SPECS ve ecosystem.ECO içine ekler (bir kez; mevcut kayıtları değiştirmez)."""
    from .entities import SPECS
    from .ecosystem import ECO
    added = []
    for k, v in CAVE_SPECS.items():
        if k not in SPECS:
            SPECS[k] = dict(v)
            added.append(k)
        SPECS[k].setdefault("run", int(SPECS[k].get("speed", 50) * 1.8))   # kaçma/saldırı hızı
    for k, v in CAVE_ECO.items():
        ECO.setdefault(k, dict(v))
    return added
