"""1.0.0.4 mevsim fırtınaları, Tozlu Kar büyümesi ve Kum Birikintisi (kullanıcı 2026-12-24 23:16)."""
import json
import math
import unittest

from game.game_state import Game
from game import seasons as S
from game.v1040.storms import DRIFT, threshold
from game.v1040.powder import POWDER

DESERT = None


def desert(g):
    global DESERT
    if DESERT is None:
        w = g.world
        for r in range(40, 4000, 24):
            for a in range(24):
                x, y = int(r * math.cos(a * 0.262)), int(r * math.sin(a * 0.262))
                if all(w.biome_at(x + d, y) == "desert" for d in (-14, 0, 14)):
                    DESERT = (x, y)
                    return DESERT
    return DESERT


def at(g, x, y):
    g.player.x, g.player.y = (x + 0.5) * 32, (y + 0.5) * 32
    g.world.ensure_chunks(g.player.x, g.player.y, 2, 3, budget=99)


def count(g, t):
    return sum(ch.count(t) if hasattr(ch, "count") else sum(1 for v in ch if v == t) for ch in g.world.chunks.values())


def level(g, snow=None, sand=None):
    d = g.st40()
    d["load"] = True
    if snow is not None:
        d["snow"] = snow
    if sand is not None:
        d["sand"] = sand
    g.apply_drifts(budget=99)


class Storms(unittest.TestCase):
    def test_seasons(self):
        n = {"tundra": 0, "snowy_forest": 0}
        for day in range(1, 401):
            for b in S.CLIMATE:
                w = S.weather_of(5, day, b)
                if w == "blizzard":
                    self.assertEqual((S.climate_of(b), S.season_of_day(day)), ("cold", "winter"))
                    if b in n:
                        n[b] += 1
                if w == "sandstorm":
                    self.assertEqual(b, "desert")
        self.assertGreater(n["tundra"], 8)
        summer = sum(S.weather_of(5, d, "desert") == "sandstorm" for d in range(1, 801) if S.season_of_day(d) == "summer")
        winter = sum(S.weather_of(5, d, "desert") == "sandstorm" for d in range(1, 801) if S.season_of_day(d) == "winter")
        self.assertGreater(summer, winter)
        self.assertLess(sum(S.weather_of(5, d, "tundra", 0.5) == "blizzard" for d in range(1, 801)),
                        sum(S.weather_of(5, d, "tundra", 1.6) == "blizzard" for d in range(1, 801)))

    def test_snow_grows_and_shrinks(self):
        g = Game(seed=5)
        at(g, -1126, -1608)
        level(g, snow=0.3)
        base = count(g, POWDER)
        level(g, snow=1.0)
        big = count(g, POWDER)
        level(g, snow=0.0)
        small = count(g, POWDER)
        self.assertLess(small, base)
        self.assertLess(base, big)
        self.assertLess(threshold("snow", 1.0), threshold("snow", 0.0))

    def test_levels_follow_weather(self):
        g = Game(seed=5)
        g.rules["season_offset"] = 5                       # yaz
        g.weather_override = "sandstorm"
        g.storm_levels()
        for _ in range(20):
            g.time += 0.04
            g.storm_levels()
        up = g.st40()["sand"]
        self.assertGreater(up, 0.9)
        self.assertGreater(g.storm_power() if g.biome == "desert" else 1, 0)
        g.weather_override = ""
        for _ in range(3):
            g.day += 1
            g.storm_levels()
        self.assertLess(g.st40()["sand"], 0.05)

    def test_drift_rules(self):
        g = Game(seed=5)
        x, y = desert(g)
        at(g, x, y)
        level(g, sand=0.0)
        self.assertEqual(count(g, DRIFT), 0)
        level(g, sand=1.0)
        w = g.world
        self.assertGreater(count(g, DRIFT), 20)
        cells = [(cx * 16 + (i & 15), cy * 16 + (i >> 4)) for (cx, cy), ch in w.chunks.items() for i, t in enumerate(ch)
                 if t == DRIFT]
        for tx, ty in cells:
            self.assertEqual(w.biome_at(tx, ty), "desert")
            self.assertFalse(w.near_village40(tx, ty))
            self.assertFalse(w.tile_blocked(tx, ty) and w.obj_at(tx, ty) is None)
        # yapı konunca birikinti çekilir
        tx, ty = next(c for c in cells if w.obj_at(*c) is None)
        w.place("chest", tx, ty)
        g.apply_drifts(budget=99)
        self.assertNotEqual(w.tile_at(tx, ty), DRIFT)
        # kazınca kum gelir, zemin alçalmaz, yer bir süre açık kalır
        tx, ty = next(c for c in cells if w.obj_at(*c) is None and w.tile_at(*c) == DRIFT)
        h = g.terrain().h(tx, ty)
        n = g.inventory.count("sand")
        g.player.x, g.player.y = (tx - 0.6) * 32, (ty + 0.5) * 32
        self.assertTrue(g._dig(tx, ty, "shovel"))
        self.assertEqual(g.inventory.count("sand"), n + 1)
        self.assertEqual(g.terrain().h(tx, ty), h)
        g.apply_drifts(budget=99)
        self.assertNotEqual(w.tile_at(tx, ty), DRIFT)
        self.assertNotIn((tx, ty), w.tile_over)
        # yavaşlatır, hasar vermez
        from game.biomes import TILE_INFO
        self.assertLess(TILE_INFO[DRIFT][3], 0.6)

    def test_save(self):
        g = Game(seed=5)
        x, y = desert(g)
        at(g, x, y)
        level(g, snow=0.7, sand=0.8)
        g.st40()["off"][(3, 4)] = 1.25
        d = json.loads(json.dumps(g.seasons_dump()))
        g._init_seasons(d)
        self.assertAlmostEqual(g.st40()["sand"], 0.8)
        self.assertAlmostEqual(g.st40()["snow"], 0.7)
        self.assertEqual(g.st40()["off"], {(3, 4): 1.25})
        self.assertFalse(any(t in (DRIFT,) for t in g.world.tile_over.values()))


if __name__ == "__main__":
    unittest.main()
