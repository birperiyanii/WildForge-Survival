"""1.0.0.4.2 Sefer Modu (kullanıcının "SEFER MODU" dokümanı): hazırlan, yola çık, risk al, keşfet, kazandıklarınla dön.

* Oyuncu Sefer Merkezi'nde başlar. Görev Panosu'ndan bir sefer seçer, yanına alacaklarını ayırır, yola çıkar; her sefer
  uzakta, yalnız o sefer için üretilen bir bölgede geçer (sefer_map.py). Bitince bölge kayıttan silinir.
* Durum Game.sefer sözlüğüdür (yalnız bu modda; öteki modlarda None). Oyun sistemleri ortaktır: canlılar, boss, eşya,
  üretim, hava, kayıt ve çok oyunculu aynen kullanılır; burada yalnız görev, bölge ve ilerleme yönetilir.
* Ödül, etkin sefer kapatıldıktan sonra bir kez verilir; aynı sefer ikinci kez ödül veremez.
* En fazla 2 oyuncu. Her şey Host'ta yürür; misafir sefer_do isteklerini gönderir, durumu sefer_view ile alır."""

import math
import random

from ..config import TILE
from ..inventory import Inventory
from ..items import ITEMS, tool_base
from ..world import derive_seed
from . import sefer_data as D
from . import sefer_map as M
from . import sites as S

DEPO = 60
MODE = "sefer"
MAX_PLAYERS = 2
CAMP_BOX = 24          # 1.0.0.4.3: bütün sandıklar 4x6
DIG_HP = 6                          # kazı yeri: elle 6, kürekle 3, fırçayla 2 vuruş
FLAG_HP = 100.0
WAVE_REST = 9.0
DIRS = ("doğu", "kuzeydoğu", "kuzey", "kuzeybatı", "batı", "güneybatı", "güney", "güneydoğu")
LETTERS = ("D", "KD", "K", "KB", "B", "GB", "G", "GD")             # pusuladaki harfler
HUD = {"mark": "Haritaya işle", "surv": "Ekibi iyileştir", "book": "Kaydı al", "trace": "İz bul", "dig": "Kazı yap",
       "relic": "Eseri al", "hold": "Sancağa git", "back": "Direğe dön"}


def on(g):
    return getattr(g, "sefer", None) is not None


def new_state():
    return {"v": 1, "xp": 0, "rec": 0, "n": 0, "open": list(D.START_OPEN), "board": [], "day": 0, "act": None, "log": [],
            "arts": {}, "bio": [], "alfa": {}, "boss": {}, "saved": 0, "ach": [], "types": {}, "best": {}, "done": 0,
            "fail": 0, "gifts": [], "depo": [None] * DEPO, "last": None, "hint": 0, "kit": []}


def rank(s):
    r = 1
    while r < D.RANK_MAX and s["xp"] >= D.rank_xp(r + 1):
        r += 1
    return r


def biome_name(b):
    from ..biomes import BIOMES
    return BIOMES[b]["name"]


# ====================================================================== pano
def make_board(g):
    """Panodaki 5 sefer: sıradaki numara ve günden, yeniden açılınca aynısı çıkar."""
    s = g.sefer
    rng = random.Random(derive_seed(g.seed, "pano-%d-%d" % (s["n"], s["day"])))
    r = rank(s)
    known = [b for b in D.REGIONS if b in s["open"]]
    unknown = [b for b in D.REGIONS if b not in s["open"] and D.REGIONS[b][1] <= D.max_danger(r)]
    out, used = [], set()
    types = [t for t in D.TYPE_ORDER if D.TYPES[t][3] <= r]
    rng.shuffle(types)
    if s.get("bosshint") and r >= D.TYPES["boss"][3] and "boss" in types:
        types.remove("boss")
        types.insert(0, "boss")
    types = (["kesif"] if unknown else []) + [t for t in types if t != "kesif" or not unknown]
    for t in types * 2:
        if len(out) >= 5:
            break
        pool = unknown if t == "kesif" and unknown and "kesif" not in used else known
        pool = [b for b in pool if fits(b, t)]
        if not pool:
            continue
        fresh = [b for b in pool if b not in [o["b"] for o in out]] or pool
        b = fresh[rng.randrange(len(fresh))]
        ds = [d for d in D.DIFF_ORDER if D.DIFFS[d][1] <= r]
        d = ds[min(len(ds) - 1, int(rng.random() ** 0.7 * len(ds)))]
        used.add(t)
        out.append(make_offer(g, "%d-%d-%d" % (s["n"], s["day"], len(out)), t, b, d, rng))
    s["board"] = out
    return out


def fits(b, t):
    row = D.REGIONS[b]
    if t in ("av", "savun"):
        return row[2] is not None
    if t == "boss":
        return any(b in v for v in D.BOSS_IN.values())
    return True


def pick_tier(g):
    """Oyuncuların ve Depo'nun en iyi kazması (1 taş, 2 bronz, 3 çelik)."""
    best = 1
    names = {"copper_pickaxe": 2, "iron_pickaxe": 3, "gold_pickaxe": 4, "diamond_pickaxe": 5}
    invs = [g.actor_state(a, "inventory").slots for a in g.all_actors()] + [g.sefer["depo"]]
    kits = [getattr(g.actor_state(a, "kit"), "slots", []) for a in g.all_actors()] if hasattr(g, "kit") else []
    for sl in invs + kits:
        for v in sl or ():
            if v:
                best = max(best, names.get(v[0], 1))
    return best


def make_offer(g, oid, t, b, diff, rng):
    """Seferin bütün içeriği (yerler, adımlar, yan görevler) daha panodayken bellidir."""
    from ..ores import ORES, ORE_TIER
    from ..v1037.fixes import GEM_RAW
    lay, dang, weak, strong, hunt, ore = D.REGIONS[b]
    lv = D.DIFF_ORDER.index(diff)
    sites, steps = [], []
    limit = 0

    def st(k, txt, n=1, **kw):
        steps.append(dict({"k": k, "n": n, "p": 0, "t": txt}, **kw))
    if t == "kesif":
        n = 3 + (lv >= 2)
        rows = rng.sample(range(8), n)
        for i, q in enumerate(rows):
            sites.append(["m%d" % i, "mark", {"i": q}])
        st("mark", "Doğal oluşumları haritaya işle", n, s=["m%d" % i for i in range(n)])
    elif t == "kaynak" and b in D.PLANTS and rng.random() < 0.45:
        kind, it = D.PLANTS[b]                                  # özel bitki toplama
        for i in range(3):
            sites.append(["v%d" % i, "vein", {"o": kind, "pl": 1, "k": (5, 5, 5, 6)[lv], "nm": ITEMS[it]["name"]}])
        st("item", "%s topla" % ITEMS[it]["name"], (10, 12, 14, 16)[lv], s=["v0", "v1", "v2"], i=it)
        limit = 1200 if lv == 3 else 0
    elif t == "kaynak":
        tier = ORE_TIER.get(ore, 1)
        if tier > pick_tier(g):
            ore = rng.choice(("copper_ore", "coal") if pick_tier(g) < 2 else ("iron_ore", "silver_ore"))
        n = (10, 12, 14, 16)[lv] if ORES[ore]["drop"][1] > 1 else (4, 5, 7, 9)[lv]
        for i in range(3):
            sites.append(["v%d" % i, "vein", {"o": ore, "k": (5, 5, 5, 6)[lv] if ORES[ore]["drop"][1] > 1 else (3, 3, 4, 4)[lv],
                                              "nm": ORES[ore]["name"]}])
        it = GEM_RAW.get(ore, ore)                              # değerli taş ham olarak düşer
        st("item", "%s topla" % ITEMS[it]["name"], n, s=["v0", "v1", "v2"], i=it)
        limit = 1200 if lv == 3 else 0
    elif t == "arkeo":
        sites.append(["r0", "ruin", {}])
        st("dig", "Kazı yerlerini kaz", 3, s=["r0"])
        st("relic", "Mührü kır, antik eseri al", 1, s=["r0"])
    elif t == "kurtar":
        n = 1 + (lv >= 1) + (lv >= 3)
        sites.append(["c0", "camp", {"k": n, "rec": 1}])
        st("surv", "Kayıp ekibi iyileştir", n, s=["c0"])
        st("book", "Araştırma kaydını al", 1, s=["c0"])
        limit = (0, 1200, 960, 780)[lv]
    elif t == "av":
        kind, n = hunt
        n = max(1, int(round(n * (0.8, 1.0, 1.3, 1.6)[lv])))
        sites += [["t0", "track", {"t": 0}], ["d0", "den", {"nm": "Av Yeri"}]]
        from ..entities import SPECS
        st("trace", "Taze izleri incele", 1, s=["t0"])
        st("hunt", "%s avla" % SPECS[kind]["name"], n, s=["d0"], i=kind)
    elif t == "savun":
        sites.append(["f0", "fort", {}])
        st("hold", "Sancağı dalgalara karşı koru", 2 + lv, s=["f0"])
    else:
        from ..bosses import BOSSES
        bids = [q for q in sorted(D.BOSS_IN) if b in D.BOSS_IN[q]]
        bid = bids[rng.randrange(len(bids))]
        for i in range(3):
            sites.append(["t%d" % i, "track", {"t": i}])
        sites.append(["l0", "lair", {"boss": bid}])
        st("trace", "%s izlerini bul" % BOSSES[bid]["name"], 3, s=["t0", "t1", "t2"])
        st("boss", "%s'i yen" % BOSSES[bid]["name"] if bid != "spider_queen" else "Kraliçe Örümcek'i yen", 1, s=["l0"], i=bid)
    st("back", "Dönüş Direği'nden merkeze dön")
    # yan görevler
    pool = ["maden", "sandik", "kayip"] + (["iz"] if strong else [])
    sides = []
    for k in rng.sample(pool, 2 if lv else rng.choice((1, 2))):
        d = {"k": k, "p": 0, "s": "x_" + k}
        if k == "maden":
            gem = rng.choice(("amethyst", "silver_ore", "gold_ore") if pick_tier(g) >= 2 else ("copper_ore", "coal"))
            if pick_tier(g) >= 3:
                gem = rng.choice(("diamond", "emerald", "ruby", "sapphire"))
            d["i"] = GEM_RAW.get(gem, gem)
            sites.append([d["s"], "vein", {"o": gem, "k": 2, "nm": ORES[gem]["name"]}])
        elif k == "sandik":
            sites.append([d["s"], "cache", {}])
        elif k == "kayip":
            sites.append([d["s"], "lost", {}])
            d["nm"] = rng.choice(D.LOST_NAMES)
        else:
            d["i"] = strong
            sites.append([d["s"], "den", {"nm": "Alfa İni"}])
        sides.append(d)
    return {"id": oid, "type": t, "b": b, "d": lay, "diff": diff, "seed": int(rng.random() * 2 ** 31), "sites": sites,
            "steps": steps, "sides": sides, "limit": limit, "new": b not in g.sefer["open"], "danger": dang}


def reward_of(o, sides=0, clean=True):
    """Panoda gösterilen ve bitince verilen ödül (kişi başına)."""
    m = D.DIFFS[o["diff"]][3] * (1.0 + 0.15 * sides)
    lv = D.DIFF_ORDER.index(o["diff"])
    dang = o["danger"]
    out = {"silver_ingot": int(round((1 + dang * 0.6) * m)), "coin": int(round(15 * (1 + dang * 0.5) * m))}
    gold = int(round(dang * 0.5 * m)) if lv or dang >= 3 else 0
    dia = int(round((dang - 2) * 0.35 * m)) if lv >= 1 and dang >= 3 else 0
    if o["type"] == "boss":
        gold += 2
        dia += 1
    if gold > 0:
        out["gold_ingot"] = gold
    if dia > 0:
        out["diamond"] = dia
    e = S.essence_of(o["b"])
    if e in ITEMS:
        out[e] = 1 + lv
    return out


def xp_of(o, sides=()):
    return int(round((D.TYPES[o["type"]][4] + 8 * (o["danger"] - 1)) * (1 + 0.35 * D.DIFF_ORDER.index(o["diff"])))) + \
        sum(D.SIDES[k][1] for k in sides)


def records_of(o, sides_all=False):
    return (2 if o["type"] == "kesif" else 1) + (D.DIFF_ORDER.index(o["diff"]) >= 2) + (1 if sides_all else 0)


# ====================================================================== yerler
def region(g):
    return M.region(g.world)


def act(g):
    return g.sefer["act"] if on(g) else None


def in_region(g):
    a = act(g)
    if not a:
        return False
    m = region(g)
    return m is not None and m.dist(g.player.x / TILE, g.player.y / TILE) <= m.r + 6


def in_hub(g):
    return not getattr(g, "depth", 0) and math.hypot(g.player.x / TILE, g.player.y / TILE) <= M.HUB_R + 3


def site_pos(m, sid):
    p = m.sites.get(sid)
    return p["c"] if p else None


def move_to(g, d, tx, ty):
    """O anki oyuncuyu katman ve karoya taşır."""
    if g.ride:
        g.stop_ride()
    if getattr(g, "veh", None) is not None:
        g.leave_vehicle(quiet=True)
    g.boat = None
    g.sitting = None
    g.fishing = None
    g._enter_layer(d, (tx + 0.5) * TILE, (ty + 0.5) * TILE)
    g.player.invuln = max(g.player.invuln, 2.5)


def spot_near(g, m, x, y, r0, r1, rng=None):
    """Patikaların üstünde, oyuncudan r0..r1 karo uzakta, boş ve yürünebilir bir karo."""
    rng = rng or g.rng
    w = g.world
    tx, ty = int(x // TILE), int(y // TILE)
    q = [c for c in m.path if r0 <= math.hypot(c[0] - tx, c[1] - ty) <= r1 and m.dist(*c) < m.r - 4]
    q.sort()
    for _ in range(40):
        if not q:
            return None
        c = q[rng.randrange(len(q))]
        if (c[0] >> 4, c[1] >> 4) in w.chunks and not w.tile_blocked(*c) and w.can_place("chest", *c) and \
                S.at(w, c[0], c[1]) is None and not w.tile_blocked(c[0], c[1] - 1):
            return c
    return None


def spawn_foe(g, kind, tx, ty, tag=None, mult=1.0, alfa=False):
    from ..entities import Animal
    x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
    a = Animal(kind, x, y, g.rng)
    a.hp = a.spec["hp"] * g.rules.get("enemy_hp", 1.0) * mult * (3.0 if alfa else 1.0)
    a.layer = getattr(g, "depth", 0)
    a.keep = True
    a.home = (x, y)
    if tag:
        a.sf = tag
    if alfa:
        a.size_k = 1.45
        a.alfa = True
    g.animals.animals.append(a)
    return a


def tagged(g, tag):
    return [a for a in g.animals.animals if a.alive and getattr(a, "sf", None) == tag]


def around(g, x, y, r0, r1, n):
    """(x, y) karosu çevresinde boş n karo."""
    out = []
    for _ in range(n * 30):
        if len(out) >= n:
            break
        a, d = g.rng.random() * math.tau, g.rng.uniform(r0, r1)
        tx, ty = int(round(x + math.cos(a) * d)), int(round(y + math.sin(a) * d))
        if not g.world.collides((tx + 0.5) * TILE, (ty + 0.5) * TILE, 13) and (tx, ty) not in out:
            out.append((tx, ty))
    return out


def walkable(g, r):
    """Oyuncunun yürüyerek varabildiği r karo içindeki karolar, yakından uzağa (kendi karosu ve bitişiği hariç)."""
    s = (int(g.player.x // TILE), int(g.player.y // TILE))
    out, q, w = [], [s], g.world
    seen = {s}
    while q:
        c = q.pop(0)
        if abs(c[0] - s[0]) + abs(c[1] - s[1]) > 1:
            out.append(c)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            n = (c[0] + dx, c[1] + dy)
            if n not in seen and max(abs(n[0] - s[0]), abs(n[1] - s[1])) <= r and not w.tile_blocked(*n):
                seen.add(n)
                q.append(n)
    return out


# ====================================================================== yola çıkma
def carried(g):
    return sum(1 for v in g.inventory.slots if v)


def counts(inv):
    out = {}
    for v in inv.slots:
        if v:
            out[v[0]] = out.get(v[0], 0) + v[1]
    return out


def apply_rules(g):
    """Zorluk, sefer boyunca düşman ve çevre kurallarını değiştirir; ayarların kendi çarpanı korunur."""
    from ..modes import rules_for
    base = rules_for(g.mode, g.options)
    a = act(g)
    k = D.DIFFS[a["diff"]][2] if a else 1.0
    g.rules["enemy_hp"] = base["enemy_hp"] * k
    g.rules["enemy_dmg"] = base["enemy_dmg"] * k
    g.rules["boss_mult"] = base["boss_mult"] * k
    hard = bool(a) and a["diff"] == "uzman"
    g.rules["hazard_mult"] = base["hazard_mult"] * (1.5 if hard else 1.0)
    g.rules["temp_mult"] = base["temp_mult"] * (1.3 if hard else 1.0)


def start(g, oid):
    s = g.sefer
    if s["act"]:
        return "Zaten süren bir sefer var."
    o = next((q for q in s["board"] if q["id"] == oid), None)
    if o is None:
        return "Bu sefer artık panoda değil."
    cap = D.cap_slots(rank(s))
    for a in g.all_actors():
        with g.acting(a):
            who = "" if a is g.host_actor and len(g.all_actors()) == 1 else "%s: " % player_name(g, a)
            if g.dead:
                return "%sönce yeniden doğmalı." % who
            if not in_hub(g):
                return "%sSefer Merkezi'nde değil." % who
            n = carried(g)
            if n > cap:
                return "%sçanta fazla dolu: %d / %d yuva. Fazlasını Depo'ya bırak." % (who, n, cap)
    s["n"] += 1
    M.forget(g.surface)
    M.set_record(g.surface, M.record(s["n"], o["seed"], o["b"], o["d"], o["sites"]))
    lw = g.get_layer(o["d"]) if o["d"] else g.surface
    if o["d"]:
        M.forget(lw)
    m = M.region(lw)
    act_ = dict(o, n=s["n"], t=0.0, ev=[], ev_t=70.0 + g.rng.random() * 40.0, bag={}, camp=None, seen=[], waves=0,
                flag=FLAG_HP, wave_t=0.0, state="run", died=0, xp=0, base=list(m.spawn))
    act_["steps"] = [dict(q) for q in o["steps"]]
    act_["sides"] = [dict(q) for q in o["sides"]]
    s["act"] = act_
    s["last"] = None
    apply_rules(g)
    for i, a in enumerate(g.all_actors()):
        with g.acting(a):
            act_["bag"][pkey(g, a)] = counts(g.inventory)
            move_to(g, o["d"], m.spawn[0] + i, m.spawn[1])
            g.msg("%s Seferi başladı: %s" % (D.TYPES[o["type"]][0], biome_name(o["b"])), 4.0)
            g.sound("discover")
    base = next(p for p in m.plans if p["sf"] == "base")
    mark(g, "Keşif Kampı", base["c"], o["d"])
    if not o["new"]:
        for sid in {q for st in o["steps"] for q in st.get("s", ())} | {q["s"] for q in o["sides"]}:
            if site_kind(o, sid) not in ("cache", "den"):
                mark(g, m.sites[sid]["name"], m.sites[sid]["c"], o["d"])
    if o["b"] not in s["bio"]:
        s["bio"].append(o["b"])
    g.journal_event("Sefer: %s, %s" % (D.TYPES[o["type"]][0], biome_name(o["b"])))
    g.want_save = True
    return ""


def site_kind(o, sid):
    return next((q[1] for q in o["sites"] if q[0] == sid), None)


def mark(g, label, c, d):
    if g.add_marker(label, "sefer", c[0], c[1], d):
        g.map_markers[-1]["sf"] = 1


def pkey(g, a):
    return "" if a is g.host_actor else a.name


def player_name(g, a):
    if a is g.host_actor:
        return getattr(getattr(g, "session", None), "name", None) or "Sen"
    return a.name


def seat_guest(g, a):
    """Bağlanan misafir: kaydı süren seferin bölgesindeyse orada kalır, değilse merkeze gelir."""
    with g.acting(a):
        x = act(g)
        if x and in_region(g) and pkey(g, a) in x["bag"]:
            return
        move_to(g, 0, 1, -3)


def join(g):
    """Sefer sürerken merkezde kalan (ya da sonradan bağlanan) oyuncu ekibe katılır."""
    a = act(g)
    if not a:
        return "Süren bir sefer yok."
    if in_region(g):
        return ""
    if carried(g) > D.cap_slots(rank(g.sefer)):
        return "Çanta fazla dolu: en çok %d yuva." % D.cap_slots(rank(g.sefer))
    a["bag"][pkey(g, g._cur_actor)] = counts(g.inventory)
    move_to(g, a["d"], *a["base"])
    return ""


# ====================================================================== ilerleme
def step_now(a):
    return next((q for q in a["steps"] if q["p"] < q["n"]), None)


def advance(g, k, n=1, i=None):
    """k türündeki adımın ilerlemesi (bir sonraki adım açılınca haber verilir)."""
    a = act(g)
    if not a:
        return None
    q = next((q for q in a["steps"] if q["k"] == k and q["p"] < q["n"]), None)
    if q is None or (i is not None and q.get("i") != i):
        return None
    q["p"] = min(q["n"], q["p"] + n)
    if q["p"] >= q["n"]:
        nx = step_now(a)
        tell(g, "Tamam: %s." % q["t"] + (" Sıradaki: %s." % nx["t"] if nx else ""), 4.0, "achievement")
        g.want_save = True
    return q


def tell(g, text, t=3.0, snd=None):
    """Bütün oyunculara."""
    for a in g.all_actors():
        with g.acting(a):
            g.msg(text, t)
            if snd:
                g.sound(snd)


def side_done(g, sd):
    if sd["p"]:
        return
    sd["p"] = 1
    tell(g, "Yan görev tamam: %s." % side_text(sd), 3.5, "achievement")
    g.want_save = True


def side_text(sd):
    from ..entities import SPECS
    if sd["k"] == "maden":
        return "%s bul" % ITEMS[sd["i"]]["name"]
    if sd["k"] == "iz":
        return "Alfa avla: %s" % SPECS[sd["i"]]["name"]
    if sd["k"] == "kayip":
        return "Kayıp gezgini bul: %s" % sd["nm"]
    return D.SIDES[sd["k"]][0]


def held(g, item):
    """Bütün oyuncuların çantası, kamp sandığı ve yerdekiler."""
    n = 0
    for a in g.all_actors():
        n += g.actor_state(a, "inventory").count(item)
    m = region(g)
    if m is not None:
        n += sum(q["n"] for q in g.world.drops if q["item"] == item)
        n += sum(v[1] for o in g.world.objects.values() if o["kind"] == "s42_sfkasa" for v in o["data"].get("items") or ()
                 if v and v[0] == item)
    return n


def second(g):
    """Host'ta saniyede bir."""
    s = g.sefer
    if g.day != s["day"] and not s["act"]:
        s["day"] = g.day
        make_board(g)
    if not s["board"] and not s["act"]:
        make_board(g)
    keep_bounds(g)
    a = s["act"]
    if not a:
        return
    a["t"] += 1.0
    here = [q for q in g.all_actors() if actor_in(g, q)]
    if not here:
        return
    with g.acting(here[0]):
        _region_second(g, a, here)


def actor_in(g, a):
    with g.acting(a):
        return in_region(g)


def keep_bounds(g):
    """Sınırın dışına düşen (ya da kaydı eski bölgede kalan) oyuncuyu merkeze / bölgeye geri alır."""
    for a in g.all_actors():
        with g.acting(a):
            if in_hub(g) or in_region(g) or g.dead:
                continue
            move_to(g, 0, 0, -3)
            g.msg("Sefer Merkezi'ne döndün.", 2.5)


def _region_second(g, a, here):
    m = region(g)
    lv = D.DIFF_ORDER.index(a["diff"])
    row = D.REGIONS[a["b"]]
    pts = []
    for q in here:
        p = g.actor_player(q)
        pts.append((p.x / TILE, p.y / TILE))

    def near(sid, r):
        c = site_pos(m, sid)
        return c is not None and min(math.hypot(c[0] - x, c[1] - y) for x, y in pts) <= r
    # süre
    if a["limit"] and step_now(a)["k"] != "back":
        left = a["limit"] - a["t"]
        if left in (300.0, 60.0):
            tell(g, "Kalan süre: %d dakika." % (left // 60), 3.0, "warn")
        if left <= 0:
            finish(g, False, "Süre doldu")
            return
    # yerler bulundukça haritaya işlenir
    for sid, p in m.sites.items():
        if sid not in a["seen"] and near(sid, 13):
            a["seen"].append(sid)
            mark(g, p["name"], p["c"], a["d"])
            _guards(g, a, m, sid, lv, row)
    # toplanacaklar: elde olan sayılır
    for q in a["steps"]:
        if q["k"] == "item":
            got = sum(max(0, g.actor_state(z, "inventory").count(q["i"]) - a["bag"].get(pkey(g, z), {}).get(q["i"], 0))
                      for z in g.all_actors())
            was = q["p"]
            q["p"] = min(q["n"], got)
            if was < q["n"] <= got:
                tell(g, "Tamam: %s. Sıradaki: Dönüş Direği'ne dön." % q["t"], 4.0, "achievement")
        elif q["k"] in ("relic", "book") and q["p"] >= q["n"]:
            it = "sf_art_" + a["b"] if q["k"] == "relic" else "sf_notes"
            if held(g, it):
                a["miss"] = 0
            else:
                a["miss"] = a.get("miss", 0) + 1
                if a["miss"] >= 4:
                    finish(g, False, "%s kayboldu" % ITEMS[it]["name"])
                    return
        elif q["k"] == "hunt" and q["p"] < q["n"] and a["steps"].index(q) == a["steps"].index(step_now(a)) and near("d0", 15):
            live = tagged(g, "hunt") or adopt(g, q["i"], "hunt", site_pos(m, "d0"))
            need = q["n"] - q["p"] - len(live)
            if need > 0 and a["t"] - a.get("hunt_t", -99) > 20:
                a["hunt_t"] = a["t"]
                c = site_pos(m, "d0")
                for x, y in around(g, c[0], c[1], 3, 8, need):
                    spawn_foe(g, q["i"], x, y, "hunt")
        elif q["k"] == "hold":
            _hold(g, a, m, q, near, lv, row)
            if g.sefer["act"] is not a:
                return
    for sd in a["sides"]:
        if sd["p"]:
            continue
        if sd["k"] == "maden":
            if any(g.actor_state(z, "inventory").count(sd["i"]) > a["bag"].get(pkey(g, z), {}).get(sd["i"], 0)
                   for z in g.all_actors()):
                side_done(g, sd)
        elif sd["k"] == "iz" and near(sd["s"], 14):
            if not (tagged(g, "alfa") or adopt(g, sd["i"], "alfa", site_pos(m, sd["s"]))):
                c = site_pos(m, sd["s"])
                for x, y in around(g, c[0], c[1], 1, 4, 1):
                    spawn_foe(g, sd["i"], x, y, "alfa", alfa=True)
                    tell(g, "Alfa ortaya çıktı!", 3.0, "warn")
    # hava olayı süresi
    if a.get("w"):
        a["w"][1] -= 1
        if a["w"][1] <= 0:
            a["w"] = None
            g.weather_override = None
    a["ev_t"] -= 1.0
    if a["ev_t"] <= 0:
        a["ev_t"] = 75.0 + g.rng.random() * 60.0
        event(g, a, m, pts, row, lv)


def adopt(g, kind, tag, c):
    """Kayıttan dönünce etiketini yitiren canlı yeniden sahiplenilir."""
    out = []
    for z in g.animals.animals:
        if z.alive and z.kind == kind and z.keep and getattr(z, "sf", None) is None and \
                math.hypot(z.x / TILE - c[0], z.y / TILE - c[1]) < 16 and (tag != "alfa" or z.hp > z.spec["hp"] * 1.3):
            z.sf = tag
            if tag == "alfa":
                z.size_k, z.alfa = 1.45, True
            out.append(z)
    return out


def _guards(g, a, m, sid, lv, row):
    """Yer ilk bulunduğunda bekçiler (saldırgansız bölgede yok)."""
    k = site_kind(a, sid)
    if row[2] is None or k in ("track", "den", "fort", "lair", "lost") or (k == "vein" and lv < 1):
        return
    n = (1, 2, 3, 4)[lv] if row[1] > 1 or lv else (1 if k in ("camp", "ruin") else 0)
    c = site_pos(m, sid)
    for i, (x, y) in enumerate(around(g, c[0], c[1], 4, 8, n)):
        z = spawn_foe(g, row[3] if i == 2 else row[2], x, y, "guard")
        z.angry = 4.0


# ---------------------------------------------------------------------- savunma
def _hold(g, a, m, q, near, lv, row):
    if a["state"] != "hold":
        return
    c = site_pos(m, q["s"][0])
    live = tagged(g, "wave")
    fx, fy = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
    hit = sum(1 for z in live if math.hypot(z.x - fx, z.y - fy) < 2.3 * TILE)
    if hit:
        a["flag"] = max(0.0, a["flag"] - min(5, hit) * (1.0 + 0.4 * lv))
        g.fx("dust", fx, fy, 0.7)
        g.sound("chop")
        if a["flag"] <= 0:
            finish(g, False, "Sancak düştü")
            return
    if not near(q["s"][0], 40):
        a["away"] = a.get("away", 0) + 1
        if a["away"] == 1:
            tell(g, "Sancaktan uzaklaşma: kamp savunmasız kaldı!", 3.0, "warn")
        if a["away"] > 25:
            finish(g, False, "Kamp terk edildi")
            return
    else:
        a["away"] = 0
    if live:
        return
    if a["waves"]:                                               # dalga bitti
        if a.get("wave_live"):
            a["wave_live"] = 0
            advance(g, "hold")
            if q["p"] >= q["n"]:
                a["state"] = "run"
                return
            a["wave_t"] = WAVE_REST
            a["flag"] = min(FLAG_HP, a["flag"] + 25.0)          # dalga arasında sancak onarılır
            tell(g, "%d. dalga püskürtüldü. Yenisi geliyor." % a["waves"], 3.0, "sfx_event_start")
    a["wave_t"] -= 1.0
    if a["wave_t"] > 0:
        return
    a["waves"] += 1
    a["wave_live"] = 1
    w = a["waves"]
    n = 2 + lv + w + (2 if len(g.all_actors()) > 1 else 0)
    last = w >= q["n"]
    for i, (x, y) in enumerate(around(g, c[0], c[1], 10, 13, min(10, n))):
        z = spawn_foe(g, row[3] if (w >= 3 and i % 3 == 0) else row[2], x, y, "wave")
        z.keep = True
    if last:
        for x, y in around(g, c[0], c[1], 10, 13, 1):
            spawn_foe(g, row[3], x, y, "wave", alfa=True)
    tell(g, "Son dalga! Aralarında bir Alfa var." if last else "%d. dalga geliyor!" % w, 3.0, "warn")


def march(g, dt):
    """Dalga düşmanları: yakınlarında oyuncu yoksa sancağa yürür, varsa ona saldırır."""
    a = act(g)
    if not a or a["state"] != "hold":
        return
    m = region(g)
    if m is None:
        return
    c = site_pos(m, "f0")
    fx, fy = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
    w = g.world
    for z in g.animals.animals:
        if getattr(z, "sf", None) != "wave" or not z.alive:
            continue
        near = min((math.hypot(z.x - g.actor_player(q).x, z.y - g.actor_player(q).y) for q in g.actors_here()), default=9e9)
        if near < 6 * TILE:
            z.angry = max(z.angry, 3.0)
            continue
        z.angry = 0.0
        z.flee_timer = 0.0
        d = math.hypot(fx - z.x, fy - z.y)
        if d < 1.7 * TILE:
            continue
        v = z.spec["run"] * 0.6 * dt
        ux, uy = (fx - z.x) / d, (fy - z.y) / d
        s = z.__dict__.get("sf_side", 1)
        for vx, vy in ((ux, uy), (ux - uy * s, uy + ux * s), (-uy * s, ux * s)):
            if not w.collides(z.x + vx * v, z.y + vy * v, z.radius * 0.7):
                z.x += vx * v
                z.y += vy * v
                z.face_left = vx < 0
                break
        else:
            z.sf_side = -s
            z.sf_stuck = getattr(z, "sf_stuck", 0.0) + dt
            if z.sf_stuck > 4.0:                                 # sıkıştı: açık bir yerden yeniden çıkar
                z.sf_stuck = 0.0
                for x, y in around(g, c[0], c[1], 6, 9, 1):
                    z.x, z.y = (x + 0.5) * TILE, (y + 0.5) * TILE


# ---------------------------------------------------------------------- olaylar
def event(g, a, m, pts, row, lv):
    if a["state"] == "hold" or g.bosses:
        return
    done = a["ev"]
    pool = [k for k in D.EVENTS if k not in done and not (k == "suru" and row[2] is None)]
    if a["d"] and "hava" in pool:
        pool.remove("hava")
    if a["type"] == "boss" and "bossiz" in pool:
        pool.remove("bossiz")
    if not pool:
        return
    k = pool[g.rng.randrange(len(pool))]
    x, y = pts[g.rng.randrange(len(pts))]
    if k == "hava":
        cold = a["b"] in ("snowy_forest", "snowy_mountains", "tundra")
        hot = a["b"] in ("desert", "red_canyon", "savanna", "volcanic", "ashlands")
        wid = g.rng.choice(("snow", "coldwave") if cold else ("sandstorm", "heatwave") if hot else ("storm", "fog"))
        g.weather_override = wid
        a["w"] = [wid, 90]
        from ..seasons import WEATHER
        tell(g, "Hava birden değişti: %s!" % WEATHER[wid]["name"], 3.5, "warn")
        done.append(k)
        return
    if k == "suru":
        c = around(g, x, y, 11, 14, 3 + lv)
        if not c:
            return
        for q in c:
            spawn_foe(g, row[2], q[0], q[1], "guard").angry = 12.0
        tell(g, "Bir yaratık sürüsü sana doğru geliyor!", 3.5, "warn")
        done.append(k)
        return
    c = spot_near(g, m, x * TILE, y * TILE, 7, 15)
    if c is None:
        a["ev_t"] = 15.0
        return
    w = g.world

    def put(kind, dx=0, dy=0, **data):
        q = (c[0] + dx, c[1] + dy)
        if (dx or dy) and (w.tile_blocked(*q) or not w.can_place("chest", *q)):
            return None
        o = w.place("s42_" + kind if not data.pop("raw", 0) else kind, *q)
        o["data"].update(data, b=a["b"], ev=1)
        w.mark_changed(o)
        return o
    if k == "kamp":
        put("sftent")
        put("firepit", -2, -1)
        put("tchest" if g.rng.random() < 0.3 else "sfcache", 2, -1, tr="alarm")
        name = "Terk Edilmiş Kamp"
    elif k == "yardim":
        put("sfsurv", nm=D.LOST_NAMES[g.rng.randrange(len(D.LOST_NAMES))])
        name = "Yardım İsteyen Gezgin"
    elif k == "olusum":
        put("sfmark")
        put(g.rng.choice(("crystal", "bigshroom", "geyser", "rootarch")), 0, 2)
        name = "Nadir Oluşum"
    elif k == "gecit":
        st = step_now(a)
        sid = (st.get("s") or ["base"])[0]
        t = site_pos(m, sid)
        far = None
        if t is not None:
            q = [z for z in m.path if 5 <= math.hypot(z[0] - t[0], z[1] - t[1]) <= 9]
            q.sort()
            far = q[g.rng.randrange(len(q))] if q else None
        if far is None or math.hypot(far[0] - c[0], far[1] - c[1]) < 14:
            far = tuple(a["base"])
        put("sfgate", to=list(far))
        name = "Gizli Geçit"
    else:
        put("sftrace", i=3)
        name = "Boss İzi"
    done.append(k)
    mark(g, name, c, a["d"])
    dx, dy = c[0] - x, c[1] - y
    tell(g, "%s: %s yönünde." % (D.EVENTS[k], DIRS[int(round(math.atan2(dy, dx) / (math.pi / 4))) % 8]), 4.0, "discover")


# ====================================================================== bitiş
def finish(g, ok, why=""):
    """Seferi kapatır: önce durum, sonra herkes merkeze, en son ödül. Aynı sefer ikinci kez kapanmaz."""
    s = g.sefer
    a = s["act"]
    if not a:
        return
    sides = [q["k"] for q in a["sides"] if q["p"]]
    clean = bool(a["sides"]) and len(sides) == len(a["sides"])
    s["act"] = None
    before = rank(s)
    res = {"ok": bool(ok), "why": why, "type": a["type"], "b": a["b"], "diff": a["diff"], "t": int(a["t"]), "sides": sides,
           "all": clean, "items": {}, "xp": 0, "rec": 0, "lost": {}, "n": a["n"], "gear": None, "up": 0, "gift": [], "ach": [],
           "opened": 0}
    if a.get("w"):
        g.weather_override = None
    if ok:
        res["xp"] = xp_of(a, sides) + a["xp"]
        res["rec"] = records_of(a, clean)
        res["items"] = reward_of(a, len(sides), clean)
    else:
        res["xp"] = int(xp_of(a, sides) * 0.15) + a["xp"]
    # herkes merkeze; başarısızlıkta ganimetin payı kaybolur
    lay = a["d"]
    lw = g.get_layer(lay) if lay else g.surface
    for i, z in enumerate(g.all_actors()):
        with g.acting(z):
            if in_hub(g) and pkey(g, z) != a.get("fell"):
                continue
            if not ok:
                res["lost"][pkey(g, z)] = lose(g, a, D.DIFFS[a["diff"]][4])
            for it in ("sf_notes", "sf_art_" + a["b"]):          # görev eşyası teslim edilir ya da kaybolur
                n = g.inventory.count(it)
                if n:
                    g.inventory.remove(it, n)
            move_to(g, 0, -1 + i * 2, -3)
            g.boss_here = None
    for z in list(lw.objects.values()):                          # kamptaki sandıkta kalanlar Depo'ya
        if z["kind"] == "s42_sfkasa" and ok:
            for v in z["data"].get("items") or ():
                if v:
                    to_depo(g, v)
    for rt in getattr(g.layer_runtimes, "_runtimes", {}).values():
        if rt.animals is not None:
            rt.animals.animals = [q for q in rt.animals.animals if q.pet or (not rt.depth and
                                  math.hypot(q.x / TILE, q.y / TILE) < M.HUB_R + 6)]
        rt.bosses = []
    g.animals.animals = [q for q in g.animals.animals if q.pet or math.hypot(q.x / TILE, q.y / TILE) < M.HUB_R + 6]
    g.bosses = []
    g.projectiles = []
    M.set_record(g.surface, None)
    M.forget(lw)
    if lay:
        M.forget(g.surface)
    g.map_markers[:] = [q for q in g.map_markers if not (q["layer"] == lay and (lay or math.hypot(q["tx"], q["ty"]) > M.HUB_R + 40))]
    apply_rules(g)
    g.__dict__.get("temples42", {}).clear()
    # ilerleme
    s["xp"] += res["xp"]
    s["rec"] += res["rec"]
    if ok:
        s["done"] += 1
        s["types"][a["type"]] = s["types"].get(a["type"], 0) + 1
        k = "%s-%s" % (a["type"], a["diff"])
        s["best"][k] = min(s["best"].get(k, 10 ** 9), res["t"])
        if a["new"] and a["b"] not in s["open"]:
            s["open"].append(a["b"])
            res["opened"] = 1
        if a["type"] == "arkeo":
            first = a["b"] not in s["arts"]
            s["arts"][a["b"]] = s["arts"].get(a["b"], 0) + 1
            if not first:
                res["items"]["gold_ingot"] = res["items"].get("gold_ingot", 0) + 1
        if a["type"] == "boss":
            bid = next(q["i"] for q in a["steps"] if q["k"] == "boss")
            s["boss"][bid] = s["boss"].get(bid, 0) + 1
            s["bosshint"] = 0
    else:
        s["fail"] += 1
    s["log"].append({"n": a["n"], "type": a["type"], "b": a["b"], "diff": a["diff"], "ok": bool(ok), "t": res["t"],
                     "day": g.day, "sides": len(sides), "why": why, "k": a.get("kills", 0)})
    del s["log"][:-60]
    res["gear"] = gear_drop(g, a) if ok else None
    after = rank(s)
    res["up"] = after if after > before else 0
    for r in range(before + 1, after + 1):
        gift(g, r, res)
    achieve(g, a, res, clean)
    for z in g.all_actors():
        with g.acting(z):
            for it, n in res["items"].items():
                left = g.inventory.add(it, n)
                if left:
                    to_depo(g, [it, left])
            if res["gear"]:
                v = [q if not isinstance(q, dict) else dict(q) for q in res["gear"]]
                if g.inventory.add(v[0], 1, v[2], v[3]):
                    to_depo(g, v)
            g.ui_request = ("sefer", "sonuc")
            g.sound("victory" if ok else "warn")
    s["last"] = res
    s["day"] = g.day
    make_board(g)
    g.want_save = True


def in_region_of(g, a):
    """Harita kaydı silinmeden önce: oyuncu bu seferin bölgesinde mi?"""
    c = M.center(a["n"])
    return getattr(g, "depth", 0) == a["d"] and math.hypot(g.player.x / TILE - c[0], g.player.y / TILE - c[1]) < M.REG_R + 60


def lose(g, a, frac):
    """Bu seferde kazanılanların payı kaybolur. Dönüş: {eşya: adet}."""
    bag = a["bag"].get(pkey(g, g._cur_actor), {})
    out = {}
    for it, n in counts(g.inventory).items():
        x = n - bag.get(it, 0)
        k = int(math.ceil(x * frac)) if x > 0 else 0
        if k:
            g.inventory.remove(it, k)
            out[it] = k
    return out


def to_depo(g, slot):
    d = Inventory(DEPO)
    d.load_list(g.sefer["depo"])
    left = d.add(slot[0], slot[1], slot[2] if len(slot) > 2 else None, slot[3] if len(slot) > 3 else None)
    g.sefer["depo"] = d.to_list()
    if left:
        g.drop_items({slot[0]: left}, *g.surface.spawn_px)
    return left


def gear_drop(g, a):
    """Bölgenin diyarına özgü silah ya da zırh parçası (zor ve uzmanda, boss seferinde hep)."""
    p = {"kolay": 0.05, "normal": 0.18, "zor": 0.45, "uzman": 0.8}[a["diff"]]
    if a["type"] != "boss" and g.rng.random() >= p:
        return None
    from ..equipment import new_meta
    from ..v1040 import gear24_reg as R
    b = a["b"] if a["b"] in R.D.GEAR else ("volcanic" if a["danger"] >= 5 else "rocky_mountains")
    pool = sorted(k for k, v in R.OWNER.items() if v == b and k in ITEMS and ITEMS[k].get("durability") and
                  ITEMS[k]["cat"] in ("weapon", "armor"))
    if not pool:
        return None
    it = pool[g.rng.randrange(len(pool))]
    meta = new_meta(it, rarity=min(4, 1 + D.DIFF_ORDER.index(a["diff"])), rng=g.rng)
    return [it, 1, meta.get("md") or ITEMS[it]["durability"], meta]


def gift(g, r, res):
    s = g.sefer
    k = D.RANK_GIFTS.get(r)
    if not k or r in s["gifts"]:
        return
    s["gifts"].append(r)
    if k == "tarif":
        from ..recipes import RECIPES
        hid = [q for q in RECIPES if q.get("hidden") and q["id"] not in g.unlocked]
        if hid:
            low = min(q.get("tier") or 0 for q in hid)
            hid = [q for q in hid if (q.get("tier") or 0) == low]
            q = hid[g.rng.randrange(len(hid))]
            g.unlocked.add(q["id"])
            res["gift"].append("Yeni tarif: %s" % ITEMS[q["out"]]["name"])
            return
        k = "diamond"
    if k == "diamond":
        res["items"]["diamond"] = res["items"].get("diamond", 0) + 1
        return
    from ..market import COSMETICS
    g.cosmetics.add(k)
    res["gift"].append("Yeni görünüm: %s" % next(n for q, n, _p in COSMETICS if q == k))


def achieve(g, a, res, clean):
    s = g.sefer
    ok = res["ok"]
    test = {
        "ilk": s["done"] >= 1, "yedi": len(s["types"]) >= len(D.TYPES), "on": s["done"] >= 10, "elli": s["done"] >= 50,
        "bolge10": len(s["open"]) >= 10, "bolgeler": len(s["open"]) >= len(D.REGIONS), "eser5": len(s["arts"]) >= 5,
        "eser20": len(s["arts"]) >= 20, "kurtar10": s["saved"] >= 10, "alfa5": sum(s["alfa"].values()) >= 5,
        "boss3": len(s["boss"]) >= 3, "uzman": ok and a["diff"] == "uzman", "temiz": ok and clean,
    }
    for k, v in test.items():
        if v and k not in s["ach"]:
            s["ach"].append(k)
            res["ach"].append(k)
            for it, n in D.ACHV[k][2].items():
                res["items"][it] = res["items"].get(it, 0) + n


# ====================================================================== parçalara dokunma
def _site_of(g, o, p):
    return o["data"].get("sid") or (p or {}).get("sid")


def t_mark(g, o, p):
    d = o["data"]
    a = act(g)
    if d.get("on") or not a:
        g.msg("Bu yer haritaya işlendi.", 1.6)
        return None
    d["on"] = 1
    g.world.mark_changed(o)
    g.burst((o["tx"] + 0.5) * TILE, (o["ty"] + 1) * TILE, (0.6, 1.0, 0.6), 12)
    g.sound("discover")
    if d.get("ev"):
        a["xp"] += 10
        tell(g, "Nadir oluşum haritaya işlendi (+10 sefer deneyimi).", 3.0)
        return True
    q = advance(g, "mark")
    if q and q["p"] < q["n"]:
        tell(g, "%s haritaya işlendi: %d / %d" % (p["name"] if p else "Yer", q["p"], q["n"]), 3.0)
    return True


AID = ("bandage", "health_potion", "greater_health_potion", "medicine", "herbal_remedy", "healing_herb")


def t_surv(g, o, p):
    d = o["data"]
    a = act(g)
    if not a or d.get("on"):
        g.msg("\"Teşekkürler, ben iyiyim. Kampa dönüyorum.\"", 2.0)
        return None
    x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    if any(math.hypot(z.x - x, z.y - y) < 8 * TILE for z in tagged(g, "guard")):
        g.msg("Önce çevredeki düşmanları uzaklaştır.", 2.2)
        return None
    it = next((k for k in AID if g.inventory.count(k)), None)
    if it is None:
        g.msg("İyileştirmek için bandaj ya da ilaç gerekli.", 2.2)
        g.player.action_cd = 0.5
        return None
    g.inventory.remove(it, 1)
    d["on"] = 1
    g.world.mark_changed(o)
    g.fx("heal", x, y, 1.0)
    g.sound("heal")
    s = g.sefer
    s["saved"] += 1
    if d.get("ev"):
        a["xp"] += 15
        s["rec"] += 1
        tell(g, "%s iyileşti, teşekkür için 1 Keşif Kaydı verdi." % d.get("nm", "Gezgin"), 3.5)
        return True
    sid = _site_of(g, o, p) or ""
    if sid.startswith("x_"):
        for sd in a["sides"]:
            if sd["s"] == sid:
                side_done(g, sd)
        return True
    q = advance(g, "surv")
    if q and q["p"] < q["n"]:
        tell(g, "Ekip iyileşiyor: %d / %d" % (q["p"], q["n"]), 2.5)
    return True


def _hand(g, item):
    if g.inventory.add(item, 1):
        g.msg("Çantada yer yok.", 2.0)
        return False
    return True


def t_book(g, o, p):
    if act(g) is None or not _hand(g, "sf_notes"):
        return None
    g.world.remove_object(o)
    advance(g, "book")
    return True


def t_trace(g, o, p):
    a = act(g)
    d = o["data"]
    if not a or d.get("on"):
        g.msg("Bu izi inceledin.", 1.6)
        return None
    d["on"] = 1
    g.world.mark_changed(o)
    g.sound("discover")
    if d.get("ev"):
        a["xp"] += 10
        g.sefer["bosshint"] = 1
        tell(g, "Boss izi: dönünce panoda bir Boss Seferi olacak (3. rütbeden sonra).", 4.0)
        return True
    b = next((q["i"] for q in a["steps"] if q["k"] == "boss"), None)
    if b:
        tell(g, D.WEAK_TIPS[b][int(d.get("i", 0)) % 3], 5.0)
    q = advance(g, "trace")
    if q and q["p"] >= q["n"]:                                   # sıradaki yer haritaya işlenir
        m = region(g)
        nx = step_now(a)
        for sid in nx.get("s", ()):
            mark(g, m.sites[sid]["name"], m.sites[sid]["c"], a["d"])
    return True


def t_dig(g, o, p):
    d = o["data"]
    if act(g) is None or d.get("on"):
        g.msg("Burası kazıldı.", 1.4)
        return None
    pw = 3 if g.selected_item() == "brush" else 2 if tool_base(g.selected_item()) == "shovel" else 1
    o["hp"] -= pw
    g.player.action_cd = 0.45
    g.health.spend(1.5)
    x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    g.burst(x, y, (0.7, 0.45, 0.3), 4)
    g.sound("dig")
    if o["hp"] > 0:
        g.world.mark_changed(o)
        return None
    o["hp"] = 1
    d["on"] = 1
    g.world.mark_changed(o)
    g.drop_items({"pottery_shard": 1, "ancient_coin": g.rng.randint(1, 2)}, x, y - 12)
    q = advance(g, "dig")
    if q and q["p"] < q["n"]:
        tell(g, "Kazı yeri açıldı: %d / %d" % (q["p"], q["n"]), 2.5)
    return True


def t_seal(g, o, p):
    a = act(g)
    q = a and next((q for q in a["steps"] if q["k"] == "dig"), None)
    if q and q["p"] < q["n"]:
        g.msg("Mühür açılmıyor: önce %d kazı yerini kaz." % q["n"], 2.4)
        g.player.action_cd = 0.5
        return None
    x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    g.world.remove_object(o)
    g.fx("dust", x, y, 1.6)
    g.sound("crumble")
    g.msg("Mühür kırıldı, gizli oda açıldı.", 2.5)
    return True


def t_relic(g, o, p):
    a = act(g)
    d = o["data"]
    if not a or d.get("on"):
        g.msg("Kaide boş.", 1.4)
        return None
    if not _hand(g, "sf_art_" + a["b"]):
        return None
    d["on"] = 1
    g.world.mark_changed(o)
    g.burst((o["tx"] + 0.5) * TILE, (o["ty"] + 0.8) * TILE, (1.0, 0.9, 0.4), 16)
    advance(g, "relic")
    return True


def t_flag(g, o, p):
    a = act(g)
    if not a:
        return None
    q = next((q for q in a["steps"] if q["k"] == "hold"), None)
    if q is None or q["p"] >= q["n"]:
        g.msg("Kamp güvende.", 1.6)
        return None
    if a["state"] == "hold":
        g.msg("Sancak: %d / %d" % (a["flag"], FLAG_HP), 1.6)
        return None
    a["state"] = "hold"
    a["wave_t"] = 6.0
    a["waves"] = q["p"]
    a["wave_live"] = 0
    tell(g, "Savunma başladı! İlk dalga birazdan geliyor.", 3.5, "warn")
    return True


def t_lair(g, o, p):
    a = act(g)
    if not a:
        return None
    q = step_now(a)
    if q["k"] == "trace":
        g.msg("Önce izleri bul: %d / %d" % (q["p"], q["n"]), 2.2)
        return None
    if q["k"] != "boss":
        g.msg("İn sessiz.", 1.6)
        return None
    if any(z.alive for z in g.bosses):
        return None
    from ..bosses import BOSS_BALANCE, BOSSES, Boss
    bid = q["i"]
    b = Boss(bid, (o["tx"] + 0.5) * TILE, (o["ty"] - 2.5) * TILE, max(BOSS_BALANCE["players"], len(g.all_actors())))
    bm = g.rules.get("boss_mult", 1.0)
    b.max_hp *= bm
    b.hp = b.max_hp
    b.dmg_m *= bm
    g.bosses.append(b)
    st = g.boss_state.setdefault(bid, {"defeated": 0, "encounters": 0})
    st["encounters"] = st.get("encounters", 0) + 1
    tell(g, "%s uyandı!" % BOSSES[bid]["name"], 4.0, "roar")
    return True


def t_cache(g, o, p):
    a = act(g)
    d = o["data"]
    if not a or d.get("on"):
        g.msg("Boş.", 1.2)
        return None
    d["on"] = 1
    lv = D.DIFF_ORDER.index(a["diff"])
    out = S.loot(g, a["b"], 3 + lv)
    out["silver_ingot"] = out.get("silver_ingot", 0) + 1 + lv
    x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    g.world.remove_object(o)
    g.drop_items(out, x, y)
    g.sound("open")
    g.burst(x, y, (0.95, 0.85, 0.4), 12)
    sid = _site_of(g, o, p)
    for sd in a["sides"]:
        if sd["s"] == sid:
            side_done(g, sd)
    return True


def t_gate(g, o, p):
    c = o["data"].get("to")
    if not c:
        return None
    x, y = (c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE
    g.fx("dust", g.player.x, g.player.y, 1.2)
    g._enter_layer(g.depth, x, y)
    for cx, cy in [(c[0], c[1])] + around(g, c[0], c[1], 1, 3, 4):
        if not g.world.collides((cx + 0.5) * TILE, (cy + 0.5) * TILE, g.player.radius):
            g.player.x, g.player.y = (cx + 0.5) * TILE, (cy + 0.5) * TILE
            break
    g.player.invuln = 1.0
    g.sound("crumble")
    g.msg("Geçitten geçtin.", 2.0)
    return True


def t_kasa(g, o, p):
    g.open_chest = o
    g.sound("open")
    return True


def opener(tab):
    def f(g, o, p):
        if not on(g):
            return S.NO
        g.ui_request = ("sefer", tab)
        g.sound("open")
        g.player.action_cd = 0.4
        return True
    return f


# ====================================================================== pencerelerin istekleri
def do(g, what, arg="", n=0):
    """Pencere düğmeleri (o anki oyuncu için). Dönüş: söylenecek yazı ya da boş."""
    s = g.sefer
    if g.dead:
        return ""
    if what == "start":
        return start(g, arg) if in_hub(g) else "Yola yalnız Sefer Merkezi'nden çıkılır."
    if what == "join":
        return join(g)
    if what in ("put", "take", "putall", "auto"):
        if not in_hub(g):
            return "Depo yalnız Sefer Merkezi'nde."
        return depo_do(g, what, n)
    if what == "open":
        return open_region(g, arg)
    if what == "refresh":
        if s["act"] or not in_hub(g):
            return ""
        if g.inventory.count("coin") < 10:
            return "Panoyu yenilemek 10 sikke."
        g.inventory.remove("coin", 10)
        s["n"] += 1
        make_board(g)
        return ""
    if what == "home":
        a = act(g)
        if not a or not in_region(g):
            return ""
        m = region(g)
        base = next(p for p in m.plans if p["sf"] == "base")["c"]
        if math.hypot(g.player.x / TILE - base[0], g.player.y / TILE - base[1]) > 7:
            return "Dönmek için Dönüş Direği'nin yanında ol."
        st = step_now(a)
        if st["k"] != "back":
            return "Ana görev bitmedi: %s." % st["t"]
        if a["state"] == "hold" or g.bosses:
            return "Savaş sürerken dönülmez."
        st["p"] = 1
        finish(g, True)
        return ""
    if what == "giveup":
        if not act(g):
            return ""
        finish(g, False, "Sefer bırakıldı")
        return ""
    return ""


def depo_do(g, what, n):
    s = g.sefer
    inv = g.inventory
    d = Inventory(DEPO)
    d.load_list(s["depo"])
    r = ""
    if what == "put":
        if 0 <= n < inv.size and inv.slots[n] and inv.transfer_slot_to(n, d) == 0 and inv.slots[n]:
            r = "Depo dolu."
    elif what == "take":
        if 0 <= n < DEPO and d.slots[n] and d.transfer_slot_to(n, inv) == 0 and d.slots[n]:
            r = "Çanta dolu."
    elif what == "putall":
        for i in range(inv.size):
            if inv.slots[i]:
                inv.transfer_slot_to(i, d)
    else:                                                        # önerilen hazırlık
        for i in range(inv.size):
            if inv.slots[i]:
                inv.transfer_slot_to(i, d)
        for i in suggest(d, D.cap_slots(rank(s))):
            d.transfer_slot_to(i, inv)
    inv._changed()
    s["depo"] = d.to_list()
    return r


def suggest(d, cap):
    """Depodan önerilen: en iyi silah, aletler, iyileştirme, yemek, su, ışık, kamp."""
    def best(test, key=lambda v: 0, n=1):
        q = [i for i, v in enumerate(d.slots) if v and i not in out and test(v[0], ITEMS[v[0]])]
        q.sort(key=lambda i: key(d.slots[i]), reverse=True)
        out.extend(q[:n])
    out = []
    best(lambda k, t: t["cat"] == "weapon", lambda v: ITEMS[v[0]].get("damage", 0), 2)
    best(lambda k, t: "pickaxe" in k or k == "stone_pick", lambda v: ("steel" in v[0]) * 2 + ("bronze" in v[0]))
    best(lambda k, t: k.endswith("axe") and "pick" not in k and t["cat"] == "tool", lambda v: ("steel" in v[0]) * 2 + ("bronze" in v[0]))
    best(lambda k, t: k in AID, lambda v: v[1], 2)
    best(lambda k, t: k in ("boiled_water", "bowl_water") or t.get("thirst", 0) > 10, lambda v: v[1])
    best(lambda k, t: bool(t.get("hunger") or t.get("food")), lambda v: v[1], 2)
    best(lambda k, t: k == "torch")
    best(lambda k, t: k == "camp_kit")
    best(lambda k, t: k == "brush")
    best(lambda k, t: k == "arrow" or t["cat"] == "ammo", lambda v: v[1])
    best(lambda k, t: t["cat"] == "armor", n=4)
    return out[:cap]


def open_region(g, b):
    s = g.sefer
    if b not in D.REGIONS or b in s["open"]:
        return ""
    dang = D.REGIONS[b][1]
    if dang > D.max_danger(rank(s)):
        return "Bu bölge için rütben yetmiyor."
    c = D.OPEN_COST[dang]
    if s["rec"] < c:
        return "%d Keşif Kaydı gerekli, %d var." % (c, s["rec"])
    s["rec"] -= c
    s["open"].append(b)
    if not s["act"]:
        make_board(g)
    tell(g, "Yeni bölge açıldı: %s" % biome_name(b), 3.0, "discover")
    return ""


# ====================================================================== görünüm (HUD, misafir)
def view(g):
    """Pencerelerin okuduğu durum; misafire de bu gider. Yalnız düz veri."""
    s = g.sefer
    a = s["act"]
    out = {k: s[k] for k in ("xp", "rec", "open", "board", "arts", "bio", "alfa", "boss", "saved", "ach", "types", "best",
                             "done", "fail", "last", "depo")}
    out["log"] = s["log"][-30:]
    out["hub"] = in_hub(g)
    if a:
        out["act"] = {k: a[k] for k in ("id", "type", "b", "d", "diff", "steps", "sides", "limit", "n", "state", "new", "danger", "ev",
                                        "seen", "base", "waves")}
        out["act"]["camp"] = a.get("camp")
        out["act"]["here"] = in_region(g)
    return out


def live(g):
    """Sık değişenler: süre, sancak, sıradaki yer."""
    a = act(g)
    if not a:
        return None
    t = target(g)
    return {"t": int(a["t"]), "flag": int(a["flag"]), "to": list(t) if t else None}


def target(g):
    """Sıradaki adımın yeri (karo): yapılmamış en yakın yer."""
    a = act(g)
    if not a or not in_region(g):
        return None
    m = region(g)
    q = step_now(a)
    px, py = g.player.x / TILE, g.player.y / TILE
    if q["k"] == "back":
        return next(p for p in m.plans if p["sf"] == "base")["c"]
    c = []
    for sid in q.get("s", ()):
        p = m.sites[sid]
        if q["k"] in ("mark", "trace") and _touched(g, p):
            continue
        if q["k"] == "item" and sid in a["seen"] and not _ore_left(g, p):
            continue
        c.append(p["c"])
    return min(c, key=lambda z: (z[0] - px) ** 2 + (z[1] - py) ** 2) if c else None


def _touched(g, p):
    for c, v in p["obj"].items():
        if v[0] in ("sfmark", "sftrace"):
            o = g.world.objects.get("g:%d:%d" % c)
            if o is not None and o["data"].get("on"):
                return True
    return False


def _ore_left(g, p):
    return any(v[1].get("raw") and "g:%d:%d" % c not in g.world.removed for c, v in p["obj"].items())


def hud_line(g):
    """Köy görevinin yerindeki satır: sıradaki iş, ilerleme, yön."""
    v = g.sefer_view()
    a = v.get("act")
    if not a:
        return "Görev Panosu'ndan sefer seç"
    lv = g.sefer_live() or {}
    q = next((z for z in a["steps"] if z["p"] < z["n"]), None)
    if q is None:
        return ""
    if not a.get("here"):
        return "Sefer sürüyor: panodan katıl"
    t = HUD.get(q["k"], q["t"])
    s = "%s%s" % (t, "  %d/%d" % (q["p"], q["n"]) if q["n"] > 1 else "")
    if a["state"] == "hold":
        s = "Sancak %d  · Dalga %d/%d" % (lv.get("flag", 0), a["waves"], q["n"]) if a["waves"] else "Dalga geliyor"
    elif lv.get("to"):
        dx, dy = lv["to"][0] - g.player.x / TILE, lv["to"][1] - g.player.y / TILE
        d = math.hypot(dx, dy)
        if d > 6:
            s += "  · %s %d" % (LETTERS[int(round(math.atan2(dy, dx) / (math.pi / 4))) % 8], d)
    if a["limit"] and q["k"] != "back":
        left = max(0, a["limit"] - lv.get("t", 0))
        s += "  · [color=%s]%d:%02d[/color]" % ("ff9a88" if left < 120 else "ffd27a", left // 60, left % 60)
    return s


# ====================================================================== kayıt ve bağlama
def register():
    from ..equipment import _reg_item
    from ..world import STORAGE
    if "sf_notes" in ITEMS:
        return
    _reg_item("sf_notes", {"name": "Araştırma Kaydı", "cat": "other", "stack": 1, "rarity": 2, "value": 0,
                           "desc": "Kayıp ekibin notları. Sefer Merkezi'ne götürülmeli."})
    for b, (nm, _f) in D.ARTIFACTS.items():
        _reg_item("sf_art_" + b, {"name": nm, "cat": "other", "stack": 1, "rarity": 3, "value": 0,
                                  "desc": "%s bölgesinin antik eseri. Sefer Merkezi'ne götürülmeli." % biome_name(b)})
    STORAGE["s42_sfkasa"] = CAMP_BOX
    S.NAMES.update(sfboard="Görev Panosu", sfstand="Ekipman Alanı", sfdepo="Depo", sfmap="Harita Masası",
                   sftrophy="Ödül Alanı", sftent="Keşif Çadırı", sfpost="Dönüş Direği", sfmark="Keşif Kazığı",
                   sfsurv="Yaralı Kâşif", sfbook="Araştırma Kayıtları", sftrace="Taze İz", sfdig="Kazı Yeri",
                   sfseal="Mühürlü Taş", sfrelic="Eser Kaidesi", sfflag="Kamp Sancağı", sfpike="Kazık Çit",
                   sflair="Boss İni", sfcache="Gizli Zula", sfkasa="Kamp Sandığı", sfgate="Gizli Geçit")
    S.HANDLERS.update(sfboard=opener("gorev"), sfstand=opener("ekipman"), sfdepo=opener("hazirlik"), sfmap=opener("harita"),
                      sftrophy=opener("odul"), sfpost=opener("donus"), sfmark=t_mark, sfsurv=t_surv, sfbook=t_book,
                      sftrace=t_trace, sfdig=t_dig, sfseal=t_seal, sfrelic=t_relic, sfflag=t_flag, sflair=t_lair,
                      sfcache=t_cache, sfgate=t_gate, sfkasa=t_kasa)

    def tip(txt, off=None):
        def f(g, o):
            if o["data"].get("on"):
                return (off, "b8b8b8") if off else None
            return (txt, "a8f0a0")
        return f
    S.TIPS.update(sfboard=tip("Sefer seç"), sfstand=tip("Kuşan"), sfdepo=tip("Hazırlan"), sfmap=tip("Bölgelere bak"),
                  sftrophy=tip("Ödüller ve arşiv"), sfpost=tip("Merkeze dön"), sfmark=tip("Haritaya işle", "İşlendi"),
                  sfsurv=tip("İyileştir", "İyileşti"), sfbook=tip("Al"), sftrace=tip("İncele", "İncelendi"),
                  sfdig=tip("Kaz", "Kazıldı"), sfseal=tip("Kır"), sfrelic=tip("Eseri al", "Boş"), sfflag=tip("Savun"),
                  sflair=tip("Uyandır"), sfcache=tip("Aç"), sfgate=tip("Geç"), sfkasa=tip("Aç"))


def install(Game):
    register()
    from .. import world as W
    from ..nature import NATURE
    for q in (NATURE["s42_sfdig"], W.OBJ_SPECS["s42_sfdig"]):
        q["hp"] = DIG_HP
    M.install()
    _i, _fs, _ts = Game.__init__, Game.from_save.__func__, Game._to_save

    def __init__(self, seed=None, mode="infinite", name=None, options=None, mods=None):
        _i(self, seed, mode, name, options, mods)
        self.sefer = new_state() if self.mode == MODE else None
        if self.sefer is not None:
            self.sefer["kit"] = [""]
            self.give(dict(D.KIT))
            self.tutorial.step = 10 ** 6
            self.sefer["day"] = self.day
            make_board(self)
            self.msg("Sefer Merkezi'ne hoş geldin. Görev Panosu'ndan ilk seferini seç.", 6.0)

    def from_save(cls, data):
        g = _fs(cls, data)
        g.sefer = None
        if g.mode == MODE:
            st = new_state()
            sv = data.get("sefer42")
            if isinstance(sv, dict):
                st.update({k: v for k, v in sv.items() if k in st or k in ("bosshint",)})
            g.sefer = st
            if st["act"] and not g.surface.sf_rec:               # bozuk kayıt: sefer bilgisi haritasız kalmasın
                st["act"] = None
            apply_rules(g)
        return g

    def _to_save(self):
        d = _ts(self)
        if self.sefer is not None:
            d["sefer42"] = self.sefer
        return d
    Game.__init__, Game.from_save, Game._to_save = __init__, classmethod(from_save), _to_save

    Game.sefer = None
    Game.want_save = False
    Game.sefer_view = lambda self: view(self)
    Game.sefer_live = lambda self: live(self)
    Game.sefer_line = lambda self: hud_line(self)

    def sefer_do(self, what, arg="", n=0):
        if self.sefer is None:
            return ""
        r = do(self, what, str(arg), int(n))
        if r:
            self.msg(r, 3.0)
            self.sound("ui_cozy_error")
        return r
    Game.sefer_do = sefer_do

    _sec, _upd, _new = Game._v050_second, Game.update, Game._v110_new_guest

    def _v050_second(self):
        _sec(self)
        if self.sefer is not None and not self.is_client:
            second(self)
    Game._v050_second = _v050_second

    def update(self, dt, mx=0.0, my=0.0, run=False):
        r = _upd(self, dt, mx, my, run)
        if self.sefer is not None and not self.is_client:
            march(self, min(dt, 0.1))
            if self.dead:                                        # ölüm ekranındayken de ekip arkadaşının seferi sürer
                self._sf_dead_t = getattr(self, "_sf_dead_t", 0.0) + dt
        return r
    Game.update = update

    def _v110_new_guest(self, actor, saved=None):
        _new(self, actor, saved)
        if self.sefer is not None and not self.is_client:
            if not saved and actor.name not in self.sefer["kit"]:
                self.sefer["kit"].append(actor.name)
                with self.acting(actor):
                    self.give(dict(D.KIT))
    Game._v110_new_guest = _v110_new_guest

    # ---- avlanma
    from ..entities import AnimalManager as AM
    _nk = AM.note_kill

    def note_kill(self, a, by_player=True):
        g = self.game
        tag = getattr(a, "sf", None)
        s = getattr(g, "sefer", None)
        if s is not None and s["act"]:
            x = s["act"]
            x["kills"] = x.get("kills", 0) + (1 if by_player else 0)
            if by_player and tag != "wave":
                q = step_now(x)
                if q["k"] == "hunt" and q["i"] == a.kind:
                    advance(g, "hunt", 1, a.kind)
                    if q["p"] < q["n"]:
                        tell(g, "%s: %d / %d" % (a.spec["name"], q["p"], q["n"]), 2.0)
            if getattr(a, "alfa", False):
                s["alfa"][a.kind] = s["alfa"].get(a.kind, 0) + 1
                g.drop_items({"silver_ingot": 1, "coin": 15}, a.x, a.y)
                for sd in x["sides"]:
                    if sd["k"] == "iz" and tag == "alfa":
                        side_done(g, sd)
        return _nk(self, a, by_player)
    AM.note_kill = note_kill

    _bd = Game.boss_defeated

    def boss_defeated(self, boss):
        _bd(self, boss)
        if self.sefer is not None and self.sefer["act"]:
            advance(self, "boss", 1, boss.bid)
    Game.boss_defeated = boss_defeated

    # ---- ölüm: ganimetin payı kaybolur; tek başınaysan sefer biter, arkadaşın ayaktaysa kampta doğarsın
    _dr, _rs, _rp = Game._drop_on_death, Game.respawn, Game.respawn_point

    def _drop_on_death(self):
        if self.sefer is None:
            return _dr(self)
        a = self.sefer["act"]
        self.corpse_note = "Eşyaların yanında."
        if not a or self.is_client or not in_region(self):
            return
        a["died"] += 1
        others = [q for q in self.all_actors() if q is not self._cur_actor and actor_in(self, q) and
                  not self.actor_state(q, "dead")]
        if others:
            lost = lose(self, a, D.DIFFS[a["diff"]][4])
            self.corpse_note = "Bu seferde topladıklarının %%%d'i kayboldu. Kampta yeniden doğacaksın." % (
                D.DIFFS[a["diff"]][4] * 100) if lost else "Kampta yeniden doğacaksın."
        else:
            a["over"] = 1
            self.corpse_note = "Sefer başarısız: bu seferde topladıklarının %%%d'i kayboldu." % (D.DIFFS[a["diff"]][4] * 100)

    def respawn_point(self):
        if self.sefer is not None:
            return self.surface.spawn_px
        return _rp(self)

    def _reborn(self):
        """Yeniden doğan oyuncu: ekip ayaktaysa kampa, değilse sefer biter ve merkeze."""
        a = self.sefer["act"]
        if not a:
            if not in_hub(self):
                move_to(self, 0, 0, -3)
            return
        if a.get("over") or not any(actor_in(self, q) and not self.actor_state(q, "dead") for q in self.all_actors()
                                    if q is not self._cur_actor):
            a["fell"] = pkey(self, self._cur_actor)          # doğma noktasına taşındı: payı yine de kaybolur
            finish(self, False, "Öldün")
        else:
            move_to(self, a["d"], *a["base"])

    def respawn(self):
        r = _rs(self)
        if self.sefer is not None and not self.is_client:
            _reborn(self)
        return r
    _gr = Game.guest_respawn

    def guest_respawn(self, a):
        r = _gr(self, a)
        if self.sefer is not None:
            with self.acting(a):
                _reborn(self)
        return r
    Game._drop_on_death, Game.respawn, Game.respawn_point = _drop_on_death, respawn, respawn_point
    Game.guest_respawn = guest_respawn

    # ---- geçici kamp: sefer başına bir tane, 24 yuvalık sandık, tezgâh, onarım
    _dc, _pc, _ns = Game.deploy_camp, Game.pack_camp, Game.near_station

    def deploy_camp(self):
        if self.sefer is None:
            return _dc(self)
        a = self.sefer["act"]
        if not a or not in_region(self):
            self.msg("Kamp yalnız seferde kurulur.", 2.0)
            return False
        if a.get("camp"):
            self.msg("Bu seferde zaten bir kampın var. Önce onu topla.", 2.4)
            return False
        if any(math.hypot(z.x - self.player.x, z.y - self.player.y) < 9 * TILE for z in self.animals.animals
               if z.alive and getattr(z, "sf", None)):
            self.msg("Yakında düşman varken kamp kurulmaz.", 2.0)
            return False
        if not _dc(self):
            return False
        w = self.world
        fl = next((o for o in w.objects.values() if o["kind"] == "camp_flag" and o["data"].get("camp")), None)
        cid = fl["data"]["camp"]
        spots = walkable(self, 5)                            # yalnız yürüyerek varılan karolar
        spots = [q for q in spots if 1 < abs(q[0] - fl["tx"]) + abs(q[1] - fl["ty"]) < 7]
        for k in ("s42_sfkasa", "workbench"):
            c = next((q for q in spots if w.can_place(k, *q)), None)
            if c:
                spots = [q for q in spots if abs(q[0] - c[0]) + abs(q[1] - c[1]) > 1]      # önleri açık kalsın
                o = w.place(k, *c)
                o["data"].update(camp=cid, b=a["b"])
        a["camp"] = [fl["tx"], fl["ty"]]
        return True

    def pack_camp(self, flag):
        if self.sefer is None:
            return _pc(self, flag)
        w = self.world
        cid = flag["data"].get("camp")
        for o in [o for o in w.objects.values() if o["data"].get("camp") == cid and o["kind"] in ("s42_sfkasa", "workbench")]:
            for v in o["data"].get("items") or ():
                if v:
                    w.spawn_drop(list(v), (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE)
            w.remove_object(o)
        if self.sefer["act"]:
            self.sefer["act"]["camp"] = None
        return _pc(self, flag)

    def near_station(self, st, *a, **k):
        if _ns(self, st, *a, **k):
            return True
        x = act(self)
        c = x and x.get("camp")
        return bool(c and st in ("anvil", "workbench") and in_region(self) and
                    math.hypot(c[0] - self.player.x / TILE, c[1] - self.player.y / TILE) <= 5)
    Game.deploy_camp, Game.pack_camp, Game.near_station = deploy_camp, pack_camp, near_station

    # ---- merkezde saldırgan canlı doğmaz
    _sp = AM.spawn_at

    def spawn_at(self, kind, tx, ty, min_dist):
        g = self.game
        if getattr(g, "sefer", None) is not None and math.hypot(tx, ty) < M.HUB_R + 6 and not getattr(g, "depth", 0):
            from ..entities import SPECS
            if SPECS[kind]["ai"] in ("predator", "defensive"):
                return None
        return _sp(self, kind, tx, ty, min_dist)
    AM.spawn_at = spawn_at
