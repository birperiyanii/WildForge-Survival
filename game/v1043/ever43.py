"""1.0.0.4.3 Tarım ve Doğa modu: çiftlik, hayvanlar, makineler, kasaba, topluluk, müze, şenlik, ustalık (saf Python).

Durum g.ever'dedir: çiftlik ortaktır, ustalık, dostluk, tarif ve eş her oyuncunun kendisinindir (ever["p"][ad]). Yalnız Host
hesaplar; pencereler modeview ile misafire de gider. Başka modların hiçbir şeyi değişmez."""

import math

from ..config import TILE
from ..items import ITEMS
from . import ever_data as D
from . import ever_people as P
from . import ever_map as M

MODE = "farm"
COIN = "coin"
HOUR = 60.0                             # bir oyun saati kaç saniye
LIVE_K = "ev_l_"
MACHINES = tuple(D.MACH)
DECOR = ("ev_d_garland", "ev_d_scare", "ev_d_lamp", "ev_d_fish", "ev_d_cup", "ev_d_snow")
FRUIT, VEG, FLOWER, WILD = set(), set(), {"flower", "sunflower", "ev_pl_bell", "ev_pl_moon", "moonvine", "saffron"}, set()
VALUE = {}
CAT_K = {"veg": 3.0, "fruit": 3.0, "animal": 3.0, "made": 2.0, "fish": 2.0, "wild": 1.6, "ore": 0.5}      # satış fiyatı: değer x bu


def on(g):
    """Kurallar burada mı işliyor. Misafirde hayır: orada g.ever yalnız ekrana yazılanların özetidir."""
    return getattr(g, "mode", None) == MODE and getattr(g, "ever", None) is not None and not getattr(g, "is_client", False)


def who(g):
    return g._cur_actor.name


def me(g, name=None):
    ps = g.ever["p"]
    n = name or who(g)
    q = ps.get(n)
    if q is None:
        q = ps[n] = {}
    for k, v in (("fr", {}), ("gd", {}), ("gw", {}), ("td", {}), ("sc", {}), ("kn", {}), ("xp", {}), ("pk", {}), ("rec", []), ("sp", None),
                 ("cnt", {}), ("big", [0, 0.0, ""]), ("medal", 0), ("mail", 0)):
        q.setdefault(k, v)
    return q


KIT = (("hoe", 1), ("watering_can", 1), ("axe", 1), ("pickaxe", 1), ("sickle", 1), ("carpenter", 1), ("workbench", 1), ("seed_carrot", 8), ("seed_wheat", 8),
       ("bread", 3), (COIN, 100))


def kit(g):
    """Başlangıç eşyası: her oyuncuya bir kez (sonradan katılan misafire de)."""
    q = me(g)
    if q.get("kit"):
        return
    q["kit"] = 1
    if "ev_f_corn" not in q["rec"]:
        q["rec"].append("ev_f_corn")
    for i, n in KIT:
        g.inventory.add(i, n)


def new_state():
    return {"v": 1, "day": 0, "stage": 1, "b": {"house": 1}, "an": [], "aid": 1, "hay": 15, "bun": {}, "open": [], "areas": [], "mus": [], "bin": [],
            "mk": {k: 1.0 for k in P.MARKET}, "ord": [], "oid": 1, "week": None, "inc": [], "pond": None, "pondn": 0, "cnt": {}, "p": {}, "fest": None,
            "shop": {}, "sday": 0, "deep": 0, "queen": 0, "news": [], "out": True}


def count(g, key, n=1):
    c = g.ever["cnt"]
    c[key] = c.get(key, 0) + n
    q = me(g)["cnt"]
    q[key] = q.get(key, 0) + n
    w = g.ever.get("week")
    if w and w["k"] == key and not w.get("done"):
        w["n"] += n


# ====================================================================== değer, kalite, para
def cat_of(i):
    if i.startswith("fish_") and i not in ("fish_bait", "fish_pie"):
        return "fish"
    if i in FRUIT:
        return "fruit"
    if i in VEG or i in FLOWER:
        return "veg"
    if i in ("egg", "bowl_milk", "wool", "feather", "ev_duck_egg", "ev_star_egg", "ev_goat_milk", "ev_cloud_wool", "ev_angora", "ev_truffle", "raw_meat", "hide"):
        return "animal"
    if i in VALUE and (i.startswith("ev_") or ITEMS[i].get("dish")) or i in ("cheese", "bread", "cloth", "plant_oil", "dried_fruit", "dried_mushroom", "dried_tomato", "honey", "beeswax"):
        return None if i in ("ev_hay", "ev_vet", "ev_ring", "ev_book", "ev_medal") or i.startswith(("ev_sprinkler", "ev_d_")) else "made"
    from ..ores import ORES
    if i in ORES or i.endswith("_ingot") or i in ("crystal_shard", "stone"):
        return "ore"
    if i in WILD:
        return "wild"
    return None


def price(g, i, q=0):
    """Satış Kutusu'nun vereceği Sikke (o günkü pazarla)."""
    c = cat_of(i)
    if c is None:
        return 0
    from ..npcs import PRICE
    v = float(VALUE.get(i) or max(ITEMS[i].get("value") or 1, PRICE.get(i, 0))) * CAT_K.get(c, 1.0)
    v *= D.Q_MULT[q] * g.ever["mk"].get(c, 1.0)
    for s, k, cs, m in (("farm", 2, ("veg", "fruit"), 1.15), ("live", 2, ("animal",), 1.2), ("mine", 3, ("ore",), 1.2), ("fish", 2, ("fish",), 1.25),
                        ("craft", 2, ("made",), 1.25)):
        if c in cs and perk(g, s, k):
            v *= m
    return max(1, int(round(v)))


def slot_q(s):
    return int(s[3].get("q", 0)) if s and len(s) > 3 and isinstance(s[3], dict) else 0


def give_q(g, i, n, q=0, x=None, y=None):
    """Kaliteli eşya verir; sığmayanı yere bırakır."""
    p = g.player
    x, y = (p.x, p.y) if x is None else (x, y)
    left = g.inventory.add(i, n, dur=0, meta={"q": q}) if q else g.inventory.add(i, n)
    if left:
        g.world.spawn_drop([i, left] + ([0, {"q": q}] if q else []), x, y, 0.45, 0, 0)
    g.floater(x, y + 18, "+%d %s%s" % (n, (D.Q_NAMES[q] + " ") if q else "", ITEMS[i]["name"]))


def roll_q(g, skill, extra=0.0):
    r = g.rng.random() * 100 - lv(g, skill) * 3.2 - extra * 100
    return 3 if r < 4 else 2 if r < 16 else 1 if r < 38 else 0


def coins(g):
    return g.inventory.count(COIN)


def pay(g, c, mats=None):
    """Sikke ve malzeme öder. Yetmezse eksikleri söyler."""
    mats = mats or {}
    lack = ["%d Sikke" % (c - coins(g))] if coins(g) < c else []
    lack += ["%d %s" % (n - g.inventory.count(i), ITEMS[i]["name"]) for i, n in mats.items() if g.inventory.count(i) < n]
    if lack:
        return "Eksik: " + ", ".join(lack) + "."
    if c:
        g.inventory.remove(COIN, c)
    for i, n in mats.items():
        g.inventory.remove(i, n)
    return None


def earn(g, n):
    if n <= 0:
        return
    if g.inventory.add(COIN, n):
        g.world.spawn_drop([COIN, n], g.player.x, g.player.y, 0.45, 0, 0)
    g.sound("coin")


# ====================================================================== ustalık
def lv(g, s):
    x = me(g)["xp"].get(s, 0)
    return sum(1 for q in D.XP_LV[1:] if x >= q)


def perk(g, s, i):
    return i in me(g)["pk"].get(s, ())


def xp(g, s, n):
    a = lv(g, s)
    q = me(g)["xp"]
    q[s] = round(q.get(s, 0) + n, 1)
    b = lv(g, s)
    if b > a:
        g.msg("%s ustalığın %d. seviyeye çıktı!%s" % (D.SKILLS[s][0], b, " Defterden bir yetenek seç." if b in (5, 10) else ""), 4)
        g.sound("victory")


def m_speed(g):
    if getattr(g, "ever", None) is None:                    # normal oyun: atölye ve ustalık yok
        return 1.0
    v = (1.0, 1.15, 1.3)[g.ever["b"].get("shed", 0)]
    return v * (1.15 if perk(g, "craft", 0) else 1.0)


# ====================================================================== aşama, bölge
def measure(g, k):
    st = g.ever
    if k == "met":
        return max([len(q.get("td", {})) for q in st["p"].values()] or [0])
    if k == "friends":
        return max([sum(1 for v in q.get("fr", {}).values() if v >= 600) for q in st["p"].values()] or [0])
    if k == "build":
        return sum(1 for b, l in st["b"].items() if b not in ("house", "green") and l > 0)
    return {"animals": len(st["an"]), "bundles": len(st["open"]), "museum": len(st["mus"]), "depth": st["deep"]}.get(k, st["cnt"].get(k, 0))


def check(g):
    st = g.ever
    while st["stage"] < 5 and all(measure(g, k) >= n for k, n, _t in D.GOALS[st["stage"] - 1]):
        st["stage"] += 1
        news(g, "Yeni aşama: %s" % D.STAGES[st["stage"] - 1])
        g.sound("victory")
        v = g.vstates.get("0:0")
        if v:
            v["level"] = min(4, st["stage"])
            g.surface.__dict__.setdefault("vlevels", {})["0:0"] = v["level"]
    for a, (nm, _w, (k, n)) in D.AREAS.items():
        if a not in st["areas"] and (st["stage"] >= n if k == "stage" else n in st["open"] if k == "bundle" else len(st["mus"]) >= n):
            st["areas"].append(a)
            news(g, "%s yolu açıldı!" % nm)
    _gates(g)


def _gates(g):
    w = g.surface
    for a, (x, y) in M.GATES.items():
        cs = [(x + (0 if a in ("gol", "koru", "bahce") else i), y + (i if a in ("gol", "koru", "bahce") else 0)) for i in (-1, 0, 1)]
        opened = a in g.ever["areas"]
        for i, c in enumerate(cs):
            o = w.obj_at(*c)
            if opened and o is not None and o["kind"].startswith("ev_gate"):
                w.remove_object(o)
            elif not opened and o is None:
                w.place("ev_gate" if i == 1 else "ev_gate2", *c)["data"].update({"a": a, "v": 1 if a in ("gol", "koru", "bahce") else 0})


def goal_line(g):
    """Ekrandaki görev satırı: şenlik oyunu, yoksa bitmemiş ilk hedef."""
    st = g.ever
    if "goal" in st:                                            # misafir: Host yazar
        return st["goal"]
    r = (st.get("fest") or {}).get("run")
    if r:
        return "[color=ffe08a]%d / %d · %d sn[/color]" % (r["n"], GAME_N, max(0, int(r["t"])))
    if st["stage"] < 5:
        for k, n, t in D.GOALS[st["stage"] - 1]:
            v = measure(g, k)
            if v < n:
                return "%s  %d/%d" % (t, v, n)
    return "Çiftlik Defteri"


def news(g, s):
    n = g.ever["news"]
    n.insert(0, [g.day, s])
    del n[12:]
    for a in g.all_actors():
        with g.acting(a):
            g.msg(s, 4.5)


# ====================================================================== çiftliğin nesneleri
def b_spr(key, l):
    return "ev_b_%s%d" % (key, max(1, l))


def refresh_buildings(g):
    """Yapı yerlerini duruma uydurur: tabela ya da yapı. Bir kez kurulur, seviye yalnız çizimi değiştirir."""
    w = g.surface
    st = g.ever
    for k in D.BUILD:
        l = st["b"].get(k, 0)
        cs = M.build_cells(k)
        bx, by = D.BUILD[k][2]
        a = w.obj_at(bx, by)
        if l <= 0:
            if k != "green" and a is None:
                w.place("ev_sign", bx, by)["data"].update({"b": k})
            continue
        if a is not None and a["kind"] == "ev_sign":
            w.remove_object(a)
            a = None
        if a is None or a["kind"] != "ev_bld":
            for c in cs:
                o = w.obj_at(*c)
                if o is not None:
                    w.remove_object(o)
            a = w.place("ev_bld", bx, by)
            for c in cs:
                if c != (bx, by):
                    w.place("ev_blk", *c)["data"].update({"of": [bx, by]})
        a["data"].update({"b": k, "l": l, "w": D.BUILD[k][1][0]})
        w.__dict__.setdefault("dirty_objs", set()).add(a["id"])
    if w.obj_at(4, 8) is None:
        w.place("ev_bin", 4, 8)
    if st["b"].get("green"):
        x0, y0, x1, y1 = D.GREEN
        for x in range(x0 - 1, x1 + 2):
            for y in (y0 - 1, y1 + 1):
                if y == y0 - 1 and x in (9, 10, 11) or w.obj_at(x, y) is not None:
                    continue
                w.place("ev_glass", x, y)
        for y in range(y0, y1 + 1):
            for x in (x0 - 1, x1 + 1):
                if w.obj_at(x, y) is None:
                    w.place("ev_glass", x, y)["data"]["v"] = 1


def in_green(g, tx, ty):
    x0, y0, x1, y1 = D.GREEN
    return g.ever["b"].get("green", 0) if x0 <= tx <= x1 and y0 <= ty <= y1 else 0


def on_farm(tx, ty):
    return M.zone(tx, ty) == "ciftlik"


def upgrade(g, key):
    st = g.ever
    nm, _s, _c, rows, stage = D.BUILD[key]
    l = st["b"].get(key, 0)
    if l >= len(rows):
        return "%s en üst seviyede." % nm
    if st["stage"] < stage and l == 0:
        return "%s, %s aşamasında kurulur." % (nm, D.STAGES[min(4, stage - 1)])
    if key == "green" and l == 0:
        return rows[0][2]
    c, mats, txt = rows[l]
    k = 0.85 if perk(g, "craft", 1) else 1.0
    e = pay(g, int(c * k), mats)
    if e:
        return e
    st["b"][key] = l + 1
    refresh_buildings(g)
    xp(g, "craft", 12)
    news(g, "%s %s" % (nm, "kuruldu." if l == 0 else "%d. seviyeye çıktı." % (l + 1)))
    g.sound("build" if l else "place")
    check(g)
    return txt


# ====================================================================== hayvanlar
def live_in(g, bld):
    return [a for a in g.ever["an"] if D.LIVE[a["k"]][1] == bld]


def cap(g, bld):
    return D.B_CAP[bld][g.ever["b"].get(bld, 0)]


def adult(a):
    return a["a"] >= D.LIVE[a["k"]][5]


def add_animal(g, kind, breed=None, age=0, name=None):
    st = g.ever
    bs = D.LIVE[kind][6]
    if breed is None:
        w = [D.BREED_ODDS.get(b[0], 1.0) for b in bs]
        r = g.rng.random() * sum(w)
        for b, q in zip(bs, w):
            breed = b[0]
            r -= q
            if r <= 0:
                break
    used = {a["n"] for a in st["an"]}
    free = [n for n in D.LIVE_NAMES if n not in used] or list(D.LIVE_NAMES)
    a = {"i": st["aid"], "k": kind, "v": breed, "n": name or g.rng.choice(free), "a": age, "f": 1, "h": 70, "c": 80, "b": 0, "s": 0,
         "p": g.rng.choice(sorted(D.PERS)), "t": 0, "r": None, "l": 0, "m": 0}
    st["aid"] += 1
    st["an"].append(a)
    check(g)
    return a


def shop_animals(g):
    """Gülce'nin sattığı türler."""
    o = ["chicken", "duck", "goat", "cow", "sheep"]
    if g.ever["stage"] >= 3 or "hayvan" in g.ever["open"]:
        o += ["rabbit", "pig"]
    if "zanaat" in g.ever["open"]:
        o += ["star_hen", "cloud_sheep"]
    return o


def buy_animal(g, kind):
    nm, bld, c = D.LIVE[kind][:3]
    if cap(g, bld) == 0:
        return "Önce %s kurmalısın." % D.BUILD[bld][0]
    if len(live_in(g, bld)) >= cap(g, bld):
        return "%s dolu." % D.BUILD[bld][0]
    e = pay(g, c)
    if e:
        return e
    a = add_animal(g, kind, age=1)
    return "%s çiftliğe geldi: %s." % (nm, a["n"])


def live_of(g, a):
    """Dünyadaki hayvanın çiftlik kaydı."""
    i = getattr(a, "ev", None)
    return by_id(g, i) if i is not None and getattr(g, "ever", None) else None


def product(d):
    return D.LIVE[d["k"]][3]


def by_id(g, i):
    return next((a for a in g.ever["an"] if a["i"] == i), None)


def pet_live(g, a):
    if a["l"] == g.day:
        return "%s bugün zaten okşandı." % a["n"]
    a["l"] = g.day
    k = (2 if perk(g, "live", 0) else 1) * (0.6 if a["p"] == "urkek" else 1)
    a["b"] = min(1000, int(a["b"] + 25 * k))
    a["h"] = min(100, a["h"] + (24 if a["p"] == "oyuncu" else 12))
    if a["p"] == "sefkatli":
        for o in live_in(g, D.LIVE[a["k"]][1]):
            o["h"] = min(100, o["h"] + 2)
    xp(g, "live", 2)
    g.sound("pet")
    return "%s mutlu oldu." % a["n"]


def take_product(g, a, x=None, y=None):
    if a["r"] is None:
        return "%s bugün ürün vermiyor." % a["n"]
    it = D.LIVE[a["k"]][3]
    if it in ("bowl_milk", "ev_goat_milk") and g.inventory.count("wooden_bowl") < 1:
        return "Süt için boş bir Ahşap Kase gerekiyor."
    if it in ("bowl_milk", "ev_goat_milk"):
        g.inventory.remove("wooden_bowl", 1)
    n = 1 + (1 if a["p"] == "obur" and g.rng.random() < .5 else 0)
    give_q(g, it, n, a["r"], x, y)
    a["r"] = None
    a["b"] = min(1000, a["b"] + 5)
    count(g, "animal", n)
    xp(g, "live", 5)
    g.sound("harvest")
    return None


def heal_live(g, a):
    if not a["s"]:
        return "%s sağlıklı." % a["n"]
    if not g.inventory.remove("ev_vet", 1):
        return "Hayvan İlacı gerekiyor. Şifahane ve Gülce satar."
    a["s"] = 0
    a["b"] = min(1000, a["b"] + 30)
    xp(g, "live", 6)
    return "%s iyileşti." % a["n"]


def feed_all(g, bld):
    n = 0
    for a in live_in(g, bld):
        need = 1 if perk(g, "live", 1) else 2 if a["p"] == "obur" else 1
        if a["f"]:
            continue
        if g.ever["hay"] >= need:
            g.ever["hay"] -= need
        elif not g.inventory.remove("ev_hay", need):
            return "%d hayvan doydu, Kuru Ot bitti." % n
        a["f"] = 1
        n += 1
    return "%d hayvan doydu." % n if n else "Hepsinin yemi var."


def clean_all(g, bld):
    n = sum(1 for a in live_in(g, bld) if a["c"] < 95)
    for a in live_in(g, bld):
        a["c"] = 100
    if n:
        xp(g, "live", 2 + n)
        g.health.spend(2.0 + n)
    return "%s temizlendi." % D.BUILD[bld][0] if n else "Zaten tertemiz."


def breed(g, a):
    k = D.LIVE[a["k"]]
    if k[1] == "coop":
        return "Kuşlar ve tavşanlar Kuluçka Evi'nde çoğalır."
    if not adult(a) or a["m"]:
        return "%s şu an yavrulayamaz." % a["n"]
    mate = next((o for o in g.ever["an"] if o is not a and o["k"] == a["k"] and adult(o) and not o["m"]), None)
    if mate is None:
        return "Yanında aynı türden bir yetişkin daha olmalı."
    if min(a["h"], mate["h"]) < 70:
        return "İkisi de mutlu olmalı (en az %70)."
    if len(live_in(g, k[1])) >= cap(g, k[1]):
        return "Ahırda yavruya yer yok."
    a["m"] = 2 if perk(g, "live", 3) else 3
    a["mv"] = g.rng.choice([a["v"], mate["v"]])
    return "%s %d gün sonra yavrulayacak." % (a["n"], a["m"])


EGG_OF = {"egg": "chicken", "ev_duck_egg": "duck", "ev_star_egg": "star_hen", "ev_angora": "rabbit"}


def incubate(g, item):
    kind = EGG_OF[item]
    c = D.B_CAP["hatch"][g.ever["b"].get("hatch", 0)]
    if c == 0:
        return "Önce Kuluçka Evi kurmalısın."
    if len(g.ever["inc"]) >= c:
        return "Kuluçka dolu."
    if not g.inventory.remove(item, 1 if kind != "rabbit" else 3):
        return "Gerekli: %s." % ITEMS[item]["name"]
    g.ever["inc"].append([kind, 1 if g.ever["b"]["hatch"] > 1 else 2])
    return "%s yumurtası ısınıyor." % D.LIVE[kind][0] if kind != "rabbit" else "Tavşan yuvası hazır."


def live_day(g):
    st = g.ever
    wet = g.weather_id() in ("rain", "storm", "snow", "blizzard") if hasattr(g, "weather_id") else False
    care = st["b"].get("care", 0)
    born = []
    for a in st["an"]:
        a["a"] += 1
        bld = D.LIVE[a["k"]][1]
        grazed = st["out"] and not wet and g.season != "winter"
        if not a["f"] and grazed:
            a["f"] = 1
        if not a["f"] and st["b"].get(bld, 0) >= 3 and st["hay"] > 0:
            st["hay"] -= 1
            a["f"] = 1
        fed = a["f"]
        a["h"] = max(0, min(100, a["h"] + (6 if fed else -25) + (6 if grazed else 0) - (0 if a["l"] >= g.day - 1 else (4 if a["p"] == "sakin" else 8)) -
                            (10 if a["p"] == "urkek" and wet else 0) + (5 if "hayvan" in st["open"] else 0) - (8 if a["c"] < 30 else 0)))
        if a["l"] < g.day - 2:
            a["b"] = max(0, a["b"] - 5)
        a["c"] = 100 if care else max(0, a["c"] - 18)
        if a["s"]:
            a["s"] += 1
            a["h"] = max(0, a["h"] - 10)
            if care >= 2:
                a["s"] = 0
        elif g.rng.random() < (0.02 + (0.10 if a["c"] < 30 else 0) + (0.05 if not fed else 0)) * (0.5 if care else 1):
            a["s"] = 1
            news(g, "%s hastalandı. Hayvan İlacı ver." % a["n"])
        if adult(a) and fed and not a["s"]:
            a["t"] += 1
            if a["t"] >= D.LIVE[a["k"]][4] and a["r"] is None and not (a["k"] == "pig" and not grazed):
                a["t"] = 0
                s = a["b"] / 1000.0 * 0.5 + a["h"] / 100.0 * 0.3
                r = g.rng.random()
                a["r"] = 3 if r < s - 0.5 else 2 if r < s - 0.15 else 1 if r < s + 0.1 else 0
        if a["m"]:
            a["m"] -= 1
            if a["m"] == 0:
                born.append((a["k"], a.pop("mv", None)))
        a["f"] = 0
    for k, v in born:
        b = add_animal(g, k, v)
        news(g, "Ahırda bir yavru doğdu: %s (%s)." % (b["n"], D.LIVE[k][0]))
    for q in list(st["inc"]):
        q[1] -= 1
        if q[1] <= 0 and len(live_in(g, "coop")) < cap(g, "coop"):
            st["inc"].remove(q)
            b = add_animal(g, q[0])
            news(g, "Kuluçkadan %s çıktı: %s." % (D.LIVE[q[0]][0].lower(), b["n"]))


# ---- görünen hayvanlar
def sync_live(g):
    """Gündüz, hava iyiyken hayvanlar otlakta gezer; akşam yapısına döner."""
    if g.depth:
        return
    am = g.animals
    h = g.time * 24
    wet = g.weather_id() in ("rain", "storm", "snow", "blizzard")
    out = g.ever["out"] and 7 <= h < 19 and not wet and g.season != "winter"
    near = any(abs(q.x / TILE - M.FARM[0]) < 60 and abs(q.y / TILE) < 45 for q in [g.player])
    seen = {}
    for a in am.animals:
        i = getattr(a, "ev", None)
        if i is not None:
            seen[i] = a
    want = {a["i"]: a for a in g.ever["an"]} if out and near else {}
    for i, a in seen.items():
        if i not in want:
            a.alive = False
    am.animals = [a for a in am.animals if a.alive or getattr(a, "ev", None) is None]
    from ..entities import Animal
    x0, y0, x1, y1 = D.PASTURE
    for i, d in want.items():
        a = seen.get(i)
        if a is None:
            x = (g.rng.uniform(x0, x1) + .5) * TILE
            y = (g.rng.uniform(y0, y1) + .5) * TILE
            a = Animal(LIVE_K + d["k"], x, y, g.rng)
            a.ev, a.keep = i, True
            am.animals.append(a)
        a.variant = d["v"]
        a.age = "adult" if adult(d) else "baby"
        a.ev_it = "ev_vet" if d["s"] else product(d) if d["r"] is not None else ""


def step_live(am, a, dt):
    """Çiftlik hayvanının sakin gezintisi (yaban ekosistemine karışmaz, oyuncudan kaçmaz)."""
    g = am.game
    a.timer -= dt
    a.hurt = max(0.0, a.hurt - dt)
    if a.timer <= 0:
        x0, y0, x1, y1 = D.PASTURE
        if g.rng.random() < .55:
            a.state, a.vx, a.vy = "graze", 0.0, 0.0
            a.timer = g.rng.uniform(1.5, 5)
        else:
            tx, ty = (g.rng.uniform(x0, x1) + .5) * TILE, (g.rng.uniform(y0, y1) + .5) * TILE
            n = math.hypot(tx - a.x, ty - a.y) or 1
            sp = a.spec["speed"] * .7
            a.vx, a.vy, a.state = (tx - a.x) / n * sp, (ty - a.y) / n * sp, "walk"
            a.timer = min(5.0, n / sp)
    nx, ny = a.x + a.vx * dt, a.y + a.vy * dt
    if a.vx or a.vy:
        if g.world.collides(nx, ny, a.radius * .7):
            a.vx = a.vy = 0.0
            a.timer = .3
        else:
            a.x, a.y = nx, ny
        a.face_left = a.vx < 0
        a.anim += dt * 3


# ====================================================================== makineler
def group_of(tag):
    return FRUIT if tag == "@fruit" else VEG if tag == "@veg" else FRUIT | VEG


def recipe(kind, item):
    """(çıktı, adet, saat) ya da None."""
    rs = D.MACH[kind][3]
    r = rs.get(item)
    if r is None:
        t = next((q for q in rs if q[0] == "@" and item in group_of(q)), None)
        if t is None:
            return None
        r = rs[t]
    if r[0] == "@seed":
        from ..farming import CROPS
        c = next((k for k, v in CROPS.items() if v["yield"][0] == item), None)
        return ("seed_" + c, r[1], r[2]) if c else None
    return r


def m_load(g, o, item=None):
    """Makineye elindeki (ya da verilen) malzemeyi koyar."""
    d = o["data"]
    kind = o["kind"]
    if d.get("n"):
        return "%s çalışıyor: %s." % (ITEMS[kind]["name"], m_left(g, o))
    if item is None:
        s = g.inventory.slots[g.hotbar_index]
        item = s[0] if s else None
    r = recipe(kind, item) if item else None
    if r is None or g.inventory.count(item) < 1:
        return None
    l = d.get("lv", 0)
    q = max([slot_q(s) for s in g.inventory.slots if s and s[0] == item] or [0])
    n = min(D.MACH_CAP[l], g.inventory.count(item))
    for s in [s for s in g.inventory.slots if s and s[0] == item and slot_q(s) == q][:1]:
        n = min(n, max(s[1], 1))
    _take_q(g, item, n, q)
    if item in ("bowl_milk", "ev_goat_milk"):
        g.give({"wooden_bowl": n})
    d.update({"in": item, "n": n, "q": q, "t0": round(g.play_time, 1), "dur": round(r[2] * HOUR / D.MACH_SPEED[l] / m_speed(g), 1)})
    _dirty(g, o)
    g.sound("place")
    return "%d %s konuldu: %s." % (n, ITEMS[item]["name"], m_left(g, o))


def _take_q(g, item, n, q):
    for i in range(g.inventory.size - 1, -1, -1):
        s = g.inventory.slots[i]
        if n > 0 and s and s[0] == item and slot_q(s) == q:
            k = min(n, s[1])
            g.inventory.remove_from_slot(i, k)
            n -= k
    if n > 0:
        g.inventory.remove(item, n)


def _dirty(g, o):
    g.world.__dict__.setdefault("dirty_objs", set()).add(o["id"])
    g.world.mark_changed(o)


def m_ready(g, o):
    d = o["data"]
    return bool(d.get("n")) and g.play_time - d.get("t0", 0) >= d.get("dur", 0)


def m_left(g, o):
    d = o["data"]
    m = max(0, d["dur"] - (g.play_time - d["t0"])) / HOUR
    return "hazır" if m <= 0 else "%d saat %02d dk kaldı" % (int(m), int(m * 60) % 60)


def m_take(g, o):
    d = o["data"]
    r = recipe(o["kind"], d["in"])
    ev = getattr(g, "ever", None) is not None
    q = min(3, d.get("q", 0) + (1 if ev and perk(g, "craft", 3) else 0))
    out, k = r[0], r[1] * d["n"]
    give_q(g, out, k, 0 if out.startswith("seed_") else q, (o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE)
    n = d["n"]
    for x in ("in", "n", "q", "t0", "dur"):
        d.pop(x, None)
    _dirty(g, o)
    g.sound("pickup")
    if ev:
        count(g, "made", k)
        xp(g, "craft", 4 * n)
        check(g)


def machines(g):
    return [o for o in g.surface.objects.values() if o["kind"] in D.MACH]


# ====================================================================== kasaba: dostluk
def npc_of(g, key):
    return next((n for n in g.npcs.values() if n.d.get("ev") == key), None)


def hearts(g, key):
    return me(g)["fr"].get(key, 0) // 100


def befriend(g, key, n):
    q = me(g)
    a = q["fr"].get(key, 0)
    q["fr"][key] = max(0, min(1000, a + n))
    if q["fr"][key] // 100 > a // 100:
        g.msg("%s ile dostluğun %d kalp oldu." % (P.PEOPLE[key]["name"], q["fr"][key] // 100), 3)
        for d, r in P.DISHES.items():
            if isinstance(r[6], tuple) and r[6][0] == key and q["fr"][key] >= r[6][1] * 100 and d not in q["rec"]:
                q["rec"].append(d)
                g.msg("%s sana bir tarif öğretti: %s" % (P.PEOPLE[key]["name"], r[0]), 4)
        check(g)
    n_ = npc_of(g, key)
    if n_:
        n_.d["friend"] = q["fr"][key] / 10.0


def bday(g, key):
    """Bugün doğum günü mü."""
    from .. import seasons as S
    _y, m, d, _q = g.date()
    bm, bd = P.PEOPLE[key]["bday"]
    return m == bm and d == max(1, bd * (S.SEASON_DAYS // 3) // 5)


def bday_text(key):
    from .. import seasons as S
    from .calendar43 import MONTHS
    m, d = P.PEOPLE[key]["bday"]
    return "%d %s" % (max(1, d * (S.SEASON_DAYS // 3) // 5), MONTHS[m])


def taste(key, i):
    p = P.PEOPLE[key]
    if i in p["love"]:
        return 80
    if i in p["like"]:
        return 45
    if i in p["hate"]:
        return -25
    return -10 if i in ("stone", "sand", "dirt", "rotten_food", "ash") else 20 if ITEMS[i].get("dish") or cat_of(i) else 8


def gift(g, npc):
    key = npc.d["ev"]
    p, q = P.PEOPLE[key], me(g)
    s = g.inventory.slots[g.hotbar_index]
    if not s or s[0] == COIN:
        return "Elinde verecek bir şey yok. Hediyeyi seç, sonra yeniden konuş."
    i = s[0]
    if i == "ev_ring":
        return propose(g, npc)
    if ITEMS[i].get("tool") or ITEMS[i].get("cat") in ("tool", "armor", "weapon"):
        return "\"Bu sana lazım, bende durmasın.\""
    if q["gd"].get(key) == g.day:
        return "\"Bugün zaten bir hediye aldım, şımartma beni!\""
    wk = (g.day - 1) // 7
    gw = q["gw"].get(key, [wk, 0])
    if gw[0] != wk:
        gw = [wk, 0]
    b = bday(g, key)
    if gw[1] >= 3 and not b and q["sp"] != key:
        return "\"Bu hafta yeterince hediye getirdin. Haftaya yine uğra.\""
    v = taste(key, i)
    ql = slot_q(s)
    if v > 0:
        v = int(v * (1 + ql * .15)) * (4 if b else 1)
    g.inventory.remove_from_slot(g.hotbar_index, 1)
    q["gd"][key], q["gw"][key] = g.day, [wk, gw[1] + 1]
    if i not in q["kn"].setdefault(key, []):
        q["kn"][key].append(i)
    count(g, "gift")
    befriend(g, key, v)
    if b:
        return "\"Doğum günümü hatırladın! Teşekkür ederim.\"  [color=a8f0a0](+%d)[/color]" % v
    if v >= 80:
        return "\"Buna bayılırım! Nereden bildin?\"  [color=a8f0a0](+%d)[/color]" % v
    if v >= 45:
        return "\"Ne güzel, çok severim bunu.\"  [color=a8f0a0](+%d)[/color]" % v
    if v > 0:
        return "\"Teşekkür ederim.\"  [color=a8f0a0](+%d)[/color]" % v
    return "\"Şey... teşekkürler sanırım.\"  [color=ff9a88](%d)[/color]" % v


def propose(g, npc):
    key = npc.d["ev"]
    p, q = P.PEOPLE[key], me(g)
    if not p.get("ro"):
        return "\"Çok naziksin, ama ben seni dostum olarak seviyorum.\""
    if q["sp"]:
        return "Zaten evlisin."
    if any(o.get("sp") == key for o in g.ever["p"].values()):
        return "\"Benim kalbim dolu.\""
    if hearts(g, key) < 10:
        return "\"Seni seviyorum ama biraz daha zamana ihtiyacım var.\" (10 kalp gerekir)"
    if g.ever["b"].get("house", 1) < 3:
        return "\"Evet! Ama önce ikimize yetecek bir ev...\" (Çiftlik Evi 3. seviye olmalı)"
    g.inventory.remove("ev_ring", 1)
    q["sp"] = key
    npc.d["home"] = [M.FARM[0] + 1, D.BUILD["house"][2][1] - 1]
    news(g, "%s ile evlendin! Kasaba meydanda kutladı." % p["name"])
    g.sound("victory")
    return "\"Evet!\" %s sana sarılıyor. Bu akşamdan sonra çiftlikte seninle yaşayacak." % p["name"]


def next_scene(g, key):
    q = me(g)
    i = q["sc"].get(key, 0)
    sc = P.PEOPLE[key]["scenes"]
    return i if i < len(sc) and hearts(g, key) >= sc[i][0] else None


def line(g, npc):
    key = npc.d["ev"]
    p, q = P.PEOPLE[key], me(g)
    r = g.rng.random()
    if bday(g, key):
        return "\"Bugün benim doğum günüm! Akşam handa pasta var.\""
    f = fest_today(g)
    if f:
        return "\"Bugün %s! Meydandaki sahneye uğradın mı?\"" % f[1]
    if q["sp"] == key:
        return g.rng.choice(("\"Günaydın! Çayın masada.\"", "\"Tarlaya çıkmadan şapkanı al.\"", "\"Bu evi seninle güzel buluyorum.\"", "\"Akşam yıldızlara bakalım mı?\""))
    if r < .2:
        o, rel = P.LINKS[key]
        return "\"%s ile aramız çok iyidir. Görürsen selam söyle.\"" % P.PEOPLE[o]["name"]
    if r < .4:
        k, v = max(g.ever["mk"].items(), key=lambda t: abs(t[1] - 1))
        return "\"Pazarda bugün %s %s, haberin olsun.\"" % (P.MARKET[k].lower(), "pahalı" if v > 1 else "ucuz")
    if r < .5 and g.ever["stage"] < 5:
        return "\"Senin çiftliğin için '%s' diyorlar artık.\"" % D.STAGES[g.ever["stage"] - 1]
    return "\"%s\"" % g.rng.choice(p["lines"])


def talk(g, npc, topic):
    key = npc.d["ev"]
    p, q = P.PEOPLE[key], me(g)
    opts = []
    npc.d["friend"] = q["fr"].get(key, 0) / 10.0
    if topic == "greet" or topic == "chat":
        first = key not in q["td"]
        text = line(g, npc)
        if first:
            text = "\"Merhaba, ben %s. Demek eski çiftliğe sen taşındın. %s seni bekliyordu!\"" % (p["name"], D.TOWN)
            npc.d["met"] = True
        if q["td"].get(key) != g.day:
            q["td"][key] = g.day
            befriend(g, key, 40 if first else 15)
            xpn = "  [color=a8f0a0](+dostluk)[/color]"
            text += xpn
            check(g)
    elif topic == "gift":
        text = gift(g, npc)
    elif topic == "ev:scene":
        i = next_scene(g, key)
        if i is None:
            return line(g, npc), [("Hoşça kal", "bye")]
        s = p["scenes"][i]
        return s[1], [(a[0], "ev:ans:%d:%d" % (i, j)) for j, a in enumerate(s[2])]
    elif topic.startswith("ev:ans:"):
        i, j = (int(v) for v in topic.split(":")[2:4])
        if next_scene(g, key) != i:
            return line(g, npc), [("Hoşça kal", "bye")]
        a = p["scenes"][i][2][j]
        q["sc"][key] = i + 1
        befriend(g, key, a[1])
        for it, n in p["scenes"][i][3].items():
            give_q(g, it, n)
        text = a[2]
    elif topic == "ev:give":
        text = deliver(g, key)
    elif topic == "ev:self":
        o, rel = P.LINKS[key]
        text = "%s, %s. Yakını: %s (%s). Doğum günü %s." % (PROF_TR(p["prof"]), p["pers"], P.PEOPLE[o]["name"], rel, bday_text(key))
        kn = [ITEMS[i]["name"] for i in q["kn"].get(key, ()) if taste(key, i) >= 45]
        text += "\nSevdiklerinden bildiklerin: %s." % (", ".join(kn) if kn else "henüz yok")
    else:
        text = line(g, npc)
    if npc.state == "sleep" or npc.inside:
        return text, [("Hoşça kal", "bye")]
    if next_scene(g, key) is not None:
        opts.append(("Anlatacakları var", "ev:scene"))
    od = next((o for o in g.ever["ord"] if o["w"] == key and not o.get("done")), None)
    if od:
        opts.append(("Siparişi ver: %d %s" % (od["n"], ITEMS[od["i"]]["name"]), "ev:give"))
    opts += [("Sohbet et", "chat"), ("Onu tanı", "ev:self"), ("Hediye ver (seçili eşya)", "gift")]
    if p.get("shop"):
        opts.append(("Dükkâna bak", "ev:shop:" + p["shop"]))
    opts.append(("Hoşça kal", "bye"))
    return text, opts


def PROF_TR(k):
    from ..npcs import PROFS
    return PROFS[k]["name"]


# ---- günlük ve haftalık program
def npc_target(g, n, lay, old):
    key = n.d.get("ev")
    if key is None or n.state == "ko":
        return old
    p, h = P.PEOPLE[key], g.time * 24.0
    home = tuple(n.d["home"])
    if h >= 22 or h < 6.5:
        return "sleep", home
    f = fest_today(g)
    if f and 9 <= h < 20:
        i = sorted(P.PEOPLE).index(key)
        a = i * math.tau / 12
        return "social", (M.TOWN[0] + int(round(math.cos(a) * 5)), M.TOWN[1] - 3 + int(round(math.sin(a) * 2.6)))
    wet = g.weather_id() in ("rain", "storm", "snow", "blizzard")
    if h < 8:
        return "morning", lay["plaza"]
    if wet and 9 <= h < 21 and key not in P.RAIN and h >= 17:
        return "eat", M.SPOTS["han"]
    wd, place = p["off"]
    if (g.day - 1) % 7 == wd and 9 <= h < 18:
        if place in M.SPOTS and (place not in D.AREAS or place in g.ever["areas"]):
            return "social", M.SPOTS[place]
        return "social", lay["plaza"]
    if 12 <= h < 13:
        return "eat", M.SPOTS["han"]
    if key == "bora":
        pts = (lay["plaza"], (M.TOWN[0] - 18, M.TOWN[1] + 3), (M.TOWN[0] + 1, M.TOWN[1] - 15), (M.TOWN[0] + 15, M.TOWN[1] + 7))
        return "patrol", pts[int(h * 1.5) % 4]
    if 18 <= h < 20.5:
        o = P.LINKS[key][0]
        return ("social", M.SPOTS["han"]) if (g.day + len(o)) % 2 else ("social", lay["plaza"])
    if h >= 20.5:
        return "home", home
    return "work", lay["work"].get(key, lay["plaza"])


# ====================================================================== dükkân, satış, sipariş
def open_now(g, key):
    """Dükkân açık mı: (evet, neden)."""
    h = g.time * 24
    if not P.HOURS[0] <= h < P.HOURS[1]:
        return False, "Kapalı. Dükkânlar %d.00-%d.00 arası açık." % P.HOURS
    p = P.PEOPLE[P.SHOPS[key][1]]
    if (g.day - 1) % 7 == p["off"][0] and key not in ("topluluk", "muze"):
        return False, "%s bugün izinli." % p["name"]
    return True, ""


def shop_day(g):
    from ..farming import CROPS
    st = g.ever
    st["shop"] = {}
    for k, rows in P.STOCK.items():
        out = [[i, c, 99] for i, c in rows]
        if k == "tohum":
            for c, v in sorted(CROPS.items(), key=lambda t: t[1]["name"]):
                if g.season in v["seasons"] and "temperate" in v["climates"] and "seed_" + c in ITEMS and c not in P.CROPS_EV and not v.get("special"):
                    val = max(ITEMS[v["yield"][0]].get("value") or 2, 2)
                    out.append(["seed_" + c, int(val * 1.4) + 2, 99])
        rare = P.RARE.get(k)
        if rare:
            i, c, n = rare[g.rng.randrange(len(rare))]
            if i in ITEMS:
                out.insert(0, [i, c, n])
        st["shop"][k] = out


def buy(g, shop, idx, n=1):
    ok, why = open_now(g, shop)
    if not ok:
        return why
    rows = g.ever["shop"].get(shop) or []
    if not 0 <= idx < len(rows) or n < 1:
        return None
    i, c, left = rows[idx]
    n = min(n, left)
    if n <= 0:
        return "Bugünlük tükendi."
    key = P.SHOPS[shop][1]
    c1 = max(1, int(round(c * (0.9 if hearts(g, key) >= 6 else 1.0))))
    if g.inventory.space_for(i) < n:
        return "Çantada yer yok."
    e = pay(g, c1 * n)
    if e:
        return e
    g.inventory.add(i, n)
    if left < 99:
        rows[idx][2] -= n
    g.sound("coin")
    return "%d %s aldın." % (n, ITEMS[i]["name"])


def put_bin(g, idx, n):
    s = g.inventory.slots[idx] if 0 <= idx < g.inventory.size else None
    if not s or cat_of(s[0]) is None:
        return "Bu satılmaz."
    q = slot_q(s)
    n = min(n, s[1])
    i = s[0]
    g.inventory.remove_from_slot(idx, n)
    b = g.ever["bin"]
    r = next((r for r in b if r[0] == i and r[2] == q and r[3] == who(g)), None)
    if r:
        r[1] += n
    else:
        b.append([i, n, q, who(g)])
    g.sound("place")
    return None


def take_bin(g, idx):
    b = g.ever["bin"]
    if 0 <= idx < len(b) and b[idx][3] == who(g):
        i, n, q, _w = b.pop(idx)
        give_q(g, i, n, q)
    return None


def sell_day(g):
    b, g.ever["bin"] = g.ever["bin"], []
    for a in g.all_actors():
        with g.acting(a):
            rows = [r for r in b if r[3] == who(g)]
            if not rows:
                continue
            tot = 0
            for i, n, q, _w in rows:
                tot += price(g, i, q) * n
                c = cat_of(i)
                g.ever["mk"][c] = max(.6, g.ever["mk"].get(c, 1) - 0.004 * n)       # çok satılan ucuzlar
            earn(g, tot)
            count(g, "sold", tot)
            g.msg("Satış Kutusu'ndan %d Sikke kazandın." % tot, 5)
    left = [r for r in b if r[3] not in {a.name for a in g.all_actors()}]
    g.ever["bin"] += left


WANT = (("veg", ("wheat", "carrot", "potato", "onion", "tomato", "corn", "strawberry", "cabbage", "pumpkin")), ("animal", ("egg", "bowl_milk", "wool")),
        ("wild", ("mushroom", "flower", "berry", "acorn")), ("made", ("ev_jam", "cheese", "bread", "ev_mayo", "ev_pickle")),
        ("fish", ("fish_carp", "fish_perch", "fish_reed_perch")), ("ore", ("coal", "copper_ore", "iron_ore")))


def orders_day(g):
    st = g.ever
    st["ord"] = [o for o in st["ord"] if not o.get("done") and o["d"] >= g.day]
    from ..farming import CROPS
    pool = [k for k in P.PEOPLE if k not in {o["w"] for o in st["ord"]}]
    ok = []
    for c, its in WANT:
        if c == "ore" and "maden" not in st["areas"] or c == "animal" and not st["an"] or c == "made" and st["stage"] < 2:
            continue
        ok += [i for i in its if i in ITEMS and (i not in CROPS or g.season in CROPS[i]["seasons"])]
    for _ in range(2 if len(st["ord"]) < 5 else 0):
        if pool and ok:
            w = pool.pop(g.rng.randrange(len(pool)))
            i = g.rng.choice(ok)
            n = g.rng.randint(2, 6) + st["stage"]
            st["ord"].append({"id": st["oid"], "w": w, "i": i, "n": n, "c": int(max(6, price(g, i)) * n * 1.7) + 15, "d": g.day + g.rng.randint(3, 6)})
            st["oid"] += 1
    if st["week"] is None or (g.day - 1) % 7 == 0:
        k = P.WEEKLY[(g.day // 7 + g.seed) % len(P.WEEKLY)]
        if k[0] == "mob" and "maden" not in st["areas"]:
            k = P.WEEKLY[0]
        st["week"] = {"k": k[0], "t": k[2], "goal": k[1], "c": k[3], "n": 0}


def deliver(g, key):
    o = next((o for o in g.ever["ord"] if o["w"] == key and not o.get("done")), None)
    if o is None:
        return "\"Şu an bir isteğim yok.\""
    if g.inventory.count(o["i"]) < o["n"]:
        return "\"Daha %d %s lazım.\"" % (o["n"] - g.inventory.count(o["i"]), ITEMS[o["i"]]["name"])
    g.inventory.remove(o["i"], o["n"])
    o["done"] = 1
    earn(g, o["c"])
    befriend(g, key, 60)
    count(g, "orders")
    return "\"Tam istediğim gibi! Al bakalım, %d Sikke.\"  [color=a8f0a0](+dostluk)[/color]" % o["c"]


def week_take(g):
    w = g.ever["week"]
    if not w or w["n"] < w["goal"] or w.get("done"):
        return "Henüz bitmedi."
    w["done"] = 1
    earn(g, w["c"])
    give_q(g, "ev_book", 1)
    return "Haftanın görevi tamam: %d Sikke ve bir Tarif Defteri." % w["c"]


# ====================================================================== Topluluk Merkezi ve müze
def bundle_put(g, room, item):
    st = g.ever
    if room in st["open"]:
        return None
    need = P.BUNDLES[room][1].get(item, 0)
    got = st["bun"].setdefault(room, {})
    n = min(need - got.get(item, 0), g.inventory.count(item))
    if n <= 0:
        return "Çantanda %s yok." % ITEMS[item]["name"]
    g.inventory.remove(item, n)
    got[item] = got.get(item, 0) + n
    g.sound("place")
    if all(got.get(i, 0) >= k for i, k in P.BUNDLES[room][1].items()):
        st["open"].append(room)
        news(g, "%s açıldı: %s." % (P.BUNDLES[room][0], P.BUNDLES[room][2]))
        earn(g, 200)
        if room == "bahce":
            st["b"]["green"] = 1
            refresh_buildings(g)
        g.sound("victory")
        check(g)
    return None


def donate(g, item):
    st = g.ever
    if item in st["mus"]:
        return "Müzede bundan var."
    if not g.inventory.remove(item, 1):
        return "Çantanda yok."
    st["mus"].append(item)
    earn(g, 40)
    befriend(g, "aras", 10)
    xp(g, "forage", 6)
    r = P.MUSEUM_GIFTS.get(len(st["mus"]))
    if r is not None:
        for i, n in r.items():
            earn(g, n) if i == COIN else give_q(g, i, n)
        news(g, "Müzede %d parça oldu!%s" % (len(st["mus"]), " Hediyen çantanda." if r else ""))
    check(g)
    return "%s müzeye kondu, 40 Sikke bağış karşılığı aldın." % ITEMS[item]["name"]


# ====================================================================== şenlik
def fest_of(g, day_shift=0):
    """(ay, gün) bugünse şenlik: her ayın son günü."""
    from .. import seasons as S
    from .calendar43 import date_of
    _y, m, d, _q = date_of(g.cal_day() + day_shift, S.SEASON_DAYS)
    return P.FESTS.get(m) if d == S.SEASON_DAYS // 3 else None


def fest_today(g):
    return fest_of(g) if on(g) else None


def fest_open(g):
    return fest_today(g) and 9 <= g.time * 24 < 20


def fstate(g):
    f = fest_today(g)
    if not f:
        return None
    s = g.ever["fest"]
    if not s or s["d"] != g.day:
        s = g.ever["fest"] = {"d": g.day, "id": f[0], "in": {}, "best": {}, "run": None}
    return s


def fits(kind, i):
    if kind == "flower":
        return i in FLOWER
    if kind == "crop":
        return i in FRUIT or i in VEG
    if kind == "dish":
        return bool(ITEMS[i].get("dish"))
    return cat_of(i) is not None


def compete(g, idx=None):
    """Yarışmaya katıl; sonuç hemen açıklanır."""
    f, s = fest_today(g), fstate(g)
    if not f or not fest_open(g):
        return "Şenlik 9.00-20.00 arası."
    if who(g) in s["in"]:
        return "Bu yarışmaya katıldın."
    kind, q = f[2], me(g)
    if kind == "animal":
        a = max(g.ever["an"], key=lambda a: a["b"] / 10 + a["h"] + a["c"] / 2, default=None)
        if a is None:
            return "Yarışacak bir hayvanın yok."
        nm, sc = a["n"], a["b"] / 10.0 + a["h"] + a["c"] / 2.0
        k = 105
    elif kind == "fish":
        if q["big"][0] != g.day:
            return "Bugün henüz balık tutmadın."
        nm, sc, k = "%.0f cm %s" % (q["big"][1], q["big"][2]), q["big"][1], 58
    elif kind == "harvest":
        nm, sc, k = "Bu ay %d ürün" % q["cnt"].get("mh", 0), q["cnt"].get("mh", 0), 26 + g.ever["stage"] * 14
    elif kind == "gift":
        n = sum(1 for v in q["gd"].values() if v == g.day)
        nm, sc, k = "Bugün %d hediye" % n, n * 20, 62
    else:
        sl = g.inventory.slots[idx] if idx is not None and 0 <= idx < g.inventory.size else None
        if not sl or not fits(kind, sl[0]):
            return "Bu yarışmaya uygun değil."
        i, ql = sl[0], slot_q(sl)
        v = float(VALUE.get(i) or ITEMS[i].get("value") or 2)
        g.inventory.remove_from_slot(idx, 1)
        nm, sc = ITEMS[i]["name"], 22 * (1 + ql) + 9 * math.sqrt(v)
        k = {"flower": 52, "crop": 66, "dish": 70}.get(kind, 74)
    rv = [(P.PEOPLE[r]["name"], int(k * g.rng.uniform(.62, 1.22))) for r in P.RIVALS[f[0]]]
    rows = sorted(rv + [("Sen", int(sc))], key=lambda t: -t[1])
    pl = [r[0] for r in rows].index("Sen") + 1
    m = (0, 4, 2, 1, 1)[pl]
    s["in"][who(g)] = {"n": nm, "rows": [list(r) for r in rows], "pl": pl}
    give_q(g, "ev_medal", m)
    earn(g, (0, 250, 120, 60, 20)[pl])
    count(g, "contest")
    if pl == 1:
        g.sound("victory")
        news(g, "%s birincisi: %s!" % (f[1], who(g) if who(g) != "Host" else "sen"))
    return "%s ile %d. oldun, %d madalya aldın." % (nm, pl, m)


GAME_T, GAME_N = 45.0, 12


def game_start(g):
    f, s = fest_today(g), fstate(g)
    if not f or not fest_open(g):
        return "Şenlik 9.00-20.00 arası."
    if s["run"]:
        return "Şu an bir oyun sürüyor."
    if s["best"].get(who(g), [0, 0])[1] >= 3:
        return "Bugünlük 3 hakkın bitti."
    w, ids = g.surface, []
    for _ in range(300):
        if len(ids) >= GAME_N:
            break
        x, y = M.TOWN[0] + g.rng.randint(-11, 12), M.TOWN[1] + g.rng.randint(-8, 7)
        if w.obj_at(x, y) is None and not w.tile_blocked(x, y):
            o = w.place("ev_token", x, y)
            o["data"]["f"] = f[0]
            ids.append(o["id"])
    s["run"] = {"w": who(g), "t": GAME_T, "ids": ids, "n": 0}
    g.msg("%s başladı! %d saniyen var, üstlerinden geç." % (f[3], GAME_T), 4)
    return "close!"


def game_tick(g, dt):
    s = g.ever.get("fest")
    r = s and s.get("run")
    if not r:
        return
    r["t"] -= dt
    w = g.surface
    a = next((a for a in g.all_actors() if a.name == r["w"]), None)
    if a is not None:
        p = g.actor_player(a)
        for i in list(r["ids"]):
            o = w.objects.get(i)
            if o is None:
                r["ids"].remove(i)
            elif abs((o["tx"] + .5) * TILE - p.x) < 24 and abs((o["ty"] + .5) * TILE - p.y) < 24:
                w.remove_object(o)
                r["ids"].remove(i)
                r["n"] += 1
                with g.acting(a):
                    g.floater(p.x, p.y + 24, "%d / %d" % (r["n"], GAME_N))
                    g.sound("pickup")
    if r["t"] <= 0 or not r["ids"] or a is None:
        for i in r["ids"]:
            o = w.objects.get(i)
            if o is not None:
                w.remove_object(o)
        s["run"] = None
        b = s["best"].setdefault(r["w"], [0, 0])
        b[1] += 1
        m = 3 if r["n"] >= GAME_N else 2 if r["n"] >= 9 else 1 if r["n"] >= 5 else 0
        b[0] = max(b[0], r["n"])
        if a is not None:
            with g.acting(a):
                if m:
                    give_q(g, "ev_medal", m)
                g.msg("Oyun bitti: %d / %d. %s" % (r["n"], GAME_N, "%d madalya aldın." % m if m else "Bir daha dene!"), 4)


def fest_buy(g, item, c):
    f = fest_today(g)
    if not f or (item, c) not in (P.FEST_SHOP[f[0]],) + P.FEST_EXTRA:
        return None
    if g.inventory.count("ev_medal") < c:
        return "%d Şenlik Madalyası gerekiyor." % c
    g.inventory.remove("ev_medal", c)
    give_q(g, item, 1)
    return None


# ====================================================================== mutfak
def cook(g, d):
    r = P.DISHES.get(d)
    if r is None or d not in me(g)["rec"]:
        return None
    if g.ever["b"].get("house", 1) < 2:
        return "Mutfak için Çiftlik Evi 2. seviye olmalı."
    e = pay(g, 0, r[3])
    if e:
        return e
    give_q(g, d, 1, 1 if g.rng.random() < .15 else 0)
    if "bowl_milk" in r[3]:
        g.give({"wooden_bowl": 1})
    g.stat_add("dishes", 1)
    xp(g, "craft", 5)
    return None


def read_book(g):
    q = me(g)
    left = [d for d, r in P.DISHES.items() if r[6] == "book" and d not in q["rec"]] or [d for d in P.DISHES if d not in q["rec"]]
    if not left:
        g.msg("Bütün çiftlik yemeklerini biliyorsun.", 2.5)
        return False
    d = g.rng.choice(left)
    q["rec"].append(d)
    g.msg("Yeni tarif öğrendin: %s. Evindeki mutfakta pişir." % P.DISHES[d][0], 4)
    return True


# ====================================================================== balık havuzu
def pond_set(g, fid):
    if not g.ever["b"].get("pond"):
        return "Önce Balık Havuzu kurmalısın."
    if not g.inventory.remove(fid, 1):
        return "Çantanda yok."
    g.ever["pond"], g.ever["pondn"] = fid, 0
    return "Havuza %s bıraktın." % ITEMS[fid]["name"]


def pond_take(g):
    n = g.ever["pondn"]
    if n and g.ever["pond"]:
        g.ever["pondn"] = 0
        give_q(g, g.ever["pond"], n)
        xp(g, "fish", 3 * n)
    return None if n else "Havuz henüz çoğalmadı."


# ====================================================================== günler
def tiles_of(kind):
    r = {"ev_sprinkler1": ((1, 0), (-1, 0), (0, 1), (0, -1))}.get(kind)
    k = {"ev_sprinkler2": 1, "ev_sprinkler3": 2}.get(kind, 0)
    return r or [(i, j) for i in range(-k, k + 1) for j in range(-k, k + 1) if i or j]


def water_day(g):
    w = g.surface
    until = g.play_time + 1440 * 0.98
    cells = set()
    for o in w.objects.values():
        if o["kind"] in D.SPRINK:
            cells.update((o["tx"] + i, o["ty"] + j) for i, j in tiles_of(o["kind"]))
    well = g.ever["b"].get("well", 0)
    for o in list(w.objects.values()):
        if o["kind"] == "farmland" and ((o["tx"], o["ty"]) in cells or well >= 3 and on_farm(o["tx"], o["ty"]) or
                                        well == 2 and on_farm(o["tx"], o["ty"]) and (o["tx"] + o["ty"]) % 2 == 0):
            o["data"]["w"] = max(o["data"].get("w", -1), until)
            w.__dict__.setdefault("dirty_objs", set()).add(o["id"])


def weeds_day(g):
    """Boş bırakılan tarlaları ot basar; bakımsız tarla yavaş yavaş geri döner."""
    w = g.surface
    for o in [o for o in w.objects.values() if o["kind"] == "farmland" and not o["data"].get("crop")]:
        if w.obj_at(o["tx"], o["ty"]) is None and g.rng.random() < 0.06:
            w.place("tall_grass", o["tx"], o["ty"])


def spouse_day(g):
    for a in g.all_actors():
        with g.acting(a):
            q = me(g)
            if not q["sp"]:
                continue
            befriend(g, q["sp"], 10)
            nm = P.PEOPLE[q["sp"]]["name"]
            r = g.rng.randrange(4)
            if r == 0:
                n = 0
                for o in g.surface.objects.values():
                    if o["kind"] == "farmland" and o["data"].get("crop") and n < 20:
                        o["data"]["w"] = max(o["data"].get("w", -1), g.play_time + 1200)
                        n += 1
                g.msg("%s sabah %d ekini suladı." % (nm, n), 4)
            elif r == 1:
                for b in ("coop", "barn"):
                    for x in live_in(g, b):
                        x["f"] = 1
                g.msg("%s hayvanları besledi." % nm, 4)
            elif r == 2:
                give_q(g, g.rng.choice(("tomato_soup", "honey_bread", "mint_tea")), 1)
                g.msg("%s sana kahvaltı bırakmış." % nm, 4)


def new_day(g):
    st = g.ever
    st["day"] = g.day
    sell_day(g)
    live_day(g)
    water_day(g)
    weeds_day(g)
    for k in st["mk"]:
        v = st["mk"][k]
        st["mk"][k] = round(max(.7, min(1.4, v + (1 - v) * .25 + g.rng.uniform(-.12, .12))), 2)
    shop_day(g)
    orders_day(g)
    pl = st["b"].get("pond", 0)
    if pl and st["pond"]:
        st["pondn"] = min(8, st["pondn"] + (1 if pl > 1 or g.day % 2 == 0 else 0))
    _y, _m, d, _q = g.date()
    if d == 1:
        for q in st["p"].values():
            q.get("cnt", {}).pop("mh", None)
    spouse_day(g)
    f = fest_today(g)
    if f:
        news(g, "Bugün %s! Kasaba meydanındaki sahnede, 9.00-20.00." % f[1])
    elif fest_of(g, 1):
        news(g, "Yarın %s var." % fest_of(g, 1)[1])
    for k in P.PEOPLE:
        if bday(g, k):
            news(g, "Bugün doğum günü olan: %s." % P.PEOPLE[k]["name"])
    check(g)


def tick(g, dt):
    st = g.ever
    t = g.__dict__.get("_ev_t", 0.0) - dt
    game_tick(g, dt)
    if t > 0:
        g._ev_t = t
        return
    g._ev_t = 0.5
    for a in g.all_actors():
        with g.acting(a):
            kit(g)
    if st["day"] != g.day:
        new_day(g)
    sync_live(g)
    if not g.depth and not g.is_night():                    # yırtıcılar gündüz ortada dolaşmaz
        for a in g.animals.animals:
            if a.ev is None and not a.pet and a.spec["ai"] in ("predator", "hunter"):
                a.alive = False
    if g.depth > st["deep"]:
        st["deep"] = g.depth
        check(g)
    if g.depth == 5 and st["queen"] <= g.day:
        am = g.animals
        if not any(a.kind == "ev_queen" for a in am.animals) and math.hypot(g.player.x / TILE - M.QUEEN[0], g.player.y / TILE - M.QUEEN[1]) < 22:
            from ..entities import Animal
            a = Animal("ev_queen", (M.QUEEN[0] + .5) * TILE, (M.QUEEN[1] + .5) * TILE, g.rng)
            a.keep = True
            am.animals.append(a)
            g.msg("Zemin titriyor. Ana Damla uyandı!", 4)
