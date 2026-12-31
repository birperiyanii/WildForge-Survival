"""1.0.0.4.4 mod pencereleri (kullanıcı 2026-12-31: "Mod yüklerken neden yeni bir harita, yeni bir arayüz ... ekleyemiyoruz",
"İkisi de eklensin"). Mod yine kod çalıştırmaz: pencere başlık, yazı, resim, liste ve düğmelerden oluşan veridir.
Düğmelerin yapabildikleri burada sayılıdır: eşya alıp vermek, tarif öğretmek, sayfa ya da pencere değiştirmek, kapatmak."""
import re

from ..items import ITEMS

MAX_WINDOWS, MAX_PAGES, MAX_ROWS, MAX_BUTTONS, MAX_ITEMS = 8, 12, 24, 6, 6
TITLE, TEXT, ROW_TEXT, BUTTON = 40, 800, 160, 28
LIMITS = ("once", "daily")
_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")


# ====================================================================== denetim (validate_manifest çağırır)
def check(rows, mod_id, item_of, recipe_ids, creature_ids, npc_names):
    """Son söz: biçimi ve sınırları denetler, yalnız bilinen alanları alır. item_of(değer) -> kimlik ya da None."""
    from ..mods import ModError, _text, _look
    from ..entities import SPECS
    from ..npcs import PROFS

    def bad(t):
        raise ModError("Mod penceresi: " + t)

    def ident(v, seen):
        if not isinstance(v, str) or not _ID.fullmatch(v) or v in seen:
            bad("kimlik geçersiz ya da yineleniyor")
        seen.add(v)
        return v

    def image(v):
        if not v:
            return {}
        if not isinstance(v, dict):
            bad("resim geçersiz")
        if v.get("item"):
            i = item_of(v["item"])
            return {"item": i} if i else bad("resimdeki eşya yok")
        if v.get("creature"):
            c = str(v["creature"])
            if c not in SPECS and c not in creature_ids or ":" in c and c not in creature_ids:
                bad("resimdeki canlı yok")
            return {"creature": c}
        return {k: q for k, q in _look(v).items() if k in ("pixels", "palette")}

    def bundle(v, what):
        if not isinstance(v, dict) or not 1 <= len(v) <= MAX_ITEMS:
            bad("%s eşyaları geçersiz (en çok %d çeşit)" % (what, MAX_ITEMS))
        out = {}
        for k, n in v.items():
            i = item_of(k)
            if i is None or not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 99:
                bad("%s eşyası ya da sayısı geçersiz" % what)
            out[i] = n
        return out

    def act(v, pages, wins):
        if not isinstance(v, dict):
            bad("düğme geçersiz")
        out = {"text": _text(v.get("text"), "Düğme yazısı", BUTTON, True)}
        for k, w in (("take", "alınan"), ("give", "verilen")):
            if v.get(k):
                out[k] = bundle(v[k], w)
        if v.get("learn"):
            if not isinstance(v["learn"], list) or any(r not in recipe_ids for r in v["learn"]):
                bad("öğretilen tarif bu modda yok")
            out["learn"] = list(dict.fromkeys(v["learn"]))
        if v.get("page"):
            out["page"] = v["page"] if v["page"] in pages else bad("gidilen sayfa yok")
        if v.get("window"):
            out["window"] = v["window"] if v["window"] in wins else bad("açılan pencere yok")
        if v.get("close") is True:
            out["close"] = True
        if v.get("limit"):
            out["limit"] = v["limit"] if v["limit"] in LIMITS else bad("sınır once ya da daily olmalı")
        if len(out) == 1:
            bad("\"%s\" düğmesinin yaptığı bir iş yok" % out["text"])
        return out

    if not isinstance(rows, list) or not 1 <= len(rows) <= MAX_WINDOWS or any(not isinstance(w, dict) for w in rows):
        bad("en çok %d pencere olabilir" % MAX_WINDOWS)
    wins = {w.get("id") for w in rows}
    safe, seen = [], set()
    for w in rows:
        out = {"id": ident(w.get("id"), seen), "name": _text(w.get("name"), "Pencere adı", TITLE, True)}
        o = w.get("open") or {}
        if not isinstance(o, dict) or len(o) > 1:
            bad("açılışı geçersiz")
        if o.get("item"):
            i = item_of(o["item"])
            if i is None or not i.startswith(mod_id + ":"):
                bad("yalnız bu modun eşyasıyla açılabilir")
            out["open"] = {"item": i}
        elif o.get("prof"):
            out["open"] = {"prof": o["prof"]} if o["prof"] in PROFS else bad("açan köylünün mesleği yok")
        elif o.get("npc"):
            out["open"] = {"npc": o["npc"]} if o["npc"] in npc_names else bad("açan köylü bu modda yok")
        elif o.get("key") is True:
            out["open"] = {"key": True}
        else:
            out["open"] = {}
        out["icon"] = image(w.get("icon"))
        pages = w.get("pages")
        if not isinstance(pages, list) or not 1 <= len(pages) <= MAX_PAGES or any(not isinstance(p, dict) for p in pages):
            bad("1 ile %d arası sayfa olmalı" % MAX_PAGES)
        ids, got = {p.get("id") for p in pages}, set()
        out["pages"] = []
        for p in pages:
            q = {"id": ident(p.get("id"), got), "name": _text(p.get("name"), "Sayfa adı", TITLE, True),
                 "text": _text(p.get("text", ""), "Sayfa yazısı", TEXT), "image": image(p.get("image")), "rows": [], "buttons": []}
            if len(p.get("rows") or ()) > MAX_ROWS or len(p.get("buttons") or ()) > MAX_BUTTONS:
                bad("bir sayfada en çok %d satır ve %d düğme olabilir" % (MAX_ROWS, MAX_BUTTONS))
            for r in p.get("rows") or ():
                if not isinstance(r, dict):
                    bad("liste satırı geçersiz")
                q["rows"].append({"text": _text(r.get("text", ""), "Satır yazısı", ROW_TEXT), "image": image(r.get("image")),
                                  "act": act(r["act"], ids, wins) if r.get("act") else None})
            q["buttons"] = [act(b, ids, wins) for b in p.get("buttons") or ()]
            out["pages"].append(q)
        out["menu"] = w.get("menu") is True
        safe.append(out)
    return safe


# ====================================================================== serbest yazılmışı düzeltme (modfile43.tidy çağırır)
def tidy(rows, mid, local, creatures, npcs, recipes):
    """Yapay zekânın yazdığı pencereyi check'in istediği biçime getirir. local: {küçük ad: kimlik}; tariflere hidden işler."""
    from ..mods import ModError
    from ..v1043.modfile43 import find, low, slug, _clamp, _list, _art, _index
    npc_names = {low(n["name"]): n["name"] for n in npcs}
    cre = {low(c["name"]): "%s:%s" % (mid, c["id"]) for c in creatures}
    ours = set(local.values())

    def item(v):
        i = find("item", v, local)
        return "%s:%s" % (mid, i) if i in ours else i

    def image(v):
        if not v:
            return {}
        if isinstance(v, dict):
            if v.get("pixels"):
                out = {}
                _art(v, out)
                return {k: out[k] for k in ("pixels", "palette") if k in out}
            v = v.get("item") or v.get("creature") or v.get("look")
        if low(v) in cre:
            return {"creature": cre[low(v)]}
        try:
            return {"item": item(v)}
        except ModError:
            pass
        ix = _index()
        if low(v) in ix["animal"] or v in ix["ids"]["animal"]:
            return {"creature": find("animal", v)}
        raise ModError("Penceredeki \"%s\" resmi için oyunda ya da modda böyle bir eşya veya canlı yok" % str(v)[:40])

    def bundle(v):
        if isinstance(v, str):
            v = {v: 1}
        if isinstance(v, list):
            v = {(n.get("item") or n.get("name")) if isinstance(n, dict) else n:
                 n.get("n", n.get("count", 1)) if isinstance(n, dict) else 1 for n in v}
        out = {}
        for k, n in list((v or {}).items())[:MAX_ITEMS]:
            out[item(k)] = _clamp(n, 1, 99, 1, True)
        return out

    def names(xs, what):
        """[{id,name}] -> {küçük ad ya da kimlik: kimlik}, kimlikler yinelenmeden."""
        ids, ix = [], {}
        for i, x in enumerate(xs):
            nm = str(x.get("name") or x.get("title") or x.get("id") or "%s %d" % (what, i + 1)).strip()[:TITLE]
            pid = x["id"] if isinstance(x.get("id"), str) and _ID.fullmatch(x["id"]) else slug(nm)
            while pid in ids:
                pid += "_2"
            ids.append(pid)
            ix.setdefault(low(nm), pid)
            ix.setdefault(low(x.get("id") or nm), pid)
            ix.setdefault(pid, pid)
            x["_"] = (pid, nm)
        return ix

    def ref(v, ix, what):
        k = low(v)
        if k in ix or slug(v) in ix:
            return ix.get(k) or ix[slug(v)]
        raise ModError("Düğmenin gittiği \"%s\" adlı %s yazılmamış" % (str(v)[:40], what))

    def act(b, pages, wins, dflt=""):
        out = {"text": str(b.get("text") or b.get("name") or dflt).strip()[:BUTTON]}
        for k in ("take", "give"):
            if b.get(k):
                q = bundle(b[k])
                if q:
                    out[k] = q
        ln = b.get("learn")
        if ln:
            got = []
            for x in [ln] if isinstance(ln, str) else ln:
                hit = [r for r in recipes if r["id"] == x]
                if not hit:
                    o = find("item", x, local)
                    hit = [r for r in recipes if r["out"] == o]
                if not hit:
                    raise ModError("Öğretilecek \"%s\" tarifi bu modda yazılmamış" % str(x)[:40])
                for r in hit:
                    r["hidden"] = True                       # öğrenilene kadar Üretim'de görünmez
                    got.append(r["id"])
            out["learn"] = list(dict.fromkeys(got))
        if b.get("page"):
            out["page"] = ref(b["page"], pages, "sayfa")
        if b.get("window"):
            out["window"] = ref(b["window"], wins, "pencere")
        if b.get("close") in (True, "true", "evet"):
            out["close"] = True
        lim = low(b.get("limit") or "")
        if lim:
            out["limit"] = "daily" if lim in ("daily", "günde bir", "günlük", "her gün", "day") else "once"
        if not out["text"]:
            out["text"] = "Takas et" if out.get("take") and out.get("give") else "Al" if out.get("give") else \
                "Ver" if out.get("take") else "Öğren" if out.get("learn") else "Aç" if len(out) > 1 else ""
        if len(out) == 1:
            if low(out["text"]) in ("kapat", "çık", "çıkış", "tamam", "bitti", "kapa"):
                out["close"] = True
            else:
                raise ModError("Penceredeki \"%s\" düğmesinin ne yapacağı yazılmamış" % (out["text"] or "adsız"))
        return out

    src = _list(rows, "Pencereler")
    if len(src) > MAX_WINDOWS:
        raise ModError("Bir modda en çok %d pencere olabilir" % MAX_WINDOWS)
    wix = names(src, "Pencere")
    out, linked = [], set()
    for w in src:
        wid, nm = w["_"]
        o, op = w.get("open"), {}
        if isinstance(o, dict):
            if o.get("key") or low(o.get("type") or "") in ("tuş", "key"):
                o = True
            else:
                o = o.get("item") or o.get("npc") or o.get("prof") or o.get("villager")
        if o is True or isinstance(o, str) and low(o) in ("tuş", "düğme", "key", "button", "ekran"):
            op = {"key": True}
        elif o:
            if low(o) in local or o in ours:
                op = {"item": "%s:%s" % (mid, local.get(low(o), o))}
            elif low(o) in npc_names:
                op = {"npc": npc_names[low(o)]}
            else:
                try:
                    op = {"prof": find("prof", o)}
                except ModError:
                    raise ModError("%s penceresini açacak \"%s\" bulunamadı. open alanına bu moddaki bir eşyanın adını, "
                                   "bir köylü mesleğini ya da tuş yaz" % (nm, str(o)[:40]))
        pages = _list(w.get("pages"), "Sayfalar")
        if not pages:                                        # tek sayfalık pencerede sayfa yazılmayabilir
            pages = [{k: w[k] for k in ("text", "image", "list", "rows", "buttons") if k in w}]
            pages[0]["name"] = nm
        pages = [dict(p) for p in pages[:MAX_PAGES]]
        pix = names(pages, "Sayfa")
        safe = []
        for p in pages:
            pid, pn = p["_"]
            rs = []
            for r in _list(p.get("list") or p.get("rows"), "Liste")[:MAX_ROWS]:
                b = r.get("act") if isinstance(r.get("act"), dict) else dict(r, text=r.get("button") or "")
                has = any(b.get(k) for k in ("take", "give", "learn", "page", "window", "close"))
                rs.append({"text": str(r.get("text") or r.get("name") or "").strip()[:ROW_TEXT], "image": image(r.get("image")),
                           "act": act(b, pix, wix) if has else None})
            bs = [act(b, pix, wix) for b in _list(p.get("buttons"), "Düğmeler")[:MAX_BUTTONS]]
            for b in bs + [r["act"] for r in rs if r["act"]]:
                if b.get("window"):
                    linked.add(b["window"])
            safe.append({"id": pid, "name": pn, "text": str(p.get("text") or "").strip()[:TEXT], "image": image(p.get("image")),
                         "rows": rs, "buttons": bs})
        links = any(b.get("page") for p in safe for b in p["buttons"] + [r["act"] or {} for r in p["rows"]])
        out.append({"id": wid, "name": nm, "open": op, "icon": image(w.get("icon")), "pages": safe,
                    "menu": bool(w["menu"]) if "menu" in w else len(safe) > 1 and not links})
    for w in out:
        if not w["open"] and w["id"] not in linked:          # hiçbir yerden açılmayan pencereye tuş verilir
            w["open"] = {"key": True}
    return out


# ====================================================================== oyunda
def windows(g):
    """{(mod, pencere): tanım} açık modlardan."""
    c = g.__dict__.get("_modwin44")
    if c is None or c[0] is not g.mods or c[1] != g.mods_off:
        c = g._modwin44 = (g.mods, set(g.mods_off),
                           {(m, w["id"]): w for m, man in g.active_mods().items() for w in man.get("windows", ())})
    return c[2]


def by_item(g, it):
    if not it or ":" not in it:
        return None
    return next((k for k, w in windows(g).items() if w["open"].get("item") == it), None)


def by_key(g):
    return [k for k, w in windows(g).items() if w["open"].get("key")]


def by_npc(g, npc):
    return [(k, w["name"]) for k, w in windows(g).items()
            if w["open"].get("prof") == npc.prof or w["open"].get("npc") == npc.name]


def page(g, key, pid=None):
    w = windows(g).get(key)
    if w is None:
        return None
    return next((p for p in w["pages"] if p["id"] == pid), w["pages"][0])


def action(g, key, pid, spot):
    """spot: ("r", sıra) liste satırı ya da ("b", sıra) düğme."""
    p = page(g, key, pid)
    if p is None:
        return None
    try:
        return p["rows"][spot[1]]["act"] if spot[0] == "r" else p["buttons"][spot[1]]
    except (IndexError, KeyError):
        return None


def need_name(i):
    from ..v1037.fixes import need_name as nn
    return nn(i)


def state(g):
    return g.__dict__.setdefault("modwin", {"used": {}, "learned": []})


def _tag(key, pid, spot):
    return "%s/%s/%s/%s%d" % (key[0], key[1], pid, spot[0], spot[1])


def why_not(g, key, pid, spot):
    """Düğme şimdi çalışmıyorsa nedeni, çalışıyorsa ''."""
    a, st = action(g, key, pid, spot), state(g)
    if a is None:
        return "Bu düğme artık yok."
    if getattr(g, "ghost", False) or g.dead:
        return "Şu an kullanılamaz."
    day = st["used"].get(_tag(key, pid, spot))
    if day is not None and a.get("limit"):
        if a["limit"] == "once":
            return "Bunu bir kez yapabilirsin."
        if day >= g.day:
            return "Yarın yeniden yapabilirsin."
    if a.get("learn") and not a.get("give") and all("%s:%s" % (key[0], r) in st["learned"] for r in a["learn"]):
        return "Bunu zaten biliyorsun."
    for i, n in (a.get("take") or {}).items():
        if g.inventory.count(i) < n:
            return "Eksik: %s (%d/%d)" % (need_name(i), g.inventory.count(i), n)
    return ""


def run(g, key, pid, spot):
    """Düğmeyi çalıştırır -> (oldu mu, yazı, nereye): nereye = {"page"|"window"|"close": ...}."""
    a = action(g, key, pid, spot)
    no = why_not(g, key, pid, spot)
    if no:
        return False, no, {}
    inv, said = g.inventory, []
    if a.get("take") or a.get("give"):
        both = [q for q in (inv, inv.__dict__.get("kit")) if q is not None]
        keep = [[list(s) if s else None for s in q.slots] for q in both]
        for i, n in (a.get("take") or {}).items():
            inv.remove(i, n)
        if a.get("give"):
            if not inv.can_add_all(a["give"]):
                for q, old in zip(both, keep):
                    q.slots[:] = old
                    q._changed()
                return False, "Çantanda yer yok.", {}
            for i, n in a["give"].items():
                inv.add(i, n)
            said.append(", ".join("+%d %s" % (n, ITEMS[i]["name"]) for i, n in a["give"].items()))
        else:
            said.append("Verdin: " + ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in a["take"].items()))
        g.sound("craft" if a.get("give") else "click")
    if a.get("learn"):
        st = state(g)
        new = ["%s:%s" % (key[0], r) for r in a["learn"] if "%s:%s" % (key[0], r) not in st["learned"]]
        if new:
            st["learned"] += new
            g._set_mods(g.mods, g.mods_off)
            said.append("Yeni tarif: " + ", ".join(dict.fromkeys(ITEMS[g.recipe_by_id[r]["out"]]["name"] for r in new
                                                                 if r in g.recipe_by_id)))
            g.sound("craft")
    if a.get("limit"):
        state(g)["used"][_tag(key, pid, spot)] = g.day
    return True, "  ·  ".join(said), {k: a[k] for k in ("page", "window", "close") if a.get(k)}


def install(Game):
    _sm = Game._set_mods

    def _set_mods(self, raw, off=()):
        _sm(self, raw, off)
        self.__dict__.pop("_modwin44", None)
        known = set((self.__dict__.get("modwin") or {}).get("learned") or ())
        gone = {"%s:%s" % (m, r["id"]) for m, man in self.active_mods().items() for r in man.get("recipes", ())
                if r.get("hidden")} - known
        if gone:                                             # öğrenilmemiş tarif Üretim'de görünmez
            self.recipes = [r for r in self.recipes if r["id"] not in gone]
            for r in gone:
                self.recipe_by_id.pop(r, None)
        for w in windows(self).values():
            it = w["open"].get("item")
            if it in ITEMS:
                ITEMS[it]["use"] = "modwin"
    Game._set_mods = _set_mods

    _us, _sl = Game.use_selected, Game.use_slot

    def use_selected(self):
        k = by_item(self, self.selected_item())
        if k is not None and not getattr(self, "ghost", False) and self.build is None:
            self.ui_request = ("modwin44", k)
            self.player.action_cd = 0.3
            return None
        return _us(self)
    Game.use_selected = use_selected

    def use_slot(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        k = by_item(self, s[0]) if s else None
        if k is not None and not getattr(self, "ghost", False):
            self.ui_request = ("modwin44", k)
            return True
        return _sl(self, idx)
    Game.use_slot = use_slot

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        q = self.__dict__.get("modwin")
        if q and (q["used"] or q["learned"]):
            d["modwin44"] = {"used": dict(q["used"]), "learned": list(q["learned"])}
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        q = data.get("modwin44")
        if isinstance(q, dict):
            g.modwin = {"used": {str(k): int(v) for k, v in (q.get("used") or {}).items() if isinstance(v, (int, float))},
                        "learned": [str(r) for r in q.get("learned") or ()]}
            if g.modwin["learned"]:
                g._set_mods(g.mods, g.mods_off)
        return g
    Game.from_save = classmethod(from_save)
