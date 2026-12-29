"""v0.5.0 mevsimler, hava olayları ve dünya etkinlikleri (Game'e SeasonMixin olarak eklenir).

- Dört mevsim: İlkbahar, Yaz, Sonbahar, Kış. Her mevsim SEASON_DAYS oyun günü (varsayılan 15 gün; 1.0.0.4.3).
- Biyomun iklim sınıfı mevsim etkisini belirler: çöl kışın karla kaplanmaz, tropikal orman soğuk biyom gibi davranmaz.
- Günlük hava olayı (seed + gün ile deterministik): fırtına, kar, sis, sıcak/soğuk hava dalgası, kuraklık,
  kum fırtınası, kül yağmuru, spor bulutu. Yağmur v0.0.5'teki sistemle (health.weather_rain) birleşir.
- Dünya etkinlikleri: ilkbahar çiçeklenmesi, hasat şenliği, kış şenliği, göç dönemi, nadir balık sezonu, nadir canlı
  gözlemi, meteor yağmuru, kristal filizlenmesi. Zorunlu değildir; katılan oyuncu ödül/koleksiyon kazanır."""

import zlib

SEASON_DAYS = 15          # 1.0.0.4.3: çalışan dünyanın mevsim uzunluğu (15 ya da 90; game/v1043/calendar43.py ayarlar)
SEASONS = ("spring", "summer", "autumn", "winter")
SEASON_NAMES = {"spring": "İlkbahar", "summer": "Yaz", "autumn": "Sonbahar", "winter": "Kış"}
# biyom -> iklim sınıfı
CLIMATE = {"green_forest": "temperate", "meadow": "temperate", "dense_forest": "temperate",
           "autumn_forest": "temperate", "rocky_mountains": "temperate", "desert": "hot", "volcanic": "hot",
           "snowy_forest": "cold", "snowy_mountains": "cold", "swamp": "tropical", "tropical_forest": "tropical",
           "mushroom_forest": "tropical",
           # v0.5.1
           "savanna": "hot", "tundra": "cold", "ashlands": "hot", "red_canyon": "hot", "coral_shores": "tropical",
           "deep_mire": "tropical", "luminous_forest": "tropical", "ancient_forest": "temperate",
           "blossom_valley": "temperate", "forgotten_ruins": "temperate", "waterfall_valley": "temperate",
           "starfall_fields": "temperate"}
# iklim sınıfı × mevsim -> sıcaklık farkı (°C)
TEMP_OFFSET = {"temperate": {"spring": 0, "summer": 6, "autumn": -3, "winter": -10},
               "cold": {"spring": 3, "summer": 8, "autumn": 0, "winter": -6},
               "hot": {"spring": 0, "summer": 4, "autumn": -2, "winter": -6},
               "tropical": {"spring": 0, "summer": 2, "autumn": 0, "winter": -2}}
# zemin renk tonu (r, g, b) iklim × mevsim
TINT = {"temperate": {"spring": (1.0, 1.04, 0.98), "summer": (1.04, 1.0, 0.9), "autumn": (1.12, 0.92, 0.72),
                      "winter": (0.9, 0.95, 1.08)},
        "cold": {"spring": (0.98, 1.0, 1.02), "summer": (1.0, 1.02, 0.96), "autumn": (1.0, 0.98, 0.95),
                 "winter": (0.95, 0.97, 1.05)},
        "hot": {"spring": (1.0, 1.0, 0.98), "summer": (1.05, 1.0, 0.92), "autumn": (1.02, 0.98, 0.94),
                "winter": (0.97, 0.98, 1.02)},
        "tropical": {"spring": (1.0, 1.03, 1.0), "summer": (1.02, 1.02, 0.96), "autumn": (1.02, 1.0, 0.96),
                     "winter": (0.99, 1.0, 1.0)}}

# hava olayları: ad, iklim sınıfları, mevsimler, günlük olasılık, etkiler
WEATHER = {
    "storm": {"name": "Fırtına", "climates": ("temperate", "tropical"), "seasons": ("summer", "autumn"), "p": 0.18,
              "rain": 1.0, "temp": -3, "wind": True},
    "snow": {"name": "Kar yağışı", "climates": ("cold", "temperate"), "seasons": ("winter", "autumn", "spring"),
             "p": 0.35, "temp": -4, "snow": True},
    "fog": {"name": "Sis", "climates": ("temperate", "tropical", "cold"), "seasons": ("spring", "autumn", "winter"),
            "p": 0.16, "fog": 0.45},
    "heatwave": {"name": "Sıcak hava dalgası", "climates": ("temperate", "hot", "tropical"), "seasons": ("summer",),
                 "p": 0.2, "temp": 7, "thirst": 1.4, "norain": True},
    "coldwave": {"name": "Soğuk hava dalgası", "climates": ("temperate", "cold", "hot"), "seasons": ("winter",),
                 "p": 0.2, "temp": -7},
    "drought": {"name": "Kuraklık", "climates": ("temperate", "hot"), "seasons": ("summer",), "p": 0.12,
                "thirst": 1.25, "norain": True, "crops": 0.6},
    "sandstorm": {"name": "Kum fırtınası", "climates": ("hot",), "seasons": SEASONS, "p": 0.14, "biomes": ("desert",),
                  "fog": 0.5, "sand": True, "thirst": 1.2},
    "ashfall": {"name": "Kül yağmuru", "climates": ("hot",), "seasons": SEASONS, "p": 0.3, "biomes": ("volcanic",),
                "fog": 0.35, "ash": True},
    "spores": {"name": "Spor bulutu", "climates": ("tropical",), "seasons": ("spring", "autumn"), "p": 0.3,
               "biomes": ("mushroom_forest",), "fog": 0.25, "spores": True},
}

# v0.6.0 Yaratıcı hava kontrolü: doğal döngüde rastgele seçilmeyen, yalnızca elle seçilen durumlar
CREATIVE_WEATHER = {
    "rain": {"name": "Yağmur", "rain": 0.9, "rain_all": True, "temp": -1},
    "cloudy": {"name": "Bulutlu", "fog": 0.14, "temp": -1},
}
# dünya etkinlikleri
EVENTS = {
    "bloom": {"name": "İlkbahar Çiçeklenmesi", "seasons": ("spring",), "p": 0.35,
              "desc": "Çiçekler ve meyveler bol: toplarken iki kat ürün, arılar ve kelebekler çoğalır."},
    "harvest_fest": {"name": "Hasat Şenliği", "seasons": ("autumn",), "p": 0.35,
                     "desc": "Köyler ürünleri iki kat fiyata alır; köy görevlerinin ödülleri artar."},
    "winter_fest": {"name": "Kış Şenliği", "seasons": ("winter",), "p": 0.35,
                    "desc": "Köylerde fenerler yanar; tanıdığın her köylü bir kez hediye verir."},
    "migration": {"name": "Göç Dönemi", "seasons": ("spring", "autumn"), "p": 0.25,
                  "desc": "Sürüler yer değiştiriyor: geyik, at ve keçi sürüleri daha sık görülür."},
    "fish_season": {"name": "Nadir Balık Sezonu", "seasons": SEASONS, "p": 0.12,
                    "desc": "Nadir balıkların oltaya gelme olasılığı üç kat."},
    "rare_sighting": {"name": "Nadir Canlı Gözlemi", "seasons": SEASONS, "p": 0.1,
                      "desc": "Nadir renkli canlılar bugün çok daha sık görülür."},
    "meteor": {"name": "Meteor Yağmuru", "seasons": ("summer", "autumn", "winter"), "p": 0.1, "night": True,
               "desc": "Gece gökten yıldız taşları düşer: çevrede meteor parçaları ara."},
    "crystal_bloom": {"name": "Kristal Filizlenmesi", "seasons": ("spring", "winter"), "p": 0.08,
                      "desc": "Nadir kristal kümeleri yüzeye çıktı: kayalık ve dağlık yerlere bak."},
}


def _h(*parts):
    return zlib.crc32(repr(parts).encode()) & 0xFFFFFFFF


def season_of_day(day, n=None):
    return SEASONS[((max(1, day) - 1) // (n or SEASON_DAYS)) % 4]


def climate_of(biome):
    return CLIMATE.get(biome, "temperate")


def weather_of(seed, day, biome, mult=1.0, season_day=None):
    """O gün o biyomdaki hava olayı kimliği ya da None (deterministik). mult: v0.6.0 hava sıklığı."""
    cl = climate_of(biome)
    s = season_of_day(day if season_day is None else season_day)
    h = _h(seed, "weather", day)
    cands = [w for w, d in WEATHER.items() if cl in d["climates"] and s in d["seasons"]
             and ("biomes" not in d or biome in d["biomes"])]
    if not cands:
        return None
    w = cands[h % len(cands)]
    if (h >> 8) % 1000 / 1000.0 < WEATHER[w]["p"] * 1.6 * mult:
        if w == "snow" and cl == "temperate" and s != "winter":
            return None                    # ılıman bölgede yalnızca kışın kar
        return w
    return None


def event_of(seed, day):
    """O günün dünya etkinliği ya da None."""
    s = season_of_day(day)
    h = _h(seed, "event", day)
    if h % 100 >= 40:
        return None
    cands = [e for e, d in EVENTS.items() if s in d["seasons"]]
    e = cands[(h >> 8) % len(cands)]
    return e if ((h >> 16) % 1000) / 1000.0 < EVENTS[e]["p"] * 2.2 else None


class SeasonMixin:
    def _init_seasons(self, data=None):
        data = data or {}
        self.event_log = {int(k): v for k, v in (data.get("events") or {}).items()} if isinstance(
            data.get("events"), dict) else {}
        self.event_part = dict(data.get("part") or {})      # etkinliğe katılım (gün:etkinlik -> sayı)
        self._season_seen = data.get("seen_season")
        self._wx_day = None

    def seasons_dump(self):
        return {"events": {str(k): v for k, v in self.event_log.items()}, "part": self.event_part,
                "seen_season": self._season_seen}

    @property
    def season(self):
        off = getattr(self, "rules", {}).get("season_offset", 0)       # v1.0.0 başlangıç mevsimi
        if not getattr(self, "rules", {}).get("seasons", True):      # v0.6.0: mevsim döngüsü kapalı
            return season_of_day(1 + off)
        return season_of_day(self.day + off)

    @property
    def season_name(self):
        return SEASON_NAMES[self.season]

    def season_day(self):
        return (self.day + getattr(self, "rules", {}).get("season_offset", 0) - 1) % SEASON_DAYS + 1

    def climate(self):
        if getattr(self, "depth", 0) > 0:
            return "underground"
        return climate_of(self.biome)

    def weather_id(self):
        if getattr(self, "depth", 0) > 0:
            return None
        ov = getattr(self, "weather_override", None)                   # v0.6.0 Yaratıcı: hava kontrolü
        if ov is not None:
            return ov or None
        r = getattr(self, "rules", {})
        off = r.get("season_offset", 0)
        return weather_of(self.seed, self.day, self.biome, r.get("weather_mult", 1.0),
                          (self.day + off) if r.get("seasons", True) else 1 + off)

    def weather(self):
        w = self.weather_id()
        return (WEATHER.get(w) or CREATIVE_WEATHER.get(w)) if w else None

    def event_id(self):
        if not getattr(self, "rules", {}).get("world_events", True):      # v0.6.0 PDF: olaylar kapalı
            return None
        return event_of(self.seed, self.day)

    def season_temp(self):
        """Mevsim + hava olayının ortam sıcaklığına katkısı (°C)."""
        cl = self.climate()
        if cl == "underground":
            return 0.0
        t = TEMP_OFFSET[cl][self.season]
        w = self.weather()
        if w:
            t += w.get("temp", 0)
        return float(t)

    def season_tint(self):
        cl = self.climate()
        if cl == "underground":
            return (1.0, 1.0, 1.0)
        return TINT[cl][self.season]

    def fog_level(self):
        w = self.weather()
        if not w or not w.get("fog"):
            return 0.0
        if self.weather_id() == "fog" and not (0.2 < self.time < 0.45 or self.time > 0.75):
            return w["fog"] * 0.4               # sis sabah ve akşam yoğun
        return w["fog"]

    def thirst_factor(self):
        w = self.weather()
        return w.get("thirst", 1.0) if w else 1.0

    def rain_override(self, r):
        """Mevsim ve hava olayına göre yağış: kuraklıkta yağmur yok, fırtınada sağanak; kışın ılıman yağmur kara döner."""
        if getattr(self, "weather_override", None) == "":
            return 0.0                                   # yaratıcı: açık hava seçildi
        w = self.weather()
        if w and w.get("norain"):
            return 0.0
        if w and w.get("rain"):
            hour = self.time * 24
            if w.get("rain_all") or 9 <= hour <= 20:
                r = max(r, w["rain"] * 0.8)
        return r

    def snowing(self):
        w = self.weather()
        if w and w.get("snow"):
            return True
        return self.climate() == "temperate" and self.season == "winter" and getattr(self.health, "rain", 0) > 0

    def frozen_water(self):
        """Kışın soğuk ve ılıman bölgelerde göl ve dereler donar (balık tutulamaz; buzu kırıp içilir).
        v0.5.0 PDF: donan su görünür ve yürünür (seasonal_life.ice_tick sığ suyu buza çevirir)."""
        from .seasonal_life import freeze_active
        return freeze_active(self, self.climate())

    # -------------------------------------------------------------- günlük kontrol
    def update_seasons(self):
        """Saniyede bir çağrılır: mevsim değişimi ve günün etkinliği duyurusu."""
        from . import seasonal_life as _sl          # v0.5.0 PDF: donan su, etkinlik etkileri, mevsim sesleri
        _sl.ice_tick(self)
        _sl.event_day_tick(self)
        _sl.season_sound_tick(self, 1.0)
        s = self.season
        if s != self._season_seen:
            first = self._season_seen is None
            self._season_seen = s
            if not first:
                if getattr(self, "show_event_msgs", True):      # v1.0.0.3.8: Ayarlar > Arayüz > Olay yazıları
                    self.msg("Mevsim değişti: %s" % SEASON_NAMES[s], 4)
                self.journal_event("%s başladı" % SEASON_NAMES[s])
                self.stat_add("seasons", 1)
        if self._wx_day != self.day:
            self._wx_day = self.day
            e = self.event_id()
            if e and self.day not in self.event_log:
                self.event_log[self.day] = e
                ev = EVENTS[e]
                if getattr(self, "show_event_msgs", True):
                    self.msg("Dünya etkinliği: %s — %s" % (ev["name"], ev["desc"]), 6)
                self._journal_mark("world_events", e, "Etkinlik: %s" % ev["name"])
            w = self.weather_id()
            if w:
                if getattr(self, "show_event_msgs", True):
                    self.msg("Hava: %s" % (WEATHER.get(w) or CREATIVE_WEATHER[w])["name"], 3)
                self._journal_mark("weather", w)

    def event_mult(self, kind):
        """Etkinlik çarpanları: 'gather', 'rare_fish', 'variant', 'herd', 'sell_crops', 'quest_reward'."""
        e = self.event_id()
        return {("bloom", "gather"): 2.0, ("fish_season", "rare_fish"): 3.0, ("rare_sighting", "variant"): 6.0,
                ("migration", "herd"): 2.0, ("harvest_fest", "sell_crops"): 2.0,
                ("harvest_fest", "quest_reward"): 1.5}.get((e, kind), 1.0)

    def event_participate(self, what):
        e = self.event_id()
        if not e:
            return
        key = "%d:%s" % (self.day, e)
        n = self.event_part.get(key, 0)
        self.event_part[key] = n + 1
        if hasattr(self, "quest_event"):
            self.quest_event("event", e)                     # v1.0.0.3.5 etkinlik görevleri
        if n == 0:
            self.stat_add("events_joined", 1)
            self.msg("%s etkinliğine katıldın!" % EVENTS[e]["name"], 3)
            self._journal_mark("events_joined", e, "Etkinliğe katıldın: %s" % EVENTS[e]["name"])
