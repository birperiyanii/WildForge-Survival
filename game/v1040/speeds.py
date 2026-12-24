"""1.0.0.4 canlı hızları (kullanıcı 2026-12-24 22:55: "Her canlının koşma hızı farklı olmalı ve mobların
yakalanabilir hızda olmalı yetişmesi imkansız şu an").

Ölçüm (1.0.0.3.9): oyuncu yürürken 150, koşarken 217 birim/sn. Kaçan türlerin çoğu 150–190 koşuyordu: yürüyerek
hiçbirine yetişilemiyordu, koşarken fark çok küçüktü ve oyuncuyu yavaşlatan zemin (kar, çamur, orman) canlıları
yavaşlatmıyordu.

* Tek tablo: ORDER en yavaştan en hızlıya bütün türler. Hız tür türden farklıdır (iki tür aynı hızda olamaz).
  Yeni canlı eklenince ORDER'a kendi yerini almak zorunda (tests/test_v1040_speeds.py denetler).
* SLOW: yürüyerek de yakalanır; FAST: koşmak gerekir (kullanıcı 22:57: "Yavaşlar yürüyerek"). Hepsi yakalanabilir.
* Zemin canlıyı da yavaşlatır (kendi zemininde yaşayan türler hariç); uzun süre kaçan canlı yorulur."""

from ..config import TILE

SLOW_RANGE = (24.0, 128.0)                                # oyuncu yürürken 150
FAST_RANGE = (153.0, 174.0)                               # oyuncu koşarken 217
TIRE_AFTER, TIRE_TO = 5.0, 0.9                            # sn sonra yorulmaya başlar; en az bu çarpana iner

# yürüyerek de yakalananlar (en yavaştan hızlıya)
SLOW = (
    "magma_slug", "crystal_snail", "sea_turtle", "ghost_fish", "butterfly", "swamp_fish", "glow_bug", "prism_wisp",
    "spore_shambler", "blind_salamander", "cave_crayfish", "hedgehog", "ruin_sentinel", "scorpion", "beach_crab",
    "cave_beetle", "golden_beetle", "frost_moth", "glow_moth", "chicken", "beaver", "snake", "crystal_sentinel",
    "cow", "ice_beetle", "spore_toad", "lava_crab", "bee", "mosquito", "sheep", "thorn_crawler", "marmot",
    "marsh_wraith", "frog", "clockwork_beetle", "cave_eel", "crystal_crawler", "lava_salamander", "elephant",
    "frost_wisp", "heron", "songbird", "ember_lizard", "ember_imp", "crocodile", "camel", "cave_spider", "toucan",
    "parrot", "owl", "seagull", "vulture", "cave_lurker", "crow", "bat", "bear", "giraffe", "moose", "polar_bear",
    "shadow_stalker", "magma_hound", "boar", "storm_lizard", "wolf",
)
# yakalamak için koşmak gerekenler
FAST = (
    "cave_rat", "lizard", "monkey", "echo_bat", "fox", "arctic_fox", "mountain_goat", "squirrel", "desert_fox", "deer",
    "lynx", "shade_stalker", "eagle", "rabbit", "jaguar", "reindeer", "snow_hare", "zebra", "desert_hare", "lion",
    "horse",
)
ORDER = SLOW + FAST
NATIVE = {"snow": ("snow_hare", "arctic_fox", "polar_bear", "reindeer", "frost_wisp", "lynx", "mountain_goat", "ice_beetle",
                   "frost_moth"),
          "wet": ("frog", "crocodile", "marsh_wraith", "snake", "beaver", "sea_turtle", "heron", "beach_crab", "cave_eel")}


def run_speed(kind):
    """Türün koşma hızı. Tabloda olmayan (mod) canlı yavaşların üst sıralarından, adına göre küçük farkla alır."""
    if kind in _SLOW:
        lo, hi = SLOW_RANGE
        return round(lo + (hi - lo) * (_SLOW[kind] / float(len(SLOW) - 1)) ** 0.8, 1)
    if kind in _FAST:
        lo, hi = FAST_RANGE
        return round(lo + (hi - lo) * _FAST[kind] / float(len(FAST) - 1), 1)
    return round(80.0 + (sum(ord(c) * (i + 1) for i, c in enumerate(kind)) % 997) / 997.0 * 40.0, 2)


_SLOW = {k: i for i, k in enumerate(SLOW)}
_FAST = {k: i for i, k in enumerate(FAST)}


def apply():
    from ..entities import SPECS
    for k, s in SPECS.items():
        s.setdefault("run39", s.get("run"))
        s.setdefault("speed39", s.get("speed", 40))
        s["run"] = run_speed(k)
        s["speed"] = round(min(s["speed39"], s["run"] * (0.95 if s["ai"] == "ambient" else 0.5)), 1)


def terrain_factor(world, a):
    from ..biomes import TILE_INFO, SNOW, MUD, MARSH
    t = world.tile_at(int(a.x // TILE), int(a.y // TILE))
    f = TILE_INFO.get(t, (0, 0, 0, 1.0))[3]
    if f >= 1.0 or a.ambient:
        return 1.0
    if (t == SNOW and a.kind in NATIVE["snow"]) or (t in (MUD, MARSH) and a.kind in NATIVE["wet"]):
        return 1.0
    return max(0.5, f)


def install(Game):
    from ..entities import AnimalManager
    if getattr(AnimalManager, "_sp40", False):
        return
    AnimalManager._sp40 = True
    apply()
    _mv = AnimalManager._move

    def _move(self, a, dt):
        if not (a.vx or a.vy):
            a.run_t = max(0.0, getattr(a, "run_t", 0.0) - dt * 2)
            return _mv(self, a, dt)
        k = terrain_factor(self.game.world, a)
        if a.state == "flee":                                # uzun kaçış yorar
            a.run_t = getattr(a, "run_t", 0.0) + dt
            if a.run_t > TIRE_AFTER:
                k *= max(TIRE_TO, 1.0 - (a.run_t - TIRE_AFTER) * 0.06)
        else:
            a.run_t = max(0.0, getattr(a, "run_t", 0.0) - dt)
        if k >= 0.999:
            return _mv(self, a, dt)
        vx, vy = a.vx, a.vy
        a.vx, a.vy = vx * k, vy * k
        cx, cy = a.vx, a.vy
        try:
            return _mv(self, a, dt)
        finally:                                             # çarpınca dönmüşse yönü korunur, hız geri gelir
            a.vx = vx if a.vx == cx else -vx if a.vx == -cx else a.vx
            a.vy = vy if a.vy == cy else -vy if a.vy == -cy else a.vy
    AnimalManager._move = _move
