"""1.0.0.4.1 çok oyunculu eşitlemesi: canlı madenler, sıcak bölge, yük taşıma ve köy pencereleri.

* Misafir maden arabasına biner ve vagon çeker: yön isteği girdi mesajındaki bakış yönünden okunur, yolculuğu Host yürütür.
* Konuşma, ticaret ve köy pencereleri: "vil" açık pencerenin verisi (köylü, köy, sakinler), "vres" isteklerin sonucu.
* Yük: X41_RPC. Hiçbiri Kivy kullanmaz; bilinmeyen alanlar eski sürümce yok sayılır."""

import math

from ..config import TILE
from ..items import ITEMS

X41_RPC = {"cargo_load": (str,), "cargo_move": (str,), "cargo_send": (str, int, int),
           "vil_open": (str, str), "vil_close": (), "vil_do": (int, str, str, str, int, int)}
OWN41 = ("_hot41",)
NPC_KEYS = ("id", "name", "prof", "vid", "friend", "trust", "pers", "age", "hist", "stock", "purse", "sold", "barter",
            "family", "friends", "met", "female", "home")
TALK_R = 7                              # köylüyle konuşma mesafesi (karo)
WHAT = ("talk", "trade_buy", "trade_sell", "trade_barter", "donate", "repair_village")


def install(Game):
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in OWN41 if k not in actors.PER_PLAYER)
    _new = Game._v110_new_guest

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            self._hot41 = None
        _new(self, actor, saved)
    Game._v110_new_guest = _v110_new_guest


# ====================================================================== Host
def ride_input(st, a, p):
    """Arabadaki misafirin yön isteği (HostSession._input). True: konumu Host yürütür."""
    if not st.get("ride"):
        a.ride_in = None
        return False
    a.ride_in = tuple(p.facing) if p.moving else None
    return True


def guest_tick(g, a, dt):
    """Misafirin zaman adımı (g.acting içinde)."""
    if g.ride:
        mx, my = getattr(a, "ride_in", None) or (0.0, 0.0)
        g._update_ride(dt, mx, my)
    if getattr(a, "drives_layer", False) and g.depth == 0:         # dünya sahibi yüzeyde değil: köyleri misafir işletir
        g.update_villages(dt)


def _vid_near(g, vid, extra=8):
    from ..village_life import V_RADIUS
    lay = g.lay_of(vid) if vid in g.vstates else None
    if not lay or g.depth:
        return False
    p = g.player
    return math.hypot(lay["v"]["cx"] - p.x / TILE, lay["v"]["cy"] - p.y / TILE) <= V_RADIUS + extra


def _npc_near(g, nid, r=TALK_R):
    n = g.npcs.get(nid)
    return n if n is not None and not g.depth and math.hypot(n.x - g.player.x, n.y - g.player.y) <= r * TILE else None


def npc_payload(n):
    return {k: n.d[k] for k in NPC_KEYS if k in n.d}


def vil_payload(g, ctx):
    """Açık pencerenin verisi: konuşulan köylü, köyün durumu, sakinler."""
    vid = ctx["vid"]
    st = g.vstates[vid]
    lay = g.lay_of(vid)
    n = g.npcs.get(ctx["npc"]) if ctx["npc"] else None
    return {"npc": npc_payload(n) if n is not None else None, "vid": vid,
            "v": {"name": lay["v"]["name"], "style": lay["v"]["style"]},
            "st": {"level": st["level"], "points": int(st.get("points", 0)), "needs": st.get("needs", []),
                   "project": st.get("project") or {}, "damage": int(st.get("damage", 0)),
                   "alert": 1 if st.get("alert", 0) > 0 else 0},
            "res": [[q.id, q.name, q.prof, int(q.d.get("friend", 0)), list(q.d.get("family", ())), q.state]
                    for q in (g.npcs.get(i) for i in st["npcs"]) if q is not None]}


def open_window(g, a, kind, arg):
    """Pencere isteği köyle ilgiliyse açar. Dönüş: ele alındı mı."""
    if kind in ("talk", "trade") and isinstance(arg, str) and arg in g.npcs:
        a.vil41 = {"npc": arg, "vid": g.npcs[arg].d["vid"]}
    elif kind == "village" and isinstance(arg, str) and arg in g.vstates:
        a.vil41 = {"npc": "", "vid": arg}
    else:
        return False
    if g.lay_of(a.vil41["vid"]) is None:
        a.vil41 = None
        return False
    return True


def _far(a):
    """Host pencereyi kapattı. Sayı her seferinde değişir: art arda iki kapanış da misafire gider."""
    a.far_n41 = getattr(a, "far_n41", 0) + 1
    return {"far": a.far_n41}


def state_for(g, a, last, put, out):
    """"x40" alanlarına ekler (g.acting(misafir) içinde)."""
    r = g.ride
    if r:
        w = g.world
        cart = w.objects.get(r["oid"])
        d = r.get("dir") or (0, 0)
        put("ride", {"oid": r["oid"], "tx": r["tx"], "ty": r["ty"], "dir": [d[0], d[1]], "t": round(r["t"], 2),
                     "cars": [[c, w.objects[c]["tx"], w.objects[c]["ty"]] for c in r.get("cars", ()) if c in w.objects]}
            if cart is not None else None)
    else:
        put("ride", None)
    ctx = getattr(a, "vil41", None)
    if ctx:
        ok = _npc_near(g, ctx["npc"]) is not None if ctx["npc"] else _vid_near(g, ctx["vid"])
        if not ok or ctx["vid"] not in g.vstates:
            a.vil41 = None
            put("vil", _far(a))                          # uzaklaştı: misafirde pencere kapanır
        else:
            if ctx["npc"]:
                g.__dict__.setdefault("_talk41", {})[ctx["npc"]] = g.play_time + 1.0
            put("vil", vil_payload(g, ctx))
    elif a.__dict__.pop("far41", None):
        put("vil", _far(a))
    elif last.get("vil") not in (None, "None"):             # misafir kapattı (yenisini açmış olabilir): haber gerekmez
        put("vil", None)
    res = a.__dict__.pop("vres41", None)
    if res:
        out["vres"] = res


def host_rpc(g, sess, name, conv):
    """X41_RPC isteği (g.acting(misafir) içinde). Mesafe, eşya ve izin burada ve oyunun yöntemlerinde denetlenir."""
    a = sess.guest
    if name.startswith("cargo_"):
        o = g.world.objects.get(conv[0])
        if o is None or o["kind"] not in ("cargo_platform", "cargo_wagon", "minecart") or not sess._near(o, 4.5) or \
                not sess.perms["chest"]:
            return
        if name == "cargo_load":
            g.cargo_load(o)
        elif name == "cargo_move":
            g.cargo_move(o)
        else:
            g.cargo_send(o, conv[1], bool(conv[2]))
        sess.sent_chunks = {}
        return
    if name == "vil_close":
        a.vil41 = None
        return
    if name == "vil_open":
        kind, arg = conv
        if kind in ("talk", "trade") and _npc_near(g, arg) is not None or kind == "village" and _vid_near(g, arg):
            open_window(g, a, kind, arg)
        else:
            a.vil41, a.far41 = None, True
        return
    seq, what, oid, s, i, n = conv
    a.__dict__.setdefault("vres41", []).append([seq, _do(g, what, oid, s, i, n)])


def _do(g, what, oid, s, i, n):
    """Penceredeki bir düğme. Sonuç: talk [metin, seçenekler], ticaret [tamam, yazı], köy yazı."""
    far = "Çok uzaklaştın."
    if what not in WHAT:
        return ["", []]
    if what in ("donate", "repair_village"):
        if not _vid_near(g, oid):
            return far
        if what == "repair_village":
            return g.repair_village(oid)
        return g.donate(oid, "need" if s == "need" else "project", i) if i >= 0 else "?"
    npc = _npc_near(g, oid)
    if npc is None or npc.d.get("vid") not in g.vstates:
        return [far, [["Hoşça kal", "bye"]]] if what == "talk" else [False, far]
    if what == "talk":
        text, opts = g.talk(npc, s[:80])
        return [text, [[o[0], o[1]] for o in opts]]
    if what == "trade_buy":
        r = g.trade_buy(npc, i) if i >= 0 else (False, "?")
    elif what == "trade_sell":
        r = g.trade_sell(npc, i, max(1, min(999, n))) if 0 <= i < g.inventory.size else (False, "?")
    else:
        r = g.trade_barter(npc, i) if i >= 0 else (False, "?")
    return [bool(r[0]), str(r[1])]


# ====================================================================== misafir
class Client41Mixin:
    ride = None

    def _x41_apply(self, x):
        if "ride" in x:
            r = x["ride"]
            if isinstance(r, dict):
                d = r.get("dir") or [0, 0]
                w = self.world
                for c in [[r["oid"], r["tx"], r["ty"]]] + list(r.get("cars") or ()):
                    o = w.objects.get(c[0])
                    if o is not None and (o["tx"], o["ty"]) != (int(c[1]), int(c[2])):
                        w.move_object(o, int(c[1]), int(c[2]))
                self.ride = {"oid": r["oid"], "tx": int(r["tx"]), "ty": int(r["ty"]), "t": float(r["t"]),
                             "dir": (int(d[0]), int(d[1])) if d[0] or d[1] else None,
                             "cars": [c[0] for c in r.get("cars") or ()]}
            else:
                self.ride = None
        if "vil" in x:
            self._vil_apply(x["vil"])
        for row in x.get("vres") or ():
            fn = self.__dict__.setdefault("_vil_wait", {}).pop(row[0], None)
            if fn is not None:
                fn(row[1])

    def ride_step(self, dt, mx, my):
        """Arabada: yön isteği gönderilir, konum Host'tan gelen yolculuğa göre yumuşatılır."""
        from ..underground_play import RIDE_SPEED
        p, r = self.player, self.ride
        m = math.hypot(mx, my)
        p.moving = m > 0.4
        if p.moving:
            p.facing = (mx / m, my / m)
        d = r["dir"] or (0, 0)
        if r["dir"]:
            r["t"] = min(1.0, r["t"] + RIDE_SPEED * (1.0 - 0.08 * len(r["cars"])) * dt / TILE)
            p.dir = {(1, 0): "right", (-1, 0): "left", (0, 1): "up", (0, -1): "down"}[d]
        gx, gy = (r["tx"] + 0.5 + d[0] * r["t"]) * TILE, (r["ty"] + 0.5 + d[1] * r["t"]) * TILE
        if math.hypot(gx - p.x, gy - p.y) > 3 * TILE:
            p.x, p.y = gx, gy
        else:
            k = min(1.0, dt * 16.0)
            p.x += (gx - p.x) * k
            p.y += (gy - p.y) * k

    # ---- köy pencereleri
    def _vil_apply(self, v):
        from ..npcs import NPC, PROFS
        if not isinstance(v, dict) or not isinstance(v.get("st"), dict):
            fn = self.__dict__.get("vil_listener")
            if fn is not None and isinstance(v, dict) and v.get("far"):
                fn(False)                                   # Host pencereyi kapattı (uzaklaştı)
            return
        vid = str(v["vid"])
        self.__dict__.setdefault("_vil_lay", {})[vid] = {"v": {"name": str(v["v"]["name"]), "style": v["v"]["style"]}}
        st = self.vstates.setdefault(vid, {"npcs": [], "events": {}, "donated": {}, "watered": {}})
        st.update(v["st"])
        ids = []
        for q in v.get("res") or ():
            if q[2] not in PROFS:
                continue
            n = self.npcs.get(q[0])
            if n is None:
                n = self.npcs[q[0]] = NPC({"id": q[0], "name": str(q[1])[:20], "prof": q[2], "vid": vid, "friends": [],
                                           "family": [], "hist": {}, "trust": 0, "pers": "", "age": "", "friend": 0})
            n.d["friend"], n.d["family"] = q[3], list(q[4])
            n.state = str(q[5])
            ids.append(q[0])
        st["npcs"] = ids
        d = v.get("npc")
        if isinstance(d, dict) and d.get("prof") in PROFS:
            n = self.npcs.get(d["id"])
            if n is None:
                n = self.npcs[d["id"]] = NPC(dict(d))
            n.d.update(d)
        fn = self.__dict__.get("vil_listener")
        if fn is not None:
            fn(True)

    def lay_of(self, vid):
        try:
            lay = super().lay_of(vid)
        except Exception:
            lay = None
        return lay or self.__dict__.get("_vil_lay", {}).get(vid)

    def vil_ask(self, what, oid, args, done):
        """Penceredeki düğme: Host yapar, sonuç gelince done(sonuç) çağrılır."""
        self._vil_seq = getattr(self, "_vil_seq", 0) + 1
        wait = self.__dict__.setdefault("_vil_wait", {})
        if len(wait) > 40:
            wait.clear()
        wait[self._vil_seq] = done
        s = next((a for a in args if isinstance(a, str)), "")
        nums = [int(a) for a in args if isinstance(a, int)] + [0, 0]
        return self._rpc("vil_do", self._vil_seq, what, oid, s, nums[0], nums[1])

    def vil_open(self, kind, arg):
        return self._rpc("vil_open", kind, arg)

    def vil_close(self):
        return self._rpc("vil_close")

    # ---- yük
    def cargo_load(self, obj):
        return self._rpc("cargo_load", obj["id"])

    def cargo_move(self, obj):
        return self._rpc("cargo_move", obj["id"])

    def cargo_send(self, obj, d, ride=False):
        return self._rpc("cargo_send", obj["id"], int(d), 1 if ride else 0)
