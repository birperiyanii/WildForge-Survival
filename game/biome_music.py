"""v1.0.0.3.5 (v1.0.0 Final PDF §17 Ses: biyom müzikleri): biyoma, derinliğe ve duruma göre arka plan müziği.

Parçalar tools/make_music.py ile üretilir (assets/sounds/music_<parça>.wav). Seçim önceliği:
  boss savaşı > ana menü > yeraltı (özel mağara türü, yoksa derinlik) > köy içi > gece > biyom
Parça değişimi sık titremesin diye yeni seçim en az MIN_HOLD saniye korunur (boss ve menü hemen geçer).
Bir parça dosyası yoksa sakin müziğe (music_calm) düşülür; oyun hiçbir zaman sessiz kalmaz."""

# parça kimliği -> (ad, ruh hali) · ses dosyası: "music_" + kimlik
TRACKS = {
    "forest": ("Yeşil Patikalar", "calm"),
    "deep_forest": ("Sık Ağaçlar", "mystic"),
    "autumn": ("Sonbahar Rüzgârı", "warm"),
    "desert": ("Kum Tepeleri", "exotic"),
    "snow": ("Kar Sessizliği", "cold"),
    "swamp": ("Bataklık Sisi", "dark"),
    "meadow": ("Çayır Şarkısı", "bright"),
    "mountain": ("Kaya Yükseklikleri", "epic"),
    "tropical": ("Tropik Davul", "lively"),
    "volcanic": ("Kor Toprak", "tense"),
    "mystic": ("Parlayan Diyar", "mystic"),
    "ruins": ("Unutulmuş Taşlar", "mystic"),
    "cave_shallow": ("Damlayan Tüneller", "cave"),
    "cave_deep": ("Derin Karanlık", "cave_dark"),
    "cave_crystal": ("Kristal Yankısı", "crystal"),
    "cave_ice": ("Buz Salonları", "cold"),
    "cave_lava": ("Lav Nabzı", "tense"),
    "cave_lake": ("Yeraltı Gölü", "calm"),
    "cave_mushroom": ("Spor Ormanı", "mystic"),
    "cave_ancient": ("Antik Yankı", "cave_dark"),
    "night": ("Gece Nöbeti", "night"),
    "village": ("Köy Meydanı", "bright"),
    "boss": ("Efsanevi Düşman", "battle"),
    "menu": ("WildForge", "epic"),
}

# biyom -> parça (12 ana + 12 özel biyom ve yeni biyomlar)
BIOME_TRACK = {
    "green_forest": "forest", "dense_forest": "deep_forest", "autumn_forest": "autumn", "desert": "desert",
    "snowy_forest": "snow", "snowy_mountains": "mountain", "swamp": "swamp", "meadow": "meadow",
    "rocky_mountains": "mountain", "tropical_forest": "tropical", "volcanic": "volcanic",
    "mushroom_forest": "mystic",
    "crystal_caverns": "cave_crystal", "ancient_forest": "deep_forest", "luminous_forest": "mystic",
    "ashlands": "volcanic", "frozen_caverns": "cave_ice", "blossom_valley": "meadow", "deep_mire": "swamp",
    "red_canyon": "desert", "coral_shores": "tropical", "forgotten_ruins": "ruins", "waterfall_valley": "forest",
    "starfall_fields": "mystic", "savanna": "desert", "tundra": "snow", "mushroom_caverns": "cave_mushroom",
}
DEPTH_TRACK = {1: "cave_shallow", 2: "cave_shallow", 3: "cave_deep", 4: "cave_ancient", 5: "cave_deep"}
MIN_HOLD = 20.0             # sn
FALLBACK = "calm"


def sound_name(track):
    return "music_" + track


def pick(biome=None, depth=0, cave_type_music=None, night=False, in_village=False, boss=False, menu=False):
    """Şu an çalması gereken parça kimliği."""
    if boss:
        return "boss"
    if menu:
        return "menu"
    if depth and depth > 0:
        if cave_type_music and cave_type_music in TRACKS:
            return cave_type_music
        if biome in BIOME_TRACK and BIOME_TRACK[biome].startswith("cave_"):
            return BIOME_TRACK[biome]
        return DEPTH_TRACK.get(depth, "cave_deep")
    if in_village:
        return "village"
    if night:
        return "night"
    return BIOME_TRACK.get(biome, "forest")


class MusicDirector:
    """Seçimi zamanla yumuşatır: aynı parça sürerken değişmez, yeni parça MIN_HOLD dolunca geçer."""

    def __init__(self):
        self.current = None
        self.pending = None
        self.held = 0.0

    def update(self, dt, want, urgent=False):
        """want: istenen parça. Döner: çalınması gereken parça kimliği."""
        self.held += dt
        if self.current is None or urgent or want in ("boss", "menu") or self.current in ("boss", "menu"):
            if want != self.current:
                self.current, self.held = want, 0.0
            self.pending = None
            return self.current
        if want == self.current:
            self.pending = None
            return self.current
        self.pending = want
        if self.held >= MIN_HOLD:
            self.current, self.held, self.pending = want, 0.0, None
        return self.current


def resolve(sounds, track):
    """Yüklü ses sözlüğünde parça yoksa sakin müziğe düşer."""
    name = sound_name(track)
    if name in sounds:
        return name
    return sound_name(FALLBACK) if sound_name(FALLBACK) in sounds else None
