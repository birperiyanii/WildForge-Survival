"""1.0.0.4.3: hastalıklar kapalı gelir, can yenilenmesi, kırmızı gaz ve lanet, otomatik yeme (kullanıcı 29 Aralık)."""
import json
import unittest

from game.game_state import Game
from game.modes import CUSTOM_DEFAULTS, NORMAL_OFF, rules_for


def world(**o):
    g = Game(seed=5, options=o)
    g.animals.animals.clear()
    g.time = 0.5
    return g


def run(g, sec, dt=0.05):
    for _ in range(int(sec / dt)):
        g.health.update(dt, False, False, True, False, False)
        g._update_survival(dt)


class HealthTests(unittest.TestCase):
    def test_new_world_has_no_disease(self):
        self.assertEqual(CUSTOM_DEFAULTS["diseases"], "none")
        for m in ("infinite", "apocalypse", "brutal", "peaceful", "normal", "sefer"):
            g = Game(seed=5, mode=m)
            for c in NORMAL_OFF:
                if c in ("cold_body", "hypothermia"):
                    continue
                g.health.add(c)
            self.assertFalse(g.health.conditions, m)
        g = world()
        g.health.body_temp = 33.0
        self.assertNotIn("hypothermia", g.health.derived())

    def test_player_can_open_and_close(self):
        g = world(diseases="on")
        g.health.add("infected_wound")
        g.health.add("poison")
        self.assertEqual(set(g.health.conditions), {"infected_wound", "poison"})
        g.options["diseases"] = "none"
        g.rules = rules_for(g.mode, g.options)
        g.health.update(0.1, False, False, True, False, False)
        self.assertFalse(g.health.conditions)

    def test_old_save_keeps_its_setting(self):
        g = world(diseases="mild")
        d = json.loads(json.dumps(g.to_save()))
        del d["options"]["diseases"]
        g2 = Game.from_save(d)
        self.assertEqual(g2.rules["diseases"], "mild")
        g2.health.add("cut")
        self.assertIn("cut", g2.health.conditions)

    def test_heals_with_every_disease(self):
        """Cihaz fotoğrafı: can 8, Enfekte Yara. Açlık ve su doluysa net can artar."""
        g = world(diseases="on")
        for c in ("infected_wound", "infection", "cut", "poison", "cold", "stomach", "bruise"):
            g.health.add(c)
        p = g.player
        p.health, p.hunger, p.thirst = 8.0, 100.0, 100.0
        run(g, 20)
        self.assertGreater(p.health, 8 + 0.6 * 20)
        used = p.health - 8
        self.assertAlmostEqual(100 - p.hunger, used * 1.5, delta=3)
        self.assertAlmostEqual(100 - p.thirst, used, delta=3)

    def test_limits(self):
        """Açlık 5 bar, su 3 bar: altında durur, üstüne çıkınca sürer."""
        g = world()
        p = g.player
        for h, t, ok in ((99, 74, True), (51, 31, True), (49, 90, False), (90, 29, False), (60, 60, True)):
            p.health, p.hunger, p.thirst = 20.0, float(h), float(t)
            run(g, 0.5)
            self.assertEqual(p.health > 20.0, ok, (h, t))
            self.assertEqual(g.heal_note43()[1], ok)
        p.health, p.hunger, p.thirst = 20.0, 80.0, 20.0
        run(g, 0.2)
        self.assertIn("su en az 3 bar", g.heal_note43()[0])
        self.assertIn("Su kutun boş", g.heal_note43()[0])

    def test_gas_and_curse_stop_healing(self):
        g = world()
        p = g.player
        p.health, p.hunger, p.thirst = 40.0, 100.0, 100.0
        g._fl = dict(g.__dict__.get("_fl") or {}, hp_cap=40.0)
        g.st110.apply("bleed", 2.0, 30.0)
        run(g, 3)
        self.assertEqual(p.health, 40.0)
        self.assertIn("gaz", g.heal_note43()[0])
        g._fl["hp_cap"] = None
        p.hunger = p.thirst = 100.0
        run(g, 2)
        self.assertFalse(g.st110.has("bleed"))
        self.assertGreater(p.health, 41.0)
        h = p.health
        g.st110.apply("curse", 0.15, 30.0)
        run(g, 2)
        self.assertAlmostEqual(p.health, h, delta=0.01)
        self.assertIn("anet", g.heal_note43()[0])
        g.st110.remove("curse")
        run(g, 2)
        self.assertGreater(p.health, h + 1)

    def test_auto_eat_and_drink(self):
        g = world()
        p = g.player
        g.set_auto_eat_at(95)
        from game.v1038_kit import KIT_INDEX
        g.kit.slots[KIT_INDEX["water"]] = ["boiled_water", 3]
        g.kit.slots[KIT_INDEX["food"]] = ["cooked_meat", 3]
        p.health, p.hunger, p.thirst = 50.0, 74.0, 74.0
        g._kit_t = 2.0
        g._kit_tick(1.0)
        self.assertGreater(p.hunger, 74)
        self.assertGreater(p.thirst, 74)


if __name__ == "__main__":
    unittest.main()
