"""Uzun oyun denemesi, ekransız: rastgele oynayan oyuncu; bütün biyomlar, katlar, gece gündüz, kayıt ve yeniden yükleme.
Kullanım: python tools/uzun44.py mod tohum oyun_dakikası.  Hatalar ve 0,25 sn'den uzun süren kareler yazılır."""
import json
import os
import random
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KIVY_NO_ARGS", "1")
from game import guard                                          # noqa: E402
from game.game_state import Game                                # noqa: E402
from game.items import ITEMS                                    # noqa: E402

MODE, SEED, MIN = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
R = random.Random(SEED)
LOG, SLOW = {}, []
guard.SINK[0] = lambda t: LOG.setdefault(t.strip().splitlines()[-1] + " | " + t.splitlines()[0], t)


def att(fn, *a, **k):
    try:
        return fn(*a, **k)
    except Exception:
        guard.oops("oyuncu")


g = Game(seed=SEED, name="Uzun", mode=MODE)
g.tutorial.step = 99
KS = sorted(ITEMS)
WEAP = [k for k in KS if any(w in k for w in ("sword", "axe", "bow", "staff", "spear", "hammer", "shovel", "hoe", "pickaxe"))]
FOOD = [k for k, d in ITEMS.items() if d.get("cat") in ("food", "medical")]
t0, sim, n, saves, places = time.time(), 0.0, 0, 0, 0
mx = my = 0
depths = set()
run = False
WALL = float(os.environ.get("DUVAR", "540"))
while sim < MIN * 60 and time.time() - t0 < WALL:
    p = g.player
    n += 1
    if n % 25 == 0:
        a = R.random() * 6.28
        import math
        mx, my = (math.cos(a), math.sin(a)) if R.random() < .85 else (0, 0)
        run = R.random() < .4
    if n % 7 == 0:
        k = R.random()
        if k < .55:
            att(g.interact)
        elif k < .7:
            att(g.context_action)
        elif k < .8:
            att(g.use_selected)
        elif k < .87:
            att(g.dodge, mx, my)
        else:
            g.hotbar_index = R.randrange(9)
    if n % 200 == 0:
        for i in range(9):
            it = R.choice(WEAP if i < 4 else (FOOD if i < 6 else KS))
            d = ITEMS[it]
            g.inventory.slots[i] = [it, 1] + ([d["durability"]] if d.get("durability") else [])
        g.inventory._changed()
    if g.dead or n % 60 == 0:
        p.health = p.max_health
        p.hunger = p.thirst = 90
        g.dead = False
    if n % 900 == 0:                                            # uzak bir yere
        places += 1
        att(lambda: setattr(p, "x", p.x + R.choice((-1, 1)) * R.randrange(3000, 26000)))
        att(lambda: setattr(p, "y", p.y + R.choice((-1, 1)) * R.randrange(3000, 26000)))
    if n % 1300 == 0:                                           # en yakın mağaradan in, sonra çık
        d = R.randrange(0, 6)
        att(g.change_depth, d, int(p.x // 32), int(p.y // 32))
        depths.add(d)
    if n % 2500 == 0:
        def sv():
            global g, saves
            s = json.dumps(g.to_save(), ensure_ascii=False)
            g = Game.from_save(json.loads(s))
            saves += 1
        att(sv)
    for q in ("open_chest", "open_campfire", "ui_request"):
        if getattr(g, q, None) is not None:
            setattr(g, q, None)
    g.open_craft = False
    q = time.time()
    att(g.update, .05, mx, my, run)
    q = time.time() - q
    if q > .25:
        SLOW.append((round(q, 2), n, places))
    g.sounds.clear()
    sim += .05
SLOW.sort(reverse=True)
print("%s %d: oyun %.0f dk, %d kare, kare ort %.1f ms, %d yer, %d kayıt, yavaş %d %s, gün %d, katlar %s" % (
    MODE, SEED, sim / 60, n, (time.time() - t0) * 1000 / max(1, n), places, saves, len(SLOW), SLOW[:6], g.day, sorted(depths)))
for k, t in LOG.items():
    c = next((v[0] for kk, v in guard.SEEN.items() if kk[1] in k), 0)
    print("== %s" % k)
    print("\n".join(t.splitlines()[-9:]))
