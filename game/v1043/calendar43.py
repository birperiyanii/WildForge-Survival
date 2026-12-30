"""1.0.0.4.3 takvim (kullanıcı kararları 2026-12-24 23:23-23:34).

* Yıl 12 ay, 4 mevsim. Varsayılan mevsim 15 gün (ay 5 gün, yıl 60 gün); seçenek 90 gün (ay 30 gün, yıl 360 gün).
* Tek zaman kaynağı oyunun gün sayacıdır (Game.day); ay, yıl, mevsim ve şenlikler ondan hesaplanır, ayrıca kaydedilmez.
* Şenlikler sabit tarihlidir: ayın ortası (3. ya da 15. gün), Yeni Yıl 1 Filizay. Göç, nadir balık, nadir canlı ve kristal
  günleri rastgele kalır.
* Eski dünyalar (5 günlük mevsim) bulundukları mevsimin aynı yerinden devam eder (convert)."""

from .. import seasons as S

MONTHS = ("Filizay", "Yeşeren", "Çiçekay", "Altıngün", "Korgün", "Başakay", "Bakıray", "Rüzgâray", "Sisay", "Buzay", "Ayazgün",
          "Gecekış")
FESTS = {0: "new_year", 2: "bloom", 4: "meteor", 6: "harvest_fest", 10: "winter_fest"}       # ay (0 tabanlı) → etkinlik
RANDOM = ("migration", "fish_season", "rare_sighting", "crystal_bloom")
FEST_TEXT = {
    "new_year": ("Yeni Yıl", "Köylerde kutlama var: köylüler yeni yılını kutlar, gece havai fişekler atılır."),
    "bloom": ("Çiçek Şenliği", "Topladığın bitki, meyve ve çiçekler iki kat."),
    "meteor": ("Yıldız Gecesi", "Gece gökten yıldız taşları yağar; düştükleri yer haritada işaretlenir."),
    "harvest_fest": ("Hasat Şenliği", "Köyler ekinleri iki kat fiyata alır."),
    "winter_fest": ("Kış Şenliği", "Tanıdığın her köylü bir hediye verir."),
}


def mid(n):
    """n günlük mevsimde şenliğin ayın kaçında olduğu: 5 günlük ayda 3, 30 günlük ayda 15."""
    return (n // 3 + 1) // 2


def date_of(day, n):
    """Takvim günü (1 tabanlı, mevsim kayması eklenmiş) → (yıl, ay 0-11, ayın günü, yılın günü)."""
    q = max(1, int(day)) - 1
    y, d = divmod(q, n * 4)
    m, md = divmod(d, n // 3)
    return y + 1, m, md + 1, d + 1


def fest_on(month, mday, n):
    e = FESTS.get(month)
    return e if e and mday == (1 if e == "new_year" else mid(n)) else None


def _idx(o):
    return {"summer": 1, "autumn": 2, "winter": 3}.get(o.get("start_season"), 0)


def convert(o, day):
    """1.0.0.4.2 ve öncesinin ayarları: 5 günlük mevsimdeki yeri yeni takvime taşır. Bir kez."""
    if o.get("cal43"):
        return o
    o["cal43"] = 1
    from ..modes import season_len
    q = (int(day) - 1) + 5 * _idx(o) + int(o.get("season_shift", 0) or 0)
    if day <= 1 and not o.get("season_shift"):
        return o
    _put(o, day, (q // 5) % 4, (q % 5) / 5.0, season_len(o))
    return o


def _put(o, day, season, frac, n):
    o["season_shift"] = (season * n + int(frac * n) - (int(day) - 1) - n * _idx(o)) % (n * 4)


def relength(o, day, old):
    """Kayıtlı dünyada mevsim uzunluğu değişti: bugünkü mevsim aynı oranda sürer."""
    from ..modes import season_len
    a, b = season_len({"season_len": old}), season_len(o)
    if a == b:
        return
    q = (int(day) - 1) + a * _idx(o) + int(o.get("season_shift", 0) or 0)
    _put(o, day, (q // a) % 4, (q % a) / float(a), b)


def install(Game):
    for k, (nm, desc) in FEST_TEXT.items():
        S.EVENTS.setdefault(k, {"seasons": ("spring",), "p": 0.0})
        S.EVENTS[k].update(name=nm, desc=desc)
    S.EVENTS["meteor"]["night"] = True

    def event_of(seed, day):
        """Rastgele dünya etkinlikleri (şenlik günleri dışında)."""
        s = S.season_of_day(day)
        h = S._h(seed, "event", day)
        if h % 100 >= 40:
            return None
        cands = [e for e in RANDOM if s in S.EVENTS[e]["seasons"]]
        e = cands[(h >> 8) % len(cands)]
        return e if ((h >> 16) % 1000) / 1000.0 < S.EVENTS[e]["p"] * 2.2 else None
    S.event_of = event_of

    def cal_day(self):
        """Takvim günü sayacı: oyun günü + başlangıç mevsimi kayması. Mevsim uzunluğu da burada etkin olur."""
        r = self.rules
        S.SEASON_DAYS = r.get("season_days", 15)
        return self.day + r.get("season_offset", 0)
    Game.cal_day = cal_day

    def date(self):
        d = cal_day(self)
        return date_of(d, S.SEASON_DAYS)
    Game.date = date

    def date_text(self, year=False):
        y, m, d, _q = date(self)
        return "%d %s (%d)" % (d, MONTHS[m], m + 1) + (" · %d. yıl" % y if year else "")
    Game.date_text = date_text

    def hour_text(self):
        t = int(self.time * 24 * 60)
        return "%02d:%02d" % (t // 60, t % 60)
    Game.hour_text = hour_text

    def event_id(self):
        if not self.rules.get("world_events", True) or self.mode == "farm":      # Tarım ve Doğa: kendi şenlikleri var
            return None
        d = cal_day(self)
        _y, m, md, _q = date_of(d, S.SEASON_DAYS)
        return (fest_on(m, md, S.SEASON_DAYS) if self.day > 1 else None) or S.event_of(self.seed, d)
    Game.event_id = event_id

    _season = Game.season

    def season(self):
        cal_day(self)
        return _season.fget(self)
    Game.season = property(season)

    def season_day(self):
        return (cal_day(self) - 1) % S.SEASON_DAYS + 1
    Game.season_day = season_day
    _wid = Game.weather_id

    def weather_id(self):
        cal_day(self)
        return _wid(self)
    Game.weather_id = weather_id

    def next_seasons(self):
        """[(mevsim adı, kaç gün sonra)] sıradaki dört mevsim."""
        d = cal_day(self) - 1
        n = S.SEASON_DAYS
        return [(S.SEASON_NAMES[S.SEASONS[(d // n + i) % 4]], (d // n + i) * n - d) for i in range(1, 5)]
    Game.next_seasons = next_seasons

    def next_fests(self):
        """[(etkinlik, ay, gün, kaç gün sonra)] sıradaki şenlikler, yakından uzağa."""
        d = cal_day(self)
        n = S.SEASON_DAYS
        q = (d - 1) % (n * 4)
        out = []
        for m, e in FESTS.items():
            md = 1 if e == "new_year" else mid(n)
            out.append(((m * (n // 3) + md - 1 - q) % (n * 4), e, m, md))
        return [(e, m, md, left) for left, e, m, md in sorted(out)]
    Game.next_fests = next_fests

    # ------------------------------------------------------------ eski dünyalar ve yeni dünya işareti
    _new = Game.__init__

    def __init__(self, *a, **kw):
        _new(self, *a, **kw)
        self.options.setdefault("cal43", 1)
    Game.__init__ = __init__
    _fs = Game.from_save.__func__

    def from_save(cls, data):
        data = dict(data)
        o = data["options"] = dict(data.get("options") or {})
        convert(o, int(data.get("day", 1)))
        return _fs(cls, data)
    Game.from_save = classmethod(from_save)

    # ------------------------------------------------------------ Yıldız Gecesi: üç meteor; Yeni Yıl: köy kutlaması
    _sec = Game._v050_second

    def _v050_second(self):
        r = _sec(self)
        e = self.event_id()
        if self.depth > 0:
            return r
        if e == "meteor" and 0.75 < self.time < 0.98 and self._meteor_day == self.day:
            k = self.__dict__.setdefault("_stars43", [0, 0])
            if k[0] != self.day:
                k[0], k[1] = self.day, 0
            if k[1] < 4 and self.time > 0.79 + k[1] * 0.04:
                k[1] += 1
                star_fall(self)
        elif e == "new_year":
            new_year_tick(self)
        return r
    Game._v050_second = _v050_second


def star_fall(g):
    """Yıldız Gecesi: oyuncunun çevresine bir yıldız taşı düşer."""
    import math
    from ..biomes import WATER, DEEP, MARSH, LAVA
    p, w = g.player, g.world
    for _ in range(30):
        a, r = g.rng.uniform(0, math.tau), g.rng.uniform(5, 14)
        tx, ty = int(p.x // 32 + math.cos(a) * r), int(p.y // 32 + math.sin(a) * r)
        if (tx >> 4, ty >> 4) in w.chunks and not w.tile_blocked(tx, ty) and w.tile_at(tx, ty) not in (WATER, DEEP, MARSH, LAVA) \
                and w.obj_at(tx, ty) is None:
            x, y = (tx + 0.5) * 32, (ty + 0.5) * 32
            w.spawn_drop(["starstone", 1], x, y, delay=0.4)
            g.burst(x, y, (1.0, 0.92, 0.55), 14)
            g.map_markers.append({"tx": tx, "ty": ty, "layer": 0, "kind": "custom", "label": "Yıldız taşı"})
            g.msg("Bir yıldız taşı düştü! Haritada işaretlendi.", 3)
            g.sound("crystal")
            return True
    return False


FIRE_COL = ((1.0, 0.35, 0.3), (1.0, 0.85, 0.35), (0.45, 0.85, 1.0), (0.6, 1.0, 0.5), (0.95, 0.55, 1.0))


def new_year_tick(g):
    """Yeni Yıl gecesi köyün üstünde havai fişekler (köy yakındayken)."""
    if not (g.time > 0.79 or g.time < 0.04) or g.rng.random() > 0.45:
        return
    v = near_village(g)
    if v is None:
        return
    p = g.player
    x, y = p.x + g.rng.uniform(-220, 220), p.y + g.rng.uniform(40, 200)
    c = FIRE_COL[g.rng.randrange(len(FIRE_COL))]
    for _i in range(3):
        g.burst(x, y, c, 14)
    g.sound("sfx_firework43")
    if not g.__dict__.get("_ny43") == g.day:
        g._ny43 = g.day
        g.event_participate("newyear")


def near_village(g):
    """Uyanık bir köylü yakında mı (köy kutlaması orada görünür)."""
    p = g.player
    return next((n for n in g.npcs.values() if abs(n.x - p.x) < 460 and abs(n.y - p.y) < 460), None)


def greeting(g, npc):
    """Yeni Yıl ve şenlik günlerinde köylünün ilk sözü (günde bir kez)."""
    e = g.event_id()
    if e != "new_year" or npc.d.get("ny43") == g.day:
        return None
    npc.d["ny43"] = g.day
    g.event_participate("newyear")
    return "%d. yılın kutlu olsun! Akşam köyde havai fişek atacağız, sen de gel." % g.date()[0]
