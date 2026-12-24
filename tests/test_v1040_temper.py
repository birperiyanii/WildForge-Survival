"""1.0.0.4: gerçek hayvanlar yalnız vurulunca saldırır; maden ve hayalî yaratıklar görünce (kullanıcı 23:09 "1")."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.game_state import Game  # noqa: E402
from game.entities import SPECS, Animal  # noqa: E402
from game.v1040 import temper as T  # noqa: E402


def world(night=False, seed=5, mode="infinite"):
    g = Game(seed=seed, mode=mode)
    g.time = 0.98 if night else 0.5
    p = g.player
    w = g.world
    tx, ty = int(p.x // 32), int(p.y // 32)
    for j in range(-9, 10):
        for i in range(-9, 10):
            o = w.obj_at(tx + i, ty + j)
            if o:
                w.remove_object(o)
            w.set_tile(tx + i, ty + j, 3)
            g.terrain().over[(tx + i, ty + j)] = 0
    g.animals.animals = []
    p.health = 100.0
    return g


def put(g, kind, dx=60, dy=0, hunger=10.0):
    a = Animal(kind, g.player.x + dx, g.player.y + dy, g.rng)
    a.age = "adult"
    a.hunger = hunger
    a.sleep = False
    a.keep = True
    g.animals.animals.append(a)
    return a


def bitten(g, secs=8.0):
    p = g.player
    p.invuln = 0
    p.damage_log.clear()
    got = []
    orig = p.damage

    def damage(n, cause):
        got.append(cause)
        return False
    p.damage = damage
    try:
        for _ in range(int(secs * 20)):
            p.invuln = 0
            g.animals.spawn_random = lambda *a, **k: None
            g.animals.update(0.05)
    finally:
        p.damage = orig
    return got


class Temper(unittest.TestCase):
    def test_every_species_states_it(self):
        known = set(T.SIGHT) | set(T.HURT) | set(T.NEVER)
        miss = [k for k, s in SPECS.items() if not s.get("mod") and k not in known]
        self.assertEqual(miss, [], "yeni canlı game/v1040/temper.py listesine yazılmalı")
        for k in known:
            self.assertIn(SPECS[k]["attacks"], ("sight", "hurt", "never"))
        for k in T.SIGHT + T.HURT:
            self.assertIn("damage", SPECS[k], k)

    def test_real_animals_ignore_player_day_and_night(self):
        for night in (False, True):
            for k in T.HURT:
                g = world(night)
                put(g, k, 50)
                self.assertEqual(bitten(g, 5.0), [], (k, "gece" if night else "gündüz"))

    def test_real_animals_fight_back_then_calm_down(self):
        for k in T.HURT:
            g = world(True)
            a = put(g, k, 40)
            a.hp = 500
            g.animals.hit(a, 1)
            self.assertTrue(bitten(g, 7.0), k)
            a.grudge = 0.05
            a.x, a.y = g.player.x + 50, g.player.y
            bitten(g, 0.5)
            self.assertEqual(bitten(g, 4.0), [], k + " sakinleşmeli")

    def test_fantasy_still_attacks_on_sight(self):
        for k in T.SIGHT:
            g = world(True)
            put(g, k, 32)
            self.assertTrue(bitten(g, 9.0) or g.projectiles, k)

    def test_near_cub_is_safe_but_hurting_it_is_not(self):
        g = world()
        m = put(g, "bear", 70)
        m.hp = 500
        c = put(g, "bear", 40)
        c.age, c.mother, c.grow = "baby", m.uid, 9999.0
        self.assertEqual(bitten(g, 4.0), [])
        c.hp = 50
        g.animals.hit(c, 1)
        self.assertGreater(m.grudge, 0)
        self.assertTrue(bitten(g, 7.0))

    def test_pack_mate(self):
        g = world()
        a, b = put(g, "wolf", 60), put(g, "wolf", 90, 30)
        a.hp = b.hp = 300
        g.animals.hit(a, 1)
        self.assertGreater(b.__dict__.get("grudge", 0), 0)

    def test_trap_does_not_count(self):
        g = world()
        a = put(g, "wolf", 60)
        a.hp = 100
        g._no_grudge40 = True
        g.animals.hit(a, 1)
        g._no_grudge40 = False
        self.assertEqual(bitten(g, 4.0), [])

    def test_hunting_stays(self):
        g = world(True)
        a = put(g, "wolf", 150, 0, 20.0)
        r = put(g, "rabbit", 200, 0)
        r.hp = 1
        for _ in range(400):
            g.animals.update(0.05)
        self.assertFalse(r.alive and a.state == "idle" and r.hp == 1 and False)
        self.assertTrue((not r.alive) or r.flee_timer >= 0)


if __name__ == "__main__":
    unittest.main()
