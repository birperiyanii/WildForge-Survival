"""1.0.0.4.2 tapınak düzenekleri, muhafız, tuzaklı sandıklar, sahte duvarlar.

Bulmaca durumu nesnelerin verisinde ve Game.temples42'de durur: dünyayla birlikte kaydedilir, misafirlere nesne
eşitlemesiyle gider. Çözülen tapınak çözülmüş kalır; muhafız bir kez yenilir, ödül bir kez alınır. Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS
from . import sites as S
from .temples import GLYPHS, THEMES

FIRE_T = 14.0                        # mangalın yanma süresi
SHOW_T = 3.0                         # güvenli yolun göründüğü süre
GUARD_HP, GUARD_DMG = 150, 15
TRAP_NAMES = {"gas": "zehirli gaz", "spike": "diken", "alarm": "alarm", "sleep": "uyku tozu", "blast": "patlayıcı"}
DIRS = {"r": (1, 0), "l": (-1, 0), "u": (0, 1), "d": (0, -1)}
TURN = {"r": "d", "d": "l", "l": "u", "u": "r"}
BIRDS = {"r": "sağa", "l": "sola", "u": "yukarı", "d": "aşağı"}
# katman -> alarmla gelen canlı
ALARM = {0: "ruin_sentinel", 1: "cave_spider", 2: "cave_lurker", 3: "ruin_sentinel", 4: "shade_stalker", 5: "crystal_sentinel"}


def st42(g):
    d = g.__dict__.get("temples42")
    if d is None:
        d = g.__dict__["temples42"] = {}
    return d


def tst(g, p):
    return st42(g).setdefault("%d/%s" % (getattr(g, "depth", 0), p["id"]), {})


def pieces(g, p, *kinds):
    """Plandaki bu türden nesneler (hâlâ yerinde olanlar): [(karo, nesne)]."""
    out = []
    for c, v in p["obj"].items():
        if v[0] in kinds:
            o = g.world.obj_at(*c)
            if o is not None and o["kind"] == "s42_" + v[0]:
                out.append((c, o))
    return out


def center(o):
    return (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE


def put(g, o, **kw):
    o["data"].update(kw)
    g.world.mark_changed(o)


# ====================================================================== bulmaca çözümü
def solved(g, p):
    t = tst(g, p)
    if t.get("solved"):
        return
    t["solved"] = 1
    for c, o in pieces(g, p, "tdoor"):
        x, y = center(o)
        g.world.remove_object(o)
        g.fx("dust", x, y, 1.6)
        g.burst(x, y, (0.95, 0.85, 0.5), 16)
    g.sound("achievement")
    g.msg("Bulmaca çözüldü: mühürlü kapı açıldı!", 3.5)
    g.add_xp(30)
    g.journal_event("%s: bulmaca çözüldü" % p["name"])


def _reset(g, p, txt=None):
    for _c, o in pieces(g, p, "plate"):
        if o["data"].get("on"):
            put(g, o, on=0)
    tst(g, p)["i"] = 0
    g.sound("block")
    if txt:
        g.msg(txt, 2.2)


def glyph(g, o, p):
    """Yazıt: bulmacayı anlatır."""
    g.player.action_cd = 0.5
    if p is None or p["kind"] != "temple":
        g.msg("Yazılar çoktan silinmiş.", 1.8)
        return None
    if tst(g, p).get("solved"):
        g.msg("Yazıtın ışığı sönmüş: bulmaca çözüldü.", 2.0)
        return None
    k = p["puz"]
    if k == "order":
        g.msg("Yazıt: %s" % " → ".join(GLYPHS[i] for i in p["seq"]), 7.0)
    elif k == "mirror":
        g.msg("Yazıt: Aynaları çevir, güneşi taşa ulaştır.", 4.0)
    elif k == "push":
        g.msg("Yazıt: Üç taşı üç basamağa it. Kol taşları geri getirir.", 4.0)
    elif k == "fire":
        g.msg("Yazıt: İlk ateş sönmeden beş mangalı yak.", 4.0)
    elif k == "lever":
        g.msg("Yazıt: Her kol komşusunu da çevirir. Beşini de aç.", 4.0)
    elif k == "path":
        tst(g, p)["show"] = round(g.play_time + SHOW_T, 2)
        g.msg("Yazıt: Yolu aklında tut, yalnız ona bas.", 3.5)
        g.sound("crystal")
    elif k == "stars":
        g.msg("Yazıt: Yerdeki taşlarda aynı takımyıldızı yak.", 4.0)
    elif k == "bells":
        t = tst(g, p)
        t["play"] = round(g.play_time + 0.3, 2)
        t["i"] = 0
        g.msg("Yazıt ezgiyi çalıyor: dinle ve çanlarla tekrarla.", 4.0)
    return True


# ---------------------------------------------------------------------- ışık ve ayna
def beam(g, p):
    """[(x0, y0, x1, y1)], alıcıya ulaştı mı. Mercekten çıkar, her aynada aynanın baktığı yöne döner."""
    src = next(((c, o) for c, o in pieces(g, p, "lens") if o["data"].get("src")), None)
    if src is None:
        return [], False
    mir = {c: o["data"].get("f", "d") for c, o in pieces(g, p, "mirror_d")}
    rec = {c for c, _o in pieces(g, p, "receiver")}
    (x, y), d = src[0], DIRS[src[1]["data"]["src"]]
    out, seen = [], set()
    for _ in range(8):
        x0, y0 = x, y
        for _q in range(20):
            x, y = x + d[0], y + d[1]
            if (x, y) in mir or (x, y) in rec:
                break
            o = g.world.obj_at(x, y)
            if o is not None and g.world.obj_blocks(o):
                break
        out.append((x0, y0, x, y))
        if (x, y) in rec:
            return out, True
        if (x, y) not in mir or (x, y) in seen:
            return out, False
        seen.add((x, y))
        d = DIRS[mir[(x, y)]]
    return out, False


def mirror(g, o, p):
    g.player.action_cd = 0.3
    if p is None or p["kind"] != "temple" or tst(g, p).get("solved"):
        return None
    put(g, o, f=TURN[o["data"].get("f", "d")])
    g.sound("crystal")
    if beam(g, p)[1]:
        for _c, r in pieces(g, p, "receiver"):
            put(g, r, on=1)
        solved(g, p)
    return True


# ---------------------------------------------------------------------- taş itme
def push(g, o, p):
    """Taşı oyuncunun baktığı yöne bir karo iter."""
    g.player.action_cd = 0.32
    pl, w = g.player, g.world
    px, py = int(pl.x // TILE), int(pl.y // TILE)
    dx, dy = o["tx"] - px, o["ty"] - py
    if abs(dx) == abs(dy):
        g.msg("Taşı itmek için tam arkasına geç.", 1.5)
        return None
    dx, dy = ((dx > 0) - (dx < 0), 0) if abs(dx) > abs(dy) else (0, (dy > 0) - (dy < 0))
    nx, ny = o["tx"] + dx, o["ty"] + dy
    q = w.obj_at(nx, ny)
    rooms = (p or {}).get("rooms") or {}
    if (nx, ny) not in rooms or w.tile_blocked(nx, ny) or (q is not None and q["kind"] != "s42_plate"):
        g.msg("Taş bu yöne gitmiyor.", 1.2)
        g.sound("block")
        return None
    _move_stone(g, o, nx, ny)
    g.sound("dig_stone")
    g.fx("dust", *(center(o) + (0.8,)))
    if p is not None and not tst(g, p).get("solved"):
        on = {(s["tx"], s["ty"]) for s in stones(g, p)}
        if all(c in on for c, v in p["obj"].items() if v[0] == "plate"):
            solved(g, p)
    return True


def stones(g, p):
    """İtilebilir taşlar: yerleri değiştiği için türünden aranır."""
    b, out = p["bbox"], []
    for o in list(g.world.objects.values()):
        if o["kind"] == "s42_pushstone" and b[0] <= o["tx"] <= b[2] and b[1] <= o["ty"] <= b[3]:
            out.append(o)
    return out


def _move_stone(g, o, x, y):
    """Taş bir "yerleştirilmiş" nesneye dönüşür: basamağın üstündeyken basamak altta kalır (data["under"])."""
    w = g.world
    d = dict(o["data"])
    under = d.pop("under", None)
    ox, oy = o["tx"], o["ty"]
    if "h" not in d:
        d["h"] = [ox, oy]
    q = w.obj_at(x, y)
    if q is not None and q["kind"] == "s42_plate":
        d["under"] = 1
        w.remove_object(q)
    w.remove_object(o)
    if under:
        r = w.place("s42_plate", ox, oy)
        r["data"].update(g=-1, b=d.get("b"))
    r = w.place("s42_pushstone", x, y)
    r["data"].update(d)
    o.update(tx=x, ty=y)


# ---------------------------------------------------------------------- kollar, mangallar, çanlar
def lever(g, o, p):
    g.player.action_cd = 0.4
    g.sound("anvil")
    d = o["data"]
    if p is None or p["kind"] != "temple":
        put(g, o, on=0 if d.get("on") else 1)
        return True
    if d.get("reset"):
        put(g, o, on=0 if d.get("on") else 1)
        if not tst(g, p).get("solved"):
            for s in stones(g, p):                              # iki geçiş: ev karosu başka taşla doluysa sonra
                h = s["data"].get("h")
                if h and (s["tx"], s["ty"]) != tuple(h) and g.world.obj_at(*h) is None:
                    _move_stone(g, s, *h)
            for s in stones(g, p):
                h = s["data"].get("h")
                if h and (s["tx"], s["ty"]) != tuple(h) and g.world.obj_at(*h) is None:
                    _move_stone(g, s, *h)
            g.msg("Taşlar yerine döndü.", 1.6)
        return True
    if tst(g, p).get("solved"):
        return None
    lv = {q["data"].get("n"): q for _c, q in pieces(g, p, "lever")}
    n = d.get("n", 0)
    for k in (n - 1, n, n + 1):
        if k in lv:
            put(g, lv[k], on=0 if lv[k]["data"].get("on") else 1)
    if all(q["data"].get("on") for q in lv.values()):
        solved(g, p)
    return True


def brazier(g, o, p):
    g.player.action_cd = 0.3
    if p is None or p["kind"] != "temple":
        put(g, o, on=0 if o["data"].get("on") else 9e9)
        g.sound("fire")
        return True
    if tst(g, p).get("solved"):
        return None
    put(g, o, on=round(g.play_time + FIRE_T, 2))
    g.sound("fire")
    g.fx("fire", o["tx"] * TILE + 16, o["ty"] * TILE + 26, 0.8)
    br = [q for _c, q in pieces(g, p, "brazier")]
    if all(q["data"].get("on", 0) > g.play_time for q in br):
        for q in br:
            put(g, q, on=9e9)
        solved(g, p)
    return True


def bell(g, o, p):
    n = o["data"].get("n")
    if n is None or p is None or p["kind"] != "temple":
        return S.NO                                              # biyom yapısındaki çan: kendi işi
    g.player.action_cd = 0.28
    t = tst(g, p)
    put(g, o, on=round(g.play_time + 0.35, 2))
    g.sound(("coin", "crystal", "discover", "block")[n])
    if t.get("solved"):
        return True
    i = t.get("i", 0)
    if p["tune"][i] != n:
        t["i"] = 0
        g.msg("Yanlış çan. Ezgiyi yazıttan yeniden dinle.", 2.0)
        return True
    t["i"] = i + 1
    if i + 1 >= len(p["tune"]):
        solved(g, p)
    return True


# ---------------------------------------------------------------------- kapılar
def door(g, o, p):
    g.player.action_cd = 0.5
    g.msg("Kapı mühürlü. Bu odadaki bulmacayı çöz.", 2.2)
    g.sound("block")
    return None


def lock(g, o, p):
    g.player.action_cd = 0.5
    if g.inventory.count("temple_key") <= 0:
        g.msg("Kapı kilitli. Anahtar Tapınak Muhafızı'nda.", 2.2)
        g.sound("block")
        return None
    g.inventory.remove("temple_key", 1)
    x, y = center(o)
    g.world.remove_object(o)
    g.burst(x, y, (1.0, 0.85, 0.3), 16)
    g.sound("open")
    g.msg("Hazine odası açıldı!", 2.6)
    return True


# ---------------------------------------------------------------------- sahte duvar, gizli bölme
def fake(g, o, p):
    """Çatlak duvar: üç vuruşta yıkılır, her aletle ya da elle."""
    pl = g.player
    pl.action_cd = 0.35
    d = o["data"]
    n = d.get("h", 3) - 1
    x, y = center(o)
    g.hit_fx[o["id"]] = 0.15
    g.burst(x, y, (0.7, 0.65, 0.6), 5)
    g.sound("mine")
    if n > 0:
        put(g, o, h=n)
        return True
    g.world.remove_object(o)
    g.fx("dust", x, y, 1.6)
    g.sound("crumble")
    g.msg("Duvarın ardında gizli bir oda vardı!", 3.0)
    g._journal_mark("secret42", "%d:%d:%d" % (getattr(g, "depth", 0), o["tx"], o["ty"]))
    g.add_xp(15)
    return True


# ---------------------------------------------------------------------- hazine
def treasure(g, o, p):
    g.player.action_cd = 0.6
    d = o["data"]
    x, y = center(o)
    if d.get("open"):
        g.msg("Sandık boş.", 1.4)
        return None
    put(g, o, open=1)
    out = {}
    iid = d.get("prize")
    if iid in ITEMS:
        out[iid] = 1
    b = d.get("b")
    for i, n in S.loot(g, b, 5).items():
        out[i] = out.get(i, 0) + n
    e = S.essence_of(b)
    if e:
        out[e] = out.get(e, 0) + 2
    out["gold_ingot"] = out.get("gold_ingot", 0) + 2
    g.drop_items(out, x, y - 18)
    g.sound("achievement")
    g.burst(x, y, (1.0, 0.85, 0.3), 24)
    if iid in ITEMS:
        g.msg("Benzersiz eşya buldun: %s!" % ITEMS[iid]["name"], 4.0)
        g._journal_mark("uniq42", iid)
    g.add_xp(60 if p is not None and p["kind"] == "temple" else 35)
    g.journal_event("%s: hazine bulundu" % (p["name"] if p else "Eski sandık"))
    return True


# ---------------------------------------------------------------------- tuzaklı sandık
def trap_seen(g):
    """Tuzaklı sandığı ayırt eden oyuncu: Prizma elinde ya da Tuzak Algılayıcı takılı."""
    return g.selected_item() == "prism_eye" or g.stat("trap_sense") > 0


def spring(g, kind, x, y):
    """Tuzak çalışır."""
    pl = g.player
    if g.rules.get("creative"):
        return
    if kind == "gas":
        g.fx("dust", x, y, 1.8)
        if math.hypot(pl.x - x, pl.y - y) < 2.6 * TILE and not g.mask_on41():
            g.health.add("poison")
            pl.damage(g.hazard(4), "Zehirli gaz tuzağı")
        g.burst(x, y, (0.5, 0.85, 0.25), 20)
        g.sound("gas")
    elif kind == "spike":
        pl.damage(g.hazard(14), "Diken tuzağı")
        g.sound("hit")
    elif kind == "blast":
        g.fx("dust", x, y, 2.2)
        g.burst(x, y, (1.0, 0.6, 0.2), 26)
        if math.hypot(pl.x - x, pl.y - y) < 3 * TILE:
            pl.damage(g.hazard(18), "Patlayıcı tuzak")
        g.sound("break")
    elif kind == "sleep":
        g.health.stamina = 0.0
        g.burst(x, y, (0.8, 0.6, 1.0), 20)
        g.sound("gas")
    elif kind == "alarm":
        g.sound("warn")
        for _ in range(2):
            alarm_spawn(g, x, y)


def alarm_spawn(g, x, y):
    from ..entities import Animal, SPECS
    k = ALARM.get(min(5, int(getattr(g, "depth", 0) or 0)))
    if k not in SPECS or not g.rules.get("hostile", True):
        return None
    for _ in range(24):
        a = g.rng.uniform(0, math.tau)
        d = g.rng.uniform(3.0, 5.5) * TILE
        px, py = x + math.cos(a) * d, y + math.sin(a) * d
        if not g.world.collides(px, py, 10):
            m = Animal(k, px, py, g.rng)
            m.layer = getattr(g, "depth", 0)
            m.angry = 12.0
            m.hp *= g.rules.get("enemy_hp", 1.0)
            g.animals.animals.append(m)
            g.fx("dust", px, py, 1.0)
            return m
    return None


def trap_chest(g, o, p):
    g.player.action_cd = 0.6
    d = o["data"]
    x, y = center(o)
    tr = d.get("tr") or "gas"
    if not d.get("done"):
        put(g, o, done=1)
        kit = next((i for i, s in enumerate(g.inventory.slots) if s and s[0] == "trap_kit"), None)
        if trap_seen(g) and kit is not None:
            g._wear(kit)
            g.drop_items({"spring": 1, "gear": 1}, x, y - 16)
            g.msg("Tuzağı söktün: %s. Yay ve çark aldın." % TRAP_NAMES[tr], 3.0)
            g.sound("craft")
            g._journal_mark("trap42", "s")
        elif kit is not None and g.rng.random() < 0.6:
            g._wear(kit)
            g.msg("Tuzak Takımı işe yaradı: %s tuzağını söktün." % TRAP_NAMES[tr], 3.0)
            g.sound("craft")
        else:
            g.msg("Tuzak! Sandıktan %s çıktı." % TRAP_NAMES[tr], 3.0)
            spring(g, tr, x, y)
        return True
    if not d.get("loot_done"):                                   # içi sıradan sandıktan zengin
        items = [None] * 12
        from ..underground import loot_for
        out = loot_for((getattr(g, "depth", 0) or 1) + 1, g.rng, 4)
        for i, n in S.loot(g, d.get("b"), 2).items():
            out[i] = out.get(i, 0) + n
        for i, (it, n) in enumerate(list(out.items())[:12]):
            items[i] = [it, n] + ([ITEMS[it]["durability"]] if ITEMS[it].get("durability") else [])
        from ..v1043.enchant import chest_gear
        chest_gear(items, (getattr(g, "depth", 0) or 1) + 1, g.rng, 0.6)
        d["items"], d["loot_done"] = items, True
        g.world.mark_changed(o)
    g.open_chest = o
    g.sound("open")
    return True


# ====================================================================== basılan karolar ve zaman
def step(g, x, y):
    """Oyuncu bu karoya yeni bastı."""
    o = g.world.obj_at(x, y)
    if o is None or not o["kind"].startswith("s42_"):
        return
    k, d = o["kind"][4:], o["data"]
    if k in ("vent", "spikes") and d.get("trap"):
        if d.get("cd", 0) > g.play_time:
            return
        d["cd"] = round(g.play_time + 1.6, 2)
        d["on"] = round(g.play_time + 0.7, 2)
        g.world.mark_changed(o)
        spring(g, d["trap"], *center(o))
        g.msg("Tuzaklı karo! Güvenli karoyu ara.", 2.0)
        return
    if k != "plate":
        return
    p = S.at(g.world, x, y)
    if p is None or p["kind"] != "temple" or tst(g, p).get("solved"):
        return
    t = tst(g, p)
    pz = p["puz"]
    if pz == "order":
        i = t.get("i", 0)
        if d.get("on"):
            return
        if d.get("g") != p["seq"][i]:
            _reset(g, p, "Yanlış sıra. Baştan başla.")
            return
        put(g, o, on=1)
        t["i"] = i + 1
        g.sound("crystal")
        if i + 1 >= len(p["seq"]):
            solved(g, p)
    elif pz == "stars":
        put(g, o, on=0 if d.get("on") else 1)
        g.sound("crystal")
        on = [0] * 9
        for _c, q in pieces(g, p, "plate"):
            on[q["data"]["n"]] = 1 if q["data"].get("on") else 0
        if on == p["pat"]:
            solved(g, p)
    elif pz == "path":
        if d.get("ok"):
            put(g, o, on=1)
            g.sound("gather")
            if y - p["c"][1] >= 2 and all(any(q["data"].get("on") for c, q in pieces(g, p, "plate") if c[1] == r)
                                          for r in range(p["c"][1] - 1, p["c"][1] + 3)):
                solved(g, p)
        else:
            g.burst(center(o)[0], center(o)[1], (0.7, 0.4, 0.9), 16)
            g.player.damage(g.hazard(5), "Spor tuzağı")
            _reset(g, p, "Yanlış basamak! Başa dön ve yolu yeniden izle.")
            gx, gy = p["c"][0], p["c"][1] - 2
            g.player.x, g.player.y = (gx + 0.5) * TILE, (gy + 0.5) * TILE


def tick(g, dt):
    """Her oyuncu için her karede: yeni basılan karo."""
    pl = g.player
    if g.dead or g.boat is not None or getattr(g, "fly", False):
        return
    c = (int(pl.x // TILE), int(pl.y // TILE), getattr(g, "depth", 0))
    if g.__dict__.get("_step42") != c:
        g._step42 = c
        step(g, c[0], c[1])


def second(g):
    """Saniyede bir: muhafız doğar, yenilince anahtar düşer; ezgi çalar."""
    w = g.world
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    for p in S.plans_in(w, tx - 14, ty - 14, tx + 14, ty + 14):
        if p["kind"] != "temple":
            continue
        t = tst(g, p)
        if t.get("guard") == 2:
            continue
        live = g.__dict__.setdefault("_guard42", {})
        a = live.get(p["id"])
        if a is None:
            gx, gy = (p["guard"][0] + 0.5) * TILE, (p["guard"][1] + 0.5) * TILE
            a = next((q for q in g.animals.animals if q.kind == "tguard" and q.alive and
                      math.hypot(q.x - gx, q.y - gy) < 16 * TILE), None)
            if a is None and p["hall"] in p["rooms"].get((tx, ty), ()) and len(p["rooms"][(tx, ty)]) == 1:
                a = guard_spawn(g, p, gx, gy)
            if a is not None:
                live[p["id"]] = a
                a.th42 = p["theme"]
        elif not a.alive:
            t["guard"] = 2
            live.pop(p["id"], None)
            g.drop_items({"temple_key": 1}, a.x, a.y)
            g.msg("%s yenildi: Tapınak Anahtarı düştü." % THEMES[p["theme"]][3], 4.0)
            g.sound("achievement")
            g.add_xp(50)
        elif a not in g.animals.animals:
            live.pop(p["id"], None)


def guard_spawn(g, p, x, y):
    from ..entities import Animal
    a = Animal("tguard", x, y, g.rng)
    a.hp = GUARD_HP * g.rules.get("enemy_hp", 1.0) * g.animals.power()
    a.layer = getattr(g, "depth", 0)
    a.keep = True
    a.home = (x, y)
    a.angry = 6.0
    g.animals.animals.append(a)
    tst(g, p)["guard"] = 1
    g.fx("dust", x, y, 2.0)
    g.sound("warn")
    g.msg("%s uyandı!" % THEMES[p["theme"]][3], 3.0)
    return a


# ====================================================================== kayıt
def register():
    from ..entities import SPECS
    from ..equipment import _reg_item, _reg_recipe
    from ..nature import NATURE
    if "tguard" in SPECS:
        return
    SPECS["tguard"] = {"name": "Tapınak Muhafızı", "ai": "predator", "hp": GUARD_HP, "speed": 34, "run": 92, "radius": 15,
                       "aggro_r": 260, "night_aggro_r": 260, "damage": GUARD_DMG, "attack": "Tapınak Muhafızı",
                       "style": "heavy", "drops": {"stone": 6, "gold_ingot": 1}, "attacks": "sight", "night": 0,
                       "biomes": [], "tiles": [], "cave": True}
    _reg_item("temple_key", {"name": "Tapınak Anahtarı", "cat": "other", "stack": 5, "rarity": 2, "value": 40,
                             "desc": "Tapınak Muhafızı'ndan düşer. Tapınağın kilitli hazine odasını açar."})
    _reg_item("trap_kit", {"name": "Tuzak Takımı", "cat": "tool", "stack": 1, "durability": 8, "rarity": 1, "value": 45,
                           "desc": "Çantandayken tuzaklı sandığın tuzağını söker. Prizma ya da Tuzak Algılayıcı ile hiç şaşmaz."})
    _reg_recipe("trap_kit42", "trap_kit", {"iron_ingot": 1, "rope": 1, "wood": 2}, "workbench", 4.0)
    NATURE["s42_tchest"]["type"] = "s42"
    S.HANDLERS.update(glyphstone=glyph, mirror_d=mirror, pushstone=push, lever=lever, brazier=brazier, bell=bell,
                      tdoor=door, tdoor_lock=lock, wall_fake=fake, goldchest=treasure, tchest=trap_chest)

    def tip(txt, col="ffd27a"):
        return lambda g, o: (txt, col)

    def temple_only(txt, other):
        def f(g, o):
            p = S.at(g.world, o["tx"], o["ty"])
            return (txt, "ffd27a") if p and p["kind"] == "temple" else (other, "a8f0a0")
        return f
    S.TIPS.update(
        glyphstone=tip("Oku", "a8f0a0"), pushstone=tip("İt"), lever=tip("Çek"), tdoor=tip("Bulmacayı çöz"),
        mirror_d=lambda g, o: ("Çevir · şimdi %s" % BIRDS[o["data"].get("f", "d")], "ffd27a"),
        tdoor_lock=lambda g, o: ("Aç", "a8f0a0") if g.inventory.count("temple_key") else ("Tapınak Anahtarı gerekli", "ff9a88"),
        wall_fake=tip("Arkası boş, kır"), brazier=tip("Yak"), bell=temple_only("Çal", S.HINT["harita"]),
        goldchest=lambda g, o: ("Boş", "b8b8b8") if o["data"].get("open") else ("Aç", "a8f0a0"),
        plate=lambda g, o: (GLYPHS[o["data"]["g"]], "ffd27a") if o["data"].get("g", -1) >= 0 else None,
        tchest=lambda g, o: ("Aç", "a8f0a0") if o["data"].get("done") or not trap_seen(g) else
        ("Tuzaklı: %s" % TRAP_NAMES[o["data"].get("tr") or "gas"], "ff9a88"),
        vent=tip("Tuzak", "ff9a88"), spikes=tip("Tuzak", "ff9a88"))


def install(Game):
    register()
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in ("_step42",) if k not in actors.PER_PLAYER)
    _new = Game._v110_new_guest

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            self._step42 = None
        _new(self, actor, saved)
    Game._v110_new_guest = _v110_new_guest
    _upd, _sec, _gt = Game.update, Game._v050_second, Game._guest_tick

    def update(self, dt, mx=0.0, my=0.0, run=False):
        r = _upd(self, dt, mx, my, run)
        if not self.is_client and self.player is not None:
            tick(self, dt)
        return r

    def _guest_tick(self, a, dt):
        _gt(self, a, dt)
        if not self.dead:
            tick(self, dt)

    def _v050_second(self):
        _sec(self)
        if self.is_client:
            return
        done = set()
        for a in self.all_actors():
            with self.acting(a):
                k = (self.depth, int(self.player.x // 320), int(self.player.y // 320))
                if k not in done:
                    done.add(k)
                    second(self)
    Game.update, Game._v050_second, Game._guest_tick = update, _v050_second, _guest_tick

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        d["temples42"] = {k: {q: r for q, r in v.items() if q in ("solved", "guard", "i")} for k, v in st42(self).items() if v}
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        t = data.get("temples42")
        if isinstance(t, dict):
            g.temples42 = {str(k): dict(v) for k, v in t.items() if isinstance(v, dict)}
        return g
    Game.from_save = classmethod(from_save)
