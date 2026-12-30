"""1.0.0.4.3 Tarım ve Doğa pencereleri (çizen: ui/v1043_view.py). Çiftlik Defteri'nin 9 sayfası ve kasabadaki yerler."""

from ..items import ITEMS
from . import ever_data as D
from . import ever_people as P
from . import ever_map as M
from . import ever43 as E
from .modeview import view, act, h, p, kv, row, btns, b

K = "ever"
TABS = [["ciftlik", "Çiftlik", "house"], ["yapilar", "Yapılar", "hammer"], ["hayvanlar", "Hayvanlar", "paw"], ["kasaba", "Kasaba", "person"],
        ["topluluk", "Topluluk", "flag"], ["muze", "Müze", "relic"], ["ustalik", "Ustalık", "trophy"], ["pano", "Siparişler", "scroll"],
        ["takvim", "Takvim", "clock"]]


def nm(i):
    return ITEMS[i]["name"]


def cost(c, mats):
    return " · ".join((["%d Sikke" % c] if c else []) + ["%d %s" % (n, nm(i)) for i, n in mats.items()]) or "Bedava"


def spr_live(k, v, a=None):
    return "spr:ev_l_%s@%s_0" % (k, v)


def npc_ic(key):
    q = P.PEOPLE[key]
    return "npc:%s:meadow:%d:%d" % (q["prof"], q["f"], q["age"] == "yaşlı")


@view(K)
def _view(g, tab, sel=None):
    kind, _q, arg = (tab or "ciftlik").partition(":")
    if g.mode != E.MODE:                                     # normal oyun: yalnız makine penceresi, defter yok
        title, rows = pg_machine(g, arg if kind == "makine" else "", sel)
        return {"title": title, "tabs": [[tab, title, "gear"]], "tab": tab, "rows": rows}
    fn = PAGES.get(kind, PAGES["ciftlik"])
    title, rows = fn(g, arg, sel)
    side = TABS if kind in {t[0] for t in TABS} else [[tab, title, SIDE_IC.get(kind, "house")], ["ciftlik", "Çiftlik Defteri", "book"]]
    return {"title": title, "tabs": side, "tab": tab or "ciftlik", "rows": rows}


SIDE_IC = {"yapi": "hammer", "hayvan": "paw", "satis": "coin", "dukkan": "coin", "senlik": "flag", "makine": "gear", "asansor": "pickaxe", "kisi": "person"}


# ---------------------------------------------------------------------------------------- defterin sayfaları
def pg_farm(g, arg, sel):
    st = g.ever
    s = st["stage"]
    r = [kv(["Aşama", "%d. %s" % (s, D.STAGES[s - 1])], ["Kesen", "%d Sikke" % E.coins(g)], ["Gün", g.date_text()])]
    if s < 5:
        r.append(h("Sıradaki aşama: " + D.STAGES[s]))
        for k, n, t in D.GOALS[s - 1]:
            v = min(n, E.measure(g, k))
            r.append(row("%s  [color=c8d8a0]%d / %d[/color]" % (t, v, n), None, (), v / float(n)))
    else:
        r.append(p("Çiftliğin kasabanın gururu oldu. Kalan bölgeleri ve müzeyi tamamlayabilirsin."))
    r.append(h("Bölgeler"))
    from .ever_hooks import gate_text
    for a, (n, w, _q) in D.AREAS.items():
        o = a in st["areas"]
        r.append(row("%s\n[color=%s]%s[/color]" % (n, "a8f0a0" if o else "d8b8a0", "Açık. " + w if o else gate_text(a).split("kapalı. ")[1]), None))
    if st["news"]:
        r.append(h("Son haberler"))
        r += [p("%d. gün: %s" % (d, t)) for d, t in st["news"][:5]]
    return "Çiftlik Defteri", r


def bld_row(g, k, big=False):
    n, _s, _c, rows, stage = D.BUILD[k]
    l = g.ever["b"].get(k, 0)
    if l >= len(rows):
        return row("[b]%s[/b]  %d. seviye\n%s" % (n, l, rows[-1][2]), "spr:" + E.b_spr(k, l))
    c, mats, txt = rows[l]
    if k == "green" and l == 0:
        t = "[b]%s[/b]\n%s" % (n, txt)
        return row(t, "spr:" + E.b_spr(k, 1))
    if l == 0 and g.ever["stage"] < stage:
        return row("[b]%s[/b]\n[color=d8b8a0]%s aşamasında açılır.[/color]" % (n, D.STAGES[min(4, stage - 1)]), "spr:" + E.b_spr(k, 1))
    ds = int(c * (.85 if E.perk(g, "craft", 1) else 1))
    return row("[b]%s[/b]%s\n%s\n[color=c8d8a0]%s[/color]" % (n, "  %d. seviye" % l if l else "", txt, cost(ds, mats)), "spr:" + E.b_spr(k, l + 1),
               [b("Kur" if l == 0 else "Yükselt", "hammer", "up", k, k="green")])


def pg_builds(g, arg, sel):
    return "Çiftlik Yapıları", [p("Bir yapıya ya da tabelasına dokununca da aynı bilgi açılır.")] + [bld_row(g, k) for k in D.BUILD]


def state_of(a):
    s = []
    if a["s"]:
        s.append("[color=ff9a88]Hasta[/color]")
    if not E.adult(a):
        s.append("Yavru")
    if a["m"]:
        s.append("%d gün sonra yavrulayacak" % a["m"])
    if a["r"] is not None:
        s.append("[color=ffe08a]%s hazır[/color]" % nm(D.LIVE[a["k"]][3]))
    s.append("Doydu" if a["f"] else "Aç")
    return " · ".join(s)


def live_row(g, a):
    q = D.LIVE[a["k"]]
    v = next((x[1] for x in q[6] if x[0] == a["v"]), "")
    return row("[b]%s[/b]  %s %s\n%s\n%s" % (a["n"], v, q[0], state_of(a), "Mutluluk %d · Bağ %d" % (a["h"], a["b"] // 10)), spr_live(a["k"], a["v"]),
               [b("Topla", "hand", "take", a["i"], k="green") if a["r"] is not None else b("Okşa", "heart", "pet", a["i"]),
                b("Bilgi", "info", "tab", "hayvan:%d" % a["i"])], a["h"] / 100.0)


def pg_live(g, arg, sel):
    st = g.ever
    r = [kv(["Kümes", "%d / %d" % (len(E.live_in(g, "coop")), E.cap(g, "coop"))], ["Ahır", "%d / %d" % (len(E.live_in(g, "barn")), E.cap(g, "barn"))],
            ["Kuru Ot", "%d" % st["hay"]]),
         btns(b("Kümesi besle", "food", "feed", "coop"), b("Ahırı besle", "food", "feed", "barn")),
         btns(b("Kümesi temizle", "sparkle", "clean", "coop"), b("Ahırı temizle", "sparkle", "clean", "barn")),
         btns(b("Otlak kapısı: %s" % ("açık" if st["out"] else "kapalı"), "house", "gate"), b("Kuru Ot koy", "bag", "hay"))]
    if not st["an"]:
        r.append(p("Henüz hayvanın yok. Kümes kurup kasabada Gülce'ye uğra."))
    r += [live_row(g, a) for a in sorted(st["an"], key=lambda a: (a["r"] is None, a["l"] == g.day, a["i"]))]
    return "Hayvanlar", r


def pg_animal(g, arg, sel):
    a = E.by_id(g, int(arg or 0))
    if a is None:
        return "Hayvan", [p("Bu hayvan artık çiftlikte değil.")]
    q = D.LIVE[a["k"]]
    ps = D.PERS[a["p"]]
    v = next((x[1] for x in q[6] if x[0] == a["v"]), "")
    r = [row("[b]%s[/b]  %s %s\n%s" % (a["n"], v, q[0], state_of(a)), spr_live(a["k"], a["v"])),
         kv(["Mutluluk", "%d" % a["h"], a["h"] / 100.0], ["Bağ", "%d" % (a["b"] // 10), a["b"] / 1000.0], ["Temizlik", "%d" % a["c"], a["c"] / 100.0]),
         p("Huyu %s: %s" % (ps[0].lower(), ps[1])),
         p("Ürünü %s, %s." % (nm(q[3]), "her gün" if q[4] == 1 else "%d günde bir" % q[4])),
         btns(b("Okşa", "heart", "pet", a["i"], k="green"), b("Topla", "hand", "take", a["i"]), b("Temizle", "sparkle", "brush", a["i"])),
         btns(b("İlaç ver", "herb", "heal", a["i"]), b("Yavrulat", "paw", "breed", a["i"]), b("Adını değiştir", "book", "ask", "name", "%s için yeni ad" % a["n"], a["n"])),
         btns(b("Sat: %d Sikke" % sell_live_price(a), "coin", "sel", "sat", k="red") if sel != "sat" else
              b("Evet, %s satılsın" % a["n"], "coin", "sell", a["i"], k="red"))]
    g._ev_name = a["i"]
    return a["n"], r


def sell_live_price(a):
    return int(D.LIVE[a["k"]][2] * (.35 + a["b"] / 2000.0)) if E.adult(a) else int(D.LIVE[a["k"]][2] * .25)


def pg_town(g, arg, sel):
    q = E.me(g)
    r = [p("Her gün konuş, haftada 3 hediye ver. Doğum gününde hediye 4 kat değerlidir.")]
    for k, x in P.PEOPLE.items():
        hr = E.hearts(g, k)
        met = k in q["td"]
        t = "[b]%s[/b]  %s%s\n[color=ff9aa8]%s[/color][color=8a7a70]%s[/color]  %d / 10\nDoğum günü %s%s" % (
            x["name"], E.PROF_TR(x["prof"]), "  · Eşin" if q["sp"] == k else "", "♥" * hr, "♥" * (10 - hr), hr, E.bday_text(k),
            " · [color=ffe08a]Bugün![/color]" if E.bday(g, k) else "")
        r.append(row(t if met else "[b]?[/b]\nHenüz tanışmadın. %s" % where(k), npc_ic(k) if met else None, [b("Bilgi", "info", "tab", "kisi:" + k)] if met else ()))
    return D.TOWN, r


def where(k):
    s = P.PEOPLE[k].get("shop")
    return "%s yakınında." % P.SHOPS[s][0] if s else "Kasabada dolaşıyor."


def pg_person(g, arg, sel):
    if arg not in P.PEOPLE:
        return D.TOWN, []
    x, q = P.PEOPLE[arg], E.me(g)
    kn = q["kn"].get(arg, [])
    o, rel = P.LINKS[arg]
    days = ("1.", "2.", "3.", "4.", "5.", "6.", "7.")
    good = [nm(i) for i in kn if E.taste(arg, i) >= 80]
    ok = [nm(i) for i in kn if 45 <= E.taste(arg, i) < 80]
    bad = [nm(i) for i in kn if E.taste(arg, i) < 0]
    ho = E.hearts(g, arg)
    nxt = next((s[0] for s in x["scenes"][q["sc"].get(arg, 0):]), None)
    return x["name"], [
        row("[b]%s[/b]  %s\n%s · Doğum günü %s" % (x["name"], E.PROF_TR(x["prof"]), x["pers"].capitalize(), E.bday_text(arg)), npc_ic(arg)),
        kv(["Dostluk", "%d / 10 kalp" % ho, ho / 10.0], ["İzin günü", "haftanın %s günü" % days[x["off"][0]]], ["Yakını", "%s (%s)" % (P.PEOPLE[o]["name"], rel)]),
        h("Hediyeler"),
        p("Bayıldıkları: %s" % (", ".join(good) or "henüz bilmiyorsun")), p("Sevdikleri: %s" % (", ".join(ok) or "henüz bilmiyorsun")),
        p("Sevmedikleri: %s" % (", ".join(bad) or "henüz bilmiyorsun")),
        h("Hikâyesi"),
        p("%d / %d anı yaşandı.%s" % (q["sc"].get(arg, 0), len(x["scenes"]), " Sıradaki %d kalpte." % nxt if nxt else "")),
        p("Onunla evlenebilirsin: 10 kalp, Söz Yüzüğü ve 3. seviye ev gerekir." if x.get("ro") else "Senin için iyi bir dost.")]


def pg_hall(g, arg, sel):
    st = g.ever
    r = [p("Odaları tamamla, kasaba canlansın. Verdiklerin geri alınmaz.")]
    for k, (n, need, gift, ic) in P.BUNDLES.items():
        if k in st["open"]:
            r.append(row("[b]%s[/b]  [color=a8f0a0]Tamamlandı[/color]\n%s" % (n, gift), ic, (), 1.0))
            continue
        got = st["bun"].get(k, {})
        r.append(h("%s: %s" % (n, gift)))
        for i, q in need.items():
            v = got.get(i, 0)
            r.append(row("%s  [color=c8d8a0]%d / %d[/color]  (çantanda %d)" % (nm(i), v, q, g.inventory.count(i)), "item:" + i,
                         [b("Ver", "hand", "bundle", k, i, k="green")] if v < q and g.inventory.count(i) else (), v / float(q)))
    return "Topluluk Merkezi", r


def pg_museum(g, arg, sel):
    st = g.ever
    tot = sum(len(v[1]) for v in P.MUSEUM.values())
    nx = next((k for k in sorted(P.MUSEUM_GIFTS) if k > len(st["mus"])), None)
    r = [kv(["Parça", "%d / %d" % (len(st["mus"]), tot), len(st["mus"]) / float(tot)], ["Sıradaki hediye", "%d parçada" % nx if nx else "hepsi alındı"])]
    for k, (n, ls) in P.MUSEUM.items():
        r.append(h("%s  %d / %d" % (n, sum(1 for i in ls if i in st["mus"]), len(ls))))
        for i in ls:
            if i in st["mus"]:
                r.append(row("%s  [color=a8f0a0]Sergide[/color]" % nm(i), "item:" + i))
            elif g.inventory.count(i):
                r.append(row("%s\n%s" % (nm(i), ITEMS[i].get("desc", "")), "item:" + i, [b("Bağışla", "hand", "donate", i, k="green")]))
            else:
                r.append(row("[color=b0a898]?  %s[/color]" % (P.MUS_HINT.get(i) or D.where_fish(i)), None))
    return "Derebahçe Müzesi", r


def pg_skill(g, arg, sel):
    r = [p("5. ve 10. seviyede birer yetenek seçersin. Seçim kalıcıdır.")]
    q = E.me(g)
    for k, (n, ic, a5, a10) in D.SKILLS.items():
        l = E.lv(g, k)
        x = q["xp"].get(k, 0)
        lo, hi = D.XP_LV[l], D.XP_LV[min(10, l + 1)]
        pk = q["pk"].get(k, [])
        t = "[b]%s[/b]  %d. seviye" % (n, l)
        for i in pk:
            y = (a5 + a10)[i]
            t += "\n[color=ffe08a]%s[/color]: %s" % y
        r.append(row(t, ic, (), 1.0 if l >= 10 else (x - lo) / float(max(1, hi - lo))))
        for need, ls, base in ((5, a5, 0), (10, a10, 2)):
            if l >= need and not any(i in pk for i in (base, base + 1)):
                r.append(p("%s yeteneğini seç:" % n))
                for i in (0, 1):
                    r.append(row("[b]%s[/b]\n%s" % ls[i], None, [b("Seç", "check", "perk", k, base + i, k="green")]))
    return "Ustalık", r


def pg_board(g, arg, sel):
    st = g.ever
    w = st["week"]
    r = []
    if w:
        r += [h("Haftanın görevi"), row("%s  [color=c8d8a0]%d / %d[/color]\nÖdül: %d Sikke ve Tarif Defteri" % (w["t"], min(w["n"], w["goal"]), w["goal"], w["c"]), "item:ev_book",
              [b("Ödülü al", "coin", "week", k="green")] if w["n"] >= w["goal"] and not w.get("done") else (), min(1.0, w["n"] / float(w["goal"])))]
        if w.get("done"):
            r.append(p("Bu haftanın ödülünü aldın."))
    r.append(h("Siparişler"))
    ls = [o for o in st["ord"] if not o.get("done")]
    if not ls:
        r.append(p("Bugün sipariş kalmadı. Yarın yenileri gelir."))
    for o in ls:
        x = P.PEOPLE[o["w"]]
        r.append(row("[b]%s[/b]  %s\nKalan %d gün · Ödül %d Sikke ve dostluk · Çantanda %d" % (
            "%d %s" % (o["n"], nm(o["i"])), x["name"], max(0, o["d"] - g.day), o["c"], g.inventory.count(o["i"])), "item:" + o["i"],
            [b("Teslim et", "check", "deliver", o["w"], k="green")] if g.inventory.count(o["i"]) >= o["n"] else ()))
    return "Kasaba Panosu", r


def pg_cal(g, arg, sel):
    from .. import seasons as S
    from .calendar43 import MONTHS
    _y, m, d, _q = g.date()
    last = S.SEASON_DAYS // 3
    r = [kv(["Bugün", g.date_text()], ["Mevsim", S.SEASON_NAMES[g.season]], ["Ay", "%d gün" % last])]
    r.append(h("Şenlikler (ayın son günü, 9.00-20.00)"))
    for k in sorted(P.FESTS, key=lambda k: ((k - m) % 12, k)):
        f = P.FESTS[k]
        left = ((k - m) % 12) * last + last - d
        r.append(row("[b]%s[/b]  %d %s%s\n%s" % (f[1], last, MONTHS[k], " · [color=ffe08a]Bugün![/color]" if left == 0 else " · %d gün sonra" % left, f[4]),
                     "item:" + P.FEST_SHOP[f[0]][0]))
    r.append(h("Doğum günleri"))
    ls = sorted(P.PEOPLE, key=lambda k: ((P.PEOPLE[k]["bday"][0] - m) % 12, P.PEOPLE[k]["bday"][1]))
    r += [p("%s: %s%s" % (E.bday_text(k), P.PEOPLE[k]["name"], "  (bugün!)" if E.bday(g, k) else "")) for k in ls]
    return "Takvim", r


# ---------------------------------------------------------------------------------------- yerler
def pg_build(g, k, sel):
    if k not in D.BUILD:
        return "Yapı", []
    l = g.ever["b"].get(k, 0)
    r = [bld_row(g, k)]
    st = g.ever
    if k == "house":
        r.append(btns(b("Uyu", "bed", "sleep", k="green")))
        if l >= 2:
            r.append(h("Mutfak"))
            q = E.me(g)
            for d, v in P.DISHES.items():
                if d in q["rec"]:
                    ok = all(g.inventory.count(i) >= n for i, n in v[3].items())
                    r.append(row("[b]%s[/b]\n%s" % (v[0], ", ".join("%d %s" % (n, nm(i)) for i, n in v[3].items())), "item:" + d,
                                 [b("Pişir", "fire", "cook", d, k="green")] if ok else ()))
            r.append(p("Bildiğin tarif: %d / %d. Kasabalılar ve Tarif Defteri öğretir." % (len(q["rec"]), len(P.DISHES))))
        else:
            r.append(p("2. seviyede mutfak açılır."))
    elif k in ("coop", "barn") and l:
        r.append(btns(b("Besle", "food", "feed", k, k="green"), b("Temizle", "sparkle", "clean", k)))
        r += [live_row(g, a) for a in E.live_in(g, k)]
    elif k == "silo":
        r += [kv(["Kuru Ot", "%d / %d" % (st["hay"], D.B_CAP["silo"][l]), st["hay"] / float(D.B_CAP["silo"][l])], ["Çantanda", "%d" % g.inventory.count("ev_hay")]),
              btns(b("Hepsini koy", "bag", "hay", k="green")), p("Orakla biçtiğin uzun otlar Kuru Ot olarak buraya gelir.")]
    elif k == "hatch" and l:
        r.append(kv(["Kuluçka", "%d / %d" % (len(st["inc"]), D.B_CAP["hatch"][l])]))
        r += [p("%s: %d gün kaldı" % (D.LIVE[q[0]][0], max(1, q[1]))) for q in st["inc"]]
        for i, kd in E.EGG_OF.items():
            if g.inventory.count(i):
                r.append(row("%s\n%s yavrusu%s" % (nm(i), D.LIVE[kd][0], " için 3 tane" if kd == "rabbit" else ""), "item:" + i, [b("Isıt", "fire", "inc", i, k="green")]))
    elif k == "pond" and l:
        if st["pond"]:
            r.append(row("[b]%s[/b]\nHavuzda %d balık birikti (en çok 8)" % (nm(st["pond"]), st["pondn"]), "item:" + st["pond"],
                         [b("Topla", "hand", "pond_take", k="green")] if st["pondn"] else (), st["pondn"] / 8.0))
        r.append(h("Havuza balık bırak"))
        fs = [i for i in dict.fromkeys(s[0] for s in g.inventory.slots if s) if E.cat_of(i) == "fish" and i[5:] not in D.LEGEND]
        r += [row(nm(i), "item:" + i, [b("Bırak", "hand", "pond_set", i)]) for i in fs] or [p("Çantanda balık yok.")]
    elif k == "well" and l:
        r.append(btns(b("Sulama Kabı'nı doldur", "drop", "fill", k="green"), b("Su iç", "drop", "drink")))
    return D.BUILD[k][0], r


def sellable(g):
    return [(i, s) for i, s in enumerate(g.inventory.slots) if s and E.cat_of(s[0])]


def pg_sell(g, arg, sel):
    r = [p("Koyduklarının parası ertesi sabah kesene gelir. Kalite ve pazar fiyatı değiştirir."),
         kv(*[[P.MARKET[c], "%%%d" % round(v * 100)] for c, v in g.ever["mk"].items() if c != "wild"])]
    mine = [(i, x) for i, x in enumerate(g.ever["bin"]) if x[3] == E.who(g)]
    if mine:
        r.append(h("Kutuda: %d Sikke" % sum(E.price(g, x[0], x[2]) * x[1] for _i, x in mine)))
        r += [row("%d %s%s" % (x[1], (D.Q_NAMES[x[2]] + " ") if x[2] else "", nm(x[0])), "item:" + x[0], [b("Geri al", "hand", "unbin", i)]) for i, x in mine]
    r.append(h("Çantan"))
    ls = sellable(g)
    for i, s in ls:
        q = E.slot_q(s)
        r.append(row("[b]%s%s[/b]  %d tane\nTanesi %d Sikke" % ((D.Q_NAMES[q] + " ") if q else "", nm(s[0]), s[1], E.price(g, s[0], q)), "item:" + s[0],
                     [b("1 tane", "coin", "bin", i, 1), b("Hepsi", "coin", "bin", i, 999, k="green")]))
    if not ls:
        r.append(p("Çantanda satılacak ürün yok."))
    return "Satış Kutusu", r


def pg_shop(g, k, sel):
    if k not in P.SHOPS:
        return "Dükkân", []
    n, who = P.SHOPS[k]
    ok, why = E.open_now(g, k)
    r = [row("[b]%s[/b]\n%s" % (P.PEOPLE[who]["name"], "\"Hoş geldin! Neye bakmıştın?\"" if ok else why), npc_ic(who)), kv(["Kesen", "%d Sikke" % E.coins(g)])]
    if k == "topluluk":
        return n, [row("Odaları görmek için", None, [b("Aç", "flag", "tab", "topluluk", k="green")])]
    if k == "muze":
        return n, [row("Koleksiyonu görmek için", None, [b("Aç", "relic", "tab", "muze", k="green")])]
    if k == "hayvan":
        r.append(h("Hayvanlar"))
        for a in E.shop_animals(g):
            q = D.LIVE[a]
            r.append(row("[b]%s[/b]  %d Sikke\n%s gerekir (%d / %d) · %s, %s" % (q[0], q[2], D.BUILD[q[1]][0], len(E.live_in(g, q[1])), E.cap(g, q[1]), nm(q[3]),
                         "her gün" if q[4] == 1 else "%d günde bir" % q[4]), spr_live(a, q[6][0][0]), [b("Al", "coin", "buyan", a, k="green")] if ok else ()))
        r.append(h("Malzeme"))
    f = .9 if E.hearts(g, who) >= 6 else 1.0
    if f < 1:
        r.append(p("6 kalplik dostuna %10 indirim."))
    for i, (it, c, left) in enumerate(g.ever["shop"].get(k) or ()):
        if it not in ITEMS:
            continue
        r.append(row("[b]%s[/b]  %d Sikke%s\nÇantanda %d" % (nm(it), max(1, int(round(c * f))), "" if left >= 99 else "  · [color=ffe08a]Bugüne özel, %d tane[/color]" % left,
                     g.inventory.count(it)), "item:" + it, [b("1 al", "coin", "buy", k, i, 1, k="green"), b("5 al", "coin", "buy", k, i, 5)] if ok and left else ()))
    if k == "marangoz":
        r.append(row("Çiftlik yapıları", None, [b("Aç", "hammer", "tab", "yapilar", k="green")]))
    return n, r


def pg_fest(g, arg, sel):
    f, s = E.fest_today(g), E.fstate(g)
    if not f:
        return "Meydan Sahnesi", [p("Bugün şenlik yok. Şenlikler her ayın son günü kurulur."), row("Takvime bak", None, [b("Aç", "clock", "tab", "takvim", k="green")])]
    r = [p(f[4])]
    if not E.fest_open(g):
        r.append(p("Şenlik 9.00-20.00 arası sürer."))
    me = s["in"].get(E.who(g))
    r.append(h("Yarışma"))
    if me:
        r.append(p("Yarıştırdığın: %s" % me["n"]))
        r += [row("%d. %s" % (i + 1, "[color=ffe08a][b]Sen[/b][/color]" if n == "Sen" else n), None, (), v / float(max(1, me["rows"][0][1]))) for i, (n, v) in enumerate(me["rows"])]
    elif f[2] in ("animal", "fish", "harvest", "gift"):
        t = {"animal": "En bakımlı hayvanın yarışır.", "fish": "Bugün tuttuğun en büyük balık yarışır.", "harvest": "Bu ayki hasadın sayılır.",
             "gift": "Bugün verdiğin hediyeler sayılır."}[f[2]]
        r.append(row(t, None, [b("Katıl", "flag", "compete", k="green")]))
    else:
        ls = [(i, q) for i, q in enumerate(g.inventory.slots) if q and E.fits(f[2], q[0])]
        r.append(p("Göstereceğin ürünü seç. Yarışan ürün jüride kalır." if ls else "Çantanda bu yarışmaya uygun bir şey yok."))
        r += [row("%s%s" % ((D.Q_NAMES[E.slot_q(q)] + " ") if E.slot_q(q) else "", nm(q[0])), "item:" + q[0], [b("Göster", "flag", "compete", i, k="green")]) for i, q in ls]
    bs = s["best"].get(E.who(g), [0, 0])
    r += [h("Oyun: " + f[3]), row("%d saniyede meydana saçılan 12 işareti topla.\nEn iyin %d · Kalan hak %d" % (E.GAME_T, bs[0], 3 - bs[1]), None,
          [b("Başlat", "play", "game", k="green")] if bs[1] < 3 else ())]
    r.append(h("Şenlik Dükkânı: %d madalyan var" % g.inventory.count("ev_medal")))
    for i, c in (P.FEST_SHOP[f[0]],) + P.FEST_EXTRA:
        r.append(row("[b]%s[/b]  %d madalya\n%s" % (nm(i), c, ITEMS[i].get("desc", "")), "item:" + i, [b("Al", "trophy", "fbuy", i, c, k="green")]))
    return f[1], r


def pg_machine(g, oid, sel):
    o = g.world.objects.get(oid)
    if o is None or o["kind"] not in D.MACH:
        return "Makine", [p("Makine kaldırılmış.")]
    q, d = D.MACH[o["kind"]], o["data"]
    l = d.get("lv", 0)
    farm = g.mode == E.MODE                                  # yükseltme yalnız modda (kullanıcı: "Yükseltme olmasın")
    r = [row("[b]%s[/b]%s\n%s\nBir seferde %d ürün" % (nm(o["kind"]), "  %d. seviye" % (l + 1) if farm else "", q[4], D.MACH_CAP[l]), "item:" + o["kind"])]
    if d.get("n"):
        t = E.recipe(o["kind"], d["in"])
        v = min(1.0, (g.play_time - d["t0"]) / max(1.0, d["dur"]))
        r.append(row("%d %s → %s\n%s" % (d["n"], nm(d["in"]), nm(t[0]), E.m_left(g, o)), "item:" + t[0], [b("Al", "hand", "mtake", oid, k="green")] if v >= 1 else (), v))
    else:
        r.append(h("Koyabileceklerin"))
        ls = [i for i in dict.fromkeys(s[0] for s in g.inventory.slots if s) if E.recipe(o["kind"], i)]
        for i in ls:
            t = E.recipe(o["kind"], i)
            r.append(row("[b]%s[/b]  %d tane\n%d %s, %d saat" % (nm(i), g.inventory.count(i), t[1], nm(t[0]), t[2]), "item:" + i, [b("Koy", "hand", "mput", oid, i, k="green")]))
        if not ls:
            r.append(p("Çantanda bu makineye uygun bir şey yok."))
    if farm and l < 2:
        c, mats = D.MACH_UP[l + 1]
        r.append(row("Yükselt: %%%d daha hızlı, %d ürün\n[color=c8d8a0]%s[/color]" % (round(D.MACH_SPEED[l + 1] * 100 - 100), D.MACH_CAP[l + 1], cost(c, mats)), None,
                     [b("Yükselt", "hammer", "mup", oid)]))
    return nm(o["kind"]), r


def pg_lift(g, arg, sel):
    r = [p("Maden Odası açıldığı için asansör çalışıyor.")]
    for i in range(0, 6):
        if i == g.depth:
            r.append(p("%s: buradasın" % ("Yüzey" if not i else "%d. kat" % i)))
        elif i <= g.ever["deep"] or i == 0:
            r.append(row("Yüzey" if not i else "%d. kat" % i, None, [b("Git", "pickaxe", "lift", i, k="green")]))
    return "Maden Asansörü", r


PAGES = {"ciftlik": pg_farm, "yapilar": pg_builds, "hayvanlar": pg_live, "hayvan": pg_animal, "kasaba": pg_town, "kisi": pg_person, "topluluk": pg_hall, "muze": pg_museum,
         "ustalik": pg_skill, "pano": pg_board, "takvim": pg_cal, "yapi": pg_build, "satis": pg_sell, "dukkan": pg_shop, "senlik": pg_fest, "makine": pg_machine,
         "asansor": pg_lift}


# ---------------------------------------------------------------------------------------- istekler
def _a(name, every=False):
    def d(fn):
        def run(g, *args):
            if not E.on(g) and not (every and g.mode != E.MODE and not getattr(g, "is_client", False)):
                return None
            try:
                return fn(g, *args)
            except (KeyError, IndexError, TypeError, ValueError):
                return None                                    # misafirden bozuk istek
        act(K, name)(run)
        return fn
    return d


_a("up")(lambda g, k: E.upgrade(g, k) if k in D.BUILD else None)
_a("feed")(lambda g, k: E.feed_all(g, k))
_a("clean")(lambda g, k: E.clean_all(g, k))
_a("breed")(lambda g, i: E.breed(g, E.by_id(g, i)))
_a("heal")(lambda g, i: E.heal_live(g, E.by_id(g, i)))
_a("pet")(lambda g, i: E.pet_live(g, E.by_id(g, i)))
_a("take")(lambda g, i: E.take_product(g, E.by_id(g, i)))
_a("inc")(lambda g, i: E.incubate(g, i))
_a("pond_set")(lambda g, i: E.pond_set(g, i))
_a("pond_take")(lambda g: E.pond_take(g))
_a("bundle")(lambda g, r, i: E.bundle_put(g, r, i))
_a("donate")(lambda g, i: E.donate(g, i) if any(i in v[1] for v in P.MUSEUM.values()) else None)
_a("deliver")(lambda g, k: E.deliver(g, k).split("  [")[0])
_a("week")(lambda g: E.week_take(g))
_a("bin")(lambda g, i, n: E.put_bin(g, int(i), max(1, int(n))))
_a("unbin")(lambda g, i: E.take_bin(g, int(i)))
_a("buy")(lambda g, k, i, n: E.buy(g, k, int(i), min(20, int(n))))
_a("buyan")(lambda g, k: E.buy_animal(g, k) if k in E.shop_animals(g) and E.open_now(g, "hayvan")[0] else None)
_a("compete")(lambda g, i=None: E.compete(g, i))
_a("game")(lambda g: E.game_start(g))
_a("fbuy")(lambda g, i, c: E.fest_buy(g, i, c))
_a("cook")(lambda g, d: E.cook(g, d))


@_a("brush")
def _brush(g, i):
    a = E.by_id(g, i)
    a["c"] = 100
    return "%s tertemiz oldu." % a["n"]


@_a("name")
def _name(g, s):
    a = E.by_id(g, g.__dict__.get("_ev_name", 0))
    if a and s.strip():
        a["n"] = s.strip()[:14]


@_a("sell")
def _sell(g, i):
    a = E.by_id(g, i)
    c = sell_live_price(a)
    g.ever["an"].remove(a)
    E.earn(g, c)
    return "%s yeni evine gitti. %d Sikke kazandın." % (a["n"], c)


@_a("gate")
def _gate(g):
    g.ever["out"] = not g.ever["out"]
    return "Hayvanlar gündüz otlağa çıkacak." if g.ever["out"] else "Hayvanlar içeride kalacak."


@_a("hay")
def _hay(g):
    c = D.B_CAP["silo"][g.ever["b"].get("silo", 0)]
    n = min(c - g.ever["hay"], g.inventory.count("ev_hay"))
    if n <= 0:
        return "Depo dolu." if g.ever["hay"] >= c else "Çantanda Kuru Ot yok."
    g.inventory.remove("ev_hay", n)
    g.ever["hay"] += n
    return "%d Kuru Ot kondu." % n


@_a("perk")
def _perk(g, k, i):
    i = int(i)
    q = E.me(g)["pk"].setdefault(k, [])
    base = 0 if i < 2 else 2
    if E.lv(g, k) < (5 if base == 0 else 10) or any(x in q for x in (base, base + 1)) or not 0 <= i < 4:
        return None
    q.append(i)
    return "Yetenek seçildi: %s" % (D.SKILLS[k][2] + D.SKILLS[k][3])[i][0]


@_a("mput", True)
def _mput(g, oid, i):
    return E.m_load(g, g.world.objects[oid], i)


@_a("mtake", True)
def _mtake(g, oid):
    o = g.world.objects[oid]
    if E.m_ready(g, o):
        E.m_take(g, o)


@_a("mup")
def _mup(g, oid):
    o = g.world.objects[oid]
    l = o["data"].get("lv", 0)
    if l >= 2 or o["kind"] not in D.MACH:
        return None
    e = E.pay(g, *D.MACH_UP[l + 1])
    if e:
        return e
    o["data"]["lv"] = l + 1
    E._dirty(g, o)
    g.sound("build")
    return "%s %d. seviye oldu." % (nm(o["kind"]), l + 2)


@_a("lift")
def _lift(g, d):
    d = int(d)
    if "maden" not in g.ever["open"] or not 0 <= d <= min(5, g.ever["deep"]) or d == g.depth:
        return None
    g.change_depth(d, *M.HOLES[max(0, d - 1)])
    return "close!"


@_a("sleep")
def _sleep(g):
    o = g.surface.obj_at(*D.BUILD["house"][2])
    if o is None or g.depth or abs(g.player.x / 32.0 - o["tx"]) > 8 or abs(g.player.y / 32.0 - o["ty"]) > 8:
        return "Uyumak için evinin yanında ol."
    if g.sleep(o) and g.ever["b"].get("house", 1) >= 4:
        g.player.health = min(getattr(g.player, "max_health", 100.0), g.player.health + 30)
    return "close!"


@_a("fill")
def _fill(g):
    n = 0
    for s in g.inventory.slots:
        if s and s[0] == "watering_can":
            s[2] = ITEMS["watering_can"]["durability"]
            n += 1
    return "Sulama Kabı doldu." if n else "Çantanda Sulama Kabı yok."


@_a("drink")
def _drink(g):
    g.drink_from_well()
