"""v1.0.1 denetim: çok oyunculu dayanıklılık testi (aynı süreçte gerçek soketlerle Host + misafir).
Misafir rastgele oynar (hareket, koşma, basılı tutma, etkileşim, kullanma, büyü, güçlü saldırı, hedef, kaçınma,
hotbar). Host'un "Hatalı istek reddedildi" olayları geçerli bir isteğin Host'ta istisna atması demektir: hata.
Kullanım: python3 tools/audit_mp_soak.py [adım=1500] [tohum=1]"""
import os
import random
import sys
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tests"))
os.environ.setdefault("KIVY_NO_ARGS", "1")

from test_multiplayer import MP  # noqa: E402


def main():
    steps = int(sys.argv[1]) if len(sys.argv) > 1 else 1500
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else 1
    rng = random.Random(seed)
    total = 0
    for mode in ("infinite", "apocalypse", "creative", "brutal"):
        mp = MP(mode=mode)
        if not hasattr(mp, "cg"):                      # mod çok oyunculuya kapalı (ör. Kıyamet / Acımasız kuralları)
            print("== %-10s çok oyunculuya kapalı: %s" % (mode, getattr(mp.client, "end_reason", "")))
            mp.close()
            continue
        cg = mp.cg
        errs = []
        try:
            for sid in ("fire_bolt", "water_heal"):
                try:
                    with mp.g.acting(mp.guest):
                        mp.g.learn_spell(sid)
                except Exception:
                    pass
            mx = my = 0.0
            for i in range(steps):
                if i % 15 == 0:
                    mx, my = rng.uniform(-1, 1), rng.uniform(-1, 1)
                r = rng.random()
                try:
                    if r < 0.04:
                        cg.interact()
                    elif r < 0.07:
                        cg.use_selected()
                    elif r < 0.08:
                        cg.dodge(mx, my)
                    elif r < 0.085:
                        cg.power_attack()
                    elif r < 0.09:
                        cg.cycle_target()
                    elif r < 0.095:
                        cg.cast_spell(rng.choice(["fire_bolt", "water_heal"]))
                    elif r < 0.11:
                        cg.hotbar_index = rng.randrange(10)
                except Exception:
                    errs.append("misafir: " + traceback.format_exc().strip().splitlines()[-1])
                mp.step(1, mx=mx, my=my, held=rng.random() < 0.3, run=rng.random() < 0.2)
                if getattr(cg, "dead", False):
                    try:
                        cg.respawn()
                    except Exception:
                        pass
                if mp.client.ended:
                    errs.append("bağlantı koptu: %s" % getattr(mp.client, "end_reason", "?"))
                    break
            bad = [e for e in mp.host.events if "Hatalı" in str(e)]
            errs += ["Host: " + str(e) for e in bad]
            errs += ["İstemci: " + str(e) for e in getattr(mp.client, "events", []) if "Hatalı" in str(e)]
        finally:
            mp.close()
        uniq = sorted(set(errs))
        print("== %-10s %d adım  hata %d" % (mode, steps, len(uniq)))
        for e in uniq[:15]:
            print("  ", e)
        total += len(uniq)
    print("TOPLAM HATA:", total)
    return 1 if total else 0


if __name__ == "__main__":
    sys.exit(main())
