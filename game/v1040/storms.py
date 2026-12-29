"""1.0.0.4 mevsim fırtınaları ve birikintiler (kullanıcı 2026-12-24 23:16: "Mevsimlerde biyomlara göre şiddetlenecek.
Çöl içinde kum fırtınası düşünüyorum, tozlu kar gibi kum birikintileri de oluşabilmeli").

* Kış: soğuk diyarlarda tipi çıkar; Tozlu Kar öbekleri büyür ve çoğalır. Yazın küçülür.
* Yaz: çölde kum fırtınası sık ve güçlüdür; ardından Kum Birikintisi kalır, iki günde dağılır.
* Birikinti Tozlu Kar gibi dizine kadar batırır ve yavaşlatır; hasar vermez, geçit kapatmaz.

Birikintinin yeri dünyada sabit bir gürültü alanıdır; iki sayı (kar ve kum seviyesi, 0..1) alanın ne kadarının örtülü
olduğunu belirler. Böylece kayıt ve ağ için iki sayı ile kazılan yerlerin listesi yeter. Mevsim buzu gibi yalnız yüklü
chunk'ların karoları değişir; oyuncunun değiştirdiği zemine, yapıların yanına, tarlaya ve köylere dokunulmaz."""

from .powder import POWDER, MOVE

DRIFT = 58
STEPS = 10                               # seviye bu kadar basamakta uygulanır (doku yenileme az olsun)
BASE = {"spring": 0.3, "summer": 0.0, "autumn": 0.3, "winter": 0.55}      # tipi yokken karın yöneldiği seviye
COLD = {"tundra": 1.0, "snowy_mountains": 1.15, "snowy_forest": 0.85}     # biyoma göre şiddet
SAND_SEASON = {"spring": 0.45, "summer": 1.0, "autumn": 0.45, "winter": 0.3}
CREATE_R = 2                             # yapıya bu kadar karo yaklaşmaz


def register():
    from .. import biomes as B
    from .. import world as W
    if DRIFT in B.TILE_INFO:
        return
    B.TILE_INFO[DRIFT] = ("Kum Birikintisi", False, False, MOVE)
    B.LAND_WALK.add(DRIFT)
    W.ENTRANCE_TILES.add(DRIFT)
    from .. import farming, ecosystem
    for d in farming.__dict__.values():
        if isinstance(d, dict) and B.SNOW in d and B.SAND in d and B.MUD in d:
            d.setdefault(DRIFT, d[B.SAND])
    if B.SAND in ecosystem.GRAZE_TILES:
        ecosystem.GRAZE_TILES.add(DRIFT)
    from .. import seasons as S
    S.WEATHER["sandstorm"]["wind"] = True


BLIZZARD = {"name": "Tipi", "climates": ("cold",), "seasons": ("winter",), "p": 0.3, "temp": -7, "snow": True,
            "fog": 0.5, "wind": True, "blizzard": True}


def threshold(kind, level):
    """Gürültü bu değerin üstündeyse karo örtülü."""
    if kind == "snow":
        return 0.63 + (0.3 - level) * (0.32 if level < 0.3 else 0.2)
    return 0.80 - 0.22 * level if level > 0.04 else 9.0


def install(Game):
    from .. import seasons as S
    from .. import biomes as B
    from ..world import World, CHUNK, fbm, derive_seed
    register()
    if getattr(Game, "_storms40", False):
        return
    Game._storms40 = True
    S.CREATIVE_WEATHER["blizzard"] = dict(BLIZZARD)      # günlük aday listesi (ve eski günlerin havası) değişmez

    # ------------------------------------------------------------ hava: tipi ve güçlü yaz fırtınası
    _wo = S.weather_of

    def weather_of(seed, day, biome, mult=1.0, season_day=None):
        w = _wo(seed, day, biome, mult, season_day)
        s = S.season_of_day(day if season_day is None else season_day)
        cl = S.climate_of(biome)
        h = S._h(seed, "storm40", day)
        if cl == "cold" and s == "winter" and (w == "snow" and h % 2 or w is None and h % 100 < 14 * mult):
            return "blizzard"
        if biome == "desert" and s == "summer" and w != "sandstorm" and h % 100 < 34 * mult:
            return "sandstorm"
        return w
    S.weather_of = weather_of

    def storm_power(self):
        """Şu anki fırtınanın şiddeti 0..1 (mevsim, biyom ve günün saatine göre)."""
        w = self.weather_id()
        if w == "blizzard":
            return min(1.0, COLD.get(self.biome, 0.7))
        if w == "sandstorm":
            return SAND_SEASON[self.season]
        return 0.0
    Game.storm_power = storm_power

    _fog = Game.fog_level

    def fog_level(self):
        f = _fog(self)
        if f and self.weather_id() == "sandstorm":
            f *= 0.6 + 0.8 * storm_power(self)
        return f
    Game.fog_level = fog_level
    _th = Game.thirst_factor

    def thirst_factor(self):
        t = _th(self)
        return 1.0 + (t - 1.0) * 2.0 * storm_power(self) if self.weather_id() == "sandstorm" else t
    Game.thirst_factor = thirst_factor

    # ------------------------------------------------------------ seviyeler
    def st40(self):
        d = self.__dict__.get("_st40")
        if d is None:
            d = self._st40 = {"snow": 0.3, "sand": 0.0, "off": {}, "t": None}
        return d
    Game.st40 = st40

    def day_weather(self, biome):
        self.cal_day()                                      # 1.0.0.4.3: bu dünyanın mevsim uzunluğu
        ov = getattr(self, "weather_override", None)
        if ov is not None:
            return ov or None
        r = self.rules
        if not r.get("t_weather", True):                    # 1.0.0.4.2 Hava olayları kapalı
            return None
        off = r.get("season_offset", 0)
        return S.weather_of(self.seed, self.day, biome, r.get("weather_mult", 1.0),
                            (self.day + off) if r.get("seasons", True) else 1 + off)

    def storm_levels(self):
        """Seviyeleri oyun zamanına göre ilerletir."""
        d = st40(self)
        now = self.day + self.time
        last, d["t"] = d["t"], now
        s = self.season
        mult = min(1.4, max(0.5, self.rules.get("weather_mult", 1.0)))
        if last is None:
            if not d.get("load"):
                d["snow"] = BASE[s]
            return
        dt = min(1.0, max(0.0, now - last))
        if day_weather(self, "tundra") == "blizzard":
            d["snow"] = min(1.0, d["snow"] + dt * 1.1 * mult)
        else:
            k = dt * (0.22 if d["snow"] > BASE[s] else 0.3)
            d["snow"] += max(-k, min(k, BASE[s] - d["snow"]))
        if day_weather(self, "desert") == "sandstorm":
            top = SAND_SEASON[s]
            if d["sand"] < top:
                d["sand"] = min(top, d["sand"] + dt * 1.8 * mult)
        else:
            d["sand"] = max(0.0, d["sand"] - dt * 0.5)
        if d["off"]:
            old = [k for k, v in d["off"].items() if now - v > 3.0]       # kazılan yer üç gün açık kalır
            for k in old:
                del d["off"][k]
    Game.storm_levels = storm_levels

    # ------------------------------------------------------------ birikinti karoları
    def _field(w, key):
        """Chunk'ın uygun karoları: [(sıra, 'snow'/'sand', gürültü, şiddet)] (bir kez hesaplanır)."""
        c = w.__dict__.setdefault("_st_field", {})
        f = c.get(key)
        if f is not None:
            return f
        cx, cy = key
        x0, y0 = cx * CHUNK, cy * CHUNK
        f = []
        near = getattr(w, "near_village40", None)
        s1 = w.__dict__.get("_pw_s") or derive_seed(w.seed, "powder40")
        s2 = derive_seed(w.seed, "drift40")
        over = w.tile_over
        for i, t in enumerate(w.chunks[key]):
            if t in (B.SNOW, POWDER):
                kind, s = "snow", s1
            elif t in (B.SAND, B.DUNE, B.DRY):
                kind, s = "sand", s2
            else:
                continue
            tx, ty = x0 + (i & 15), y0 + (i >> 4)
            if (tx, ty) in over or abs(tx) + abs(ty) < 14:
                continue
            n = fbm(s, tx, ty, 11.0, 2)
            if n < 0.46:
                continue
            bm = w.biome_at(tx, ty)
            if (bm not in COLD) if kind == "snow" else (bm != "desert"):
                continue
            if near is not None and near(tx, ty):
                continue
            f.append((i, kind, n, COLD.get(bm, 1.0), t))
        if len(c) > 300:
            c.clear()
        c[key] = f
        return f

    def _built(w, tx, ty, r=CREATE_R):
        """Yakında oyuncu yapısı, zemin ya da çatı var mı?"""
        from ..world import STRUCTURES
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                k = (tx + dx, ty + dy)
                if k in w.floors or k in w.roofs:
                    return True
                oid = w.tile_obj.get(k)
                if oid:
                    o = w.objects.get(oid)
                    if o is not None and o["kind"] in STRUCTURES:
                        return True
        return False

    def apply_drifts(self, budget=3):
        """Yüklü chunk'lara seviyeleri uygular; çağrı başına en çok `budget` chunk değişir."""
        w = self.world
        if getattr(self, "depth", 0) or not hasattr(w, "chunks") or w.gen_version == 1:
            return
        d = st40(self)
        lv = (round(d["snow"] * STEPS) / STEPS, round(d["sand"] * STEPS) / STEPS)
        rec = w.__dict__.setdefault("_st_rec", {})
        dirty = w.__dict__.setdefault("dirty_chunks", set())
        off, over = d["off"], w.tile_over
        done = 0
        p = self.player
        pc = (int(p.x // 32) >> 4, int(p.y // 32) >> 4)
        keys = sorted(w.chunks, key=lambda k: (k[0] - pc[0]) ** 2 + (k[1] - pc[1]) ** 2)
        for k in list(rec):
            if k not in w.chunks:
                del rec[k]
        rev = (lv, len(off), w.__dict__.get("_st_build", 0))
        for key in keys:
            tiles = w.chunks[key]
            r = rec.get(key)
            if r is not None and r == (id(tiles), rev):
                continue
            if done >= budget:
                break
            done += 1
            ch = False
            for i, kind, n, pw, orig in _field(w, key):
                cur = tiles[i]
                want = POWDER if kind == "snow" else DRIFT
                if cur != want and cur != orig and cur != (B.SNOW if kind == "snow" else orig):
                    continue
                tx, ty = key[0] * CHUNK + (i & 15), key[1] * CHUNK + (i >> 4)
                if (tx, ty) in over:
                    continue
                level = lv[0] if kind == "snow" else lv[1]
                lim = threshold(kind, min(1.0, level * pw) if level > 0.3 else level)
                on = n >= lim and (tx, ty) not in off and not _built(w, tx, ty)
                new = want if on else (B.SNOW if kind == "snow" else orig)
                if new != cur:
                    tiles[i] = new
                    ch = True
            rec[key] = (id(tiles), rev)
            if ch:                                          # kenar komşu dokuya da taşar
                dirty.update((key[0] + dx, key[1] + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1))
    Game.apply_drifts = apply_drifts

    _us = Game.update_seasons

    def update_seasons(self):
        _us(self)
        storm_levels(self)
        apply_drifts(self)
    Game.update_seasons = update_seasons

    # yapı konunca / kalkınca yakındaki birikintiler yeniden değerlendirilir
    _place = World.place

    def place(self, kind, tx, ty, *a, **k):
        o = _place(self, kind, tx, ty, *a, **k)
        if "_st_rec" in self.__dict__:
            self._st_build = self.__dict__.get("_st_build", 0) + 1
        return o
    World.place = place

    # ------------------------------------------------------------ kazma: yalnız birikinti kalkar
    _dig = Game._dig

    def dig(self, tx, ty, tool):
        w = self.world
        t = w.tile_at(tx, ty)
        temp = not getattr(self, "depth", 0) and (tx, ty) not in w.tile_over and t in (DRIFT, POWDER)
        if not temp or tool != "shovel" or self.terrain().h(tx, ty) != self.terrain().natural(tx, ty):
            return _dig(self, tx, ty, tool)
        if not self._front_free(tx, ty):
            return False
        st40(self)["off"][(tx, ty)] = self.day + self.time
        ch = w.chunks.get((tx >> 4, ty >> 4))
        if ch is not None:
            ch[(ty & 15) * CHUNK + (tx & 15)] = w.gen_tile(tx, ty) if t == DRIFT else B.SNOW
            w.__dict__.setdefault("dirty_chunks", set()).add((tx >> 4, ty >> 4))
        x, y = (tx + 0.5) * 32, (ty + 0.5) * 32
        self._give_or_drop({"sand" if t == DRIFT else "powder_snow": 1}, x, y)
        self.fx("dust", x, y, 1.0)
        self.sound("dig" if t == DRIFT else "sfx_step_snow")
        self.player.action_cd = max(self.player.action_cd, 0.4)
        return True
    Game._dig = dig
    _sst = Game._set_surface_tile

    def _set_surface_tile(self, tx, ty, level):
        """Geçici birikinti "eski zemin" olarak saklanmaz: altındaki kum ya da kar saklanır."""
        temp = (tx, ty) not in self.world.tile_over
        r = _sst(self, tx, ty, level)
        o = self._g39()["orig"]
        k = "%d,%d" % (tx, ty)
        if temp and o.get(k) in (DRIFT, POWDER):
            o[k] = self.world.gen_tile(tx, ty) if o[k] == DRIFT else B.SNOW
        return r
    Game._set_surface_tile = _set_surface_tile

    # ------------------------------------------------------------ kayıt
    _sd = Game.seasons_dump

    def seasons_dump(self):
        d = _sd(self)
        s = st40(self)
        d["st40"] = {"snow": round(s["snow"], 3), "sand": round(s["sand"], 3), "t": s["t"],
                     "off": [[k[0], k[1], round(v, 3)] for k, v in s["off"].items()]}
        return d
    Game.seasons_dump = seasons_dump
    _is = Game._init_seasons

    def _init_seasons(self, data=None):
        _is(self, data)
        s = (data or {}).get("st40")
        self.__dict__.pop("_st40", None)
        if isinstance(s, dict):
            d = st40(self)
            d.update(snow=float(s.get("snow", 0.3)), sand=float(s.get("sand", 0.0)), t=s.get("t"), load=True)
            d["off"] = {(int(a), int(b)): float(c) for a, b, c in s.get("off", [])}
    Game._init_seasons = _init_seasons


def deep(tile):
    return tile == POWDER or tile == DRIFT
