"""v0.4.0 (PDF §34) türe özgü canlı sesleri ve böcek sesleri.

Kivy'ye bağlı değildir. Ses yalnızca adıyla g.sound(...) kuyruğuna girer; main.py assets/sounds içindeki
bütün .wav dosyalarını otomatik yükler (tools/make_pdf_sounds.py üretir).

- VOICE: tür -> ses adı. Her canlı türü merkezi veriden sesini alır; yeni tür eklemek için yalnız bu tabloya
  bir satır yeter (AI'ya dokunulmaz).
- ambient_tick: oyuncuya yakın, görünür ve uyanık bir canlıyı seçip ara sıra sesini çalar (gece kuşları,
  gündüz ötücüler; uyuyan canlı ses çıkarmaz). Bir tür aynı sesi kısa sürede tekrar çalmaz.
- insect_tick: biyom, saat ve mevsime göre böcek sesleri (cırcır böceği gece, ağustos böceği yaz öğlesi,
  arı çayır/çiçek, sivrisinek bataklık, ışıl böcek mantar ormanı). Kışın ve soğuk biyomlarda böcek susar.
- on_hurt / on_alarm: yaralanan veya tehlike sezen canlının türüne özgü sesi.

Ses kanalı: amb_* adları 'Ortam' kanalına aittir (v1.0.0.3.4 ses ayarları: game/audio_map.py, varsa).
Kapatma: arayüz g.ambient_muted = True yaparsa canlı/böcek sesleri kuyruğa hiç girmez (ses ayarlarındaki
'Ortam' kanalı kapalıyken bağlanabilir)."""

import math

VOICE = {
    "deer": "amb_deer", "wolf": "amb_wolf", "fox": "amb_fox", "desert_fox": "amb_fox", "arctic_fox": "amb_fox",
    "boar": "amb_boar", "bear": "amb_bear", "mountain_goat": "amb_goat", "sheep": "amb_sheep", "cow": "amb_cow",
    "horse": "amb_horse", "chicken": "amb_chicken", "camel": "amb_camel", "frog": "amb_frog",
    "spore_toad": "amb_toad", "owl": "amb_owl", "crow": "amb_crow", "vulture": "amb_vulture", "eagle": "amb_eagle",
    "parrot": "amb_parrot", "toucan": "amb_parrot", "monkey": "amb_monkey", "jaguar": "amb_jaguar",
    "snake": "amb_snake", "crocodile": "amb_croc", "heron": "amb_heron", "songbird": "bird",
    "rabbit": "amb_squeak", "snow_hare": "amb_squeak", "desert_hare": "amb_squeak", "squirrel": "amb_squeak",
    "hedgehog": "amb_squeak", "cave_rat": "amb_squeak", "lizard": "amb_squeak", "bat": "amb_bat",
    "ember_lizard": "amb_lava_hiss", "lava_crab": "amb_lava_hiss", "clockwork_beetle": "amb_clockwork",
    "scorpion": "amb_beetle", "cave_beetle": "amb_beetle", "ice_beetle": "amb_beetle", "crystal_crawler": "amb_beetle",
    "cave_spider": "amb_beetle", "blind_salamander": "amb_squeak", "cave_lurker": "amb_bear",
    # böcek türleri (havada uçan canlılar): kendi vızıltıları
    "bee": "amb_bee", "mosquito": "amb_mosquito", "glow_bug": "amb_glowbug", "butterfly": None,
    "swamp_fish": None,
}
# yalnızca gece / yalnızca gündüz ses veren türler
NIGHT_ONLY = {"owl", "wolf", "bat", "frog", "spore_toad", "glow_bug"}
DAY_ONLY = {"songbird", "parrot", "toucan", "monkey", "chicken", "crow", "eagle", "bee", "cow", "sheep", "goat",
            "mountain_goat"}
HEAR_R = 420.0          # duyulma mesafesi (px)
SPECIES_CD = 9.0        # aynı tür en erken kaç saniyede bir ses verir

# biyom -> [(böcek sesi, koşul)] ; koşul: "night" | "day" | "noon" | "any"
INSECTS = {
    "green_forest": [("amb_cricket", "night")], "meadow": [("amb_cricket", "night"), ("amb_bee", "day")],
    "dense_forest": [("amb_cricket", "night")], "autumn_forest": [("amb_cricket", "night")],
    "desert": [("amb_cricket", "night")], "savanna": [("amb_cicada", "noon"), ("amb_cricket", "night")],
    "swamp": [("amb_mosquito", "any"), ("amb_frog", "night")], "deep_mire": [("amb_mosquito", "any")],
    "tropical_forest": [("amb_cicada", "noon"), ("amb_cricket", "night")],
    "coral_shores": [("amb_cicada", "noon")], "mushroom_forest": [("amb_glowbug", "night")],
    "luminous_forest": [("amb_glowbug", "night")], "blossom_valley": [("amb_bee", "day"), ("amb_cricket", "night")],
    "ancient_forest": [("amb_cricket", "night")], "waterfall_valley": [("amb_cricket", "night")],
    "forgotten_ruins": [("amb_cricket", "night")], "starfall_fields": [("amb_cricket", "night")],
}
INSECT_SEASONS = {"amb_cicada": ("summer",), "amb_bee": ("spring", "summer"),
                  "amb_mosquito": ("spring", "summer", "autumn"), "amb_cricket": ("spring", "summer", "autumn"),
                  "amb_glowbug": ("spring", "summer", "autumn", "winter"), "amb_frog": ("spring", "summer")}


def voice_of(kind):
    return VOICE.get(kind)


def _enabled(g):
    """Arayüz canlı/böcek seslerini kapatmak isterse g.ambient_muted = True yapar."""
    return not g.__dict__.get("ambient_muted", False)


def _season(g):
    try:
        return g.season()
    except Exception:
        return "summer"


def _time_ok(g, cond):
    hour = (g.time * 24.0) % 24
    if cond == "any":
        return True
    night = g.is_night()
    if cond == "night":
        return night
    if cond == "day":
        return not night
    if cond == "noon":
        return 10 <= hour < 17
    return True


def _can_voice(g, kind):
    if kind in NIGHT_ONLY and not g.is_night():
        return False
    if kind in DAY_ONLY and g.is_night():
        return False
    return True


def _cd(g):
    return g.__dict__.setdefault("_voice_cd", {})


def emit(g, kind, force=False):
    """Türün sesini çalar (soğuma süresine uyar). Çalındıysa ses adını döner."""
    name = VOICE.get(kind)
    if not name or not _enabled(g):
        return None
    cd = _cd(g)
    now = getattr(g, "play_time", 0.0)
    if not force and now < cd.get(kind, -99.0):
        return None
    cd[kind] = now + SPECIES_CD
    g.sound(name)
    return name


def ambient_tick(g, am):
    """Yakındaki uyanık bir canlının sesi (ecosystem yöneticisi 6–14 sn'de bir çağırır)."""
    if not _enabled(g):
        return None
    p = g.player
    cands = []
    for a in am.animals:
        if not a.alive or getattr(a, "sleep", False) or getattr(a, "hidden", 0) > 0:
            continue
        if getattr(a, "layer", 0) != getattr(g, "depth", 0):
            continue
        if not VOICE.get(a.kind) or not _can_voice(g, a.kind):
            continue
        d = math.hypot(a.x - p.x, a.y - p.y)
        if d < HEAR_R:
            cands.append((d, a))
    if not cands:
        return None
    cands.sort(key=lambda t: t[0])
    pick = cands[min(len(cands) - 1, int(g.rng.random() * min(3, len(cands))))][1]
    return emit(g, pick.kind)


def insect_tick(g):
    """Biyom/saat/mevsime uygun böcek sesi (yerüstünde)."""
    if getattr(g, "depth", 0) or not _enabled(g):
        return None
    try:
        biome = g.biome
    except Exception:
        return None
    opts = INSECTS.get(biome)
    if not opts:
        return None
    season = _season(g)
    try:
        w = g.weather() or {}
    except Exception:
        w = {}
    if w.get("rain") or w.get("snow") or w.get("sand"):
        return None                                   # yağmurda/karda böcekler susar
    ok = [s for s, cond in opts if _time_ok(g, cond) and season in INSECT_SEASONS.get(s, ("summer",))]
    if not ok:
        return None
    name = ok[int(g.rng.random() * len(ok)) % len(ok)]
    cd = _cd(g)
    now = getattr(g, "play_time", 0.0)
    if now < cd.get(name, -99.0):
        return None
    cd[name] = now + 12.0
    g.sound(name)
    return name


def on_hurt(g, a):
    """Yaralanan canlının sesi (oyuncuya yakınsa)."""
    p = g.player
    if math.hypot(a.x - p.x, a.y - p.y) < HEAR_R:
        return emit(g, a.kind, force=True)
    return None
