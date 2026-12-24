"""1.0.0.4: 24 diyarın ekipmanı. Her silah, set, büyü, rün, takı ve özel eşya gerçekten çalışır."""
import json
import math
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from game.game_state import Game  # noqa: E402
from game.items import ITEMS  # noqa: E402
from game.v110 import status as S  # noqa: E402
from game.v110 import elements as E  # noqa: E402
from game.v1040 import gear24 as D, gear24_reg as RG  # noqa: E402
from game.v1040.spells24 import SPELLS24, MINIONS  # noqa: E402
from test_v1040_temper import world, put  # noqa: E402


def clear(g):
    for o in list(g.world.objects.values()):
        if abs((o["tx"] + .5) * 32 - g.player.x) < 420 and abs((o["ty"] + .5) * 32 - g.player.y) < 420:
            g.world.remove_object(o)
    g.animals.animals = []
    g.projectiles = []
    g.player.facing = (1.0, 0.0)
    g.animals._spawn_t = 1e9


def foe(g, kind="cave_spider", dx=30, dy=0, hp=500):
    a = put(g, kind, dx, dy)
    a.hp = a.max_hp = hp
    a.angry = 30.0
    a.spec = dict(a.spec, speed=0.01, run=0.01, dmg=0)
    return a


def hold(g, iid):
    n = ITEMS[iid].get("durability")
    g.inventory.slots[g.hotbar_index] = [iid, 1, n, {}] if n else [iid, 1]


def god(g):
    g.player.health = g.player.max_health
    g.player.mana = 100.0
    g.player.invuln = 5.0
    g.health.stamina = 100.0


class Gear(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.g = world()

    def setUp(self):
        self.x0 = getattr(self, "x0", (self.g.player.x, self.g.player.y))
        self.g.g24 = None
        self.g.st24()
        self.g.st110.clear() if hasattr(self.g.st110, "clear") else None
        for k in ("head", "chest", "legs"):
            self.g.equipment[k] = None
        self.g.spellfx.clear()
        clear(self.g)

    def tearDown(self):
        self.g.player.x, self.g.player.y = self.x0

    def test_counts_icons_recipes(self):
        from game.recipes import RECIPES
        out = {r.get("out", r.get("item")) if isinstance(r, dict) else getattr(r, "out", None) for r in RECIPES}
        for i in list(RG.WEAPONS) + list(RG.ARMOR) + list(RG.ACCS) + list(RG.SPELLITEMS):
            self.assertIn(i, ITEMS)
        self.assertEqual(len(D.GEAR), 24)
        self.assertEqual((len(RG.WEAPONS), len(RG.ARMOR), len(RG.ACCS)), (72, 72, 24))
        self.assertTrue(set(RG.WEAPONS) <= {o[0] if isinstance(o, (tuple, list)) else o for o in out if o} or out == {None})

    def test_every_weapon_hits(self):
        g = self.g
        bad = []
        for w in RG.WEAPONS:
            clear(g)
            g.g24 = None
            hold(g, w)
            info = ITEMS[w]
            for i in range(g.inventory.size):
                if i != g.hotbar_index:
                    g.inventory.slots[i] = None
            for a in ("arrow", "bolt", info.get("ammo24")):
                if a and a in ITEMS:
                    g.inventory.add(a, 40)
            t = foe(g, dx=34 if not info.get("range") else 70)
            hp = t.hp
            for i in range(90):
                god(g)
                t.x, t.y = g.player.x + (34 if not info.get("range") else 70), g.player.y
                if g.player.action_cd <= 0:
                    g.try_weapon_attack()
                g.update(0.05)
                g.player.facing = (1.0, 0.0)
            if t.hp >= hp:
                bad.append((w, RG.WEAPONS[w]["type"]))
        self.assertEqual(bad, [])

    def test_every_effect_runs(self):
        g = self.g
        for b, gg in D.GEAR.items():
            set_id = gg["armor"]["id"]
            for part, slot in (("helmet", "head"), ("chest", "chest"), ("pants", "legs")):
                i = "%s_%s" % (set_id, part)
                self.assertIn(i, ITEMS)
                g.equipment[slot] = [i, 1, ITEMS[i]["durability"]]
            for w in [x["id"] for x in gg["weapons"]]:
                hold(g, w)
                for ev in ("hit", "crit", "kill", "hurt", "dodge", "low", "timer", "night", "ally", "rage", "wet", "combat",
                           "block", "cast"):
                    clear(g)
                    t = foe(g)
                    g.st24()["cd"].clear()
                    r = g.rng.random
                    g.rng.random = lambda: 0.0
                    try:
                        g.fx24(ev, t, 10.0)
                    finally:
                        g.rng.random = r
                    for _ in range(12):
                        god(g)
                        g.update(0.1)
            self.assertEqual([a["id"] for a in g.sets24()], [set_id])
            self.assertTrue(g.st110 is not None)

    def test_every_spell(self):
        g = self.g
        for sid in SPELLS24:
            iid = "spell24_" + sid
            self.assertIn(iid, ITEMS)
            clear(g)
            g.g24 = None
            t = foe(g, dx=60)
            t2 = foe(g, dx=80, dy=30)
            hold(g, iid)
            god(g)
            g.player.action_cd = 0
            g.spellbook["cds"].clear()
            m = g.player.mana
            self.assertTrue(g.cast_with_staff())
            self.assertLess(g.player.mana, m, sid)
            for _ in range(60):
                god(g)
                g.update(0.1)
            d = SPELLS24[sid]
            if d["dmg"] > 0 and d["kind"] not in ("veil", "wall", "blink"):
                self.assertTrue(t.hp < 500 or t2.hp < 500, sid)

    def test_minions_fight(self):
        g = self.g
        for k in MINIONS:
            clear(g)
            g.g24 = None
            t = foe(g, dx=70)
            hold(g, "stick" if "stick" in ITEMS else "wood")
            g.summon24(k, 20)
            for _ in range(100):
                god(g)
                g.update(0.1)
            if MINIONS[k]["dmg"]:
                self.assertLess(t.hp, 500, k)

    def test_peaceful_animals_safe(self):
        g = self.g
        t = foe(g)
        c = put(g, "rabbit", 40, 10)
        c.x, c.y, c.angry = t.x + 5, t.y + 5, 0.0
        hp = c.hp
        g.nova24(t.x, t.y, 90, 10, "fire", "burn", t)
        self.assertLess(t.hp, 500)
        self.assertEqual(c.hp, hp)

    def test_specials(self):
        g = self.g
        for i in [k for k, v in ITEMS.items() if v.get("use24")]:
            clear(g)
            g.g24 = None
            foe(g, dx=90)
            g.mount = None
            hold(g, i)
            god(g)
            g.st24()["combat"] = 0.0
            g.use_selected()
            if i not in ("magic_compass",):
                self.assertIn(i, g.g24["use"], i)
            for _ in range(80):
                god(g)
                g._move_player(0.05, 1, 0)
                g.update(0.05)
            self.assertFalse(g.player_collides(g.player.x, g.player.y, g.player.radius), i)

    def test_set_tiers_and_card(self):
        g = self.g
        b = next(iter(D.GEAR))
        sid = D.GEAR[b]["armor"]["id"]
        for n, slot in enumerate(("head", "chest", "legs")):
            i = "%s_%s" % (sid, ("helmet", "chest", "pants")[n])
            g.equipment[slot] = [i, 1, ITEMS[i]["durability"]]
        self.assertEqual(len(g.sets24()), 1)
        rows = dict(g.item_card(g.equipment["head"]))
        self.assertIn("3/3", rows["Set"])
        g.equipment["legs"] = None
        self.assertEqual(g.sets24(), ())
        for i in RG.OWNER:
            g.item_card([i, 1, ITEMS[i].get("durability"), {}] if ITEMS[i].get("durability") else [i, 1])

    def test_status_and_reactions(self):
        g = self.g
        r0 = g.rng.random
        self.addCleanup(lambda: setattr(g.rng, "random", r0))
        g.rng.random = lambda: 0.0
        for s in ("acid", "sleep", "soulweak"):
            t = foe(g)
            g.enemy_status(t, s, 1.0)
            self.assertTrue(S.of(t).has(s))
        from game.v110 import combos as CB
        for need, inc, rid, _l, _n, ef in CB.REACTIONS24:
            t = foe(g)
            S.of(t).apply(need, None, 5.0)
            parts, ev = CB.react(t, S.of(t), {inc[0]: 10.0}, 1.0)
            self.assertIn(rid, [q[0] for q in ev])
            self.assertAlmostEqual(parts[inc[0]], 10.0 * ef.get("mult", 1.0))
            g.enemy_status(t, need, 1.0)
            g.deal24(t, 5, inc[0])
        self.assertGreater(len(CB.describe()), 15)
        for e in ("earth", "wind", "spirit", "toxin", "arcane"):
            self.assertIn(e, E.TYPE_NAMES)

    def test_stealth_hides(self):
        g = self.g
        t = foe(g, dx=80)
        hold(g, "shadow_cloak")
        g.use_selected()
        g.update(0.05)
        self.assertGreater(g.hidden_t, 0)

    def test_save_roundtrip(self):
        g = self.g
        hold(g, "guardian_seal")
        g.use_selected()
        g2 = Game.from_save(json.loads(json.dumps(g.to_save())))
        g2.update(0.1)
        self.assertEqual(g2.st24()["minions"], [])


if __name__ == "__main__":
    unittest.main()
