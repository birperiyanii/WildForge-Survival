"""1.0.0.4.3 Koloni katmanı (Koloni, Krallık ve Yaşayan Koloni modları kullanır). Kivy kullanmaz.

Yerleşimin kendisi (yapılar, depo, NPC rutini, itibar, tehdit) v1.0.0.3.7 settlement.py'dedir. Bu modül oyuncunun kurduğu
yerleşime rec["col"] kaydını ekler: 9 meslek ve yetenek seviyeleri, 7 ihtiyaç ve mutluluk, üretim emirleri, inşaat sırası,
araştırma, 4 gelişim aşaması, karar isteyen olaylar. Yerleşimcinin koloni verisi n.d["c"] içindedir, NPC ile kaydedilir.
Koloni günü 8 dilime bölünür (3 saat); uzaktayken geçen dilimler en çok 7 gün olarak topluca işlenir."""
import math

from ..config import TILE
from ..items import ITEMS
from ..v1037 import settlement as S
from . import modeview as MV

MODES = ("colony", "kingdom", "living")
SLOTS = 8                                       # bir gündeki dilim
WORK = (3, 4, 5)                                # 09-18: çalışma dilimleri
MEAL = (2, 4, 6)

# meslek -> (ad, npc mesleği, simge, açıklama)
JOBS = {
    "farmer": ("Çiftçi", "farmer", "item:wheat", "Ekin eker ve hasat yapar. İki çiftçiye bir Tarla gerekir."),
    "miner": ("Madenci", "miner", "item:iron_pickaxe", "Taş, kömür ve cevher çıkarır."),
    "woodcutter": ("Oduncu", "woodcutter", "item:wood", "Ağaç keser, odun ve lif getirir."),
    "hunter": ("Avcı", "hunter", "item:raw_meat", "Et, post ve tüy getirir."),
    "crafter": ("Zanaatkâr", "crafter", "item:rope", "Üretim emirlerini depodaki malzemeyle yapar."),
    "builder": ("İnşaatçı", "builder", "item:iron_heavy_sword", "Planladığın yapıları kurar, hasarlıları onarır."),
    "merchant": ("Tüccar", "merchant", "item:coin", "Fazla malı satar, yiyecek azalınca satın alır."),
    "guard": ("Muhafız", "guard", "item:iron_sword", "Nöbet tutar, saldırıda savunur."),
    "healer": ("Şifacı", "healer", "item:bandage", "Hasta ve yaralılara bakar."),
}
OUT = {"farmer": {"wheat": 5, "carrot": 3, "potato": 2}, "miner": {"stone": 7, "coal": 2, "iron_ore": 1.5, "sand": 1, "clay": 1},
       "woodcutter": {"wood": 9, "fiber": 4, "flower": 0.7}, "hunter": {"raw_meat": 4, "hide": 1, "feather": 1}}
NEEDS = (("food", "Yiyecek"), ("water", "Su"), ("shelter", "Barınma"), ("rest", "Dinlenme"), ("safe", "Güvenlik"),
         ("health", "Sağlık"), ("social", "Sosyallik"))
WEIGHT = {"food": 2.0, "water": 1.6, "shelter": 1.2, "rest": 1.0, "safe": 1.0, "health": 1.4, "social": 0.8}

# --------------------------------------------------------------------------------------------- yeni yapılar
S._b("farm_field", "Tarla", "prod", (3, 2), {"wood": 6, "fiber": 6, "bowl_water": 0}, "field", job="farmer",
     desc="İki çiftçi çalışır. Tarlasız çiftçi çok az ürün alır.")
S._b("research_center", "Araştırma Merkezi", "common", (3, 2), {"wood": 40, "stone": 40, "glass": 6, "iron_ingot": 4}, "own", tier=3,
     svc="research", desc="Araştırma hızını iki katına çıkarır.")
S._b("guild_hall", "Lonca Binası", "common", (3, 2), {"wood": 50, "stone": 30, "cloth": 6, "iron_ingot": 4}, "own", tier=4,
     svc="guildhall", desc="Bütün meslekler daha hızlı ustalaşır.")
S._b("big_workshop", "Büyük Üretim Atölyesi", "prod", (3, 2), {"wood": 60, "stone": 50, "iron_ingot": 10}, "own", tier=4,
     svc="bigshop", desc="Zanaatkârlar üretim emirlerini %50 hızlı yapar.")
S._b("monument", "Anıt", "common", (2, 1), {"stone": 60, "gold_ingot": 2}, "own", tier=3, svc="monument",
     desc="Kolonin hatırlanır: mutluluk ve göç artar.")
OWN = {"farm_field": "s43_field", "research_center": "s43_research", "guild_hall": "s43_guild", "big_workshop": "s43_workshop",
       "monument": "s43_monument"}
# istasyon -> bu istasyonun tariflerini zanaatkâra açan yapı (None: hep açık)
STATION_OF = {None: None, "workbench": None, "campfire": None, "cooking_pot": None, "furnace": None, "loom": None,
              "carpenter": "carpentry", "anvil": "blacksmith", "weapon_bench": "blacksmith", "armor_bench": "blacksmith",
              "mechanic": "big_workshop", "oven": "bakery", "kitchen_bench": "canteen", "stove": "canteen", "smoker": "canteen",
              "drying_rack": "canteen", "leather_bench": "tannery", "stonecutter": "masonry", "jewelry": "jewelry_shop",
              "alchemy": "alchemy_lab"}

# --------------------------------------------------------------------------------------------- araştırma (7 alan x 3 seviye)
RESEARCH = {
    "farm": ("Tarım teknikleri", "item:wheat", ("Çiftçi üretimi +%20", "Mısır ve domates de yetişir", "Kışın üretim yarıya inmez")),
    "build": ("İnşaat yöntemleri", "item:stone_brick", ("İnşaat %25 hızlı", "Yapılar %15 ucuz", "Yapılar yarı hasar alır")),
    "mine": ("Madencilik", "item:iron_pickaxe", ("Bakır da çıkar", "Gümüş ve altın da çıkar", "Elmas ve safir de çıkar")),
    "craft": ("Zanaatkârlık", "item:rope", ("Üretim %25 hızlı", "Malzemenin %10'u artar", "Bazı ürünler iki tane çıkar")),
    "defense": ("Savunma", "item:iron_sword", ("Güvenlik +10", "Muhafızlar %50 etkili", "Saldırı bir gün önce haber alınır")),
    "medicine": ("Tıp", "item:bandage", ("Hastalar iki kat hızlı iyileşir", "Salgın yarı yarıya az yayılır", "Yaralanma çok azalır")),
    "store": ("Depolama ve lojistik", "item:chest", ("Depo +%30", "Yiyecek israfı azalır", "Ticaret %20 kârlı")),
}
RCOST = (15, 35, 70)
STAGES = {1: "Kamp", 2: "Köy", 3: "Kasaba", 4: "Gelişmiş Koloni"}
STAGE_TIER = {1: 2, 2: 3, 3: 5, 4: 6}
STAGE_REQ = {2: {"pop": 6, "make": 20, "sec": 10, "happy": 50, "need": ("depot", "well", "farm_field"), "rs": 0},
             3: {"pop": 14, "make": 60, "sec": 35, "happy": 55, "need": ("market", "clinic", "canteen", "blacksmith"), "rs": 4},
             4: {"pop": 24, "make": 130, "sec": 60, "happy": 60, "need": ("research_center", "guild_hall", "big_workshop", "monument"),
                 "rs": 10}}
CAPS = (10, 20, 30, 40)

# --------------------------------------------------------------------------------------------- karar isteyen olaylar
# ad -> (başlık, metin, [(yanıt, etki)]) ; etki: {happy, coins, store:{}, people, raid, ill, rp}
OFFERS = {
    "family": ("Göçmen aile", "Evini kaybetmiş üç kişilik bir aile kapına geldi.",
               (("Kabul et", {"people": 3}), ("Yiyecek verip uğurla", {"food": -12, "happy": 4}), ("Geri çevir", {"happy": -4}))),
    "bandits": ("Haydut haracı", "Haydutlar 40 Sikke istiyor, vermezsen saldıracaklar.",
                (("40 Sikke öde", {"coins": -40}), ("Reddet, savun", {"raid": 1}))),
    "trader": ("Gezgin tüccar", "Bir tüccar 30 Sikkeye 6 Demir Külçe ve 4 Kumaş satıyor.",
               (("Satın al", {"coins": -30, "store": {"iron_ingot": 6, "cloth": 4}}), ("Teşekkür et", {}))),
    "feast": ("Şenlik isteği", "Halk iyi geçen günleri bir şenlikle kutlamak istiyor.",
              (("Şenlik yap", {"food": -20, "happy": 12}), ("Şimdi değil", {"happy": -3}))),
    "sick": ("Hasta yolcu", "Ateşler içinde bir yolcu yardım istiyor. İyileşirse kalmak istediğini söylüyor.",
             (("İçeri al", {"people": 1, "ill": 1, "happy": 3}), ("Kapıda tedavi et", {"store": {"bandage": -2}, "happy": 2}),
              ("Uzak tut", {"happy": -5}))),
    "scholar": ("Gezgin bilgin", "Bir bilgin, bir gece konaklama karşılığı bildiklerini anlatacak.",
                (("Konuk et", {"food": -6, "rp": 20}), ("Geri çevir", {}))),
}


def on(g):
    return getattr(g, "mode", None) in MODES


def colony(g):
    """Oyuncunun kolonisi (ilk kurduğu yerleşim) ya da None."""
    if not on(g) or not hasattr(g, "setl"):
        return None
    return next((r for r in g.setl["list"].values() if r["kind"] == "player" and not r.get("abandoned")), None)


def data(rec):
    c = rec.get("col")
    if c is None:
        c = rec["col"] = {}
    for k, v in (("stage", 1), ("auto", True), ("orders", []), ("plans", []), ("rp", 0.0), ("rs", {}), ("cur", "farm"), ("cap", 20),
                 ("sell", True), ("offer", None), ("tick", None), ("made", []), ("used", []), ("raidday", -9), ("np", 1),
                 ("mk", {}), ("us", {})):
        c.setdefault(k, v)
    rec.setdefault("coins", 0)
    return c


def person(n):
    c = n.d.get("c")
    if c is None:
        c = n.d["c"] = {}
    for k, v in (("job", None), ("man", False), ("sk", {}), ("n", None), ("h", 60.0), ("ill", 0.0), ("inj", 0.0), ("low", 0)):
        c.setdefault(k, v)
    if c["n"] is None:
        c["n"] = {k: 70.0 for k, _n in NEEDS}
    return c


def level(xp):
    """0-10 yetenek seviyesi: her seviye biraz daha uzun sürer."""
    lv = 0
    while lv < 10 and xp >= 4 * (lv + 1) * (lv + 2):
        lv += 1
    return lv


def skill(n, job):
    return level(person(n)["sk"].get(job, 0.0))


def eff(n, job):
    c = person(n)
    if c["ill"] >= 60 or c["inj"] >= 60:
        return 0.0
    k = (0.7 + 0.08 * skill(n, job)) * (0.5 + c["h"] / 120.0)
    return k * (1 - 0.5 * max(c["ill"], c["inj"]) / 60.0)


def people(g, rec):
    st = g.vstates.get(rec["id"]) or {}
    return [g.npcs[i] for i in st.get("npcs", ()) if i in g.npcs]


def rs(rec, area):
    return data(rec)["rs"].get(area, 0)


def item_name(k):
    return ITEMS[k]["name"] if k in ITEMS else k


def add_store(g, rec, k, n, cap=None):
    """Depoya ekler (yer kadar); eklenen miktar."""
    if k not in ITEMS or n <= 0:
        return 0
    if cap is None:
        cap = g.settle_stats(rec)["store_cap"]
    room = cap - sum(rec["store"].values())
    n = min(n, max(0, room))
    if n > 0:
        rec["store"][k] = rec["store"].get(k, 0) + n
    return n


def take_store(rec, k, n):
    if rec["store"].get(k, 0) < n:
        return False
    rec["store"][k] -= n
    if rec["store"][k] <= 0:
        rec["store"].pop(k, None)
    return True


def log(g, rec, text, msg=True):
    g._settle_log(rec, text)
    if msg and g._settle_near(rec, 3.0):
        g.msg(text, 3)


# ============================================================================================== meslek dağıtımı
def set_job(g, rec, n, job, manual=True):
    c = person(n)
    c["job"], c["man"] = job, bool(manual and job)
    n.d["prof"] = JOBS[job][1] if job else "settler"
    n.d["stock"] = None
    if hasattr(g, "_settle_relayout"):
        g._settle_relayout(rec)


def wanted(g, rec, s):
    """Koloninin en çok ihtiyaç duyduğu meslekler, öncelik sırasıyla (ad, istenen kişi)."""
    c, pop = data(rec), max(1, s["residents"])
    return (("farmer", max(1, int(math.ceil(pop / 4.0))) + (1 if s["food_days"] < 2 else 0)),
            ("builder", 1 + (pop > 12) if c["plans"] or any(b.get("dmg", 0) > 5 for b in rec["buildings"].values()) else 0),
            ("crafter", (1 + pop // 12) if c["orders"] or lacking(g, rec) else 0), ("woodcutter", 1 + pop // 9), ("guard", pop // 5), ("miner", 1 + pop // 9), ("healer", 1 if pop >= 6 else 0),
            ("hunter", 1 + pop // 10),
            ("merchant", 1 if pop >= 7 and "market" in s["svcs"] else 0), ("farmer", 99))


def auto_jobs(g, rec, s=None):
    c = data(rec)
    if not c["auto"]:
        return
    s = s or g.settle_stats(rec)
    ns = people(g, rec)
    free = [n for n in ns if not person(n)["man"]]
    have = {}
    for n in ns:
        if person(n)["man"]:
            j = person(n)["job"]
            have[j] = have.get(j, 0) + 1
    plan = []
    for job, k in wanted(g, rec, s):
        for _i in range(max(0, k - have.get(job, 0))):
            if len(plan) >= len(free):
                break
            plan.append(job)
            have[job] = have.get(job, 0) + 1
    # önce işini koruyanlar, sonra en yetenekliler
    left = list(free)
    for job in list(plan):
        n = next((q for q in left if person(q)["job"] == job), None)
        if n is not None:
            left.remove(n)
            plan.remove(job)
    for job in plan:
        n = max(left, key=lambda q: person(q)["sk"].get(job, 0.0))
        left.remove(n)
        set_job(g, rec, n, job, manual=False)


# ============================================================================================== zaman dilimi
def slot_now(g):
    return int(g.day) * SLOTS + int((g.time % 1.0) * SLOTS)


def catch_up(g, rec):
    c = data(rec)
    now = slot_now(g)
    if c["tick"] is None or c["tick"] > now:
        c["tick"] = now
        return
    k = min(now - c["tick"], 7 * SLOTS)
    for i in range(now - k + 1, now + 1):
        tick(g, rec, i)
    c["tick"] = now


def tick(g, rec, idx):
    c, slot = data(rec), idx % SLOTS
    s = g.settle_stats(rec)
    rng = S._rng(g.seed, rec["id"], "col", idx)
    ns = s["npcs"]
    if slot == 1:
        auto_jobs(g, rec, s)
    if slot in WORK:
        work(g, rec, s, ns, rng)
    needs(g, rec, s, ns, slot, rng)
    hook = getattr(g, "_colony_tick", None)          # Krallık ve Yaşayan Koloni katmanı
    if hook:
        hook(rec, s, ns, slot, idx, rng)
    if slot == 0:
        for k in ("made", "used"):
            src = {"made": "mk", "used": "us"}[k]
            c[k].append(sum(c[src].values()))
            del c[k][:-7]
            c[src] = {}


def _made(rec, k, n):
    if n > 0:
        m = data(rec)["mk"]
        m[k] = m.get(k, 0) + n


def _used(rec, k, n):
    if n > 0:
        m = data(rec)["us"]
        m[k] = m.get(k, 0) + n


def output_of(g, rec, s, job):
    out = dict(OUT.get(job) or {})
    if job == "farmer":
        if rs(rec, "farm") >= 2:
            out.update({"corn": 2, "tomato": 2})
    elif job == "miner":
        lv = rs(rec, "mine")
        if lv >= 1:
            out["copper_ore"] = 1.5
        if lv >= 2:
            out.update({"silver_ore": 0.6, "gold_ore": 0.6})
        if lv >= 3:
            out.update({"raw_diamond": 0.25, "raw_sapphire": 0.25})
    return {k: v for k, v in out.items() if k in ITEMS}


def work(g, rec, s, ns, rng):
    c, cap = data(rec), s["store_cap"]
    season = getattr(g, "season", "spring")
    fields = s["types"].get("farm_field", 0) + s["types"].get("garden", 0) * 0.5
    farmers = 0
    share = 1.0 / len(WORK)
    gain = 1.0 + (0.6 if "guildhall" in s["svcs"] else 0) + (0.3 if "school" in s["svcs"] else 0)
    build = craft = heal = trade = 0.0
    for n in sorted(ns, key=lambda q: -person(q)["h"]):
        q = person(n)
        job = q["job"]
        if not job:
            continue
        e = eff(n, job) * share
        if e <= 0:
            continue
        q["sk"][job] = q["sk"].get(job, 0.0) + gain * share
        if job in OUT:
            k = e
            if job == "farmer":
                farmers += 1
                k *= 1.0 if farmers <= fields * 2 else 0.3
                k *= {"winter": 0.8 if rs(rec, "farm") >= 3 else 0.35, "autumn": 1.25}.get(season, 1.0)
                k *= 1.2 if rs(rec, "farm") >= 1 else 1.0
                k *= 1.25 if "mill" in s["types"] else 1.0
            elif job == "miner":
                k *= 1.4 if s["types"].get("mine_hut") else 0.8
            elif job == "woodcutter":
                k *= 1.0 if (rec.get("res") or {}).get("wood", 5) >= 3 else 0.6
            for it, v in output_of(g, rec, s, job).items():
                m = int(v * k + rng.random())
                _made(rec, it, m)                                # üretim gücü: depo doluysa fazlası boşa gider
                lim = cap // 5 if it in S.FOOD_VALUE else cap // 7        # tek bir mal bütün depoyu doldurmaz
                add_store(g, rec, it, min(m, max(0, lim - rec["store"].get(it, 0))), cap)
            if rng.random() < (0.001 if rs(rec, "medicine") >= 3 else 0.004) * (2 if job == "miner" else 1):
                q["inj"] = 60.0
                log(g, rec, "%s çalışırken yaralandı." % n.name)
        elif job == "builder":
            build += e
        elif job == "crafter":
            craft += e
        elif job == "healer":
            heal += e
        elif job == "merchant":
            trade += e
    if build:
        do_build(g, rec, s, build * 45 * (1.25 if rs(rec, "build") >= 1 else 1.0))
    if craft:
        do_craft(g, rec, s, craft * 90 * (1.25 if rs(rec, "craft") >= 1 else 1.0) * (1.5 if "bigshop" in s["svcs"] else 1.0), rng)
    if trade:
        do_trade(g, rec, s, trade)
    rec["_heal"] = heal
    # araştırma: her yetişkin biraz, okul, kütüphane ve merkez çok katkı verir
    c["rp"] += (len(ns) * 0.5 + 2.0 * ("school" in s["svcs"]) + 3.0 * ("library" in s["svcs"])) * share * (
        2.0 if "research" in s["svcs"] else 1.0)
    research_step(g, rec)


def research_step(g, rec):
    c = data(rec)
    a = c["cur"]
    lv = c["rs"].get(a, 0)
    if a in RESEARCH and lv < 3 and c["rp"] >= RCOST[lv]:
        c["rp"] -= RCOST[lv]
        c["rs"][a] = lv + 1
        log(g, rec, "Araştırma tamamlandı: %s, %s" % (RESEARCH[a][0], RESEARCH[a][2][lv]))
        if lv + 1 >= 3:
            c["cur"] = next((k for k in RESEARCH if c["rs"].get(k, 0) < 3), a)


# ---------------------------------------------------------------------------------------------- inşaat
def cost_of(g, rec, btype):
    cost = S.bld_cost(btype, g.rules.get("creative"))
    if rs(rec, "build") >= 2:
        cost = {k: max(1, int(v * 0.85)) for k, v in cost.items()}
    return cost


def do_build(g, rec, s, pts):
    """İnşaatçılar: sıradaki planın malzemesini depodan alır, puan dolunca yapı kurulur; plan yoksa onarır."""
    c = data(rec)
    for pl in list(c["plans"]):
        if pts <= 0:
            return
        need = {k: v - pl["got"].get(k, 0) for k, v in pl["cost"].items() if v > pl["got"].get(k, 0)}
        for k, v in need.items():
            m = min(v, count_store(g, rec, k))
            if m:
                spend_store(g, rec, k, m)
                pl["got"][k] = pl["got"].get(k, 0) + m
        full = sum(pl["cost"].values()) or 1
        ready = sum(pl["got"].values()) / float(full)
        step = min(pts, max(0.0, pl["work"] * ready - pl["done"]))
        pl["done"] += step
        pts -= step
        show_plan(g, pl)
        if ready >= 1 and pl["done"] >= pl["work"] - 0.01:
            finish_plan(g, rec, pl)
    for b in sorted(rec["buildings"].values(), key=lambda q: -q.get("dmg", 0)):
        if pts <= 0 or b.get("dmg", 0) <= 0:
            break
        m = min(pts, b["dmg"])
        b["dmg"] -= m
        pts -= m


def show_plan(g, pl):
    """Şantiyenin çizimi ilerlemeyi nesnenin kendisinden okur (misafirde de görünür)."""
    w = getattr(g, "surface", g.world)
    for x, y in S.footprint(pl["type"], pl["tx"], pl["ty"], pl["rot"]):
        o = w.obj_at(x, y)
        if o is not None and o["kind"] == "s_plan" and (o.get("data") or {}).get("foot"):
            k = round(pl["done"] / pl["work"], 2)
            if o["data"].get("k") != k:
                o["data"]["k"] = k
                if hasattr(w, "touch"):
                    w.touch(o)


def finish_plan(g, rec, pl):
    c = data(rec)
    if pl in c["plans"]:
        c["plans"].remove(pl)
    for o in list(getattr(g, "surface", g.world).objects.values()):
        if o["kind"] == "s_plan" and (o.get("data") or {}).get("pid") == pl["id"]:
            getattr(g, "surface", g.world).remove_object(o)
    w0 = g.world
    try:
        g.world = getattr(g, "surface", g.world)
        g._settle_add_building(rec, pl["type"], pl["tx"], pl["ty"], pl["rot"])
    finally:
        g.world = w0
    log(g, rec, "%s tamamlandı." % S.B[pl["type"]]["name"])
    g._settle_requests_check(rec)


def plan_cells(rec, skip=None):
    return {tuple(q) for pl in data(rec)["plans"] if pl is not skip for q in S.footprint(pl["type"], pl["tx"], pl["ty"], pl["rot"])}


# ---------------------------------------------------------------------------------------------- üretim emirleri
def craftable(g, rec, s=None):
    """Zanaatkârın yapabildiği tarifler: istasyonu açan yapı kolonide varsa."""
    s = s or g.settle_stats(rec)
    ok = {st for st, b in STATION_OF.items() if b is None or s["types"].get(b)}
    return [r for r in g.recipes if r["station"] in ok]


def lacking(g, rec):
    """İnşaat planlarının depoda olmayan malzemeleri: {eşya: eksik}."""
    out = {}
    for pl in data(rec)["plans"]:
        for k, v in pl["cost"].items():
            out[k] = out.get(k, 0) + v - pl["got"].get(k, 0)
    return {k: v - count_store(g, rec, k) for k, v in out.items() if v > count_store(g, rec, k)}


def do_craft(g, rec, s, sec, rng):
    c = data(rec)
    lack = lacking(g, rec)
    if lack:                                                # inşaatın beklediği işlenmiş malzeme emirsiz de yapılır
        rs_ = craftable(g, rec, s)
        for k, v in lack.items():
            r = next((q for q in rs_ if q["out"] == k and all(count_store(g, rec, a) >= n for a, n in q["needs"].items())), None)
            while r and v > 0 and sec > 0 and all(count_store(g, rec, a) >= n for a, n in r["needs"].items()):
                for a, n in r["needs"].items():
                    spend_store(g, rec, a, n)
                m = add_store(g, rec, k, r.get("n", 1), 10 ** 9)
                _made(rec, k, m)
                v -= max(1, m)
                sec -= max(1.0, float(r.get("time", 2.0)))
        if sec <= 0:
            return
    for o in list(c["orders"]):
        r = g.recipe_by_id.get(o["r"])
        if r is None:
            c["orders"].remove(o)
            continue
        sec += o.pop("left", 0.0)
        t = max(1.0, float(r.get("time", 2.0)))
        while o["n"] > 0 and sec >= t:
            if any(count_store(g, rec, k) < v for k, v in r["needs"].items()):
                o["wait"] = 1
                break
            o["wait"] = 0
            for k, v in r["needs"].items():
                if rs(rec, "craft") >= 2 and v > 1 and rng.random() < 0.1 * v:
                    v -= 1
                spend_store(g, rec, k, v)
            m = r.get("n", 1) * (2 if rs(rec, "craft") >= 3 and rng.random() < 0.2 else 1)
            m = add_store(g, rec, r["out"], m, 10 ** 9)
            _made(rec, r["out"], m)
            o["n"] -= 1
            sec -= t
        if o["n"] <= 0:
            c["orders"].remove(o)
            log(g, rec, "Üretim emri bitti: %s" % item_name(r["out"]))
        elif not o.get("wait"):
            o["left"] = min(sec, t)
            return


def _groups(g, k):
    from ..inventory import _group
    return list(_group(k) or (k,))


def count_store(g, rec, k):
    return sum(rec["store"].get(q, 0) for q in _groups(g, k))


def spend_store(g, rec, k, n):
    for q in _groups(g, k):
        m = min(n, rec["store"].get(q, 0))
        if m and take_store(rec, q, m):
            _used(rec, q, m)
            n -= m
        if n <= 0:
            return


# ---------------------------------------------------------------------------------------------- ticaret
def do_trade(g, rec, s, k):
    """Tüccar: depodaki fazlalığı satar; yiyecek bir günden azsa ekmek alır."""
    c = data(rec)
    mult = 0.7 * (1.2 if rs(rec, "store") >= 3 else 1.0) * (1.25 if "market" in s["svcs"] else 1.0)
    if s["food_days"] < 1 and rec.get("coins", 0) >= 4:
        m = min(12, rec["coins"] // 4)
        got = add_store(g, rec, "bread", m, s["store_cap"])
        rec["coins"] -= got * 4
        return
    if not c["sell"]:
        return
    budget = int(16 * k) + 1
    pop = max(1, s["residents"])
    for it, have in sorted(rec["store"].items(), key=lambda q: -q[1]):
        keep = pop * 14 if it in S.FOOD_VALUE else 80
        m = min(budget, have - keep)
        if m <= 0 or it == "coin":
            continue
        take_store(rec, it, m)
        rec["coins"] = rec.get("coins", 0) + max(1, int(m * g._base_price(it) * mult))
        budget -= m
        if budget <= 0:
            return


# ============================================================================================== ihtiyaçlar ve mutluluk
def _to(v, target, step):
    return min(target, v + step) if v < target else max(target, v - step)


def needs(g, rec, s, ns, slot, rng):
    c = data(rec)
    night = slot in (0, 1, 7)
    beds = s["housing"]
    svc = s["svcs"]
    natural = (rec.get("res") or {}).get("water", 3) > 0
    ill_n = sum(1 for n in ns if person(n)["ill"] > 0)
    heal = rec.get("_heal", 0.0)
    pop = max(1, len(ns))
    social = 40 + 8 * len(svc & {"meeting", "inn", "garden", "canteen", "monument"})
    for i, n in enumerate(ns):
        q = person(n)
        v = q["n"]
        v["food"] = max(0.0, v["food"] - 11)
        v["water"] = max(0.0, v["water"] - 13)
        if slot in MEAL:
            want = 0.5 if "canteen" in svc else 0.67
            want *= 0.85 if rs(rec, "store") >= 2 else 1.0
            q["eat"] = q.get("eat", 0.0) + want
            while q["eat"] > 0:
                it = max((k for k in rec["store"] if k in S.FOOD_VALUE), key=lambda k: S.FOOD_VALUE[k], default=None)
                if it is None:
                    q["eat"] = 0.0
                    break
                take_store(rec, it, 1)
                _used(rec, it, 1)
                q["eat"] -= S.FOOD_VALUE[it]
            else:
                v["food"] = min(100.0, v["food"] + 38)
        v["water"] = min(100.0, v["water"] + (26 if "water" in svc else 13 if natural else 4))
        housed = i < beds
        v["shelter"] = _to(v["shelter"], 90.0 if housed else 25.0, 12)
        v["rest"] = min(100.0, v["rest"] + (30 if housed else 14)) if night else max(0.0, v["rest"] - (9 if q["job"] else 4))
        v["safe"] = _to(v["safe"], max(10.0, min(100.0, 35 + s["security"] * 0.9 - (30 if rec.get("threat") else 0))), 8)
        fr = len(n.d.get("friends", ())) + 2 * len(n.d.get("family", ()))
        v["social"] = _to(v["social"], min(100.0, social + 7 * fr + min(20, pop)), 7)
        # sağlık
        cure = (3.0 + 9.0 * heal / max(1.0, ill_n / 3.0) + (4 if "clinic" in svc else 0)) * (2 if rs(rec, "medicine") >= 1 else 1)
        q["ill"] = max(0.0, q["ill"] - cure)
        q["inj"] = max(0.0, q["inj"] - cure)
        base = 100.0 - max(q["ill"], q["inj"]) * 0.9 - (35 if v["food"] < 10 or v["water"] < 10 else 0)
        v["health"] = _to(v["health"], max(5.0, base), 9)
        if q["ill"] <= 0 and ill_n and rng.random() < 0.02 * ill_n / pop * (0.5 if rs(rec, "medicine") >= 2 else 1):
            q["ill"] = 70.0
        t = sum(WEIGHT[k] * v[k] for k, _x in NEEDS) / sum(WEIGHT.values())
        low = min(v["food"], v["water"], v["health"])
        t -= max(0.0, 25 - low) * 0.8
        t += 5 * ("garden" in svc) + 6 * ("monument" in svc)
        q["h"] = max(0.0, min(100.0, q["h"] + (t - q["h"]) * 0.14))
        nd = n.d.setdefault("needs", {"food": 80.0, "rest": 85.0, "social": 70.0})       # köylü rutini de bunu okur
        nd["food"], nd["rest"], nd["social"] = max(35.0, v["food"]), max(35.0, v["rest"]), v["social"]
        q["low"] = q["low"] + 1 if q["h"] < 22 else 0
    rec["happy"] = sum(person(n)["h"] for n in ns) / pop if ns else 60.0
    if slot == 1 and pop > 1:
        gone = next((n for n in ns if person(n)["low"] >= 3 * SLOTS), None)
        if gone:
            leave(g, rec, gone)


def leave(g, rec, n):
    st = g.vstates[rec["id"]]
    if n.id in st["npcs"]:
        st["npcs"].remove(n.id)
    g.npcs.pop(n.id, None)
    if n in g.active_npcs:
        g.active_npcs.remove(n)
    for q in people(g, rec):
        for k in ("friends", "family"):
            if n.id in q.d.get(k, ()):
                q.d[k].remove(n.id)
    log(g, rec, "%s çok mutsuzdu, koloniden ayrıldı." % n.name)


# ============================================================================================== günlük işler
def daily(g, rec, day):
    rng = S._rng(g.seed, rec["id"], "gün", day)
    c = data(rec)
    s = g.settle_stats(rec)
    rec["food_days"] = s["food_days"]
    # göç: boş yatak, mutluluk ve yiyecek varsa
    free = s["housing"] - s["residents"]
    if free > 0 and s["residents"] < c["cap"] and rec["happy"] >= 45 and s["food_days"] >= 1:
        ch = 0.5 + (rec["happy"] - 45) / 120.0 + 0.15 * ("guest" in s["svcs"]) + 0.15 * ("family" in s["svcs"]) + 0.15 * (
            "monument" in s["svcs"])
        if rng.random() < ch:
            join(g, rec, rng)
    for n in s["npcs"]:
        n.d["hp"] = 60.0
        if n.state == "ko":
            n.state = "idle"
        fr = [q for q in s["npcs"] if q is not n and q.id not in n.d["friends"]]
        if fr and len(n.d["friends"]) < 5 and rng.random() < 0.12:
            o = rng.choice(fr)
            n.d["friends"].append(o.id)
            o.d["friends"].append(n.id)
    g._settle_new_requests(rec, s, rng)
    if not rec.get("threat") and day - c["raidday"] >= 3 and s["residents"] > 2:
        g._settle_threat_roll(rec, s, rng, day)
        th = rec.get("threat")
        if th:
            c["raidday"] = day
            if rs(rec, "defense") >= 3:
                th["day"] += 1
        elif rng.random() < 0.035 * (0.5 if rs(rec, "medicine") >= 2 else 1) * g.rules.get("hazard_mult", 1.0) and s["residents"] >= 6:
            c["raidday"] = day
            for n in rng.sample(s["npcs"], max(1, len(s["npcs"]) // 5)):
                person(n)["ill"] = 90.0
            log(g, rec, "Salgın başladı! Şifacı ve Şifa Merkezi iyileşmeyi hızlandırır.")
    if c["offer"] is None and s["residents"] >= 3 and rng.random() < 0.33:
        k = rng.choice([o for o in OFFERS if o != "bandits" or (g.rules.get("hostile", True) and day > 8)])
        c["offer"] = {"id": k, "day": day}
        log(g, rec, "%s: kararını bekliyor." % OFFERS[k][0])
    elif c["offer"] and day - c["offer"]["day"] >= 3:
        c["offer"] = None
    hook = getattr(g, "_colony_daily", None)
    if hook:
        hook(rec, s, day, rng)
    try_stage(g, rec)


def join(g, rec, rng, prof=None, why=None):
    if len(people(g, rec)) >= data(rec)["cap"]:
        return None
    n = g._settle_arrive(rec, rng, prof or rng.choice(("farmer", "woodcutter", "miner", "hunter", "crafter")), why)
    used = {q.d["name"] for q in people(g, rec) if q is not n}
    if n.d["name"] in used:                                                  # kolonide iki aynı ad olmaz
        from ..npcs import NAMES_F, NAMES_M
        pool = [q for q in (NAMES_F if n.d["female"] else NAMES_M) if q not in used]
        if pool:
            n.d["name"] = rng.choice(pool)
    c = person(n)
    c["job"] = None
    for j in rng.sample(list(JOBS), 2):
        c["sk"][j] = float(rng.choice((4, 10, 26, 50)))
    n.d["prof"] = "settler"
    auto_jobs(g, rec)
    return n


def make_per_day(rec):
    m = data(rec)["made"]
    return int(round(sum(m[-3:]) / float(len(m[-3:])))) if m else 0


def use_per_day(rec):
    m = data(rec)["used"]
    return int(round(sum(m[-3:]) / float(len(m[-3:])))) if m else 0


def stage_check(g, rec):
    c = data(rec)
    q = STAGE_REQ.get(c["stage"] + 1)
    if not q:
        return []
    s = g.settle_stats(rec)
    out = [("Nüfus %d/%d" % (s["residents"], q["pop"]), s["residents"] >= q["pop"]),
           ("Günlük üretim %d/%d" % (make_per_day(rec), q["make"]), make_per_day(rec) >= q["make"]),
           ("Güvenlik %d/%d" % (s["security"], q["sec"]), s["security"] >= q["sec"]),
           ("Mutluluk %d/%d" % (rec["happy"], q["happy"]), rec["happy"] >= q["happy"])]
    if q["rs"]:
        n = sum(c["rs"].values())
        out.append(("Araştırma %d/%d" % (n, q["rs"]), n >= q["rs"]))
    out += [("Yapı: " + S.B[b]["name"], s["types"].get(b, 0) > 0) for b in q["need"]]
    return out


def try_stage(g, rec):
    chk = stage_check(g, rec)
    if not chk or not all(ok for _t, ok in chk):
        return False
    c = data(rec)
    c["stage"] += 1
    rec["tier"] = max(rec["tier"], STAGE_TIER[c["stage"]])
    g._settle_ensure_state(rec)
    g._settle_relayout(rec)
    o = g.world.objects.get(rec.get("center_oid") or "")
    if o:
        o["data"]["tier"] = rec["tier"]
    log(g, rec, "%s artık bir %s!" % (rec["name"], STAGES[c["stage"]]))
    g.sound("victory")
    return True


def offer_pick(g, i):
    rec = colony(g)
    c = data(rec)
    if not c["offer"]:
        return None
    _t, _d, opts = OFFERS[c["offer"]["id"]]
    name, fx = opts[int(i)]
    if fx.get("coins", 0) < 0 and rec.get("coins", 0) + g.inventory.count("coin") < -fx["coins"]:
        return "Yeterli Sikke yok."
    food = sum(S.FOOD_VALUE.get(k, 0) * v for k, v in rec["store"].items())
    if fx.get("food", 0) < 0 and food < -fx["food"]:
        return "Depoda yeterli yiyecek yok."
    for k, v in (fx.get("store") or {}).items():
        if v < 0 and rec["store"].get(k, 0) < -v:
            return "Depoda yeterli %s yok." % item_name(k)
    c["offer"] = None
    apply_fx(g, rec, fx)
    log(g, rec, "Kararın: %s" % name, msg=False)
    return name


def pay(g, rec, n):
    """Önce koloni kasasından, sonra oyuncunun çantasından öder."""
    m = min(n, rec.get("coins", 0))
    rec["coins"] = rec.get("coins", 0) - m
    if n > m:
        g.inventory.remove("coin", n - m)


def apply_fx(g, rec, fx):
    rng = S._rng(g.seed, rec["id"], "fx", g.day, len(rec["log"]))
    v = fx.get("coins", 0)
    if v < 0:
        pay(g, rec, -v)
    elif v:
        rec["coins"] = rec.get("coins", 0) + v
    left = -fx.get("food", 0)
    while left > 0:
        it = max((k for k in rec["store"] if k in S.FOOD_VALUE), key=lambda k: rec["store"][k], default=None)
        if it is None:
            break
        take_store(rec, it, 1)
        left -= S.FOOD_VALUE[it]
    for k, n in (fx.get("store") or {}).items():
        if n > 0:
            add_store(g, rec, k, n)
        else:
            take_store(rec, k, -n)
    for n in people(g, rec):
        person(n)["h"] = max(0.0, min(100.0, person(n)["h"] + fx.get("happy", 0)))
    for i in range(fx.get("people", 0)):
        n = join(g, rec, rng)
        if n and fx.get("ill"):
            person(n)["ill"] = 80.0
    data(rec)["rp"] += fx.get("rp", 0)
    if fx.get("raid"):
        rec["threat"] = {"kind": "raid", "day": g.day, "power": 18 + 8 * data(rec)["stage"], "warned": True}


# ============================================================================================== oyuna bağlama
KIT = {"settlement_banner": 1, "wood": 60, "stone": 40, "rope": 4, "bread": 12, "axe": 1, "pickaxe": 1, "torch": 6}
START_STORE = {"wood": 40, "stone": 30, "bread": 16, "carrot": 12, "fiber": 12}


def install(Game):
    from .. import npcs as N
    base = N.PROFS["crafter"]
    for k, nm, line in (("settler", "Yerleşimci", "Bana bir iş verirsen hemen başlarım."),
                        ("woodcutter", "Oduncu", "Ağacın yaşını kütüğünden okurum."),
                        ("builder", "İnşaatçı", "Temeli sağlam atmazsan çatı bir gün üstüne iner.")):
        N.PROFS.setdefault(k, {"name": nm, "sells": [("wood", 20, 1), ("rope", 4, 1)], "buys": ["wood", "stone"],
                               "barter": base.get("barter", []), "quests": ["gather", "build"], "likes": ["bread", "wood", "berry"]})
        N.STORIES.setdefault(k, [line])
        N.WORK_LINES.setdefault(k, line)
    from ..world import OBJ_SPECS
    OBJ_SPECS.setdefault("s_plan", {"hp": 999, "block": False})

    _spr = S.bld_sprite

    def bld_sprite(btype, style, lvl=1):
        return OWN.get(btype) or _spr(btype, style, lvl)
    S.bld_sprite = bld_sprite

    _init = Game.__init__

    def __init__(self, *a, **k):
        _init(self, *a, **k)
        if on(self) and not self.options.get("_kit43"):
            self.options["_kit43"] = 1
            for i, n in KIT.items():
                if i in ITEMS:
                    self.inventory.add(i, n)
    Game.__init__ = __init__

    _found = Game.found_settlement

    def found_settlement(self, name=None, tx=None, ty=None):
        if on(self) and colony(self) is not None and self.mode != "kingdom":
            return False, "Bu dünyada tek kolonin var: %s." % colony(self)["name"]
        ok, r = _found(self, name, tx, ty)
        if ok and on(self):
            rec = self.settlement(r)
            data(rec)
            rec["tier"] = STAGE_TIER[1]
            rec["perm"].update({"manage": True, "demolish": True})
            for k, n in START_STORE.items():
                rec["store"][k] = rec["store"].get(k, 0) + n
            rng = S._rng(self.seed, rec["id"], "ilk")
            for n in people(self, rec):
                person(n)
                n.d["prof"] = "settler"
            while len(people(self, rec)) < 4:
                join(self, rec, rng)
            self._settle_ensure_state(rec)
            self._settle_relayout(rec)
            auto_jobs(self, rec)
            data(rec)["tick"] = slot_now(self)
        return ok, r
    Game.found_settlement = found_settlement

    _daily = Game._settle_daily

    def _settle_daily(self, rec, day):
        if on(self) and rec["kind"] == "player":
            return daily(self, rec, day)
        return _daily(self, rec, day)
    Game._settle_daily = _settle_daily

    _upd = Game.update_settlements

    def update_settlements(self, dt):
        t = getattr(self, "_s_t", 0.0) - dt
        _upd(self, dt)
        if t <= 0 and on(self) and getattr(self, "depth", 0) == 0:
            for rec in self.setl["list"].values():
                if rec["kind"] == "player" and not rec.get("abandoned"):
                    catch_up(self, rec)
                    if len(self.active_npcs) > 26:                      # kalabalıkta en yakındakiler canlandırılır
                        p = self.player
                        self.active_npcs.sort(key=lambda n: (n.x - p.x) ** 2 + (n.y - p.y) ** 2)
                        del self.active_npcs[26:]
    Game.update_settlements = update_settlements

    _stats = Game.settle_stats

    def settle_stats(self, rec):
        s = _stats(self, rec)
        if rec.get("col") and on(self):
            if rs(rec, "store") >= 1:
                s["store_cap"] = int(s["store_cap"] * 1.3)
            sec = s["security"] + (10 if rs(rec, "defense") >= 1 else 0)
            if rs(rec, "defense") >= 2:
                sec += s["guards"] * 4
            sec += sum(skill(n, "guard") for n in s["npcs"] if n.prof == "guard")
            s["security"] = min(100, int(sec))
            s["need_food"] = max(1, s["residents"]) * (1.5 if "canteen" in s["svcs"] else 2.0)
        return s
    Game.settle_stats = settle_stats

    _tier = Game.settle_try_tier

    def settle_try_tier(self, rec):
        if on(self) and rec["kind"] == "player":
            return try_stage(self, rec)
        return _tier(self, rec)
    Game.settle_try_tier = settle_try_tier

    _ok = Game._settle_place_ok

    def _settle_place_ok(self, rec, btype, foot):
        ok, why = _ok(self, rec, btype, foot)
        if ok and rec.get("col") and plan_cells(rec) & set(foot):
            return False, "Burada bir inşaat planı var"
        return ok, why
    Game._settle_place_ok = _settle_place_ok

    _can = Game.settle_can_build

    def settle_can_build(self, rec, btype):
        ok, why = _can(self, rec, btype)
        if not ok and why == "Malzeme yetersiz." and self.__dict__.get("_plan43"):
            return True, ""
        return ok, why
    Game.settle_can_build = settle_can_build

    _confirm = Game.settle_place_confirm

    def settle_place_confirm(self):
        sp = self.s_place
        if not sp or not sp.get("plan"):
            return _confirm(self)
        rec = self.settlement(sp["sid"])
        foot, ok, why = self.settle_place_preview()
        if not ok:
            self.msg(why + ".", 2)
            return False
        tx, ty = self.settle_place_target()
        add_plan(self, rec, sp["type"], tx, ty, sp.get("rot", 0))
        self.s_place = None
        self.sound("place")
        self.msg("%s planlandı. İnşaatçılar depodaki malzemeyle kuracak." % S.B[sp["type"]]["name"], 3)
        return True
    Game.settle_place_confirm = settle_place_confirm

    _thr = Game._settle_resolve_threat

    def _settle_resolve_threat(self, rec):
        dm = {k: b.get("dmg", 0) for k, b in rec["buildings"].items()} if rec.get("col") else None
        th = dict(rec.get("threat") or {})
        _thr(self, rec)
        if dm is not None and on(self):
            hit = False
            for k, b in rec["buildings"].items():
                d = b.get("dmg", 0) - dm.get(k, 0)
                if d > 0:
                    hit = True
                    if rs(rec, "build") >= 3:
                        b["dmg"] = dm.get(k, 0) + d / 2.0
            if hit and th.get("kind") == "raid":
                rng = S._rng(self.seed, rec["id"], "yara", self.day)
                ns = people(self, rec)
                for n in rng.sample(ns, min(len(ns), 1 + len(ns) // 8)):
                    person(n)["inj"] = 75.0
    Game._settle_resolve_threat = _settle_resolve_threat


def add_plan(g, rec, btype, tx, ty, rot=0):
    c = data(rec)
    cost = cost_of(g, rec, btype)
    pl = {"id": c["np"], "type": btype, "tx": tx, "ty": ty, "rot": rot, "cost": cost, "got": {}, "done": 0.0,
          "work": max(6.0, sum(cost.values()) * 0.6)}
    c["np"] += 1
    c["plans"].append(pl)
    w = getattr(g, "surface", g.world)
    for x, y in S.footprint(btype, tx, ty, rot):
        o = w.obj_at(x, y)
        if o is not None:
            w.remove_object(o)
        o = w.place("s_plan", x, y)
        if o:
            foot = S.footprint(btype, tx, ty, rot)
            o["data"].update({"sid": rec["id"], "pid": pl["id"], "type": btype, "style": rec["style"], "k": 0.0,
                              "foot": [list(q) for q in foot] if (x, y) == min(foot, key=lambda q: (q[1], q[0])) else None})
    return pl


def drop_plan(g, rec, pid):
    c = data(rec)
    pl = next((q for q in c["plans"] if q["id"] == pid), None)
    if pl is None:
        return
    for k, v in pl["got"].items():
        add_store(g, rec, k, v)
    c["plans"].remove(pl)
    w = getattr(g, "surface", g.world)
    for o in [q for q in w.objects.values() if q["kind"] == "s_plan" and (q.get("data") or {}).get("pid") == pid]:
        w.remove_object(o)


def help_plan(g, rec, pid):
    """Oyuncu inşaata yardım eder: çantasındaki eksik malzemeyi verir, sonra çalışır (enerji harcar)."""
    pl = next((q for q in data(rec)["plans"] if q["id"] == pid), None)
    if pl is None:
        return None
    gave = 0
    for k, v in pl["cost"].items():
        m = min(v - pl["got"].get(k, 0), g.inventory.count(k))
        if m > 0:
            g.inventory.remove(k, m)
            pl["got"][k] = pl["got"].get(k, 0) + m
            gave += m
    ready = sum(pl["got"].values()) / float(sum(pl["cost"].values()) or 1)
    p = g.player
    if pl["done"] < pl["work"] * ready:
        if p.stamina < 20:
            return "Çok yorgunsun, biraz dinlen."
        p.stamina -= 20
        pl["done"] = min(pl["work"] * ready, pl["done"] + 8)
        show_plan(g, pl)
    elif not gave:
        return "Malzeme eksik: %s" % ", ".join("%s %d" % (item_name(k), v - pl["got"].get(k, 0)) for k, v in pl["cost"].items()
                                              if v > pl["got"].get(k, 0))
    if ready >= 1 and pl["done"] >= pl["work"] - 0.01:
        finish_plan(g, rec, pl)
        return "Yapı tamamlandı."
    return "Yardım ettin: %%%d" % int(100 * pl["done"] / pl["work"])
