"""v1.0.1 denetim: oyun verisinin iç tutarlılığı.
- Tarif girdileri/çıktıları ve istasyonları var mı, gizli tariflerin kademesi var mı.
- Her eşyanın adı ve ikonu var mı (temel 16 px ve Doğal paket).
- Fiyat, ganimet, görev ve ihtiyaç tablolarındaki eşya kimlikleri var mı.
Kullanım: python3 tools/audit_data.py   (çıkış kodu: sorun sayısı > 0 ise 1)"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KIVY_NO_ARGS", "1")

import game.game_state  # noqa: E402,F401  bütün kayıtlar (register) yüklensin
from game.items import ITEMS  # noqa: E402
from game.equipment import RECIPES  # noqa: E402

PSEUDO = {"any_fish", "any_berry"}        # tariflerde "herhangi bir balık/meyve" yer tutucuları


def walk_ids(obj, out, depth=0):
    """İç içe tablolardan eşya kimliğine benzeyen dizgeleri toplar (yalnız ITEMS anahtarı biçimindekiler)."""
    if depth > 6:
        return
    if isinstance(obj, str):
        out.add(obj)
    elif isinstance(obj, dict):
        for k, v in obj.items():
            walk_ids(k, out, depth + 1)
            walk_ids(v, out, depth + 1)
    elif isinstance(obj, (list, tuple, set)):
        for v in obj:
            walk_ids(v, out, depth + 1)


def main():
    probs = []
    stations = {r["station"] for r in RECIPES if r.get("station")}
    for r in RECIPES:
        if r["out"] not in ITEMS:
            probs.append("tarif %s: çıktı yok: %s" % (r["id"], r["out"]))
        for k in r["needs"]:
            if k not in ITEMS and k not in PSEUDO:
                probs.append("tarif %s: girdi yok: %s" % (r["id"], k))
        if r.get("hidden") and "tier" not in r:
            probs.append("tarif %s: gizli ama kademesi yok" % r["id"])
    from game.recipes import RECIPE_BY_ID                     # v1.0.1: menü RECIPES'i gezer, ikisi aynı olmalı
    ids = {r["id"] for r in RECIPES}
    for rid in RECIPE_BY_ID:
        if rid not in ids:
            probs.append("tarif %s: RECIPE_BY_ID'de var ama RECIPES listesinde yok (üretim menüsünde görünmez)" % rid)
    for st in stations:
        if st not in ITEMS:
            probs.append("istasyon eşyası yok: %s" % st)
    spr = os.path.join(ROOT, "assets", "sprites")
    dog = os.path.join(ROOT, "assets", "packs", "dogal")
    for iid, it in ITEMS.items():
        if iid in PSEUDO:
            continue
        if not it.get("name"):
            probs.append("eşya %s: adı yok" % iid)
        for d, tag in ((spr, "temel"), (dog, "Doğal")):
            if not os.path.exists(os.path.join(d, "icon_%s.png" % iid)):
                probs.append("eşya %s: %s ikonu yok" % (iid, tag))
    # tablolar
    from game import npcs, underground, village_life
    tables = {"npcs.PRICE": npcs.PRICE, "underground.LOOT": underground.LOOT,
              "village_life.NEED_POOL": village_life.NEED_POOL}
    for name, tb in tables.items():
        ids = set()
        walk_ids(tb, ids)
        for s in ids:
            if "_" in s and s.islower() and s not in ITEMS and s.replace("_", "").isalnum() and \
                    any(s.startswith(p) for p in ("iron", "gold", "copper", "wood", "stone", "raw", "cooked")):
                probs.append("%s: bilinmeyen eşya %s" % (name, s))
        if name == "npcs.PRICE":
            for k in tb:
                if k not in ITEMS:
                    probs.append("fiyat listesinde olmayan eşya: %s" % k)
    for p in sorted(set(probs)):
        print(p)
    print("toplam:", len(set(probs)))
    return 1 if probs else 0


if __name__ == "__main__":
    sys.exit(main())
