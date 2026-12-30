"""1.0.0.4.4 kendi kendine oynayan deneme: her nesneyi, eşyayı, canlıyı, pencereyi açar ve kullanır; hata olursa yazar.
Kullanım: MK=objs|items|mobs|npcs|biomes|walk MK_I=0 MK_N=4 xvfb-run -a -s "-screen 0 1280x600x24" python tools/monkey44.py"""
import os
import random
import sys
import time
import traceback

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")
os.environ["KIVY_HOME"] = "/tmp/mk/home%s" % os.getpid()
os.makedirs(os.environ["KIVY_HOME"], exist_ok=True)
from kivy.config import Config  # noqa: E402
Config.set("graphics", "width", "1280")
Config.set("graphics", "height", "600")
import main  # noqa: E402
from kivy.base import ExceptionHandler, ExceptionManager  # noqa: E402
from kivy.clock import Clock  # noqa: E402
from kivy.core.window import Window  # noqa: E402
from kivy.uix.behaviors import ButtonBehavior  # noqa: E402
from kivy.uix.modalview import ModalView  # noqa: E402
from game import guard  # noqa: E402
from game import world as W  # noqa: E402
from game.items import ITEMS  # noqa: E402

MODE, I, N = os.environ.get("MK", "objs"), int(os.environ.get("MK_I", 0)), int(os.environ.get("MK_N", 1))
LIMIT = float(os.environ.get("MK_T", 520))
T0 = time.time()
ERR, NOW, COUNT = {}, ["başlangıç"], [0, 0, 0]
SLOW = []


def rec(text):
    ls = [x for x in str(text).strip().splitlines() if x.strip()]
    loc = [x.strip() for x in ls if x.strip().startswith("File") and "/wf/" in x and "guard.py" not in x and "monkey" not in x]
    key = (ls[-1][:160] if ls else "?", loc[-1][:140] if loc else "")
    e = ERR.setdefault(key, [0, NOW[0], []])
    e[0] += 1
    if NOW[0] not in e[2] and len(e[2]) < 12:
        e[2].append(NOW[0])
    if e[0] == 1:
        with open("/tmp/mk/%s_%d.err" % (MODE, I), "a") as f:
            f.write("=== %s\n%s\n" % (NOW[0], text))


class Catch(ExceptionHandler):
    def handle_exception(self, inst):
        rec("".join(traceback.format_exception(type(inst), inst, inst.__traceback__)))
        return ExceptionManager.PASS


def att(fn, *a):
    try:
        return fn(*a)
    except Exception:
        rec(traceback.format_exc())


def modals():
    return [w for w in Window.children if isinstance(w, ModalView)]


def closeall(gs):
    for w in modals():
        att(lambda: w.dismiss(animation=False))
    gs.panel = None
    g = gs.game
    g.open_chest = g.open_campfire = g.ui_request = None
    g.open_craft = False
    if g.build is not None:
        att(gs.toggle_build, False)


def buttons(root):
    out, seen = [], set()
    for w in root.walk():
        if isinstance(w, ButtonBehavior) and w.opacity > 0 and not getattr(w, "disabled", False):
            tx = getattr(w, "text", "") or getattr(getattr(w, "lbl", None), "text", "") or ""
            k = (type(w).__name__, tx or getattr(w, "icon", "") or "")
            if type(w).__name__ == "SlotView":
                k = ("SlotView", getattr(w, "index", 0) % 7)
            if k in seen or any(q in tx for q in ("Çık", "Dünyayı sil", "Ana Menü", "Oyundan")):
                continue
            seen.add(k)
            out.append((k, w))
    return out


def poke(gs, reopen, lim=24):
    """Açık penceredeki her düğmeye bir kez basar."""
    done = set()
    for _ in range(lim):
        ms = modals()
        if not ms:
            reopen()
            yield
            yield
            ms = modals()
            if not ms:
                return
        b = next(((k, w) for k, w in buttons(ms[0]) if k not in done), None)
        if b is None:
            if len(ms) > 1:
                att(lambda: ms[0].dismiss(animation=False))
                yield
                continue
            return
        done.add(b[0])
        old = NOW[0]
        NOW[0] = old.split(" >")[0] + " > " + str(b[0])
        att(b[1].dispatch, "on_press")
        att(b[1].dispatch, "on_release")
        COUNT[1] += 1
        yield
        NOW[0] = old.split(" >")[0]


def around(g, r=3):
    p = g.player
    return int(p.x // 32), int(p.y // 32)


def clear(g):
    x, y = around(g)
    for ty in range(y - 5, y + 6):
        for tx in range(x - 6, x + 7):
            o = g.world.obj_at(tx, ty)
            if o is not None:
                att(g.world.remove_object, o)
    for a in list(g.animals.animals):
        if not a.pet:
            a.alive = False
    g.animals.animals = [a for a in g.animals.animals if a.alive]


def heal(g):
    p = g.player
    p.health = 100
    g.dead = False
    p.action_cd = 0


def face(g, dx=1, dy=0):
    g.player.facing = (dx, dy)


def spot(app, g):
    """Düz karada bir yer bulur."""
    p = g.player
    for r in range(0, 60):
        for dx, dy in ((r, 0), (-r, 0), (0, r), (0, -r)):
            x, y = int(p.x // 32) + dx, int(p.y // 32) + dy
            if all(not g.world.tile_blocked(x + a, y + b)
                   for a in range(-2, 4) for b in range(-2, 3)):
                p.x, p.y = x * 32 + 16, y * 32 + 16
                return


def scen_objs(app, gs):
    ks = sorted(W.OBJ_SPECS)[I::N]
    for k in ks:
        g = gs.game
        NOW[0] = k
        closeall(gs)
        heal(g)
        clear(g)
        x, y = around(g)
        face(g)
        o = att(lambda: g.world.place(k, x + 1, y))
        if not isinstance(o, dict):
            o = g.world.obj_at(x + 1, y)
        if o is None:
            continue
        COUNT[0] += 1
        yield
        for sel in (None, "hand"):
            heal(g)
            def ac(o=o):
                heal(g)
                if o["id"] in g.world.objects:
                    g._interact_object(o)
            t = time.time()
            att(ac)
            yield
            yield
            if modals():
                COUNT[2] += 1
                yield from poke(gs, lambda: att(ac))
                closeall(gs)
                break
        yield
        heal(g)
        att(g.context_action)
        att(g.use_selected)
        yield
        closeall(gs)
        for _ in range(6):                                      # vur, kır
            heal(g)
            face(g)
            att(g.interact)
            closeall(gs)
        yield


def scen_items(app, gs):
    ks = sorted(ITEMS)[I::N]
    for k in ks:
        g = gs.game
        NOW[0] = k
        closeall(gs)
        heal(g)
        inv = g.inventory
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        att(inv.add, k, 3)
        g.hotbar_index = 0
        if inv.slots[0] is None:
            for i, s in enumerate(inv.slots):
                if s:
                    inv.slots[0], inv.slots[i] = s, None
                    break
        COUNT[0] += 1
        clear(g)
        face(g)
        att(g.context_action)
        att(gs._update_hud)
        yield
        att(g.use_selected)
        yield
        yield
        if modals():
            COUNT[2] += 1
            yield from poke(gs, lambda: att(g.use_selected), 10)
            closeall(gs)
        heal(g)
        att(g.interact)
        yield
        closeall(gs)


def scen_mobs(app, gs):
    from game.entities import SPECS, Animal
    g = gs.game
    ks = sorted(SPECS)[I::N]
    for k in ks:
        NOW[0] = k
        closeall(gs)
        clear(g)
        heal(g)
        n = len(g.animals.animals)
        att(g.animals.spawn, k, 40)
        a = g.animals.animals[-1] if len(g.animals.animals) > n else None
        if a is None:
            continue
        a.x, a.y = g.player.x + 60, g.player.y
        COUNT[0] += 1
        for j in range(25):
            heal(g)
            if j == 12:
                a.x, a.y = g.player.x + 24, g.player.y
            face(g)
            if j > 10:
                att(g.interact)
            yield


def scen_biomes(app, gs):
    from game.biomes import BIOMES
    g = gs.game
    for d in ([0, 1, 2, 3, 4, 5] if I == 0 else [0]):
        NOW[0] = "kat %d" % d
        if d:
            att(g.go_to_layer, d) if hasattr(g, "go_to_layer") else None
        for r in range(60):
            NOW[0] = "yer %d/%d" % (I, r)
            rr = random.Random(I * 1000 + r)
            g.player.x, g.player.y = rr.randint(-60000, 60000), rr.randint(-60000, 60000)
            for j in range(12):
                heal(g)
                gs.joy.vec = (rr.choice((-1, 0, 1)), rr.choice((-1, 0, 1)))
                yield
            att(g.interact)
            att(g.use_selected)
            yield
            closeall(gs)
            COUNT[0] += 1


def scen_tablo(app, gs):
    """Etkileşim tablosu: düğmenin adı, dokununca olan, boş elle ve aletle kırma."""
    import json
    import re
    new = json.load(open(os.environ.get("MK_LIST", "/tmp/new_objs.json")))
    seen, ks = set(), []
    for k in new:
        if re.match(r"ev_|sapling_", k):
            continue
        q = k
        if re.match(r"r[bk]_", k):
            q = re.sub(r"^(r[bk])_.*?_?([a-z0-9]+)$", r"\\1_\\2", k)
        elif re.search(r"_(rock|boulder|shroom|tree)$", k):
            q = k.rsplit("_", 1)[-1]
        if q in seen:
            continue
        seen.add(q)
        ks.append(k)
    out = open("/tmp/mk/tablo_%d.tsv" % I, "w")
    log = []
    om = gs.game.msg

    def grab(g):
        def msg(t, *a, **kw):
            log.append(str(t))
            return type(g).msg(g, t, *a, **kw)
        g.msg = msg

    def press(g):
        c = att(g.context_action)
        att(g.use_selected if c == "use" else g.interact)
        return c

    TOOLS = [["iron_axe", 1, 9999], ["iron_pickaxe", 1, 9999], ["iron_shovel", 1, 9999], ["iron_hammer", 1, 9999]]
    from game.v1038_kit import KIT_INDEX
    AD = "el balta kazma kürek çekiç takılı".split()
    for k in ks[I::N]:
        g = gs.game
        grab(g)
        NOW[0] = k
        closeall(gs)
        clear(g)
        heal(g)
        inv = g.inventory
        for i in range(len(inv.slots)):
            inv.slots[i] = None
        g.hotbar_index = 0
        x, y = around(g)
        face(g)
        w = g.world
        w.drops[:] = []

        def put():
            o = att(lambda: w.place(k, x + 1, y))
            return o if isinstance(o, dict) else (w.obj_at(x + 1, y) or w.floor_at(x + 1, y))
        o = put()
        if o is None:
            out.write("%s\tKONAMADI\n" % k)
            continue
        COUNT[0] += 1
        for _ in range(8):
            yield
        lab, ic = gs.btn_act.text, gs.btn_act.icon
        n0 = len(log)
        snap = json.dumps([o.get("state"), o["data"], o.get("hp")], default=str, sort_keys=True)
        ctx = press(g)
        yield
        yield
        yield
        win = "+".join("%s" % type(m).__name__ for m in modals())
        ch = json.dumps([o.get("state"), o["data"], o.get("hp")], default=str, sort_keys=True) != snap
        gone = o["id"] not in w.objects
        r1 = "pencere:" + win if win else ""
        m1 = " / ".join(log[n0:])
        closeall(gs)
        res = []
        for t in (None, 0, 1, 2, 3, 4):                         # boş el, balta, kazma, kürek, çekiç, ekipmana takılı
            if o["id"] not in w.objects:
                w.drops[:] = []
                for i in range(len(inv.slots)):
                    inv.slots[i] = None
                q = w.obj_at(x + 1, y)
                if q is not None:
                    w.remove_object(q)
                o = put()
                if o is None:
                    break
            inv.slots[0] = list(TOOLS[t]) if t is not None and t < 4 else None
            for q_, z_ in (("axe", 0), ("pickaxe", 1), ("shovel", 2)):
                g.kit.slots[KIT_INDEX[q_]] = list(TOOLS[z_]) if t == 4 else None
            inv._changed()
            for _ in range(4):
                yield
            lt = gs.btn_act.text
            n1 = len(log)
            c = 0
            for c in range(1, 41):
                heal(g)
                face(g)
                press(g)
                closeall(gs)
                if o["id"] not in w.objects:
                    break
                g.player.action_cd = 0
            ok = o["id"] not in w.objects
            d = {}
            for q in w.drops:
                d[q["item"]] = d.get(q["item"], 0) + q["n"]
            for s_ in inv.slots:
                if s_ and s_[0] not in ("iron_axe", "iron_pickaxe", "iron_shovel", "iron_hammer"):
                    d[s_[0]] = d.get(s_[0], 0) + s_[1]
            res.append(("%s[%s]:%dx %s" % (AD[0 if t is None else t + 1], lt, c, d)) if ok else
                       "%s[%s]:- %s" % (AD[0 if t is None else t + 1], lt, (log[n1:] or [""])[0][:70]))
            yield
        out.write("\t".join([k, ITEMS.get(k, {}).get("name", "?"), "%s(%s,%s)" % (lab, ic, ctx), r1 or ("GİTTİ" if gone else "değişti" if ch else "-"),
                             m1[:200], " | ".join(res)]) + "\n")
        out.flush()


SC = {"tablo": scen_tablo, "objs": scen_objs, "items": scen_items, "mobs": scen_mobs, "biomes": scen_biomes}


class App(main.WildForgeApp):
    def log_crash(self, text):
        rec(text)

    def on_start(self):
        att(super().on_start) if hasattr(main.WildForgeApp, "on_start") else None
        ExceptionManager.add_handler(Catch())
        guard.SINK[0] = rec
        Clock.schedule_once(self.go, 1.0)

    def go(self, dt):
        gs = self.game_screen
        g = main.Game(seed=777, name="Deneme")
        g.rules["creative"] = False
        gs.start(g, None)
        self.sm.current = "game"
        spot(self, g)
        self.gen = SC[MODE](self, gs)
        self.last = time.time()
        Clock.schedule_interval(self.step, 0)

    def step(self, dt):
        t = time.time()
        if t - self.last > 1.0:
            SLOW.append((round(t - self.last, 1), NOW[0]))
        self.last = t
        try:
            next(self.gen)
        except StopIteration:
            return self.fin("BİTTİ")
        except Exception:
            rec(traceback.format_exc())
            return self.fin("ÇÖKTÜ")
        if t - T0 > LIMIT:
            return self.fin("SÜRE DOLDU (%s)" % NOW[0])

    def fin(self, w):
        with open("/tmp/mk/%s_%d.txt" % (MODE, I), "w") as f:
            f.write("%s denenen %d düğme %d pencere %d hata türü %d %.0fsn\n" % (w, COUNT[0], COUNT[1], COUNT[2], len(ERR), time.time() - T0))
            for (e, loc), (n, first, wh) in sorted(ERR.items(), key=lambda q: -q[1][0]):
                f.write("%d× %s | %s | %s\n" % (n, e, loc, ", ".join(wh)))
            f.write("YAVAŞ: %s\n" % sorted(SLOW, reverse=True)[:25])
        os._exit(0)


if __name__ == "__main__":
    App().run()
