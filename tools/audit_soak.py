"""v1.0.1 denetim: dayanıklılık (soak) testi. Her oyun modunda rastgele oyun (hareket, koşma, etkileşim, kullanma,
kaçınma, savunma, güçlü saldırı, büyü, hotbar değişimi, ölünce yeniden doğma), ardından kaydet -> JSON -> yükle.
Yakalanan her istisna kök neden araştırması için yığın izleriyle yazdırılır.
Kullanım: python3 tools/audit_soak.py [adım=3000] [tohum=1]"""
import json
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KIVY_NO_ARGS", "1")

from game.game_state import Game, HOTBAR  # noqa: E402
from game.modes import MODES  # noqa: E402


def soak(mode, steps, seed):
    rng = random.Random(seed)
    g = Game(seed=seed, mode=mode)
    g.magic_learn = getattr(g, "learn_spell", None)
    if g.magic_learn:
        for sid in ("fire_bolt", "water_heal", "ice_shard"):
            try:
                g.learn_spell(sid)
            except Exception:
                pass
    errs = {}
    mx = my = 0.0
    t0 = time.time()

    def call(name, fn, *a):
        try:
            fn(*a)
        except Exception:
            tb = traceback.format_exc()
            key = tb.strip().splitlines()[-1] + " @ " + [l for l in tb.splitlines() if "File" in l][-1].strip()
            errs.setdefault(key, (name, tb))
    for i in range(steps):
        if i % 20 == 0:
            mx, my = rng.uniform(-1, 1), rng.uniform(-1, 1)
            if rng.random() < 0.3:
                mx = my = 0.0
        r = rng.random()
        if r < 0.05:
            call("interact", g.interact)
        elif r < 0.08:
            call("use_selected", g.use_selected)
        elif r < 0.09:
            call("dodge", g.dodge, mx, my)
        elif r < 0.10:
            call("block", g.set_blocking, rng.random() < 0.5)
        elif r < 0.105:
            call("power", g.power_attack)
        elif r < 0.11 and getattr(g, "spells", None):
            call("cast", g.cast_spell, rng.choice(list(g.spells)))
        elif r < 0.12:
            g.hotbar_index = rng.randrange(HOTBAR)
        call("update", g.update, 0.1, mx, my, rng.random() < 0.2)
        if g.dead:
            call("respawn", g.respawn)
    # kaydet / yükle
    try:
        data = json.loads(json.dumps(g.to_save()))
        g2 = Game.from_save(data)
        for k in ("day", "seed", "mode"):
            if getattr(g2, k) != getattr(g, k):
                errs["kayıt farkı " + k] = ("save", "%r != %r" % (getattr(g2, k), getattr(g, k)))
        if g2.inventory.to_list() != g.inventory.to_list():
            errs["kayıt farkı envanter"] = ("save", "")
        for i in range(50):
            g2.update(0.1, 0.5, 0.0)
    except Exception:
        tb = traceback.format_exc()
        errs["kaydet/yükle: " + tb.strip().splitlines()[-1]] = ("save", tb)
    return errs, time.time() - t0, g


def main():
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    total = 0
    for mode in MODES:
        errs, secs, g = soak(mode, steps, seed)
        print("== %-10s %5d adım %5.1f sn  gün %d  can %.0f  hata %d" % (mode, steps, secs, g.day, g.player.health,
                                                                        len(errs)))
        for k, (name, tb) in errs.items():
            print("--", name, k)
            print(tb[-1500:])
        total += len(errs)
    print("TOPLAM HATA:", total)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
