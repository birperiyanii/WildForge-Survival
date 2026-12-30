"""1.0.0.4 çok oyunculu eşitlemesi: 6 oyuncunun her biri kendi durumuyla oynar.

1. Oyuncuya özgü alanlar: Alet ve İhtiyaç yuvaları, binilen araç, yetenekler, sıvı etkileri. Eskiden bunlar Host'la
   ortaktı (misafir Host'un kazmasını kullanıyor, misafir araca binince Host da araçta sayılıyordu).
2. Misafirin zaman adımı: araç yakıtı, tekne, balık tutma, sıvı ve iksir etkileri, kendiliğinden yeme.
3. Host → misafir "x40": yukarıdakiler, göktaşı, halka/şimşek/efekt olayları, yardımcı canlılar, birikinti seviyeleri.
4. Misafir → Host istekleri: X40_RPC (ışınlanma, yuvalar, araç deposu, yetenek).
Hiçbiri Kivy kullanmaz; bilinmeyen alanlar eski sürümce yok sayılır."""

import math

from .. import config as C
from ..config import TILE
from ..items import ITEMS
from . import sync41 as X41
from . import sync42 as X42
from . import sync43 as X43

OWN = ("kit", "_kit_t", "_kit_spill", "veh", "_veh_air", "_veh_drift", "_veh_land", "_veh_spot", "_veh_brk",
       "_veh_warn", "skills_state", "_lava_t", "_fl", "_lq37", "_lq_scan", "_lq_plant", "steam_blind",
       "shadow_blind", "hidden_t", "_zone39", "anim24", "look", "_paddle_t", "_explore_last", "_met_warn", "fly", "zone")
X40_RPC = {"tp_go": (str, str), "tp_fill": (str, str, int), "tp_name": (str, str), "kit_put": (int, str),
           "kit_take": (str, int), "kit_swap": (str, str), "veh_fuel": (int,), "veh_unfuel": (int,),
           "veh_leave": (), "veh_pack": (), "skill": (str,), "fly": (int,), "lift": (str, int)}
X40_RPC.update(X43.X43_RPC)                 # 1.0.0.4.3 yeni pencereler
X40_RPC.update(X42.X42_RPC)                 # 1.0.0.4.2 Sefer Modu
X40_RPC.update(X41.X41_RPC)                 # 1.0.0.4.1 yük ve köy pencereleri
FORWARD = ("teleport", "elevator")          # misafirde de açılan pencereler
PROJ_KEYS = ("el", "it", "r", "t", "T", "zone", "swirl", "heal", "drop", "delay")
LEAD_R = 36 * TILE
WORLD_MSG = ("Yeni bir gün başladı", "Mevsim değişti", "Dünya etkinliği", "Hava: ")       # herkesi ilgilendiren yazılar


def is_world_msg(text):
    return str(text).startswith(WORLD_MSG)


def _r(v, n=1):
    return round(v, n) if isinstance(v, float) else v


# ====================================================================== oyuna bağlama
def install(Game):
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in OWN if k not in actors.PER_PLAYER)

    # ---------------------------------------------------------------- 1. yeni / kayıtlı misafir
    _new = Game._v110_new_guest

    def _v110_new_guest(self, actor, saved=None):
        d = (saved or {}).get("own40") or {}
        with self.acting(actor):
            self.steam_blind = self.shadow_blind = self.hidden_t = 0.0
            self.anim24 = self._zone39 = None
            self.fly = False
            for k in ("_fl", "_lq37", "_lq_scan", "_lq_plant", "_explore_last"):
                self.__dict__.pop(k, None)
            self._kit_spill = []
            self._veh_init(d.get("veh"))
            self._kit_init(d.get("kit"))
            self.skills_load(d.get("skills"))
            self.spawn_bed = d.get("bed") if isinstance(d.get("bed"), str) else None
            self.look = clean_look(getattr(actor, "look", None) or d.get("look"))
        _new(self, actor, saved)
        with self.acting(actor):
            self.apply_skills()
    Game._v110_new_guest = _v110_new_guest

    _dump = Game.guest_dump

    def guest_dump(self, actor):
        d = _dump(self, actor)
        with self.acting(actor):
            d["own40"] = {"veh": self._veh_dump(), "kit": self.kit_dump(), "skills": self.skills_save(),
                          "look": dict(self.look), "bed": self.spawn_bed}
        return d
    Game.guest_dump = guest_dump

    # ---------------------------------------------------------------- 2. misafirin zaman adımı
    _tick = Game._guest_tick

    def _guest_tick(self, a, dt):
        w = self.world
        w.__dict__["_mask_on"] = getattr(a, "mask_on", False)
        self._kit_link()
        cr = self.rules.get("creative")
        if cr:
            from ..v1038_creative import keep_full
            keep_full(self)
        _tick(self, a, dt)
        w = self.world                                         # katman değişmiş olabilir
        st = self.__dict__.get("_fl")
        cap = st.get("hp_cap") if st else None
        if cap is not None and self.player.health > cap:
            self.player.health = cap
        if cr:
            keep_full(self)
        if self.dead:
            return
        d = min(dt, 0.1)
        self._kit_tick(d)
        X41.guest_tick(self, a, d)
        if self.veh is not None:
            from ..v1037.vehicles37 import VEH
            if self.player.moving and VEH[self.veh["kind"]]["fuel"] and self.veh["kind"] != "veh_balloon":
                self._veh_burn(d)
            self.vehicles_tick(d)
        elif self.boat is not None:
            self.boat_moved(d)
        if self.fishing:
            self._update_fishing(d)
            if self.fishing:
                self._fish_v1037_tick(d)
        drives = getattr(a, "drives_layer", False)
        try:
            self.liquids37_tick(d) if drives else self.liquids37_player(d)
        except Exception as e:                                 # bir yan sistem oyunu durdurmasın
            if not self.__dict__.get("_lq_err"):
                self.__dict__["_lq_err"] = True
                print("liquids37:", e)
        a.mask_on = bool(w.__dict__.get("_mask_on"))
        a.sec40 = getattr(a, "sec40", 0.0) + d
        if a.sec40 >= 1.0:
            a.sec40 = 0.0
            self.zone_second()
            if drives:
                self._heat_second()
            if drives or _leads(self, a):
                self.terrain_second()
    Game._guest_tick = _guest_tick

    def _leads(self, a):
        """Yakınında kendinden önce işlenen oyuncu yok: çevresindeki arazi olaylarını o yürütür."""
        p = self.player
        for b in self.actors_here():
            if b is a:
                return True
            q = self.actor_player(b)
            if abs(q.x - p.x) < LEAD_R and abs(q.y - p.y) < LEAD_R:
                return False
        return True

    _ug = Game.update_guests

    def update_guests(self, dt):
        w = self.world
        m = w.__dict__.get("_mask_on")
        _ug(self, dt)
        w.__dict__["_mask_on"] = m
    Game.update_guests = update_guests

    _msg = Game.msg

    def msg(self, text, ttl=2.5):
        _msg(self, text, ttl)
        if self.guests and not self.is_guest_turn and is_world_msg(text):
            for a in list(self.guests.values()):
                self.run_as(a, _msg, self, text, ttl)
    Game.msg = msg

    # ---------------------------------------------------------------- 3. olay günlüğü (efekt, halka, şimşek, yıldız)
    def ev40(self, name, args):
        log = self.__dict__.get("_ev40")
        if log is None:                                        # çok oyunculu açık değil
            return
        self._ev40_n += 1
        log.append((self._ev40_n, getattr(self, "depth", 0), name, args))
        if len(log) > 300:
            del log[:100]
    Game.ev40 = ev40

    def wrap(name, tag):
        f = getattr(Game, name)

        def g(self, *a):
            ev40(self, tag, [_r(v) for v in a])
            return f(self, *a)
        setattr(Game, name, g)
    wrap("ring24", "ring")
    wrap("line24", "line")
    wrap("fall24", "fall")
    _fx = Game.fx

    def fx(self, kind, x, y, scale=1.0):
        ev40(self, "fx", [kind, _r(float(x)), _r(float(y)), _r(float(scale), 2)])
        return _fx(self, kind, x, y, scale)
    Game.fx = fx

    # misafirin kazdığı malzeme: kendi ekranında simgesiyle yükselir
    _pop = Game.pickup_pop

    def pickup_pop(self, item, n, x, y):
        if self.is_guest_turn:
            self._cur_actor.__dict__.setdefault("pops40", []).append([item, n, _r(x), _r(y)])
            self.sound("pickup")
            return
        _pop(self, item, n, x, y)
    Game.pickup_pop = pickup_pop

    # misafirin konumu geçerli mi? (araçta, teknede, sıvıda yürüyüş kurallarıyla)
    def guest_blocked(self, x, y):
        p = self.player
        if getattr(self, "fly", False) and self.rules.get("creative"):
            return False
        if self.st24()["fly"] > 0:
            return False
        if self.veh is not None:
            return self._veh_collides(x, y, p.radius * 0.8)
        if self.boat is not None:
            return self.boat_collides(x, y, p.radius * 0.8)
        return self.player_collides(x, y, p.radius * 0.8)
    Game.guest_blocked = guest_blocked

    def guest_speed_k(self):
        if self.veh is not None:
            return 2.0
        if getattr(self, "fly", False) and self.rules.get("creative"):
            return 2.4
        return 1.0
    Game.guest_speed_k = guest_speed_k


# ====================================================================== Host: durum
def _veh_row(g):
    v = g.veh
    if v is None:
        return None
    d = v["data"]
    out = {"kind": v["kind"], "air": bool(g._veh_air), "items": d.get("items")}
    if d.get("dye"):
        out["dye"] = d["dye"]
    if "fuel_t" in d:
        out["fuel"], out["fuel_t"] = d.get("fuel"), int(d["fuel_t"] + 0.99)
    return out


def state_for(g, sess, link):
    """Misafire giden "x40" alanları (g.acting(misafir) içinde). Yalnız değişenler gönderilir."""
    a = link.guest
    last = link._x40
    out = {}

    def put(k, v):
        r = repr(v)
        if last.get(k) != r:
            last[k] = r
            out[k] = v
    put("kit", g.kit_dump())
    put("veh", _veh_row(g))
    put("boat", g.boat)
    put("skills", g.skills_save())
    put("fly", bool(g.fly))
    put("slp", list(g.sleep_count()) if g.bedwait else 0)
    f = g.fishing
    put("fish", {"state": f.get("state")} if f else None)
    s = g.g24
    put("g24", {k: math.ceil(s[k] * 2) / 2.0 for k in ("stealth", "absorb", "fly")} if s else None)
    if g.anim24:
        put("an", [g.anim24[0], round(g.anim24[1], 2)])
    pops = a.__dict__.pop("pops40", None)
    if pops:
        out["pop"] = pops[-6:]
    put("lks", sess.looks())
    # katman
    d = getattr(g, "depth", 0)
    if d == 0:
        m = g.met40()
        if m["fall"] or last.get("mf") not in (None, "[]"):
            v = [[f[0], f[1], round(f[2], 2)] for f in m["fall"]]
            last["mf"] = repr([] if not v else 1)
            out["mf"] = v
        put("mc", [[c[0], c[1], round(c[2], 2)] for c in m["craters"]])
        q = g.st40()
        put("st", [round(q["snow"], 2), round(q["sand"], 2), [[k[0], k[1]] for k in q["off"]]])
    p = g.player
    if last.get("ev") is None:
        last["ev"] = g._ev40_n
    n = last["ev"]
    log = g._ev40
    if log and log[-1][0] > n:
        ev = [[e[2], e[3]] for e in log if e[0] > n and e[1] == d and _seen(p, e)]
        last["ev"] = log[-1][0]
        if ev:
            out["ev"] = ev[-24:]
    mn = [[q["k"], round(q["x"], 1), round(q["y"], 1), 1 if q["f"] else 0, round(q["hit"], 2), round(q["t"], 1),
           q.get("el") or ""] for q in g.minions_view()]
    if mn or last.get("mn"):
        last["mn"] = 1 if mn else 0
        out["mn"] = mn
    t = g.play_time
    mk = [[x.uid, 1 if getattr(x, "mark24", 0.0) > t else 0, 1 if getattr(x, "show_hp", 0.0) > t else 0]
          for x in g.animals.animals if x.alive and max(getattr(x, "mark24", 0.0), getattr(x, "show_hp", 0.0)) > t]
    if mk or last.get("mk"):
        last["mk"] = 1 if mk else 0
        out["mk"] = mk[:40]
    # pencere isteği (ışınlanma istasyonu, asansör)
    req, g.ui_request = g.ui_request, None
    if req:
        kind, arg = req
        o = g.world.objects.get(arg) if kind in FORWARD and isinstance(arg, str) else None
        if X41.open_window(g, a, kind, arg) or X42.open_window(g, a, kind, arg) or \
                X43.open_window(g, a, kind, arg):               # 1.0.0.4.1: konuşma, ticaret, köy
            out["ui"] = [kind, arg]
        elif o is None:
            g.msg("Bu pencere sunucu dünyasında henüz açılmıyor." if sess.dedicated else
                  "Bu pencere çok oyunculuda şimdilik yalnız dünya sahibinde açılıyor.", 2.5)
        else:
            out["ui"] = [kind, arg]
            if kind == "teleport":
                a.tp_obj = arg
    if getattr(a, "tp_obj", None):
        o = g.world.objects.get(a.tp_obj)
        if o is None or math.hypot((o["tx"] + 0.5) * TILE - p.x, (o["ty"] + 0.5) * TILE - p.y) > 4 * TILE:
            a.tp_obj = None
        else:
            put("tp", g.tp_rows(o))
    X41.state_for(g, a, last, put, out)
    X42.state_for(g, sess, a, last, put, out)
    X43.state_for(g, sess, a, last, put, out)
    return out


def _seen(p, e):
    """Olay misafirin ekranına yakın mı?"""
    v = e[3]
    x, y = (v[1], v[2]) if e[2] == "fx" else (v[0], v[1])
    return abs(x - p.x) < 900 and abs(y - p.y) < 650


def proj_row(q):
    row = [q["kind"], round(q["x"], 1), round(q["y"], 1), round(q["vx"], 1), round(q["vy"], 1), q["owner"]]
    ex = {k: _r(q[k], 2) for k in PROJ_KEYS if q.get(k) is not None and isinstance(q[k], (int, float, str, bool))}
    st = q.get("st")
    if isinstance(st, dict) and isinstance(st.get("elem"), dict) and st["elem"]:
        ex["st"] = {"elem": {k: _r(float(v)) for k, v in st["elem"].items()}}
    if ex:
        row.append(ex)
    return row


# ====================================================================== Host: istekler
def host_rpc(g, sess, name, conv):
    """g.acting(misafir) içinde çağrılır; mesafe, eşya ve izin denetimleri oyunun kendi yöntemlerindedir."""
    from ..v1038_kit import KIT_INDEX
    if name in X43.X43_RPC:
        X43.host_rpc(g, sess, name, conv)
        return
    if name in X42.X42_RPC:
        X42.host_rpc(g, sess, name, conv)
        return
    if name in X41.X41_RPC:
        X41.host_rpc(g, sess, name, conv)
        return
    if name in ("tp_go", "tp_fill", "tp_name"):
        o = g.world.objects.get(conv[0])
        if o is None or o["kind"] != "tp_station":
            return
        if name == "tp_go":
            g.tp_go(o, conv[1])
        elif name == "tp_fill":
            g.tp_fill(o, conv[1], max(1, min(10, conv[2])))
            sess.sent_chunks = {}
        elif sess.perms["build"]:
            g.tp_rename(o, conv[1])
    elif name == "kit_put":
        if 0 <= conv[0] < g.inventory.size and conv[1] in KIT_INDEX:
            g.kit_put(conv[0], conv[1])
    elif name == "kit_take":
        if conv[0] in KIT_INDEX and conv[1] < g.inventory.size:
            g.kit_take(conv[0], conv[1] if conv[1] >= 0 else None)
    elif name == "kit_swap":
        if conv[0] in KIT_INDEX and conv[1] in KIT_INDEX:
            g.kit_swap(*conv)
    elif name == "veh_fuel":
        if g.veh is not None and 0 <= conv[0] < g.inventory.size:
            g.veh_put_fuel(conv[0])
    elif name == "veh_unfuel":
        if g.veh is not None and 0 <= conv[0] < len(g.veh["data"].get("fuel") or ()):
            g.veh_take_fuel(conv[0])
    elif name == "veh_leave":
        g.leave_vehicle()
    elif name == "veh_pack":
        g.pick_up_vehicle()
    elif name == "skill":
        g.learn_skill(conv[0])
    elif name == "fly":
        g.fly = bool(conv[0]) and bool(g.rules.get("creative")) and bool(sess.perms["creative"])
    elif name == "lift":
        o = g.world.objects.get(conv[0])
        if o is not None and o["kind"] == "elevator" and sess._near(o, 3.5):
            g.use_elevator(o, conv[1])


def veh_set(g, sess, slots, items):
    """Araç / tekne deposu: eşyaların toplamı değişmeden yeniden düzenlenir (sandıktaki gibi)."""
    inv = g.inventory
    if g.veh is not None:
        cur = g.veh_inv()
    elif g.boat is not None and g.boat_store_obj() is not None:
        from ..inventory import Inventory
        rows = g.boat_store_obj()["data"]["items"]
        cur = Inventory(len(rows))
        cur.load_list(rows)
    else:
        return False
    if not (sess._valid_layout(slots, inv.size) and sess._valid_layout(items, cur.size)):
        return False
    if sess._sum(sess._bag(slots), sess._bag(items)) != sess._sum(sess._bag(inv.to_list()), sess._bag(cur.to_list())):
        return False
    inv.load_list(slots)
    cur.load_list(items)
    if g.veh is not None:
        g.veh_store(inv=cur)
    else:
        o = g.boat_store_obj()
        o["data"]["items"] = cur.to_list()
        g.world.mark_changed(o)
    return True


def clean_look(d):
    """Misafirin cihazındaki karakter görünümü (yalnız bilinen alanlar, doğru türde)."""
    from ..transport import DEFAULT_LOOK
    out = dict(DEFAULT_LOOK)
    for k, v in (d or {}).items() if isinstance(d, dict) else ():
        if k in out and type(v) is type(out[k]) and not (isinstance(v, str) and len(v) > 40) and \
                not (isinstance(v, int) and abs(v) > 99):
            out[k] = v
    return out


# ====================================================================== misafir
class Client40Mixin(X43.Client43Mixin, X42.Client42Mixin, X41.Client41Mixin):
    def _x40_init(self):
        self.fly = False
        self._ev40 = None

    def _x40_apply(self, x):
        if not isinstance(x, dict):
            return
        k44 = x.get("kit")                             # 1.0.0.4.3'ten beri {"s": [...]}; misafirin penceresi yenilenmiyordu
        k44 = k44.get("s") if isinstance(k44, dict) else k44
        if isinstance(k44, list):
            self.kit.load_list(k44)
        if "veh" in x:
            v = x["veh"]
            if isinstance(v, dict):
                self.veh = self._veh_fix({"kind": v["kind"], "data": {k: v[k] for k in ("items", "fuel", "fuel_t", "dye") if k in v}})
                self._veh_air = bool(v.get("air"))
                self._veh_land = 0.0
            else:
                self.veh = None
                self._veh_air = False
        if "boat" in x:
            self.boat = x["boat"]
        if isinstance(x.get("skills"), dict):
            self.skills_load(x["skills"])
        if "slp" in x:
            self.bedwait = {"n": x["slp"]} if x["slp"] else None
        if "fly" in x:
            self.fly = bool(x["fly"])
        if isinstance(x.get("lks"), dict):
            self.session.looks = {n: clean_look(v) for n, v in x["lks"].items()}
        if "fish" in x:
            self.fishing = dict(x["fish"], t=9.0) if isinstance(x["fish"], dict) else None
        if isinstance(x.get("g24"), dict):
            self.st24().update({k: float(v) for k, v in x["g24"].items() if k in ("stealth", "absorb", "fly")})
        if isinstance(x.get("an"), list):
            self.anim24 = (str(x["an"][0]), max(float(x["an"][1]), self.play_time - 0.05))
        for r in x.get("pop") or ():
            if r[0] in ITEMS:
                self.pickup_pop(r[0], int(r[1]), float(r[2]), float(r[3]))
        m = self.met40()
        if isinstance(x.get("mf"), list):
            for f in m["fall"]:                            # düştü: yakındaysa ekran sarsılır
                if f[2] < 0.6 and not any(f[0] == q[0] and f[1] == q[1] for q in x["mf"]):
                    d = math.hypot((f[0] + 0.5) * TILE - self.player.x, (f[1] + 0.5) * TILE - self.player.y) / TILE
                    if d < 26 and not self.depth:
                        self.quake40 = 0.9 * (1 - d / 30)
            m["fall"] = [[int(f[0]), int(f[1]), float(f[2])] for f in x["mf"]][:4]
        if isinstance(x.get("mc"), list):
            m["craters"] = [[int(c[0]), int(c[1]), float(c[2])] for c in x["mc"]]
        if isinstance(x.get("st"), list):
            q = self.st40()
            q["snow"], q["sand"] = float(x["st"][0]), float(x["st"][1])
            q["off"] = {(int(k[0]), int(k[1])): 0.0 for k in x["st"][2]}
        for name, v in x.get("ev") or ():
            if name == "fx":
                self.fx(str(v[0]), float(v[1]), float(v[2]), float(v[3]))
            elif name in ("ring", "line", "fall"):
                getattr(self, name + "24")(*v)
        if isinstance(x.get("mn"), list):
            self._minions40 = [{"k": r[0], "x": float(r[1]), "y": float(r[2]), "f": bool(r[3]), "hit": float(r[4]),
                                "t": float(r[5]), "el": r[6] or None} for r in x["mn"]]
        if isinstance(x.get("mk"), list):
            by = {r[0]: r for r in x["mk"]}
            for a in self.animals.animals:
                r = by.get(a.uid)
                a.mark24 = self.play_time + 0.5 if r and r[1] else 0.0
                a.show_hp = self.play_time + 0.5 if r and r[2] else 0.0
        if isinstance(x.get("tp"), list):
            self.tp40_rows = x["tp"]
        self._x41_apply(x)
        self._x42_apply(x)
        self._x43_apply(x)
        if isinstance(x.get("ui"), list) and len(x["ui"]) == 2:
            self.ui_request = tuple(x["ui"])

    def apply_options(self, o):
        """Host oynanış ayarını değiştirdi."""
        from ..modes import rules_for
        self.options.update(o)
        self.rules = rules_for(self.mode, self.options)

    def minions_view(self):
        return self.__dict__.get("_minions40") or []

    def _x40_tick(self, dt):
        """Yalnız görünüm: göktaşı iner, sarsıntı söner, birikinti ve buz Host'un seviyesiyle yerinde kurulur."""
        self.play_time += dt
        for f in self.met40()["fall"]:
            f[2] = max(0.0, f[2] - dt)
        if self.__dict__.get("quake40", 0.0) > 0:
            self.quake40 = max(0.0, self.quake40 - dt)
        lst = self.__dict__.get("pickup40")
        if lst:
            from ..v1040.digloot import POP_T
            for e in lst:
                e[4] += dt
            lst[:] = [e for e in lst if e[4] < POP_T]
        for q in self.__dict__.get("_minions40") or ():
            q["t"] = max(0.0, q["t"] - dt)
        self._x40_t = getattr(self, "_x40_t", 0.0) - dt
        if self._x40_t <= 0:
            self._x40_t = 0.5
            from .. import seasonal_life as SL
            try:
                SL.ice_tick(self)
                self.apply_drifts()
            except Exception:                              # yalnız görünüm; oyunu durdurmasın
                pass

    # Host'a giden istekler
    def tp_go(self, obj, key):
        return self._rpc("tp_go", obj["id"], str(key))

    def tp_fill(self, obj, item, n=1):
        return self._rpc("tp_fill", obj["id"], str(item), int(n))

    def tp_rename(self, obj, name):
        return self._rpc("tp_name", obj["id"], str(name)[:24])

    def tp_setup(self, obj):
        return obj.setdefault("data", {})

    def kit_put(self, inv_idx, key):
        return self._rpc("kit_put", int(inv_idx), str(key))

    def kit_take(self, key, inv_idx=None):
        return self._rpc("kit_take", str(key), -1 if inv_idx is None else int(inv_idx))

    def kit_swap(self, a, b):
        return self._rpc("kit_swap", str(a), str(b))

    def veh_put_fuel(self, inv_idx):
        return self._rpc("veh_fuel", int(inv_idx))

    def veh_take_fuel(self, idx):
        return self._rpc("veh_unfuel", int(idx))

    def leave_vehicle(self, quiet=False):
        return self._rpc("veh_leave")

    def pick_up_vehicle(self):
        return self._rpc("veh_pack")

    def learn_skill(self, sid):
        return self._rpc("skill", str(sid))

    def creative_toggle_fly(self):
        if not self.rules.get("creative") or self.perms.get("creative") is False:
            return False
        self.fly = not self.fly
        self._rpc("fly", 1 if self.fly else 0)
        self.msg("Uçuş açık: engellerin üstünden hızlı geçersin." if self.fly else "Uçuş kapalı.", 1.8)
        return self.fly

    def _depot_send(self, items):
        self._inv_sent = self.inventory.to_list()
        if self.session.conn:
            self.session.conn.send({"t": "veh_set", "slots": self.inventory.to_list(), "items": items})

    def use_elevator(self, obj, d):
        return self._rpc("lift", obj["id"], int(d))
