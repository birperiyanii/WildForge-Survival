"""Sıfırdan başlayan oyuncu her tarife ulaşabilir mi? Toplanan her şey var sayılır; cevherler yalnız yeten kazmayla çıkar,
istasyonlar önce üretilmelidir. Hiç ulaşılamayan tarifleri ve nedenini yazar. Kullanım: python tools/reach44.py [mod...]"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from game.game_state import Game, ITEMS                    # noqa: E402
from game.ores import ORES                                 # noqa: E402
from game.recipes import STATIONS                          # noqa: E402


def closed(recipes):
    """(ulaşılan eşyalar, ulaşılamayan tarifler, adımlar)"""
    made = {r["out"] for r in recipes}
    have = {i for i in ITEMS if i not in made and i not in ORES} | {"clay"}      # kil hem toplanır hem üretilir
    steps, done, tier = [], set(), 0
    st = lambda s: s is None or STATIONS[s]["object"] in have or s in have or STATIONS[s]["object"] not in made
    while True:
        new = {o for o, d in ORES.items() if o not in have and d.get("tier", 1) <= tier}
        for r in recipes:
            if r["id"] not in done and st(r["station"]) and all(k in have or k in new for k in r["needs"]):
                done.add(r["id"])
                new.add(r["out"])
        new -= have
        if not new and len(steps) and not steps[-1]:
            break
        have |= new
        steps.append(sorted(new))
        tier = max([ITEMS[i].get("mine_tier", 1) for i in have if ITEMS[i].get("tool") == "pickaxe" and i in made] or [0])
        if len(steps) > 60:
            break
    return have, [r for r in recipes if r["id"] not in done], steps, tier


if __name__ == "__main__":
    for mode in sys.argv[1:] or ("infinite", "easy"):
        g = Game(seed=1, mode=mode)
        rs = [r for r in g.recipes if not ITEMS[r["out"]].get("retired")]
        have, bad, steps, tier = closed(rs)
        print("==", mode, len(rs), "tarif, ulaşılamayan", len(bad), "en iyi kazma", tier)
        for r in bad[:25]:
            print("  ", r["id"], r["station"], [k for k in r["needs"] if k not in have])
