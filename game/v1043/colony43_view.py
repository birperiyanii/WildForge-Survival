"""Koloni penceresinin tarifi ve düğme istekleri (modeview). Kivy kullanmaz."""
from ..items import ITEMS
from ..v1037 import settlement as S
from . import colony43 as C
from . import modeview as MV
from .modeview import h, p, kv, row, btns, b

TABS = [["info", "Durum", "info"], ["people", "Yerleşimciler", "person"], ["orders", "Üretim", "hammer"], ["build", "İnşaat", "build"],
        ["store", "Depo", "chest"], ["research", "Araştırma", "book"], ["defense", "Savunma", "shield"], ["log", "Olaylar", "journal"]]
GREY, GOOD, BAD, WARN = "c9bfa8", "9be08a", "ff9a88", "f0c860"


def tok(ok):
    return "[color=%s]%s[/color]" % ((GOOD, "Tamam:") if ok else (BAD, "Eksik:"))


def col(c, s):
    return "[color=%s]%s[/color]" % (c, s)


def sub(s):
    return "[size=12][color=%s]%s[/color][/size]" % (GREY, s)


def cost_txt(g, rec, cost, have=None):
    out = []
    for k, v in cost.items():
        n = C.count_store(g, rec, k) if have is None else have.get(k, 0)
        out.append(col(GOOD if n >= v else BAD, "%s %d/%d" % (C.item_name(k), min(n, 999), v)))
    return ", ".join(out) or "Ücretsiz"


def tabs_for(g):
    return TABS


@MV.view("colony")
def _view(g, tab, sel):
    rec = C.colony(g)
    if rec is None:
        return {"title": "Koloni", "tabs": [["found", "Koloni Kur", "flag"]], "tab": "found", "rows": found_rows(g)}
    C.data(rec)
    tabs = [list(t) for t in TABS]
    fn = ROWS.get(tab) or ROWS["info"]
    tab = tab if tab in ROWS else "info"
    return {"title": "%s · %s" % (rec["name"], C.STAGES[C.data(rec)["stage"]]), "tabs": tabs, "tab": tab, "rows": fn(g, rec, sel)}


def found_rows(g):
    pl = g.player
    tx, ty = int(pl.x // 32), int(pl.y // 32)
    score, ok, notes = g.settle_site(tx, ty)
    rows = [p("Kolonini kuracağın yeri sen seçersin. Beğendiğin yere gidip bu pencereyi yeniden aç, sonra sancağı dik."),
            kv(("Bu yerin puanı", "%d / 100" % score, score / 100.0), ("Durum", col(GOOD, "Uygun") if ok else col(BAD, "Uygun değil")),
               ("Sancak", "Çantanda" if g.inventory.count("settlement_banner") else col(BAD, "Yok")))]
    rows += [row("%s [b]%s[/b]  %s" % (tok(good), n, t)) for n, good, t in notes]
    if not g.inventory.count("settlement_banner"):
        rows.append(p("Yerleşim Sancağı Çalışma Tezgâhı'nda 12 Odun, 2 Kumaş ve 2 Halat ile yapılır."))
    rows.append(btns(b("Koloniyi Buraya Kur", "flag", "ask", "found", "Koloninin adı", g._settle_name("S%d" % g.setl["next"]),
                       k="green" if ok else "wood")))
    return rows


def r_info(g, rec, sel):
    c, s = C.data(rec), g.settle_stats(rec)
    ill = sum(1 for n in s["npcs"] if C.person(n)["ill"] > 0 or C.person(n)["inj"] > 0)
    idle = sum(1 for n in s["npcs"] if not C.person(n)["job"])
    rows = [kv(("Nüfus", "%d / %d yatak" % (s["residents"], s["housing"]), min(1.0, s["residents"] / float(max(1, s["housing"])))),
               ("Mutluluk", "%d" % rec["happy"], rec["happy"] / 100.0),
               ("Yiyecek", "%.1f gün" % s["food_days"], min(1.0, s["food_days"] / 6.0)),
               ("Güvenlik", "%d" % s["security"], s["security"] / 100.0),
               ("Günlük üretim", "%d" % C.make_per_day(rec)), ("Günlük tüketim", "%d" % C.use_per_day(rec)),
               ("Kasa", "%d Sikke" % rec.get("coins", 0)), ("Hasta ve yaralı", "%d" % ill), ("Boşta", "%d" % idle))]
    if c["offer"]:
        t, d, opts = C.OFFERS[c["offer"]["id"]]
        rows += [h("Karar bekliyor: " + t), p(d), btns(*[b(o[0], None, "offer", i, k="green" if i == 0 else "wood")
                                                       for i, o in enumerate(opts)])]
    th = rec.get("threat")
    if th:
        rows.append(row("%s\n%s" % (col(BAD, "[b]Uyarı: %s, gün %d[/b]" % (S.THREATS[th["kind"]][0], th["day"])), sub(S.THREATS[th["kind"]][1])),
                        "ui:warn", [b("Savunma", "shield", "tab", "defense")]))
    if s["residents"] >= s["housing"]:
        rows.append(row("[b]Boş yatak yok[/b]\n" + sub("Yeni yerleşimci gelmesi için ev yap."), "ui:house", [b("İnşaat", "build", "tab", "build")]))
    if s["food_days"] < 2:
        rows.append(row("[b]Yiyecek azalıyor[/b]\n" + sub("Tarla kur, çiftçi ve avcı görevlendir ya da depoya yiyecek koy."), "item:bread",
                        [b("Depo", "chest", "tab", "store")]))
    if s["stored"] >= s["store_cap"] * 0.95:
        rows.append(row("[b]Depo dolu[/b]\n" + sub("Fazla üretim boşa gidiyor. Depo kur ya da Pazar ile sat."), "ui:chest", [b("İnşaat", "build", "tab", "build")]))
    if s["profs"].get("farmer", 0) > 2 * s["types"].get("farm_field", 0) + s["types"].get("garden", 0):
        rows.append(row("[b]Tarla yetmiyor[/b]\n" + sub("İki çiftçiye bir Tarla gerekir, fazlası çok az ürün alır."), "item:wheat",
                        [b("İnşaat", "build", "tab", "build")]))
    lack = C.lacking(g, rec)
    if lack:
        rows.append(row("[b]İnşaat malzeme bekliyor[/b]\n" + sub(", ".join("%s %d" % (C.item_name(k), v) for k, v in list(lack.items())[:5])),
                        "ui:build", [b("İnşaat", "build", "tab", "build")]))
    if c["stage"] < 4:
        rows.append(h("Sonraki aşama: %s" % C.STAGES[c["stage"] + 1]))
        chk = C.stage_check(g, rec)
        for i in range(0, len(chk), 2):
            rows.append(row("     ".join("%s %s" % (tok(ok), t) for t, ok in chk[i:i + 2])))
    else:
        rows.append(h("Kolonin en yüksek aşamada"))
    rows += [h("Yönetim"),
             row("[b]Meslekleri kendisi dağıtsın[/b]\n" + sub("Elle verdiğin meslekler değişmez."), "ui:gear",
                 [b("Açık" if c["auto"] else "Kapalı", "check" if c["auto"] else "close", "auto", k="green" if c["auto"] else "wood")]),
             row("[b]En çok nüfus: %d[/b]\n%s" % (c["cap"], sub("Telefonun yavaşlarsa azalt.")), "ui:person", [b("Değiştir", "sync", "cap")]),
             row("[b]Koloninin adı[/b]\n" + sub(rec["name"]), "ui:edit", [b("Değiştir", "edit", "ask", "rename", "Koloninin adı", rec["name"])])]
    return rows


def person_row(g, n):
    q = C.person(n)
    job = q["job"]
    low = [nm for k, nm in C.NEEDS if q["n"][k] < 30]
    st = ("Hasta" if q["ill"] > 0 else "") or ("Yaralı" if q["inj"] > 0 else "")
    t = "[b]%s[/b] · %s%s\n%s" % (n.name, C.JOBS[job][0] + " · seviye %d" % C.skill(n, job) if job else col(WARN, "Boşta"),
                                 (" · " + col(BAD, st)) if st else "",
                                 sub("Mutluluk %d" % q["h"] + ((" · Az: " + ", ".join(low)) if low else "")))
    return row(t, "npc:" + n.prof, [b("Yönet", "person", "sel", n.id)], q["h"] / 100.0)


def r_people(g, rec, sel):
    ns = C.people(g, rec)
    n = next((q for q in ns if q.id == sel), None)
    if n is None:
        rows = [p("Yerleşimciye dokunup mesleğini seç. Yaptıkça o meslekte ustalaşır.")]
        c = C.data(rec)
        rows += [person_row(g, q) for q in sorted(ns, key=lambda q: C.person(q)["h"])]
        near = invitable(g, rec)
        if near:
            rows.append(h("Yanındaki köylüler"))
            for q in near:
                fr = int(q.d.get("friend", 0))
                rows.append(row("[b]%s[/b]\n%s" % (q.name, sub("Dostluk %d · davet için 50 gerekir" % fr)), "npc:" + q.prof,
                                [b("Davet Et", "handshake", "invite", q.id, k="green" if fr >= 50 else "wood")]))
        rows.append(p("Nüfus sınırı %d. Bir köylüyle dost olunca yanındayken buradan davet edebilirsin." % c["cap"]))
        return rows
    q = C.person(n)
    rows = [btns(b("Listeye Dön", "back", "sel")),
            row("[b]%s[/b] · %s\n%s" % (n.name, n.d.get("pers", ""), sub("%s · arkadaş %d · aile %d" % (n.d.get("age", ""),
                len(n.d.get("friends", ())), len(n.d.get("family", ()))))), "npc:" + n.prof, (), q["h"] / 100.0),
            kv(*[(nm, "%d" % q["n"][k], q["n"][k] / 100.0) for k, nm in C.NEEDS] + [("Mutluluk", "%d" % q["h"], q["h"] / 100.0),
                                                                                  ("Hastalık", "%d" % max(q["ill"], q["inj"]))]),
            h("Meslek seç")]
    for j, (nm, _pr, ic, ds) in C.JOBS.items():
        cur = q["job"] == j
        rows.append(row("[b]%s[/b] · seviye %d\n%s" % (nm, C.skill(n, j), sub(ds)), ic,
                        [b("Görevde" if cur else "Seç", "check" if cur else "hand", "job", n.id, j, k="green" if cur else "wood")]))
    rows.append(btns(b("Koloni seçsin", "gear", "job", n.id, "auto", k="green" if not q["man"] else "wood"),
                     b("Boşta kalsın", "close", "job", n.id, "none")))
    return rows


def invitable(g, rec):
    pl = g.player
    return [n for n in g.active_npcs if n.d["vid"] != rec["id"] and not n.inside and (n.x - pl.x) ** 2 + (n.y - pl.y) ** 2 < (6 * 32) ** 2]


def r_orders(g, rec, sel):
    c, s = C.data(rec), g.settle_stats(rec)
    if isinstance(sel, str) and sel.startswith("+"):
        return order_picker(g, rec, s, sel[1:])
    n = s["profs"].get("crafter", 0)
    rows = [p("Zanaatkârların depodaki malzemeyle sırayla yapacağı işler. %s" % ("%d zanaatkâr çalışıyor." % n if n else
              col(WARN, "Şu an zanaatkâr yok; emir verince koloni birini görevlendirir."))),
            btns(b("Yeni Emir", "hammer", "sel", "+", k="green"))]
    for i, o in enumerate(c["orders"]):
        r = g.recipe_by_id.get(o["r"])
        if not r:
            continue
        rows.append(row("[b]%s[/b] · kalan %d\n%s" % (C.item_name(r["out"]), o["n"], sub("Malzeme: ") + cost_txt(g, rec, r["needs"])),
                        "item:" + r["out"], [b("+5", None, "order_n", i, 5), b("-5", None, "order_n", i, -5), b("Öne Al", "play", "order_up", i),
                                              b("Sil", "trash", "order_del", i, k="red")]))
    if not c["orders"]:
        rows.append(p("Henüz emir yok."))
    return rows


CATS = (("tool", "Aletler", "pickaxe"), ("weapon", "Silahlar", "sword"), ("armor", "Zırh", "shield"), ("food", "Yiyecek", "food"),
        ("material", "Malzeme", "cube"), ("build", "Yapı", "build"), ("medicine", "Şifa", "heart"), ("other", "Öteki", "list"))


def cat_of(iid):
    it = ITEMS.get(iid, {})
    k = it.get("cat", "other")
    if it.get("place"):
        return "build"
    return {"resource": "material", "consumable": "food", "weapon": "weapon", "tool": "tool", "armor": "armor", "food": "food",
            "medicine": "medicine", "heal": "medicine", "ammo": "weapon", "drink": "food", "build": "build", "material": "material"}.get(k, "other")


def order_picker(g, rec, s, cat):
    rows = [btns(b("Emirlere Dön", "back", "sel")), btns(*[b(n, ic, "sel", "+" + k, k="green" if k == cat else "wood") for k, n, ic in CATS[:4]]),
            btns(*[b(n, ic, "sel", "+" + k, k="green" if k == cat else "wood") for k, n, ic in CATS[4:]])]
    if not cat:
        rows.append(p("Ne üretsinler? Önce bir tür seç. Demirci, Marangoz, Terzi, Fırın, Taş İşleme ve Yemekhane yapıları yeni tarifler açar."))
        return rows
    seen, ready, rest = set(), [], []
    for r in C.craftable(g, rec, s):
        o = r["out"]
        if o in seen or cat_of(o) != cat or ("__" in o and cat == "build"):
            continue
        ok = all(C.count_store(g, rec, k) >= v for k, v in r["needs"].items())
        if ok:
            seen.add(o)
        (ready if ok else rest).append(r)
    rest = [r for r in rest if r["out"] not in seen]
    for r in (ready + rest)[:60]:
        ok = r in ready
        rows.append(row("[b]%s[/b]%s\n%s" % (C.item_name(r["out"]), " x%d" % r["n"] if r.get("n", 1) > 1 else "", cost_txt(g, rec, r["needs"])),
                        "item:" + r["out"], [b("5 tane", "hammer", "order", r["id"], 5, k="green" if ok else "wood"),
                                              b("20 tane", "hammer", "order", r["id"], 20, k="green" if ok else "wood")]))
    if len(rows) == 3:
        rows.append(p("Bu türde yapılabilecek bir şey yok."))
    return rows


def r_build(g, rec, sel):
    c, s = C.data(rec), g.settle_stats(rec)
    if isinstance(sel, str) and sel.startswith("+"):
        return build_picker(g, rec, sel[1:] or "home")
    nb = s["profs"].get("builder", 0)
    rows = [p("Planladığın yapıyı inşaatçılar depodaki malzemeyle kurar. İstersen sen de yardım edersin. %d inşaatçı var." % nb),
            btns(b("Yeni Yapı", "build", "sel", "+home", k="green"))]
    if c["plans"]:
        rows.append(h("İnşaat sırası"))
    for i, pl in enumerate(c["plans"]):
        need = {k: v - pl["got"].get(k, 0) for k, v in pl["cost"].items() if v > pl["got"].get(k, 0)}
        rows.append(row("[b]%s[/b] · %%%d\n%s" % (S.B[pl["type"]]["name"], 100 * pl["done"] / pl["work"],
                                                 (sub("Eksik: ") + cost_txt(g, rec, need)) if need else sub("Malzeme tamam")),
                        "bld:%s:%s" % (pl["type"], rec["style"]),
                        [b("Yardım Et", "hammer", "plan_help", pl["id"], k="green"), b("Öne Al", "play", "plan_up", i),
                         b("Vazgeç", "trash", "plan_del", pl["id"], k="red")], pl["done"] / pl["work"]))
    rows.append(h("Yapıların"))
    for bid, q in sorted(rec["buildings"].items(), key=lambda t: -t[1].get("dmg", 0)):
        spec, lv = S.B[q["type"]], q.get("lvl", 1)
        nxt = S.UPGRADE_COST.get(lv + 1)
        d = q.get("dmg", 0)
        rows.append(row("[b]%s[/b] · %s%s\n%s" % (spec["name"], S.LEVELS[lv][0], col(BAD, " · hasar %%%d" % d) if d > 0 else "",
                                                  sub(spec["desc"])), "bld:%s:%s" % (q["type"], rec["style"]),
                        ([b("Geliştir", "build", "upgrade", bid)] if nxt else []) + [b("Yık", "trash", "demolish", bid, k="red")]))
    return rows


def build_picker(g, rec, cat):
    rows = [btns(b("Geri", "back", "sel"), *[b(n, None, "sel", "+" + k, k="green" if k == cat else "wood") for k, n in S.CATS])]
    for bid, spec in S.B.items():
        if spec["cat"] != cat or spec.get("mode43") not in (None, g.mode):
            continue
        ok = rec["tier"] >= spec["tier"] and S.rep_level(g.settle_rep(rec)) >= spec["rep"] or g.rules.get("creative")
        ex = []
        if spec["cap"]:
            ex.append("%d yatak" % spec["cap"])
        if spec["store"]:
            ex.append("depo +%d" % spec["store"])
        if spec["defense"]:
            ex.append("güvenlik +%d" % (spec["defense"] * 1.6))
        why = "" if ok else col(WARN, "  Önce %s" % (next((nm for st, nm in C.STAGES.items() if C.STAGE_TIER[st] >= spec["tier"]), "")
                                                   if rec["tier"] < spec["tier"] else "itibar: " + S.REP_LEVELS[spec["rep"]][1]))
        rows.append(row("[b]%s[/b]%s%s\n%s\n%s" % (spec["name"], sub(" · " + ", ".join(ex)) if ex else "", why, sub(spec["desc"]),
                                                  cost_txt(g, rec, C.cost_of(g, rec, bid))), "bld:%s:%s" % (bid, rec["style"]),
                        [b("Planla", "build", "plan", bid, k="green"), b("Kendin Kur", "hammer", "place", bid)] if ok else []))
    return rows


def r_store(g, rec, sel):
    c, s = C.data(rec), g.settle_stats(rec)
    rows = [kv(("Dolu", "%d / %d" % (s["stored"], s["store_cap"]), s["stored"] / float(max(1, s["store_cap"]))),
               ("Kasa", "%d Sikke" % rec.get("coins", 0)), ("Yiyecek", "%.1f gün" % s["food_days"], min(1.0, s["food_days"] / 6.0))),
            row("[b]Tüccar fazlayı satsın[/b]\n" + sub("Kişi başına 14 yiyecek ve 80 malzeme hep depoda kalır."), "item:coin",
                [b("Açık" if c["sell"] else "Kapalı", "check" if c["sell"] else "close", "sell", k="green" if c["sell"] else "wood")]),
            btns(b("Çantandaki Yiyeceği Koy", "food", "put_food"), b("Çantandaki Malzemeyi Koy", "cube", "put_mat"),
                 b("Kasadan 50 Al", "coin", "coins", 50))]
    for k, v in sorted(rec["store"].items(), key=lambda t: -t[1]):
        if k in ITEMS and v > 0:
            rows.append(row("[b]%s[/b] x%d" % (C.item_name(k), v), "item:" + k, [b("10 Al", "hand", "take", k, 10), b("Hepsini Al", "hand", "take", k, v)]))
    seen = []
    for sl in g.inventory.slots:
        if sl and sl[0] not in seen and len(sl) < 3 and ITEMS.get(sl[0], {}).get("stack", 1) > 1 and sl[0] != "coin":
            seen.append(sl[0])
    if seen:
        rows.append(h("Çantandan koy"))
        rows += [row("[b]%s[/b] x%d" % (C.item_name(k), g.inventory.count(k)), "item:" + k, [b("Koy", "chest", "put", k, k="green")]) for k in seen]
    return rows


def r_research(g, rec, sel):
    c, s = C.data(rec), g.settle_stats(rec)
    day = (s["residents"] * 0.5 + 2.0 * ("school" in s["svcs"]) + 3.0 * ("library" in s["svcs"])) * (2.0 if "research" in s["svcs"] else 1.0)
    lv = c["rs"].get(c["cur"], 0)
    rows = [kv(("Bilgi puanı", "%d" % c["rp"], min(1.0, c["rp"] / float(C.RCOST[lv])) if lv < 3 else None), ("Günlük kazanç", "%.1f" % day),
               ("Tamamlanan", "%d / 21" % sum(c["rs"].values()))),
            p("Yerleşimciler her gün bilgi puanı kazanır. Okul, Kütüphane ve Araştırma Merkezi hızlandırır.")]
    for a, (nm, ic, lv3) in C.RESEARCH.items():
        lv = c["rs"].get(a, 0)
        cur = a == c["cur"]
        done = " ".join(col(GOOD if i < lv else GREY, "%d. %s" % (i + 1, t)) + ("\n" if i < 2 else "") for i, t in enumerate(lv3))
        rows.append(row("[b]%s[/b]%s\n[size=12]%s[/size]" % (nm, "  " + col(WARN, "%d puan" % C.RCOST[lv]) if lv < 3 else col(GOOD, "  tamam"), done),
                        ic, [] if lv >= 3 else [b("Sürüyor" if cur else "Araştır", "book", "study", a, k="green" if cur else "wood")]))
    return rows


def r_defense(g, rec, sel):
    s = g.settle_stats(rec)
    th = rec.get("threat")
    rows = [kv(("Güvenlik", "%d / 100" % s["security"], s["security"] / 100.0), ("Muhafız", "%d" % s["guards"]),
               ("Kule ve kapı", "%d" % sum(v for k, v in s["types"].items() if S.B.get(k, {}).get("cat") == "defense")))]
    if th:
        rows.append(row("%s\n%s" % (col(BAD, "[b]%s, gün %d gecesi[/b]" % (S.THREATS[th["kind"]][0], th["day"])),
                                    sub("Gücü %d. Güvenliğin bundan yüksekse zarar görmezsin; kolonide olursan güvenliğe 25 eklenir." % th["power"])),
                        "ui:warn"))
    else:
        rows.append(p("Şu an bir tehdit yok. Saldırı, yangın, fırtına ve kıtlık arada bir gelir; iki tehdit arasında en az 3 gün olur."))
    rows.append(btns(b("Savunma Yapısı Planla", "build", "tab", "build", "+defense"), b("Muhafız Seç", "person", "tab", "people")))
    for bid, q in rec["buildings"].items():
        if S.B[q["type"]]["cat"] == "defense":
            rows.append(row("[b]%s[/b] · %s\n%s" % (S.B[q["type"]]["name"], S.LEVELS[q.get("lvl", 1)][0], sub("Güvenlik +%d" % (S.B[q["type"]]["defense"] * 1.6))),
                            "bld:%s:%s" % (q["type"], rec["style"]), [b("Geliştir", "build", "upgrade", bid)] if q.get("lvl", 1) < 3 else []))
    return rows


def r_log(g, rec, sel):
    rows = []
    for i, q in enumerate(rec["requests"]):
        if q.get("done"):
            continue
        t, ok = g.settle_request_progress(rec, q)
        rows.append(row("[b]%s[/b]\n%s" % (q["title"], sub("%s · ödül %d Sikke" % (t, q["reward"]))), "ui:quest",
                        [b("Tamamla", "check", "req", i, k="green" if ok else "wood")]))
    if rows:
        rows.insert(0, h("Halkın istekleri"))
    rows.append(h("Günlük"))
    rows += [row("%s %s" % (col(WARN, "Gün %d" % d), t)) for d, t in reversed(rec["log"][-40:])]
    return rows


ROWS = {"info": r_info, "people": r_people, "orders": r_orders, "build": r_build, "store": r_store, "research": r_research,
        "defense": r_defense, "log": r_log}


# ============================================================================================== istekler
def A(name):
    def d(fn):
        def run(g, *a):
            rec = C.colony(g)
            return fn(g, rec, *a) if rec is not None else None
        for kind in ("colony", "kingdom", "living"):
            MV.act(kind, name)(run)
        return fn
    return d


for _k in ("colony", "kingdom", "living"):
    MV.act(_k, "found")(lambda g, name="": None if (r := g.found_settlement(name))[0] else r[1])


@A("auto")
def _a(g, rec):
    C.data(rec)["auto"] = not C.data(rec)["auto"]
    C.auto_jobs(g, rec)


@A("cap")
def _a(g, rec):
    c = C.data(rec)
    c["cap"] = C.CAPS[(C.CAPS.index(c["cap"]) + 1) % len(C.CAPS)] if c["cap"] in C.CAPS else 20


@A("rename")
def _a(g, rec, name):
    if str(name).strip():
        rec["name"] = str(name).strip()[:24]
        g._settle_relayout(rec)


@A("offer")
def _a(g, rec, i):
    return C.offer_pick(g, i)


@A("job")
def _a(g, rec, nid, job):
    n = next((q for q in C.people(g, rec) if q.id == nid), None)
    if n is None:
        return None
    if job in C.JOBS:
        C.set_job(g, rec, n, job)
        return "%s artık %s." % (n.name, C.JOBS[job][0])
    if job == "auto":
        C.person(n)["man"] = False
        C.auto_jobs(g, rec)
        return None
    C.set_job(g, rec, n, None)
    C.person(n)["man"] = True


@A("invite")
def _a(g, rec, nid):
    n = next((q for q in invitable(g, rec) if q.id == nid), None)
    if n is None:
        return "Çok uzaklaştı."
    if n.d.get("friend", 0) < 50:
        return "%s seni daha iyi tanımak istiyor. Konuş, hediye ver." % n.name
    s = g.settle_stats(rec)
    if s["residents"] >= s["housing"]:
        return "Kolonide boş yatak yok."
    if s["residents"] >= C.data(rec)["cap"]:
        return "Koloninin nüfus sınırı dolu."
    st = g.vstates.get(n.d["vid"])
    if st and n.id in st["npcs"]:
        st["npcs"].remove(n.id)
    n.d["vid"] = rec["id"]
    n.d["home"] = [rec["cx"], rec["cy"] - 2]
    homes = (g._lays.get(rec["id"]) or {}).get("homes") or []
    if homes:
        n.d["home"] = list(homes[len(C.people(g, rec)) % len(homes)]["data"]["door"])
    g.vstates[rec["id"]]["npcs"].append(n.id)
    old = next((j for j, v in C.JOBS.items() if v[1] == n.prof), None)
    q = C.person(n)
    if old:
        q["sk"][old] = 60.0
    n.d["prof"] = "settler"
    C.auto_jobs(g, rec)
    C.log(g, rec, "%s kolonine katıldı." % n.name, msg=False)
    return "%s kolonine katıldı." % n.name


@A("order")
def _a(g, rec, rid, n):
    c = C.data(rec)
    if rid not in g.recipe_by_id or len(c["orders"]) >= 12:
        return "En çok 12 emir verebilirsin."
    o = next((q for q in c["orders"] if q["r"] == rid), None)
    if o:
        o["n"] = min(200, o["n"] + int(n))
    else:
        c["orders"].append({"r": rid, "n": max(1, min(200, int(n)))})
    C.auto_jobs(g, rec)
    return "Emir verildi: %d %s" % (n, C.item_name(g.recipe_by_id[rid]["out"]))


@A("order_n")
def _a(g, rec, i, d):
    c = C.data(rec)
    o = c["orders"][int(i)]
    o["n"] = min(200, o["n"] + int(d))
    if o["n"] <= 0:
        c["orders"].remove(o)


@A("order_up")
def _a(g, rec, i):
    c = C.data(rec)["orders"]
    c.insert(0, c.pop(int(i)))


@A("order_del")
def _a(g, rec, i):
    C.data(rec)["orders"].pop(int(i))


def _place(g, rec, bt, plan):
    if bt not in S.B:
        return None
    g.__dict__["_plan43"] = plan
    try:
        ok = g.settle_place_start(rec["id"], bt)
    finally:
        g.__dict__["_plan43"] = False
    if not ok:
        return None
    if plan:
        g.s_place["plan"] = True
    return ["place"]


@A("plan")
def _a(g, rec, bt):
    return _place(g, rec, bt, True)


@A("place")
def _a(g, rec, bt):
    return _place(g, rec, bt, False)


@A("plan_help")
def _a(g, rec, pid):
    return C.help_plan(g, rec, pid)


@A("plan_up")
def _a(g, rec, i):
    c = C.data(rec)["plans"]
    c.insert(0, c.pop(int(i)))


@A("plan_del")
def _a(g, rec, pid):
    C.drop_plan(g, rec, pid)


@A("upgrade")
def _a(g, rec, bid):
    """Geliştirme malzemesi önce depodan, eksik kalırsa çantadan."""
    q = rec["buildings"].get(bid)
    if not q or q.get("lvl", 1) >= 3:
        return None
    cost = {k: v for k, v in S.UPGRADE_COST[q.get("lvl", 1) + 1].items() if k in ITEMS}
    miss = {}
    for k, v in cost.items():
        lack = v - C.count_store(g, rec, k)
        if lack > 0 and g.inventory.count(k) < lack:
            miss[k] = lack - g.inventory.count(k)
    if miss and not g.rules.get("creative"):
        return "Eksik: " + ", ".join("%s %d" % (C.item_name(k), v) for k, v in miss.items())
    for k, v in cost.items():
        m = min(v, C.count_store(g, rec, k))
        C.spend_store(g, rec, k, m)
        if v > m and not g.rules.get("creative"):
            g.inventory.remove(k, v - m)
    q["lvl"] = q.get("lvl", 1) + 1
    q["dmg"] = 0.0
    o = getattr(g, "surface", g.world).objects.get(q["oid"])
    if o:
        o["data"]["lvl"] = q["lvl"]
    C.log(g, rec, "%s geliştirildi: %s" % (S.B[q["type"]]["name"], S.LEVELS[q["lvl"]][0]), msg=False)
    return "%s geliştirildi." % S.B[q["type"]]["name"]


@A("demolish")
def _a(g, rec, bid):
    q = rec["buildings"].get(bid)
    if q and g.settle_demolish(rec["id"], bid):
        return "%s yıkıldı, malzemenin yarısı çantana döndü." % S.B[q["type"]]["name"]


@A("sell")
def _a(g, rec):
    C.data(rec)["sell"] = not C.data(rec)["sell"]


@A("coins")
def _a(g, rec, n):
    n = min(int(n), int(rec.get("coins", 0)))
    if n <= 0:
        return "Kasa boş."
    rec["coins"] -= n
    g.give({"coin": n})


@A("take")
def _a(g, rec, k, n):
    n = min(max(0, int(n)), rec["store"].get(k, 0), g.inventory.space_for(k))
    if n <= 0:
        return "Çantanda yer yok."
    C.take_store(rec, k, n)
    g.give({k: n})


def _put(g, rec, k):
    n = C.add_store(g, rec, k, sum(s[1] for s in g.inventory.slots if s and s[0] == k and len(s) < 3))
    left = n
    for i, sl in enumerate(g.inventory.slots):
        if left > 0 and sl and sl[0] == k and len(sl) < 3:
            m = min(left, sl[1])
            g.inventory.remove_from_slot(i, m)
            left -= m
    return n


@A("put")
def _a(g, rec, k):
    if not _put(g, rec, k):
        return "Depo dolu. Yeni bir Depo yapısı kur."


@A("put_food")
def _a(g, rec):
    n = sum(_put(g, rec, k) for k in {s[0] for s in g.inventory.slots if s} if k in S.FOOD_VALUE)
    return "%d yiyecek depoya kondu." % n if n else "Çantanda koyulacak yiyecek yok."


@A("put_mat")
def _a(g, rec):
    ks = {s[0] for s in g.inventory.slots if s and len(s) < 3 and ITEMS.get(s[0], {}).get("cat") == "resource"} - {"coin"}
    n = sum(_put(g, rec, k) for k in ks)
    return "%d malzeme depoya kondu." % n if n else "Çantanda koyulacak malzeme yok."


@A("study")
def _a(g, rec, a):
    if a in C.RESEARCH and C.data(rec)["rs"].get(a, 0) < 3:
        C.data(rec)["cur"] = a
        C.research_step(g, rec)


@A("req")
def _a(g, rec, i):
    ok, t = g.settle_request_complete(rec["id"], int(i))
    return t
