"""1.0.0.4.4 sıfırdan başlama denemesi: kendi kendine oynayan basit bir oyuncu boş çantayla başlar, yürür, toplar, içer, yer, üretir.
Hile yok: süre, enerji, açlık, susuzluk, gece ve canlılar işler. Ekrana hangi eşyaya oyun saatiyle ne zaman ulaşıldığı yazılır.
Kullanım: python tools/start44.py <mod> <seed> [gün]"""
import collections
import math
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.game_state import Game, ITEMS, C                 # noqa: E402
from game.recipes import STATIONS                          # noqa: E402

T = 32
SRC = {"wood": lambda k: "tree" in k and "root" not in k and "apple" not in k or k in ("fallen_log", "log", "branch", "driftwood"),
       "stone": lambda k: k in ("pebble", "rock", "boulder", "flint_rock") or k.endswith(("_rock", "_boulder")) and "ore" not in k,
       "fiber": lambda k: k in ("tall_grass", "bush", "reeds", "dry_bush", "fern", "grass_tuft", "vine") or "grass" in k,
       "clay": lambda k: k.startswith("pile_clay") or k == "clay",
       "coal": lambda k: k.startswith("ore_coal"), "iron_ore": lambda k: k.startswith("ore_iron"),
       "sand": lambda k: k.startswith("pile_sand"),
       "yiyecek": lambda k: k in ("bush", "berry_bush", "mushroom", "apple_tree43", "coconut_tree") or "berry" in k or "apple" in k}
TOOL = {"wood": "axe", "stone": "pickaxe", "coal": "pickaxe", "iron_ore": "pickaxe", "clay": "shovel", "sand": "shovel"}


class Bot:
    def __init__(self, mode, seed, days):
        self.g = Game(seed=seed, mode=mode)
        self.t, self.log, self.bad = 0.0, [], collections.Counter()
        self.end = days * C.DAY_LENGTH
        self.wall = time.time() + float(os.environ.get("SURE", "95"))
        self.deaths, self.seen, self.nudge = 0, {}, 0
        self.low = {"health": 100, "hunger": 100, "thirst": 100}

    def step(self, mx=0.0, my=0.0, n=1):
        g = self.g
        for _ in range(n):
            g.update(0.1, mx, my)
            self.t += 0.1
            g.ui_request = None
            p = g.player
            for k in self.low:
                self.low[k] = min(self.low[k], getattr(p, k))
            if g.dead:
                self.deaths += 1
                self.note("ÖLDÜ: %s" % getattr(g, "death_cause", ""))
                g.respawn()
        if self.t > self.end or time.time() > self.wall:
            raise TimeoutError

    def note(self, s):
        self.log.append("%5.1f dk gün %d %02d:%02d  %s" % (self.t / 60, self.g.day, self.g.time * 24, self.g.time * 1440 % 60, s))

    def have(self, it):
        if it == "wood":
            return sum(s[1] for s in self.g.inventory.slots if s and (s[0] == "wood" or s[0].endswith("_wood")))
        return self.g.inventory.count(it)

    def hold(self, tool):
        inv = self.g.inventory
        for i, s in enumerate(inv.slots):
            if s and (ITEMS[s[0]].get("tool") == tool or s[0] == tool):
                if i >= 9:
                    j = next((q for q in range(9) if inv.slots[q] is None), 0)
                    inv.slots[i], inv.slots[j] = inv.slots[j], inv.slots[i]
                    i = j
                self.g.hotbar_index = i
                return True
        j = next((q for q in range(9) if inv.slots[q] is None), None)
        if j is not None:
            self.g.hotbar_index = j
        return False

    def goto(self, x, y, near=26, limit=90):
        """(x, y) noktasına yürür; takılırsa yana kayar, çok takılırsa bir karo atlatılır (sayılır)."""
        p, t0, last, side = self.g.player, self.t, None, 1
        stuck = 0
        while math.hypot(x - p.x, y - p.y) > near:
            if self.t - t0 > limit:
                return False
            dx, dy = x - p.x, y - p.y
            d = math.hypot(dx, dy)
            mx, my = dx / d, dy / d
            if self.g.depth and stuck > 1 and self.hold("pickaxe"):      # yer altında yolu kazar
                self.g.player.facing = (dx / d, dy / d) if abs(dx) > abs(dy) else (dx / d, dy / d)
                for _ in range(12):
                    if not self.g.dig_wall(*self.g.front_tile()):
                        self.g.interact()
                    self.step(n=3)
                stuck = 0 if stuck < 20 else stuck
            if stuck > 2:
                mx, my = -my * side, mx * side
            ox, oy = p.x, p.y
            self.step(mx, my, 2)
            if math.hypot(p.x - ox, p.y - oy) < 2:
                stuck += 1
                if stuck % 6 == 0:
                    side = -side
                if stuck > 24:
                    p.x, p.y = p.x + dx / d * 40, p.y + dy / d * 40
                    self.nudge += 1
                    stuck = 0
            else:
                stuck = max(0, stuck - 1) if stuck <= 3 else stuck - 1
        p.facing = ((x - p.x) / max(1, math.hypot(x - p.x, y - p.y)), (y - p.y) / max(1, math.hypot(x - p.x, y - p.y)))
        return True

    def find(self, pred, r=16, skip=()):
        p, w = self.g.player, self.g.world
        tx, ty = int(p.x // T), int(p.y // T)
        for rr in (r, r * 2, r * 4):
            best, bd = None, 1e9
            for y in range(ty - rr, ty + rr + 1):
                for x in range(tx - rr, tx + rr + 1):
                    o = w.obj_at(x, y)
                    if o and pred(o["kind"]) and (o["tx"], o["ty"]) not in skip:
                        d = math.hypot(x - tx, y - ty)
                        if d < bd:
                            best, bd = o, d
            if best:
                return best
        return None

    def water(self):
        from game.world import WATER
        p, w = self.g.player, self.g.world
        tx, ty = int(p.x // T), int(p.y // T)
        for r in range(1, 80):
            for i in range(-r, r + 1):
                for x, y in ((tx + i, ty - r), (tx + i, ty + r), (tx - r, ty + i), (tx + r, ty + i)):
                    if w.tile_at(x, y) == WATER:
                        return x, y
        return None

    def needs(self):
        g, p = self.g, self.g.player
        if p.thirst < 45:
            w = self.water()
            if w is None:
                self.bad["su yok"] += 1
            else:
                self.goto((w[0] + .5) * T, (w[1] + .5) * T, 34, 150)
                self.hold("elboş")
                for _ in range(8):
                    if p.thirst > 90:
                        break
                    g.drink()
                    self.step(n=6)
        if p.hunger < 45:
            for _ in range(6):
                i = next((i for i, s in enumerate(g.inventory.slots) if s and ITEMS[s[0]].get("food", 0) > 0 and
                          not ITEMS[s[0]].get("harm") and s[0] != "raw_meat"), None)
                if i is None:
                    self.gather("yiyecek", 4, food=True)
                    i = next((i for i, s in enumerate(g.inventory.slots) if s and ITEMS[s[0]].get("food", 0) > 0), None)
                if i is None:
                    self.bad["yiyecek yok"] += 1
                    break
                g.eat(i)
                self.step(n=5)
                if p.hunger > 85:
                    break
        if g.health.stamina < 12:
            while g.health.stamina < 70:
                self.step(n=10)

    def gather(self, it, n, food=False):
        """Eldeki it sayısı n olana kadar toplar. Dönen: başarı."""
        g, skip, t0, n0, tr = self.g, set(), self.t, self.have(it), collections.Counter()
        try:
            return self._gather(it, n, food, g, skip, t0, tr)
        finally:
            if self.t - t0 > 150:
                self.note("yavaş %s: %d sn, +%d, %s" % (it, self.t - t0, self.have(it) - n0, dict(tr)))

    def _gather(self, it, n, food, g, skip, t0, tr):
        cnt = lambda: sum(s[1] for s in g.inventory.slots if s and ITEMS[s[0]].get("food", 0) > 0) if food else self.have(it)
        while cnt() < n:
            if self.t - t0 > 900:
                self.bad["%s bulunamadı" % it] += 1
                return False
            if not food:
                self.needs()
            if it in ("coal", "iron_ore") and not self.g.depth:
                if not self.descend():
                    return False
            o = self.find(SRC[it], skip=skip)
            if o is None and self.g.depth and self.g.depth < 3:
                if self.descend():
                    continue
            if o is None:
                self.bad["%s yakında yok" % it] += 1
                return False
            tx, ty, k = o["tx"], o["ty"], o["kind"]
            tr[k] += 1
            if not self.goto((tx + .5) * T, (ty + .5) * T, 40, 90 if not g.depth else 240):
                tr["varamadı"] += 1
                skip.add((tx, ty))
                continue
            self.hold(TOOL.get(it, "elboş"))
            b, idle = cnt(), 0
            for _ in range(60):
                q = g.world.obj_at(tx, ty)
                if q is None or q["kind"] != k or idle > 12:
                    break
                p = g.player
                a = (tx + .5) * T - p.x, (ty + .5) * T - p.y
                h = math.hypot(*a) or 1
                p.facing = (a[0] / h, a[1] / h)
                hp = q.get("hp")
                en = [z for z in g.animals.animals if z.alive and math.hypot(z.x - p.x, z.y - p.y) < 40]
                g.interact()
                self.step(n=5)
                idle = 0 if en or cnt() > b or q.get("hp") != hp else idle + 1
                b = cnt()
            self.step(n=8)
            if g.world.obj_at(tx, ty) is not None:
                skip.add((tx, ty))
            for d in list(g.world.drops)[:12] if hasattr(g.world, "drops") else ():
                if math.hypot(d["x"] - g.player.x, d["y"] - g.player.y) < 120:
                    self.goto(d["x"], d["y"], 14, 6)
        return True

    def portal(self, pred):
        g, d0 = self.g, self.g.depth
        o = self.find(pred, 20)
        if o is None:
            self.bad["geçit yok (katman %d)" % d0] += 1
            return False
        x, y = (o["tx"] + .5) * T, (o["ty"] + .5) * T
        self.goto(x, y, 36, 400)
        for _ in range(8):
            p = g.player
            h = math.hypot(x - p.x, y - p.y) or 1
            p.facing = ((x - p.x) / h, (y - p.y) / h)
            g.interact()
            self.step(n=6)
            if g.depth != d0:
                self.note("katman %d" % g.depth)
                return True
        self.bad["geçit açılmadı %s" % o["kind"]] += 1
        return False

    def descend(self):
        return self.portal(lambda k: k in ("cave_entrance", "mine_entrance", "cave_hole", "cave_down"))

    def up(self):
        while self.g.depth:
            if not self.portal(lambda k: k == "cave_up"):
                return False
        return True

    def craft(self, rid, extra=None):
        """Tarifin eksiklerini toplar, istasyonuna gider, üretir."""
        g = self.g
        r = g.recipe_by_id[rid]
        for it, n in (extra or r["needs"]).items():
            if self.have(it) >= n:
                continue
            if it in SRC:
                ok = self.gather(it, n)
            else:
                ok = True
                while self.have(it) < n and ok:
                    ok = self.craft(it if it in g.recipe_by_id else next(q["id"] for q in g.recipes if q["out"] == it))
            if not ok:
                self.note("TIKANDI: %s için %s" % (ITEMS[r["out"]]["name"], ITEMS.get(it, {}).get("name", it)))
                return False
        if r["station"] and g.depth and not self.up():
            self.note("TIKANDI: yüzeye çıkamadı")
            return False
        if r["station"] and not g.near_station(r["station"]):
            pos = self.seen.get(r["station"])
            if pos is None:
                o = self.find(lambda k: k == STATIONS[r["station"]]["object"], 20)
                pos = (o["tx"], o["ty"]) if o else None
            if pos is None:
                self.note("TIKANDI: %s istasyonu yok" % r["station"])
                return False
            self.goto((pos[0] + .5) * T, (pos[1] + .5) * T, 50, 200)
        n0 = g.inventory.count(r["out"])
        ok = g.craft(rid)
        if not ok:
            self.note("ÜRETİLEMEDİ %s: %s %s" % (rid, g.craft_status(rid), {k: self.have(k) for k in r["needs"]}))
            return False
        for _ in range(400):
            if g.inventory.count(r["out"]) > n0:
                break
            self.step(n=3)
        return True

    def place(self, it, st):
        g, p = self.g, self.g.player
        x, y = int(p.x // T), int(p.y // T)
        for r in (1, 2):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if (dx or dy) and g.world.can_place(ITEMS[it].get("place", it), x + dx, y + dy):
                        i = next((i for i, s in enumerate(g.inventory.slots) if s and s[0] == it), None)
                        if i is None:
                            return False
                        g.world.place(ITEMS[it].get("place", it), x + dx, y + dy)
                        g.inventory.remove(it, 1)
                        self.seen[st] = (x + dx, y + dy)
                        return True
        return False


PLAN = (("axe",), ("pickaxe",), ("shovel",), ("club",), ("campfire", "campfire"), ("rope",), ("workbench", "workbench"), ("torch",),
        ("bandage",), ("compost_bin", None), ("leather_bench", None), ("loom", None), ("stonecutter", None), ("cooking_pot", None),
        ("furnace", "furnace"), ("iron_ingot", None), ("anvil", None))


def main():
    mode, seed = sys.argv[1], int(sys.argv[2])
    b = Bot(mode, seed, float(sys.argv[3]) if len(sys.argv) > 3 else 3)
    try:
        for it, *st in PLAN:
            g = b.g
            rid = it if it in g.recipe_by_id else next((r["id"] for r in g.recipes if r["out"] == it), None)
            if rid is None:
                b.note("tarif yok: " + it)
                continue
            if b.craft(rid):
                b.note(ITEMS[it]["name"])
                if st and st[0]:
                    b.place(it, st[0])
    except TimeoutError:
        b.note("süre doldu")
    print("== %s seed %d: %d ölüm, en düşük can %d açlık %d su %d, atlatma %d, eksik %s" % (
        mode, seed, b.deaths, b.low["health"], b.low["hunger"], b.low["thirst"], b.nudge, dict(b.bad)))
    print("\n".join(b.log))


main()
