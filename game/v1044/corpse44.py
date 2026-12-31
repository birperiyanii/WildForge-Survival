"""1.0.0.4.4 ceset (kullanıcı 2026-12-31: "Varsayılan olarak ölünce cesedimiz kalsın", "Pencere açılsın", "Yalnız sahibi").

Cesetler dünya nesnesi değildir (kırılmaz, taşınmaz, suyla sürüklenmez, eşya sınırına girmez): g.corpses44 listesinde durur, kayda yazılır.
own: sahibin kalıcı kimliği ("host" ya da misafirin anahtarı); ad değişse de çalışır. Eşyalar yalnız Host'ta tutulur, misafire sayısı gider."""
import math
from ..world import TILE

REACH = 46
ROWS = 60
STAGES = (1.0, 3.0)                    # kullanıcı 01:04 "Böyle olsun": ilk 1 gün yatan karakter, 2. ve 3. gün iskelet, sonra mezar taşı
EMPTY_DAYS = 1                        # içinde eşya olmayan ceset ertesi gün kaybolur


def rows(g):
    return g.__dict__.setdefault("corpses44", [])


def key(g):
    a = g._cur_actor
    return "host" if a is None or a is g.host_actor else str(a.token or a.name)


def owner_name(g):
    a = g._cur_actor
    return str(getattr(a, "name", "") or "Oyuncu")[:24]


def mine(g, c):
    return bool(c.get("mine")) if getattr(g, "is_client", False) else c["own"] == key(g)


def now(g):
    return round(float(g.day) + float(g.time), 3)


def stage(g, c):
    """1 yatan karakter, 2 iskelet, 3 mezar taşı; eşyalar her aşamada içinde durur."""
    d = now(g) - c.get("t", c.get("day", g.day))
    return 1 if d < STAGES[0] else 2 if d < STAGES[1] else 3


def left(c):
    return c.get("n", 0) if "items" not in c else len(c["items"])


# ====================================================================== bırakma
def _spot(g, x, y):
    """Cesedin yeri: öldüğün nokta; duvarın içi ya da lavsa en yakın uygun kare. Suda olduğu yerde yüzer."""
    from ..world import DEEP, LAVA, WATER
    w = g.world
    tx, ty = int(x // TILE), int(y // TILE)

    def ok(cx, cy):
        t = w.tile_at(cx, cy)
        return t != LAVA and (t in (WATER, DEEP) or not w.tile_blocked(cx, cy))
    if ok(tx, ty):
        return x, y
    best = None
    for dy in range(-8, 9):
        for dx in range(-8, 9):
            d = dx * dx + dy * dy
            if (best is None or d < best[0]) and ok(tx + dx, ty + dy):
                best = (d, tx + dx, ty + dy)
    return ((best[1] + 0.5) * TILE, (best[2] + 0.5) * TILE) if best else (x, y)


def leave(g, items, worn=()):
    """items: çantadakiler; worn: [(ekipman yuvası, eşya)]. Takılı olanlar alınca yuvasına geri takılır (kullanıcı 2026-12-31)."""
    p = g.player
    x, y = _spot(g, p.x, p.y)
    q = rows(g)
    n = g.__dict__["corpse_id44"] = int(g.__dict__.get("corpse_id44", 0)) + 1
    c = {"id": n, "layer": int(getattr(g, "depth", 0)), "x": round(x, 1), "y": round(y, 1), "own": key(g), "name": owner_name(g),
         "look": dict(getattr(g, "look", None) or {}), "day": int(g.day), "t": now(g), "flip": bool(p.facing[0] < 0), "items": [["", list(s)] for s in items] + [[k, list(s)] for k, s in worn]}
    q.append(c)
    marks(g)
    return c


# ====================================================================== alma
def near(g, own=None):
    """Oyuncunun uzanabildiği en yakın ceset; kendi cesedi önce gelir."""
    p = g.player
    if p is None:
        return None
    best = None
    for c in rows(g):
        if c["layer"] != getattr(g, "depth", 0):
            continue
        m = mine(g, c)
        if own is not None and m != own:
            continue
        d = math.hypot(c["x"] - p.x, c["y"] - p.y)
        if d <= REACH and (best is None or (not m, d) < best[0]):
            best = ((not m, d), c)
    return best[1] if best else None


def by_id(g, cid):
    return next((c for c in rows(g) if c["id"] == cid), None)


def order(items):
    """Penceredeki sıra: önce ölürken takılı olanlar, sonra çantadakiler. [(sıra no, yuva adı, eşya)]"""
    return sorted(((i, e, s) for i, (e, s) in enumerate(items or ())), key=lambda q: (not q[1], q[0]))


def _give(g, e, s):
    """Bir eşyayı verir: takılı olan yuvası boşsa takılır, kalanı çantaya girer. Sığmayan miktarı döndürür."""
    if e and e in g.equipment and g.equipment[e] is None:
        g.equipment[e] = list(s)
        return 0
    return g.inventory.add_slot(s)


def take(g, c, idx=None):
    """idx None: Hepsini Al. Sığmayan cesette kalır; ceset boşalınca kendisi ve işareti kalkar."""
    rest, got = [], 0
    for i, (e, s) in enumerate(c["items"]):
        if idx is not None and i != idx:
            rest.append([e, s])
            continue
        k = _give(g, e, s)
        got += k < s[1]
        if k > 0:
            rest.append([e, [s[0], k] + list(s[2:])])
    c["items"] = rest
    g.inventory._changed()
    g.sound("pickup" if got else "deny")
    if rest:
        if idx is None:
            g.msg("Çantan doldu, %d eşya cesedinde kaldı." % len(rest), 3)
        elif not got:
            g.msg("Çantanda yer yok.", 2)
        return bool(got)
    rows(g).remove(c)
    marks(g)
    g.msg("Bütün eşyalarını geri aldın." if got else "Cesedinde eşya yoktu.", 2.5)
    return True


def in_reach(g, c):
    p = g.player
    return p is not None and c["layer"] == getattr(g, "depth", 0) and math.hypot(c["x"] - p.x, c["y"] - p.y) <= REACH * 1.7


def items_of(g, cid):
    """Penceredeki içerik (Host'ta kendisi, misafirde Host'tan gelen son hâl); ceset gittiyse ya da uzaktaysa None."""
    c = by_id(g, cid)
    if c is None or not in_reach(g, c):
        return None
    if "items" in c:
        return c["items"]
    v = g.__dict__.get("corpse_in44")
    return v[1] if v and v[0] == cid else []


def threat(g):
    """Önünde saldıracak düşman varken düğme Vur olarak kalır."""
    fx, fy = g.front_point(20)
    a = g.animals.nearest_to_point(fx, fy, 34)
    return a is not None and not a.pet and bool(getattr(a, "angry", 0) or a.spec.get("hostile"))


# ====================================================================== harita işareti (yalnız sahibinde)
def marks(g):
    if getattr(g, "is_guest_turn", False) or not hasattr(g, "map_markers"):
        return
    want = {c["id"]: c for c in rows(g) if left(c) and (c.get("mine") if getattr(g, "is_client", False) else c["own"] == "host")}
    keep = []
    for m in g.map_markers:
        if m["kind"] == "corpse":
            if want.pop(m.get("cid"), None) is None:
                if g.__dict__.get("active_marker") is m:
                    g.active_marker = None
                continue
        keep.append(m)
    for i, c in want.items():
        keep.append({"layer": c["layer"], "kind": "corpse", "tx": int(c["x"] // TILE), "ty": int(c["y"] // TILE), "label": "Cesedin", "cid": i})
    for m in keep:
        if m["kind"] == "corpse":
            m["icon"] = "ceset%d" % stage(g, next(c for c in rows(g) if c["id"] == m["cid"]))
    g.map_markers[:] = keep


def tidy(g):
    q = rows(g)
    gone = [c for c in q if not c["items"] and g.day > c["day"] + EMPTY_DAYS - 1]
    for c in gone:
        q.remove(c)


def install(Game):
    from ..net import sync43

    def _read(g):
        d, k = getattr(g, "depth", 0), key(g)
        out = [[c["id"], c["layer"], c["x"], c["y"], int(c["own"] == k), c["name"], c["look"], len(c["items"]), int(c["flip"]), c["t"]]
               for c in rows(g) if c["own"] == k or c["layer"] == d]
        return out[-ROWS:] or None

    def _write(g, v):
        from ..net.sync40 import clean_look
        g.corpses44 = [{"id": r[0], "layer": r[1], "x": r[2], "y": r[3], "mine": bool(r[4]), "name": str(r[5])[:24], "look": clean_look(r[6]),
                        "n": int(r[7]), "flip": bool(r[8]), "t": float(r[9])} for r in (v or ()) if isinstance(r, list) and len(r) == 10]
        marks(g)
    sync43.state("corpse44", _read, _write)

    def _readi(g):
        c = near(g, True)
        return [c["id"], c["items"]] if c is not None else None

    def _writei(g, v):
        g.corpse_in44 = v if isinstance(v, list) and len(v) == 2 else None
    sync43.state("corpsein44", _readi, _writei)

    @sync43.command("corpse_take")
    def corpse_take(g, cid, idx, kind):
        """idx -1: hepsi. kind: ekrandaki eşya; liste arada değiştiyse yanlış eşya alınmaz."""
        c = by_id(g, cid)
        if c is None or g.dead or not mine(g, c) or not in_reach(g, c):
            return False
        if idx == -1:
            return take(g, c)
        if not isinstance(idx, int) or not 0 <= idx < len(c["items"]) or c["items"][idx][1][0] != kind:
            return False
        return take(g, c, idx)
    sync43.window("corpse44", lambda g, arg: isinstance(arg, int))

    _in, _ca = Game.interact, Game.context_action

    def interact(self):
        p = self.player
        if not (self.dead or p.action_cd > 0 or getattr(self, "ghost", False) or self.ride or getattr(self, "is_client", False)) and rows(self):
            c = near(self)
            if c is not None and not threat(self):
                if mine(self, c):
                    p.action_cd = 0.4
                    self.interact_held = False
                    if c["items"]:
                        self.ui_request = ("corpse44", c["id"])          # sandık gibi pencere (kullanıcı 01:01)
                    else:
                        take(self, c)
                    return
                if self.find_target_object() is None and self.context_action() == "attack":
                    p.action_cd = 0.4
                    self.msg("Bu ceset %s adlı oyuncunun, eşyalarını yalnız o alabilir." % c["name"], 2.5)
                    return
        _in(self)

    def context_action(self):
        if self.player is not None and not self.dead and rows(self) and near(self, True) is not None and not threat(self):
            return "interact"
        return _ca(self)
    Game.interact, Game.context_action = interact, context_action

    _up = Game.update

    def _update(self, dt, *a, **k):
        r = _up(self, dt, *a, **k)
        if self.__dict__.get("corpses44"):
            q = [stage(self, c) for c in rows(self)] + [self.day]
            if q != self.__dict__.get("_st44c"):                          # yeni aşama: harita simgesi de değişir
                self._st44c = q
                if not getattr(self, "is_client", False):
                    tidy(self)
                marks(self)
        return r
    Game.update = _update

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        if rows(self):
            d["corpses44"] = [dict(c) for c in rows(self)]
            d["corpse_id44"] = self.__dict__.get("corpse_id44", 0)
        return d

    def from_save(cls, data):
        g = _fs(cls, data)
        good = []
        from ..items import ITEMS
        for c in data.get("corpses44") or ():
            try:
                good.append({"id": int(c["id"]), "layer": int(c["layer"]), "x": float(c["x"]), "y": float(c["y"]), "own": str(c["own"]),
                             "name": str(c.get("name", "Oyuncu")), "look": dict(c.get("look") or {}), "day": int(c.get("day", 1)),
                             "flip": bool(c.get("flip")), "t": float(c.get("t", c.get("day", 1))), "items": [[str(e), list(s)] for e, s in c["items"] if s and s[0] in ITEMS]})
            except (KeyError, TypeError, ValueError):
                continue
        if good:
            g.corpses44 = good
            g.corpse_id44 = max([int(data.get("corpse_id44", 0) or 0)] + [c["id"] for c in good])
        marks(g)
        return g
    Game._to_save, Game.from_save = _to_save, classmethod(from_save)
