"""Çok oyunculu oturumlar (Beta): HostSession (dünya sahibi, yetkili) ve ClientSession (misafir).

Mimari: Host yetkili (host-authoritative). Dünyanın tek gerçek kopyası Host'tadır. Misafirin hareketi
yerelde tahmin edilir ve Host'ta hız/çarpışma denetiminden geçer; toplama, üretim, savaş, inşa, sandık,
envanter işlemleri Host'a istek olarak gider ve Host'ta misafirin kendi durumu üzerinde (aktör) aynı oyun
kurallarıyla çalıştırılır. 1.0.0.4: bir dünyada en fazla 6 oyuncu olur; her misafirin bağlantısı ayrı bir
GuestLink'te durur ve HostSession'ın misafire özgü alanları o an işlenen bağlantıya (self._cur) gider. Host misafire 15 Hz durum, 2.5 Hz dünya farkı (chunk bazlı) gönderir.
Kivy'den bağımsızdır; arayüz her karede poll() çağırır."""

import math
import secrets
import string
import threading
import time

from .. import config as C
from ..config import TILE
from ..items import ITEMS
from ..recipes import RECIPE_BY_ID
from .protocol import PROTO_VERSION, valid, clean_name
from ..v110.netsync import V110_RPC, host_rpc as _v110_rpc, state_for as _v110_state
from .transport import Server, Beacon, Conn, connect, relay_open, relay_wait_pair, local_ips
from . import access as AC
from .admin import AdminHost, RemoteHost
from . import sync40 as X40
from . import sync41 as X41

MAX_PLAYERS = 6                  # 1.0.0.4 (kullanıcı): 6 kişilik çok oyunculu

MP_MODES = ("easy", "infinite", "normal", "peaceful", "creative", "sefer", "colony", "kingdom", "living", "farm", "custom")
MP_BLOCKED = {"brutal": "Acımasız Hayatta Kalma'da ölüm kalıcıdır; birden çok oyuncuda bu kural "
                        "adil uygulanamadığı için çok oyunculu kapalı.",
              "apocalypse": "Kıyamet modu tek oyuncu dengesiyle tasarlandı; çok oyunculu bu sürümde kapalı."}
STATE_HZ = 15.0
WORLD_HZ = 2.5
TIMEOUT = 12.0
VIEW_W, VIEW_H = 30, 20          # misafirin görüş alanı (karo, yarı genişlik/yükseklik)
PERM_KEYS = ("build", "break", "gather", "chest", "craft", "creative")
PERM_NAMES = {"build": "İnşa yapma", "break": "Yapı/blok kırma", "gather": "Kaynak toplama",
              "chest": "Sandık kullanma", "craft": "Üretim", "creative": "Yaratıcı araçları"}


def default_perms(mode):
    p = {k: True for k in PERM_KEYS}
    p["creative"] = mode == "creative"
    return p


def same_token(a, b):
    """Kimlik belirteçleri aynı mı? (Misafirden her türlü yazı gelebilir, Host çökmez.)"""
    return bool(a) and secrets.compare_digest(str(a).encode("utf-8", "replace"), str(b).encode("utf-8", "replace"))


def room_code():
    return "".join(secrets.choice(string.ascii_uppercase.replace("O", "") + "23456789") for _ in range(6))


def mp_allowed(mode):
    return mode in MP_MODES


# ---------------------------------------------------------------------- uzak oyuncu çizimi
class RemoteAvatar:
    """Diğer oyuncunun ekrandaki görüntüsü (yumuşatılmış konum)."""
    radius = 10

    def __init__(self, name):
        self.name = name
        self.x = self.y = 0.0
        self.tx = self.ty = 0.0
        self.dir = "down"
        self.facing = (0.0, -1.0)
        self.moving = False
        self.anim = 0.0
        self.invuln = 0.0
        self.hurt_flash = 0.0
        self.action_cd = 0.0
        self.health = 100.0
        self.max_health = 100.0
        self.connected = True
        self.dead = False
        self.held = None
        self.equipment = {}
        self.blocking = False
        self.attack_anim = 0.0
        self.layer = 0
        self._first = True
        # 1.0.0.4: görünüm, araç, tekne, gizlenme ve diyar silahının saldırı animasyonu
        self.look = None
        self.play_time = 0.0
        self.anim24 = None
        self.veh = None
        self._veh_air = False
        self._veh_land = 0.0
        self.boat = None
        self.boat_kind = ""
        self.cart = None
        self.hidden = False
        self.sleeping = False
        self.light44 = 0                              # 1.0.0.4.4: elindeki / başındaki ışığın yarıçapı
        self.lamp44 = False

    def selected_item(self):
        return self.held

    def apply(self, d):
        self.tx, self.ty = float(d.get("x", self.tx)), float(d.get("y", self.ty))
        if self._first:
            self.x, self.y = self.tx, self.ty
            self._first = False
        self.dir = d.get("dir", self.dir) if d.get("dir") in ("up", "down", "left", "right") else self.dir
        f = d.get("f")
        if isinstance(f, list) and len(f) == 2:
            self.facing = (float(f[0]), float(f[1]))
        self.moving = bool(d.get("mv"))
        self.health = float(d.get("hp", self.health))
        self.max_health = float(d.get("mhp", self.max_health))
        self.dead = bool(d.get("dead"))
        held = d.get("held")
        self.held = held if held in ITEMS else None
        eq = d.get("eq")
        if isinstance(eq, dict):
            self.equipment = {k: [v, 1, 1] for k, v in eq.items() if v in ITEMS}
        self.blocking = bool(d.get("blk"))
        self.attack_anim = float(d.get("atk", 0))
        self.hurt_flash = float(d.get("hurt", 0))
        self.action_cd = float(d.get("acd", 0))
        self.layer = int(d.get("layer", 0))
        self.light44, self.lamp44 = max(0, min(400, int(d.get("lt") or 0))), bool(d.get("hl"))
        an = d.get("an")
        if isinstance(an, list) and len(an) == 2 and float(an[1]) < 0.12:
            t0 = self.play_time - float(an[1])
            if self.anim24 is None or t0 - self.anim24[1] > 0.13:         # aynı vuruş yeniden başlamasın
                self.anim24 = (str(an[0]), t0)
        v = d.get("veh")
        self.veh = {"kind": str(v[0]), "data": {"dye": str(v[2])} if len(v) > 2 else {}} if isinstance(v, list) else None
        self._veh_air = bool(v and v[1])
        b = d.get("boat")
        self.boat, self.boat_kind = (b[0], str(b[1])) if isinstance(b, list) else (None, "")
        self.boat_dye = str(b[2]) if isinstance(b, list) and len(b) > 2 else None
        c = d.get("ride")
        self.cart = c if isinstance(c, str) else None
        self.hidden = bool(d.get("hid"))
        self.sleeping = bool(d.get("slp"))

    def boat_obj(self):
        return {"kind": self.boat_kind, "data": {"dye": getattr(self, "boat_dye", None)}} if self.boat else None

    def update(self, dt):
        self.play_time += dt
        k = min(1.0, dt * 12)
        self.x += (self.tx - self.x) * k
        self.y += (self.ty - self.y) * k
        if self.moving:
            self.anim += dt * 8
        self.attack_anim = max(0.0, self.attack_anim - dt)
        self.hurt_flash = max(0.0, self.hurt_flash - dt)


def avatar_state(g, actor):
    """Bir oyuncunun diğer tarafa gönderilen görünüm durumu."""
    with g.acting(actor):
        p = g.player
        it = g.selected_item()
        eq = {s: v[0] for s, v in g.equipment.items() if v and s in ("head", "chest", "legs", "offhand")}
        ex = {}                                       # 1.0.0.4: yalnız gerektiğinde gönderilen alanlar
        an = g.anim24
        if an and 0 <= g.play_time - an[1] < 0.2:
            ex["an"] = [an[0], round(g.play_time - an[1], 2)]
        if g.veh is not None:
            ex["veh"] = [g.veh["kind"], 1 if g._veh_air else 0] + [q for q in (g.veh["data"].get("dye"),) if q]
        bo = g.boat_obj() if g.boat is not None else None
        if bo is not None:
            ex["boat"] = [bo["id"], bo["kind"]] + [q for q in ((bo.get("data") or {}).get("dye"),) if q]
        if g.ride:
            ex["ride"] = g.ride["oid"]                 # 1.0.0.4.1: maden arabasında
        if g.g24 and g.g24["stealth"] > 0:
            ex["hid"] = 1
        if g.bedwait:
            ex["slp"] = 1
        r44 = int(g.player_light())
        if r44 > 80:
            ex["lt"] = r44
        from ..v1044.lights44 import head_on
        if head_on(g):
            ex["hl"] = 1
        return {**ex, "x": round(p.x, 1), "y": round(p.y, 1), "dir": p.dir, "f": [round(p.facing[0], 2), round(p.facing[1], 2)],
                "mv": bool(p.moving), "hp": round(p.health, 1), "mhp": p.max_health, "dead": bool(g.dead),
                "held": it, "eq": eq, "blk": bool(g.blocking), "atk": round(getattr(g, "attack_anim", 0), 2),
                "hurt": round(p.hurt_flash, 2), "acd": round(p.action_cd, 2), "layer": getattr(g, "depth", 0)}


def chunk_listing(w, cx, cy):
    """Bir chunk'taki bütün nesneler (zemin, nesne, çatı katmanları)."""
    out = []
    x0, y0 = cx * 16, cy * 16
    seen = set()
    for lay in (w.tile_obj, w.floors, w.roofs):
        for ty in range(y0, y0 + 16):
            for tx in range(x0, x0 + 16):
                oid = lay.get((tx, ty))
                if oid and oid not in seen:
                    o = w.objects.get(oid)
                    if o is not None:
                        seen.add(oid)
                        out.append(o)
    out.sort(key=lambda o: o["id"])
    return out


def _jsonable(o):
    d = {}
    for k, v in o.items():
        if isinstance(v, (str, int, float, bool)) or v is None:
            d[k] = v
        elif isinstance(v, (list, tuple, dict)):
            d[k] = v
    return d


def anim_row(a):
    # v0.4.0: sona eklenen alanlar (varyant, yaş, evcil adı, saklanma) eski istemcilerce yok sayılır
    return [a.uid, a.kind, round(a.x, 1), round(a.y, 1), round(a.hp, 1), 1 if a.face_left else 0,
            round(a.hurt, 2), round(a.windup, 2), round(a.vx, 1), round(a.vy, 1), a.state,
            a.variant or "", 1 if a.age == "baby" else 0, a.pet["name"] if a.pet else "", round(a.hidden, 1)] + ([a.ev_it] if a.ev_it else [])


def kid_rows(g, px, py, rx, ry):
    from ..v1044.kids44 import rows
    return None if getattr(g, "depth", 0) else rows(g, px, py, rx, ry)


def npc_row(n):
    return [n.id, n.prof, round(n.x, 1), round(n.y, 1), n.dir, 1 if n.moving else 0, n.name, n.state,
            1 if n.inside else 0,
            (1 if n.d.get("female") else 0) | (2 if n.d.get("age") == "yaşlı" else 0)]      # 1.0.0.4.3: görünüş


# ====================================================================== HOST
class GuestLink:
    """Bir misafirin bağlantısı ve ona gönderilenlerin izi. HostSession bu alanlara self._cur üzerinden ulaşır."""
    FIELDS = {"conn": lambda: None, "guest": lambda: None, "peer": lambda: None, "peer_name": str, "token": str,
              "peer_ready": bool, "_t_state": float, "_t_world": float, "_t_ping": float, "_ping_n": int,
              "_ping_sent": dict, "rtt": lambda: None, "bad": int, "sent_chunks": dict, "last_input": lambda: None,
              "_last_inv": lambda: None, "_last_eq": lambda: None, "_last_health_t": float, "_v110_last": dict,
              "_msg_seen": set, "_h39_seqs": dict, "_last_depth": lambda: None, "tiles": list, "_x40": dict,
              "look": lambda: None, "admin": bool, "adm_nonce": str, "adm_last": str}

    def __init__(self):
        for k, f in self.FIELDS.items():
            setattr(self, k, f())


def _link_field(k):
    def get(self):
        return getattr(self.link(), k)

    def put(self, v):
        setattr(self.link(), k, v)
    return property(get, put)


class HostSession(AdminHost):
    def link(self):
        """O an işlenen misafir; hiçbiri işlenmiyorsa ilk misafir (yoksa boş bağlantı)."""
        return self._cur or (self.links[0] if self.links else self._none)

    def __init__(self, game, host_name, accept="ask", lobby=True, save_fn=None, dedicated=False):
        self.links = []
        self._none = GuestLink()
        self._cur = None
        self.dedicated = dedicated     # 1.0.0.4 sunucu programı: dünya sahibi yok, Host oyuncu değil
        self.auth = []                 # şifre bekleyen [conn, hello, nonce, deneme, t0]
        self._pw_fail = {}
        self._av = {}
        self._lost = {}
        self.g = game
        self.name = clean_name(host_name, "Host")
        self.perms = default_perms(game.mode)
        self.accept = accept           # "ask" (Host onaylar) | "auto"
        self.code = room_code()
        self.lobby = lobby
        self.started = not lobby
        self.save_fn = save_fn
        self.server = None
        self.beacon = None
        self.relay = None
        self.relay_status = ""
        self.incoming = []             # [conn, hello|None, t0]
        self.requests = []             # onay bekleyen [conn, hello]
        self.host_ready = False
        self.status = "Kapalı"
        self.chat = []                 # (kimden, metin, zaman)
        self.events = []               # arayüz bildirimleri
        self.lost_tokens = {}          # bağlantısı kopan misafir: ad -> token (yeniden bağlanma)
        self.history = []
        self.closed = False
        self._admin_init()
        game.world.tile_log = []
        game._ev40, game._ev40_n = [], 0

    # ------------------------------------------------------------ açma
    def open_lan(self, port=None):
        from .protocol import LAN_PORT
        self.server = Server(port or LAN_PORT)
        self.beacon = Beacon(self.beacon_info)
        self.status = "Açık (LAN)"
        return self.server.port

    def open_relay(self, relay_host, port=None):
        """İnternet: aracı sunucuya oda kodu ile kaydol, misafiri arka planda bekle."""
        from .protocol import RELAY_PORT

        def run():
            joined, opened, fails = 0, False, 0
            self.relay_status = "Aracı sunucuya bağlanılıyor…"
            while not self.closed:                 # 1.0.0.4: bir misafir bağlanınca oda sıradaki için yeniden açılır
                if self.full():
                    time.sleep(1.0)
                    continue
                try:
                    s = relay_open(relay_host, self.code, "host", port or RELAY_PORT)
                    opened, fails = True, 0
                    self.relay_status = ("Oda açık, kod: %s — arkadaşın bekleniyor" % self.code) if not joined else \
                        "Arkadaşın aracı sunucu üzerinden bağlandı (oda açık, kod: %s)" % self.code
                    if relay_wait_pair(s, lambda: self.closed):
                        self.incoming.append([Conn(s, "relay"), None, time.time()])
                        joined += 1
                    else:
                        s.close()
                except OSError as e:
                    fails += 1
                    self.relay_status = "Aracı sunucu hatası: %s" % e
                    if not opened or fails > 20:
                        return
                    time.sleep(3.0)
        threading.Thread(target=run, daemon=True).start()

    def open_bt(self):
        """v0.5.1 Bluetooth (Android, RFCOMM): eşleşmiş bir telefonun bağlanmasını bekler."""
        from .bt import BTServer
        self.bt_status = "Bluetooth açılıyor…"

        def got(c):
            self.incoming.append([c, None, time.time()])

        def st(t):
            self.bt_status = t
            try:
                self.g.msg(t, 6)
            except Exception:
                pass
        self.bt_server = BTServer(got, st)
        self.status = "Açık (Bluetooth)"

    def beacon_info(self):
        g = self.g
        return {"name": g.world_name, "host": self.name, "mode": g.mode, "port": self.server.port if self.server else 0,
                "players": self.count(), "max": self.limit(), "ver": C.VERSION_LABEL,
                "lock": self.access_mode(), "srv": self.dedicated,
                "open": bool(self.server and self.server.accepting)}

    def set_accepting(self, on):
        if self.server:
            self.server.accepting = bool(on)

    def addresses(self):
        port = self.server.port if self.server else 0
        return ["%s:%d" % (ip, port) for ip in local_ips()]

    # ------------------------------------------------------------ ana döngü
    def poll(self, dt):
        if self.closed:
            return
        g = self.g
        if self.server:
            for c in self.server.take():
                self.incoming.append([c, None, time.time()])
        self._handle_incoming()
        self._av = {}
        self._drain_tiles()
        for ln in list(self.links):
            if ln not in self.links:                 # aynı turda yönetici çıkardı
                continue
            self._cur = ln
            try:
                self._poll_link(dt)
            finally:
                self._cur = None
        now = time.time()
        self.admin_tick(now)
        for name, t in list(self._lost.items()):     # kopan oyuncunun görüntüsü kısa süre sonra kalkar
            if now - t > 15.0:
                del self._lost[name]
                rp = g.remote_players.get(name)
                if rp is not None and not rp.connected:
                    del g.remote_players[name]
        self._set_centers()

    def _poll_link(self, dt):
        g = self.g
        c = self.conn
        for m in c.recv_all():
            if not valid(m, "h"):
                self.bad += 1
                if self.bad > 30:
                    self._drop("Çok sayıda geçersiz paket", kick=True)
                    return
                continue
            try:
                self._handle(m)
            except Exception as e:        # misafirden gelen hiçbir veri Host'u çökertmesin
                self.bad += 1
                self.events.append("Hatalı istek reddedildi: %s" % e)
            if self.conn is None:         # misafir ayrıldı
                return
        if c.closed or time.time() - c.last_recv > TIMEOUT:
            self._drop(c.error or "zaman aşımı")
            return
        if self.peer is not None:
            self.peer.update(dt)
        if self.started and self.guest is not None:
            dep = self._depth_of(self.guest)
            if dep != self._last_depth:
                self.on_layer_change()
            self._last_depth = dep
            self._t_state -= dt
            if self._t_state <= 0:
                self._t_state = 1.0 / STATE_HZ
                if self.peer is not None:          # Host ekranındaki misafir görüntüsü
                    self.peer.apply(self.avatar_of(self.guest))
                    self.peer.look = g.actor_state(self.guest, "look")
                    self.peer.connected = True
                self._send_state()
            self._t_world -= dt
            if self._t_world <= 0:
                self._t_world = 1.0 / WORLD_HZ
                self._send_world()
        self._t_ping -= dt
        if self._t_ping <= 0:
            self._t_ping = 1.0
            self._ping_n += 1
            self._ping_sent[self._ping_n] = time.time()
            c.send({"t": "ping", "n": self._ping_n})

    # ------------------------------------------------------------ oyuncular (1.0.0.4)
    def count(self):
        return len(self.links) + (0 if self.dedicated else 1)

    def full(self):
        return self.count() >= self.limit()

    def limit(self):
        """Dünyanın oyuncu sınırı (1.0.0.4.2: Sefer Modu en fazla 2 kişi)."""
        return 2 if self.g.mode in ("sefer", "colony", "kingdom", "living", "farm") else MAX_PLAYERS

    def link_of(self, name):
        return next((ln for ln in self.links if ln.peer_name == name), None)

    @property
    def players(self):
        """Dünyadaki oyuncular: ad -> gecikme (sn; Host için 0)."""
        out = {} if self.dedicated else {self.name: 0.0}
        for ln in self.links:
            out[ln.peer_name] = ln.rtt
        return out

    def send_all(self, msg, skip=None):
        for ln in self.links:
            if ln is not skip and ln.conn is not None:
                ln.conn.send(msg)

    def looks(self):
        """Oyuncuların görünümü: ad -> look."""
        out = {} if self.dedicated else {self.name: self.g.actor_state(self.g.host_actor, "look")}
        for ln in self.links:
            if ln.guest is not None:
                out[ln.peer_name] = self.g.actor_state(ln.guest, "look")
        return out

    def avatar_of(self, actor):
        """Bir oyuncunun görünümü; aynı karede her misafir için yeniden hesaplanmaz."""
        k = id(actor)
        if k not in self._av:
            self._av[k] = avatar_state(self.g, actor)
        return self._av[k]

    def _runtime(self, actor):
        reg = getattr(self.g, "layer_runtimes", None)
        return reg.for_actor(actor) if reg is not None else None

    def _depth_of(self, actor):
        rt = self._runtime(actor)
        return rt.depth if rt is not None else getattr(self.g, "depth", 0)

    def _world_of(self, actor):
        rt = self._runtime(actor)
        return rt.world if rt is not None else self.g.world

    def _drain_tiles(self):
        """Değişen karolar o katmandaki bütün misafirlerin sırasına yazılır (biri alınca öteki kaçırmasın)."""
        by = {}
        for ln in self.links:
            if ln.guest is not None:
                by.setdefault(id(self._world_of(ln.guest)), (self._world_of(ln.guest), []))[1].append(ln)
        for w, lns in by.values():
            rows = getattr(w, "tile_log", None)
            w.tile_log = []
            if rows:
                for ln in lns:
                    ln.tiles.extend(rows)
        if not by:
            self.g.world.tile_log = []

    def _set_centers(self):
        """Chunk'lar her oyuncunun çevresinde yüklü kalır."""
        g = self.g
        by = {id(g.surface): (g.surface, []), id(g.world): (g.world, [])}
        for ln in self.links:
            if ln.guest is not None:
                w = self._world_of(ln.guest)
                p = ln.guest.state["player"]
                by.setdefault(id(w), (w, []))[1].append((p.x, p.y))
        for w, pts in by.values():
            w.extra_centers = pts

    # ------------------------------------------------------------ dünyaya giriş (1.0.0.4: açık / şifreli / davetli)
    def access_mode(self):
        return AC.mode(self.g)

    def set_password(self, text):
        AC.set_password(self.g, text)

    def set_open(self):
        AC.set_open(self.g)

    def set_invite(self):
        AC.set_invite(self.g, {ln.peer_name: ln.token for ln in self.links})

    def new_invite(self):
        return AC.new_code(self.g)

    def _ip(self, c):
        return str(c.label).rsplit(":", 1)[0]

    def _ask_password(self, c, m, tries=0):
        nonce = secrets.token_hex(12)
        self.auth.append([c, m, nonce, tries, time.time()])
        c.send({"t": "need_pw", "salt": AC.salt(self.g), "nonce": nonce, "left": AC.TRIES - tries,
                "kind": self.access_mode()})

    def _handle_auth(self, now):
        for item in list(self.auth):
            c, hello, nonce, tries, t0 = item
            if c.closed or now - t0 > 120:
                self.auth.remove(item)
                c.close()
                continue
            for m in c.recv_all(10):
                if m.get("t") == "ping" and isinstance(m.get("n"), int):
                    c.send({"t": "pong", "n": m["n"]})
                    continue
                if m.get("t") == "bye":
                    self.auth.remove(item)
                    c.close()
                    break
                if m.get("t") != "auth" or not valid(m, "h"):
                    continue
                self.auth.remove(item)
                ip = self._ip(c)
                good = AC.check(self.g, nonce, m["proof"])
                if good:
                    self._pw_fail.pop(ip, None)
                    why = self._why_not(hello)
                    if why:
                        self._reject(c, why)                    # giremeyenin davet kodu harcanmaz
                        break
                    if self.access_mode() == "invite":
                        AC.drop_code(self.g, good)
                        AC.add_member(self.g, clean_name(hello["name"]), hello["token"])
                        AC.unblock(self.g, clean_name(hello["name"]))
                        if self.save_fn:
                            self.save_fn()
                    self._accept(c, hello)
                    break
                f = self._pw_fail.setdefault(ip, [0, now])
                f[0] += 1
                f[1] = now
                if tries + 1 >= AC.TRIES:
                    self._reject(c, "Davet kodu geçersiz. Dünya sahibinden yeni kod iste."
                                 if self.access_mode() == "invite" else "Şifre yanlış. Biraz sonra yeniden dene.")
                else:
                    self._ask_password(c, hello, tries + 1)
                break
            else:
                if now - getattr(c, "_kept", 0) > 2.0:
                    c._kept = now
                    c.send({"t": "ping", "n": 0})

    def _keep_pending(self, now):
        """v1.0.0.3.4 Wi-Fi düzeltmesi: Host onayı beklenirken misafirin bağlantısı canlı tutulur. Eskiden bekleyen
        isteklere hiç yanıt gidilmediği için misafir 12 sn sonra 'zaman aşımı' ile düşüyordu."""
        for item in list(self.requests):
            c = item[0]
            if c.closed:
                self.requests.remove(item)
                continue
            for m in c.recv_all(20):
                if m.get("t") == "ping" and isinstance(m.get("n"), int):
                    c.send({"t": "pong", "n": m["n"]})
            if now - getattr(c, "_kept", 0) > 2.0:
                c._kept = now
                c.send({"t": "ping", "n": 0})

    def _handle_incoming(self):
        now = time.time()
        self._keep_pending(now)
        self._handle_auth(now)
        for item in list(self.incoming):
            c, hello, t0 = item
            if c.closed or now - t0 > 15:
                self.incoming.remove(item)
                c.close()
                continue
            for m in c.recv_all(5):
                if m.get("t") != "hello" or not valid(m, "h"):
                    self._reject(c, "Geçersiz bağlantı isteği.")
                    break
                self.incoming.remove(item)
                self._consider(c, m)
                break

    def _why_not(self, m):
        """Bu oyuncu neden giremez? (None: girebilir)"""
        g = self.g
        name = clean_name(m["name"])
        if m["proto"] != PROTO_VERSION:
            return "Ağ protokolü uyumsuz (Host %d, sen %d). Aynı oyun sürümünü kullanın." % (PROTO_VERSION, m["proto"])
        if m["ver"] != C.VERSION:
            return "Oyun sürümü farklı (Host %s, sen %s). İki cihazda aynı sürüm olmalı." % (C.VERSION, m["ver"])
        if m["save"] != C.SAVE_VERSION or m["gen"] != C.WORLDGEN_VERSION:
            return "Kayıt/dünya üretim sürümü uyumsuz."
        if not mp_allowed(g.mode):
            return MP_BLOCKED.get(g.mode, "Bu modda çok oyunculu yok.")
        if name == self.name and not self.dedicated:
            return "Bu ad Host tarafından kullanılıyor; başka bir ad seç."
        old = self.link_of(name)
        if old is not None:
            if not same_token(old.token, m["token"]):
                return "Bu ad dünyada kullanılıyor; başka bir ad seç."
        elif self.full():
            return "Dünya dolu (en fazla %d oyuncu)." % self.limit()
        elif self.access_mode() != "invite" and not self._asks() and AC.blocked(g, m["token"]):
            return "Bu dünyadan çıkarıldın. Dönmek için dünyayı yönetenle konuş."
        elif self.dedicated or self.access_mode() != "open":      # onaylayan kimse yok: ad sahibinindir
            known = self._known(name)
            if known and not same_token(known, m["token"]):
                return "Bu ad bu dünyada başka bir oyuncunun; başka bir ad seç."
        return None

    def _asks(self):
        """Girmek isteyeni Host tek tek onaylıyor mu?"""
        return self.access_mode() == "open" and not self.dedicated and self.accept == "ask"

    def _known(self, name):
        return self.lost_tokens.get(name) or (self.g.saved_guests.get(name, {}).get("token"))

    def _consider(self, c, m):
        name = clean_name(m["name"])
        why = self._why_not(m)
        if why:
            self._reject(c, why)
            return
        mode = self.access_mode()
        if mode == "invite" and AC.is_member(self.g, name, m["token"]):
            self._accept(c, m)                          # daha önce davetle girmişti
            return
        if mode != "open":
            f = self._pw_fail.get(self._ip(c))
            if f and f[0] >= AC.TRIES * 2 and time.time() - f[1] < 60:
                self._reject(c, "Çok fazla yanlış deneme oldu. Bir dakika sonra yeniden dene.")
                return
            self._ask_password(c, m)
            return
        known = self._known(name)
        same = self.link_of(name) is not None
        if same or same_token(known, m["token"]) and not AC.blocked(self.g, m["token"]):
            self._accept(c, m)              # yeniden bağlanma: önceki oturum kimliği doğrulandı
        elif self.accept == "auto" or (getattr(self, "serve", False) and not AC.blocked(self.g, m["token"]) and name in getattr(self, "known", ())):
            self._accept(c, m)
        else:
            self.requests.append([c, m])
            self.events.append("%s katılmak istiyor." % name)

    def answer_request(self, idx, ok):
        if not (0 <= idx < len(self.requests)):
            return
        c, m = self.requests.pop(idx)
        why = "Host isteğini reddetti." if not ok else self._why_not(m)
        if why:
            self._reject(c, "Dünya dolu." if ok and why.startswith("Dünya dolu") else why)
        else:
            AC.unblock(self.g, clean_name(m["name"]))
            self._accept(c, m)

    def _reject(self, c, why):
        c.send({"t": "reject", "why": why})
        threading.Timer(0.5, c.close).start()

    def _accept(self, c, m):
        g = self.g
        name = clean_name(m["name"])
        old = self.link_of(name)
        if old is not None:                         # aynı oyuncu, eski bağlantısı henüz düşmemiş
            self._with(old, self._drop, "yeniden bağlandı")
        ln = GuestLink()
        ln.conn = c
        ln.peer = RemoteAvatar(name)
        ln.peer_name = name
        ln.token = m["token"]
        ln.look = m["look"] if isinstance(m.get("look"), dict) else None
        self.links.append(ln)
        self._lost.pop(name, None)
        self.history.append((time.strftime("%d.%m %H:%M"), name, c.label))
        c.send({"t": "welcome", "host": self.name, "world": g.world_name, "mode": g.mode, "seed": g.seed,
                "perms": self.perms, "lobby": not self.started, "srv": self.dedicated})
        self.status = "%s bağlandı" % name
        self.events.append("%s bağlandı." % name)
        if self.started:
            self._with(ln, self._start_guest)
        else:
            self._send_lobby()

    def _with(self, ln, fn, *a, **k):
        """fn'yi bu misafirin bağlantısı seçiliyken çalıştırır."""
        prev, self._cur = self._cur, ln
        try:
            return fn(*a, **k)
        finally:
            self._cur = prev

    def _send_lobby(self):
        self.send_all({"t": "lobby", "info": self.lobby_info()})

    def lobby_info(self):
        g = self.g
        return {"world": g.world_name, "host": self.name, "mode": g.mode, "seed": g.seed,
                "players": [self.name] + [ln.peer_name for ln in self.links], "max": self.limit(),
                "ready": {"host": self.host_ready,
                          "guest": bool(self.links) and all(ln.peer_ready for ln in self.links)},
                "readys": {ln.peer_name: ln.peer_ready for ln in self.links}, "method": self.method_name(),
                "status": self.status, "loaded": True}

    def method_name(self):
        if self.conn is not None and self.conn.label == "relay":
            return "İnternet (aracı sunucu)"
        return "LAN / IP"

    def set_ready(self, on):
        self.host_ready = bool(on)
        self._send_lobby()

    def can_start(self):
        return bool(self.links) and all(ln.peer_ready for ln in self.links) and self.host_ready and not self.started

    def start_game(self):
        if self.started:
            return True
        if not self.can_start():
            return False
        self.started = True
        for ln in list(self.links):
            self._with(ln, self._start_guest)
        return True

    def _start_guest(self):
        g = self.g
        name = self.peer.name
        saved = g.saved_guests.pop(name, None)
        if name in g.guests:
            self.guest = g.guests[name]
            self.guest.connected = True
        else:
            g._new_look40 = self.look
            hp = g.actor_player(g.host_actor)
            self.guest = g.new_guest(name, self.token, saved=saved)
            gp = self.guest.state["player"]
            if self.dedicated:                      # sunucuda Host yok: yeni gelen dünyanın başlangıcında doğar
                if not saved:
                    gp.x, gp.y = g.server_spawn()
            elif not saved or math.hypot(gp.x - hp.x, gp.y - hp.y) > 6000 or getattr(g, "depth", 0) > 0:
                gp.x, gp.y = g._free_spot(g.world, int(hp.x // TILE) + 1, int(hp.y // TILE)) \
                    if hasattr(g, "_free_spot") else (hp.x + 40, hp.y)
        if g.sefer is not None:                     # 1.0.0.4.2: gelen oyuncu merkezde başlar ya da seferine döner
            from ..v1042.sefer import seat_guest
            seat_guest(g, self.guest)
        self.guest.token = self.token
        g.remote_players[name] = self.peer
        with g.acting(g.host_actor):
            world = g._to_save()
        for k in AC.PRIVATE:                        # öteki oyuncuların kaydı ve dünya şifresi misafire gitmez
            world.pop(k, None)
        self._last_depth = getattr(g, "depth", 0)   # gönderilen dünya Host'un katmanı
        self.tiles = []
        self._h39_seqs = {}
        self._t_state = 0.012 * len(self.links)     # misafirlere aynı karede gönderilmez
        self.sent_chunks = {}
        self._last_inv = self._last_eq = None
        self.conn.send({"t": "start", "world": world, "me": self._me_full()})
        g.msg("%s dünyana katıldı." % name, 4)
        self.tell("%s dünyaya katıldı." % name, skip=self._cur)
        g.journal_event("%s ile birlikte oynandı" % name)

    def _me_full(self):
        g = self.g
        d = g.guest_dump(self.guest)
        d["perms"] = self.perms
        d["dead"] = self.guest.state["dead"]
        return d

    def tell(self, text, skip=None):
        """Öteki misafirlere bilgi yazısı."""
        for ln in self.links:
            if ln is not skip and ln.guest is not None:
                self.g.run_as(ln.guest, self.g.msg, text, 4)

    def _drop(self, why, kick=False):
        g = self.g
        ln = self.link()
        c = ln.conn
        if c is not None:
            if kick:
                c.send({"t": "bye", "why": why})
            c.close(flush=True)
        ln.conn = None
        if ln in self.links:
            self.links.remove(ln)
        if ln.guest is not None:
            name = ln.guest.name
            g.saved_guests[name] = g.guest_dump(ln.guest)          # misafir durumu Host dünyasında korunur
            self.lost_tokens[name] = ln.guest.token
            g.guests.pop(name, None)
            ln.guest = None
            self._set_centers()
            if ln.peer:
                ln.peer.connected = False
                self._lost[name] = time.time()
            g.msg("%s ile bağlantı koptu (%s). Tekrar bağlanabilir." % (name, why), 5)
            self.tell("%s dünyadan ayrıldı." % name)
            if self.save_fn:
                self.save_fn()
        ln.peer_ready = False
        self.status = "Bağlantı kesildi: %s" % why
        self.events.append(self.status)
        if not self.started:
            self._send_lobby()

    def kick(self, name=None):
        """Bir oyuncuyu çıkarır (ad verilmezse ilk misafir)."""
        ln = self.link_of(name) if name else (self.links[0] if self.links else None)
        if ln is None:
            return
        AC.drop_member(self.g, ln.peer_name)                 # davetli dünyaya dönmek için yeni kod gerekir
        AC.block(self.g, ln.peer_name, ln.token)             # ötekilerde geri alınana (ya da onaylanana) kadar giremez
        self._with(ln, self._drop, "%s seni dünyadan çıkardı" % ("Yönetici" if self.dedicated else "Host"), kick=True)
        self._lost.pop(ln.peer_name, None)
        self.g.remote_players.pop(ln.peer_name, None)

    def close(self):
        self.send_all({"t": "bye", "why": "Host oturumu kapattı."})
        for ln in list(self.links):
            self._with(ln, self._drop, "oturum kapandı", kick=False)
        for item in self.requests + self.auth:
            item[0].close()
        self.requests, self.auth = [], []
        self.closed = True
        if self.server:
            self.server.close()
        if self.beacon:
            self.beacon.close()
        if getattr(self, "bt_server", None) is not None:
            self.bt_server.close()
        self.g.remote_players = {}
        self.status = "Kapalı"

    def set_perm(self, key, on):
        if key not in PERM_KEYS:
            return
        if key == "creative" and self.g.mode != "creative":
            on = False                     # Sonsuz/Barışçıl'da Yaratıcı yetkisi yok
        self.perms[key] = bool(on)
        if self.dedicated:                 # sunucu yeniden başlayınca izinler kalır
            AC._put(self.g, "perms", dict(self.perms))
        self.send_all({"t": "perms", "perms": self.perms})

    def say(self, text):
        text = text.strip()[:200]
        if not text:
            return
        self.chat.append((self.name, text, time.time()))
        self.send_all({"t": "chat", "text": text})

    # ------------------------------------------------------------ misafirden gelenler
    def _handle(self, m):
        t = m["t"]
        g = self.g
        if t == "ping":
            self.conn.send({"t": "pong", "n": m["n"]})
            return
        if t == "pong":
            t0 = self._ping_sent.pop(m["n"], None)
            if t0:
                self.rtt = time.time() - t0
            return
        if t == "chat":
            text = "".join(ch for ch in m["text"] if ch.isprintable())[:200].strip()
            if text:
                self.chat.append((self.peer.name, text, time.time()))
                g.msg("%s: %s" % (self.peer.name, text), 5)
                self.send_all({"t": "chat", "text": text, "from": self.peer.name}, skip=self.link())
            return
        if t == "ready":
            self.peer_ready = m["on"]
            self._send_lobby()
            return
        if t == "bye":
            self._drop(m["why"][:80] or "ayrıldı")
            return
        if t == "adm":
            self._admin_msg(m)
            return
        if not self.started or self.guest is None:
            return
        if t == "input":
            self._input(m)
        elif t == "rpc":
            self._rpc(m["m"], m["a"])
        elif t == "inv_set":
            self._inv_set(m["slots"])
        elif t == "chest_set":
            self._chest_set(m)
        elif t == "veh_set":
            with g.acting(self.guest):
                if not X40.veh_set(g, self, m["slots"], m["items"]):
                    self._last_inv = None
                    self._x40.pop("veh", None)

    def _input(self, m):
        g = self.g
        a = self.guest
        st = a.state
        p = st["player"]
        st["hotbar_index"] = max(0, min(8, int(m["hb"])))
        st["interact_held"] = bool(m["held"])
        st["running"] = bool(m["run"])
        p.moving = bool(m["mv"])
        if m["dir"] in ("up", "down", "left", "right"):
            p.dir = m["dir"]
        fx, fy = float(m["fx"]), float(m["fy"])
        L = math.hypot(fx, fy)
        if L > 0.01:
            p.facing = (fx / L, fy / L)
        with g.acting(a):
            g.set_blocking(bool(m["blk"]))
        if st["dead"]:
            return
        now = time.time()
        if X41.ride_input(st, a, p):                   # 1.0.0.4.1: maden arabasında konumu Host yürütür
            self.last_input = (now, p.x, p.y)
            return
        nx, ny = float(m["x"]), float(m["y"])
        last = self.last_input or (now - 0.1, p.x, p.y)
        el = max(0.03, min(1.0, now - last[0]))
        speed = C.PLAYER_SPEED * (1.7 if st["running"] else 1.0) * 1.6
        if st["dodge_t"] > 0 or getattr(a, "dodge_recent", 0) > now:
            speed += 700
        max_d = speed * el + 24
        d = math.hypot(nx - p.x, ny - p.y)
        with g.acting(a):
            ok = d <= max_d * g.guest_speed_k() and not g.guest_blocked(nx, ny)
        if ok:
            p.x, p.y = nx, ny
        else:                                  # imkânsız hız ya da duvar içi: Host konumu düzeltir
            self.conn.send({"t": "fix", "x": round(p.x, 1), "y": round(p.y, 1)})
        self.last_input = (now, p.x, p.y)

    RPC = {"interact": (), "use_selected": (), "craft": (str, int), "satchel_transfer": (str, int),
           "cancel_craft": (int,), "equip": (int,),
           "unequip": (str,), "drop_slot": (int, int), "fill_bowl": (int,), "eat": (int,), "use_scroll": (int,),
           "campfire_action": (str, str), "upgrade": (list, str), "repair": (list,), "dodge": (float, float),
           "respawn": (), "close_ui": (), "creative_supply": (), "build": (str, int, int, int),
           "build_remove": (int, int), "set_hotbar": (int,), "use_slot": (int,), "destroy_slot": (int,),
           "equip_to": (int, str), "coop": (str, int), "mark": (int, int, int, str, int)}
    RPC.update(V110_RPC)                                   # v1.1.0 savaş ve büyü istekleri
    RPC.update(X40.X40_RPC)                                # 1.0.0.4 ışınlanma, yuvalar, araç, yetenek

    def _rpc(self, name, args):
        g = self.g
        sig = self.RPC.get(name)
        if name == "craft" and len(args) == 1:          # geriye uyumlu tek adet isteği
            sig = (str,)
        if name == "mark" and len(args) == 4:           # eski istemciler için varsayılan renk
            sig = (int, int, int, str)
        if sig is None or len(args) != len(sig):
            raise ValueError("bilinmeyen istek: %s" % name)
        conv = []
        for typ, v in zip(sig, args):
            if typ is float:
                if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
                    raise ValueError("geçersiz argüman")
                conv.append(max(-1.0, min(1.0, float(v))))
            elif typ is int:
                if isinstance(v, bool) or not isinstance(v, int):
                    raise ValueError("geçersiz argüman")
                conv.append(v)
            elif not isinstance(v, typ):
                raise ValueError("geçersiz argüman")
            else:
                conv.append(v)
        a = self.guest
        st = a.state
        inv_n = st["inventory"].size
        perms = self.perms
        if st["dead"] and name != "respawn":
            return
        if name == "mark":                                 # v1.0.0 ortak harita işareti
            g.share_marker(conv[0], conv[1], conv[2], conv[3], a.name, conv[4] if len(conv) > 4 else 0)
            return
        with g.acting(a):
            if name in V110_RPC:                           # v1.1.0: Host kurallarıyla, misafirin aktöründe
                _v110_rpc(g, self, name, conv, self._where)
                return
            if name in X40.X40_RPC:
                X40.host_rpc(g, self, name, conv)
                return
            if name == "coop":                             # v1.0.0 eşya ver / iyileştir (sunucuda doğrulanır)
                if conv[0] in ("give", "heal") and (conv[0] != "give" or 0 <= conv[1] < inv_n):
                    g.coop_action(conv[0], conv[1])
                return
            if name == "interact":
                if self._interact_allowed():
                    g.interact()
            elif name == "use_selected":
                it = g.selected_item()
                if it and ITEMS[it]["cat"] == "placeable" and not perms["build"]:
                    g.msg("Host inşa iznini kapattı.", 2)
                else:
                    g.use_selected()
            elif name == "craft":
                if not perms["craft"]:
                    g.msg("Host üretim iznini kapattı.", 2)
                elif conv[0] in RECIPE_BY_ID:
                    g.craft(conv[0], conv[1] if len(conv) > 1 else 1)
            elif name == "cancel_craft":
                if 0 <= conv[0] < len(g.craft_queue):
                    g.cancel_craft(conv[0])
            elif name == "satchel_transfer":
                direction, index = conv
                bag = g.equipment.get("bag")
                if bag and len(bag) > 3 and isinstance(bag[3], dict) and 0 <= index < 60:
                    from ..items import ITEMS as _IT
                    bn = int(_IT.get(bag[0], {}).get("bag_slots", 24))
                    from ..inventory import Inventory
                    storage = bag[3].get("storage")
                    if not isinstance(storage, list):
                        storage = [None] * bn
                    storage = (storage + [None] * bn)[:bn]
                    bag[3]["storage"] = storage
                    satchel = Inventory(bn)
                    satchel.slots = storage
                    if direction == "to_bag" and 0 <= index < inv_n:
                        g.inventory.transfer_slot_to(index, satchel)
                    elif direction == "to_inventory" and index < bn:
                        satchel.transfer_slot_to(index, g.inventory)
            elif name in ("equip", "fill_bowl", "eat", "use_scroll", "use_slot", "destroy_slot"):
                i = conv[0]
                if 0 <= i < inv_n and g.inventory.slots[i]:
                    getattr(g, name)(i)
            elif name == "equip_to":
                i, slot = conv
                if 0 <= i < inv_n and g.inventory.slots[i] and slot in g.equipment:
                    g.equip(i, slot)
            elif name == "unequip":
                if conv[0] in g.equipment:
                    g.unequip(conv[0])
            elif name == "drop_slot":
                i, n = conv
                if 0 <= i < inv_n and g.inventory.slots[i] and 1 <= n <= 999:
                    g.drop_slot(i, n)
            elif name == "campfire_action":
                o = g.world.objects.get(conv[0])
                if o and o["kind"] == "campfire" and self._near(o, 3.5) and conv[1] in ("fuel", "cook", "boil", "light", "take"):
                    g.campfire_action(o, conv[1])
            elif name in ("upgrade", "repair"):
                where = self._where(conv[0])
                if where:
                    if name == "upgrade":
                        g.upgrade(where, conv[1])
                    else:
                        g.repair(where)
            elif name == "dodge":
                if g.dodge(*conv):
                    a.dodge_recent = time.time() + 0.5
            elif name == "respawn":
                if g.dead:
                    g.guest_respawn(a)
            elif name == "close_ui":
                g.open_chest = None
                g.open_campfire = None
            elif name == "creative_supply":
                if perms["creative"] and g.mode == "creative":
                    g.creative_supply()
            elif name == "build":
                piece, tx, ty, rot = conv
                if not perms["build"]:
                    g.msg("Host inşa iznini kapattı.", 2)
                elif piece in ITEMS:
                    g.build_toggle(True)
                    g.build_select(piece)
                    g.build["rot"] = max(0, rot) % (17 if ITEMS[piece].get("rb43") == "corner" or piece == "wood_corner" else 2)
                    g.build["wood"] = getattr(self.guest, "bmat43", None)      # 1.0.0.4.3: misafirin seçtiği malzeme
                    if g.build_set_cursor(tx, ty):
                        g.build_confirm()
                    g.build = None
            elif name == "build_remove":
                tx, ty = conv
                if not perms["break"]:
                    g.msg("Host kırma iznini kapattı.", 2)
                else:
                    g.build_toggle(True)
                    g.build_set_remove(True)
                    if g.build_set_cursor(tx, ty):
                        g.build_remove()
                    g.build = None
            elif name == "set_hotbar":
                g.hotbar_index = max(0, min(8, conv[0]))

    def _where(self, w):
        if len(w) != 2:
            return None
        kind, v = w
        if kind == "inv" and isinstance(v, int) and 0 <= v < self.g.inventory.size:
            return ("inv", v)
        if kind == "eq" and isinstance(v, str) and v in self.g.equipment:
            return ("eq", v)
        return None

    def _near(self, o, tiles):
        p = self.g.player
        return math.hypot((o["tx"] + 0.5) * TILE - p.x, (o["ty"] + 0.5) * TILE - p.y) <= tiles * TILE

    def _interact_allowed(self):
        """İzin denetimi: misafirin önündeki hedefe göre (Host aktör bağlamında çağrılır)."""
        g = self.g
        from ..world import STRUCTURES, STORAGE
        perms = self.perms
        tx, ty = g.front_tile()
        o = g.world.obj_at(tx, ty)
        if o is None:
            return True
        k = o["kind"]
        if k in STORAGE:
            if not perms["chest"]:
                g.msg("Host sandık iznini kapattı.", 2)
                return False
            if k == "bond_chest":                                    # 1.0.0.4.3: herkes kendi deposunu açar
                return True
            for a in [g.host_actor] + list(g.guests.values()):       # 1.0.0.4: öteki oyuncuların hepsi
                other = g.actor_state(a, "open_chest") if a is not g._cur_actor else None
                if other is not None and other.get("id") == o["id"]:
                    g.msg("Bu sandığı şu an diğer oyuncu kullanıyor.", 2)
                    return False
            return True
        if k in STRUCTURES:
            it = g.selected_item()
            if it and ITEMS[it]["cat"] in ("tool", "weapon") and not perms["break"]:
                g.msg("Host yapı kırma iznini kapattı.", 2)
                return False
            return True
        if not perms["gather"]:
            g.msg("Host kaynak toplama iznini kapattı.", 2)
            return False
        return True

    # --- envanter ve sandık: korunum denetimli değişim
    @staticmethod
    def _bag(slots):
        out = {}
        for s in slots:
            if s is None:
                continue
            if not isinstance(s, list) or len(s) < 2 or s[0] not in ITEMS or not isinstance(s[1], int) or s[1] <= 0:
                raise ValueError("geçersiz yuva")
            key = repr([s[0]] + ([s[2]] if len(s) > 2 else []) + ([sorted(s[3].items())] if len(s) > 3 and isinstance(s[3], dict) else []))
            out[key] = out.get(key, 0) + s[1]
        return out

    def _valid_layout(self, slots, size):
        from ..items import stack_size
        if not isinstance(slots, list) or len(slots) != size:
            return False
        for s in slots:
            if s is None:
                continue
            if not isinstance(s, list) or s[0] not in ITEMS or not isinstance(s[1], int) or s[1] <= 0:
                return False
            if s[1] > stack_size(s[0]):
                return False
        return True

    def _inv_set(self, slots):
        """Misafir envanterini yeniden düzenledi (taşıma/bölme/sıralama). Eşyaların toplamı aynı kalmalı."""
        inv = self.guest.state["inventory"]
        if not self._valid_layout(slots, inv.size) or self._bag(slots) != self._bag(inv.to_list()):
            self._last_inv = None                  # reddet: doğru envanter yeniden gönderilir
            return
        inv.load_list(slots)

    def _chest_set(self, m):
        g = self.g
        a = self.guest
        chest = g.world.objects.get(m["id"])
        st = a.state
        if chest is None or st["open_chest"] is None or st["open_chest"].get("id") != m["id"]:
            self._last_inv = None
            return
        with g.acting(a):
            if not self._near(chest, 4.5 if chest["kind"] in ("minecart", "cargo_wagon") else 3.5):
                return
            inv = g.inventory
            cinv = g.chest_inventory(chest)
            ok = (self._valid_layout(m["slots"], inv.size) and self._valid_layout(m["items"], cinv.size) and
                  self._sum(self._bag(m["slots"]), self._bag(m["items"])) ==
                  self._sum(self._bag(inv.to_list()), self._bag(cinv.to_list())))
            if not ok:
                self._last_inv = None
                self.sent_chunks.pop(self._chunk_of(chest), None)
                return
            inv.load_list(m["slots"])
            cinv.load_list(m["items"])
            g.store_chest(chest, cinv)
        self.sent_chunks.pop(self._chunk_of(chest), None)

    @staticmethod
    def _sum(a, b):
        out = dict(a)
        for k, v in b.items():
            out[k] = out.get(k, 0) + v
        return out

    @staticmethod
    def _chunk_of(o):
        return (o["tx"] >> 4, o["ty"] >> 4)

    # ------------------------------------------------------------ misafire gönderilenler
    def _send_state(self):
        if self.guest is None:
            return
        with self.g.acting(self.guest):
            self._send_state_active_actor()

    def _send_state_active_actor(self):
        g = self.g
        a = self.guest
        st = a.state
        p = st["player"]
        h = st["health"]
        me = {"hp": round(p.health, 2), "mhp": p.max_health, "hu": round(p.hunger, 2), "th": round(p.thirst, 2),
              "dead": st["dead"], "cause": st["death_cause"], "hb": st["hotbar_index"],
              "cq": st["craft_queue"], "inv_cd": round(p.action_cd, 2), "inv": None, "eq": None, "buffs": st["buffs"],
              "blk": st["blocking"], "dodge": round(st["dodge_t"], 3), "invuln": round(p.invuln, 2),
              "hurt": round(p.hurt_flash, 2), "slow": round(st["slow_t"], 2), "pcd": round(st["potion_cd"], 2)}
        me["x40"] = X40.state_for(g, self, self.link())
        me["v110"] = _v110_state(g, st, self._v110_last)
        now = time.time()
        if now - self._last_health_t > 0.4:
            self._last_health_t = now
            me["health"] = h.to_dict()
            me["sh"] = st["shelter"]
            me["warm"] = st["warm"]
        inv = st["inventory"].to_list()
        if inv != self._last_inv:
            self._last_inv = inv
            me["inv"] = inv
        eqr = {k: v for k, v in st["equipment"].items()}
        if eqr != self._last_eq:
            self._last_eq = {k: (list(v) if v else None) for k, v in eqr.items()}
            me["eq"] = eqr
        msgs = []
        for msg in st["messages"]:
            if id(msg) not in self._msg_seen:
                self._msg_seen.add(id(msg))
                msgs.append([msg[0], msg[1]])
        if len(self._msg_seen) > 400:
            self._msg_seen = {id(x) for x in st["messages"]}
        if msgs:
            me["msgs"] = msgs
        if st["sounds"]:
            me["snd"] = list(set(st["sounds"]))[:8]
            st["sounds"].clear()
        ui = None
        if st["open_chest"] is not None:
            ui = {"kind": "chest", "id": st["open_chest"]["id"]}
        elif st["open_campfire"] is not None:
            ui = {"kind": "campfire", "id": st["open_campfire"]["id"]}
        elif st["open_craft"]:
            ui = {"kind": "craft", "station": st["open_craft"] if isinstance(st["open_craft"], str) else ""}
            g.open_craft = False                           # acting içinde: durum g üzerinde yaşar
        if ui:
            me["ui"] = ui
        # dünya geneli
        px, py = p.x, p.y
        vw, vh = getattr(self.guest, "view43", None) or (VIEW_W, VIEW_H)         # 1.0.0.4.3: misafirin görüş alanı
        rx, ry = vw * TILE, vh * TILE
        an = [anim_row(x) for x in g.animals.animals if x.alive and abs(x.x - px) < rx and abs(x.y - py) < ry]
        dr = [[i, d["item"], d["n"], round(d["x"], 1), round(d["y"], 1)] for i, d in enumerate(g.world.drops)
              if abs(d["x"] - px) < rx and abs(d["y"] - py) < ry][:80]
        bo = [{"bid": b.bid, "x": round(b.x, 1), "y": round(b.y, 1), "hp": round(b.hp, 1), "max_hp": b.max_hp,
               "phase": b.phase, "face": list(b.face), "hurt": round(b.hurt, 2), "alive": b.alive,
               "zones": [[round(v, 1) if isinstance(v, float) else v for v in z] if isinstance(z, (list, tuple)) else z
                         for z in getattr(b, "zones", [])][:12], "anim": round(getattr(b, "anim", 0), 2)}
              for b in g.bosses if b.alive]
        pr = [X40.proj_row(q) for q in g.projectiles if abs(q["x"] - px) < rx and abs(q["y"] - py) < ry][:40]
        others = {ln.peer_name: self.avatar_of(ln.guest) for ln in self.links if ln.guest is not None and ln.guest is not a}
        fl = [[round(f[0], 1), round(f[1], 1), f[2], round(f[3], 2)] for f in g.floaters
              if abs(f[0] - px) < rx and abs(f[1] - py) < ry][-12:]
        self.conn.send({"t": "state", "tm": round(g.time, 5), "day": g.day, "pt": round(g.play_time, 2),
                        "depth": getattr(g, "depth", 0), "me": me, "host": None if self.dedicated else self.avatar_of(g.host_actor),
                        "ps": others, "an": an, "dr": dr, "bo": bo,
                        "pr": pr, "fl": fl, "ping": round((self.rtt or 0) * 1000), "mk": g.shared_markers_rows(),
                        "np": [npc_row(n) for n in getattr(g, "active_npcs", [])
                               if abs(n.x - px) < rx and abs(n.y - py) < ry][:14],
                        "k44": kid_rows(g, px, py, rx, ry),                        # 1.0.0.4.4: köyün çocukları
                        # v1.0.0.3.5 (v1.0.0 Final §5.10): ortak görevler ve Yaratıcı hava ayarı misafirde de aynı
                        "qs": [[str(q.get("title", ""))[:40], int(q.get("prog", 0)), int(q.get("n", 1)),
                                str(q.get("type", ""))[:12]] for q in (getattr(g, "quests", None) or {}).get("active", [])][:6],
                        "wo": getattr(g, "weather_override", None)})

    def _send_world(self):
        if self.guest is None:
            return
        with self.g.acting(self.guest):
            self._send_world_active_actor()

    def _send_world_active_actor(self):
        """Chunk bazlı dünya farkı: misafirin bulunduğu katmanın chunk farklarını gönderir."""
        g = self.g
        w = g.world
        p = self.guest.state["player"]
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        put = {}
        vw, vh = getattr(self.guest, "view43", None) or (VIEW_W, VIEW_H)
        cx0, cx1 = (ptx - vw) >> 4, (ptx + vw) >> 4
        cy0, cy1 = (pty - vh) >> 4, (pty + vh) >> 4
        layer = getattr(g, "depth", 0)
        for cy in range(cy0, cy1 + 1):
            for cx in range(cx0, cx1 + 1):
                if (cx, cy) not in w.chunks:
                    continue
                objs = chunk_listing(w, cx, cy)
                hsh = hash(repr([(o["id"], o["kind"], o.get("state"), o.get("hp"), o.get("rot"),
                                  repr(o.get("data"))) for o in objs]))
                key = (layer, cx, cy)
                if self.sent_chunks.get(key) != hsh:
                    self.sent_chunks[key] = hsh
                    put["%d,%d" % (cx, cy)] = [_jsonable(o) for o in objs]
        tiles, self.tiles = self.tiles[:4000], self.tiles[4000:]
        if len(self.sent_chunks) > 600:
            self.sent_chunks = {}
        if put or tiles:
            self.conn.send({"t": "world", "chunks": put, "tiles": [[x, y, t] for x, y, t in tiles],
                            "depth": layer, "removed": []})

    def on_layer_change(self):
        """Misafirin katman geçişini Host'tan bağımsız olarak istemciye bildir."""
        g = self.g
        if self.conn and self.started and self.guest is not None:
            with g.acting(self.guest):
                p = g.player
                self._drain_tiles()
                self.tiles = []
                self.sent_chunks = {}
                self.conn.send({"t": "layer", "depth": g.depth, "x": round(p.x, 1), "y": round(p.y, 1),
                                "tiles": [[k[0], k[1], v] for k, v in list(g.world.tile_over.items())[:20000]]})


for _k in GuestLink.FIELDS:
    setattr(HostSession, _k, _link_field(_k))


# ====================================================================== İSTEMCİ
class ClientSession:
    """Misafir tarafı. connect_*() ile bağlanır; poll() her karede çağrılır."""

    def __init__(self, name, token):
        self.name = clean_name(name)
        self.token = token
        self.conn = None
        self.status = "Bağlı değil"
        self.error = ""
        self.welcome = None
        self.lobby = None
        self.ready = False
        self.game = None
        self.perms = {}
        self.chat = []
        self.events = []
        self.host_peer = None
        self.look = None                # bu cihazdaki karakter görünümü
        self.looks = {}
        self.admin = RemoteHost(self)   # sahipsiz sunucuda yönetici şifresiyle açılır
        self.peers = {}                 # 1.0.0.4: ad -> öteki oyuncu (Host dahil)
        self.password = ""              # şifreli dünya: bu oturumda yazılan şifre (yeniden bağlanırken kullanılır)
        self.need_pw = None             # Host şifre istedi: {"salt", "nonce", "left"}
        self.ended = False
        self.end_reason = ""
        self._t_in = 0.0
        self._t_ping = 0.0
        self._seq = 0
        self._ping_n = 0
        self._ping_sent = {}
        self.rtt = None
        self.addr = None
        self.reconnecting = 0
        self._started_once = False
        self.pending_start = None

    # ------------------------------------------------------------ bağlanma
    def connect_ip(self, host, port):
        self.addr = ("ip", host, int(port))
        self._open()

    def connect_relay(self, relay_host, code, port=None):
        self.addr = ("relay", relay_host, code.strip().upper(), port)
        self._open()

    def connect_bt(self, address):
        self.addr = ("bt", address)
        self._open()

    def _open(self):
        self.status = "Bağlanıyor…"
        self.error = ""

        def run():
            try:
                if self.addr[0] == "ip":
                    c = connect(self.addr[1], self.addr[2])
                elif self.addr[0] == "bt":
                    from .bt import connect_bt
                    c = connect_bt(self.addr[1])
                else:
                    from .protocol import RELAY_PORT
                    s = relay_open(self.addr[1], self.addr[2], "join", self.addr[3] or RELAY_PORT)
                    c = Conn(s, "relay")
                c.send({"t": "hello", "name": self.name, "token": self.token, "ver": C.VERSION, "look": self.look or {},
                        "proto": PROTO_VERSION, "save": C.SAVE_VERSION, "gen": C.WORLDGEN_VERSION})
                self.conn = c
                self.status = "Host onayı bekleniyor…"
            except OSError as e:
                self.error = "Bağlanılamadı: %s" % e
                self.status = "Bağlantı başarısız"
        threading.Thread(target=run, daemon=True).start()

    def close(self, why="ayrıldı"):
        if self.conn and not self.conn.closed:
            self.conn.send({"t": "bye", "why": why})
            threading.Timer(0.3, self.conn.close).start()
        self.ended = True

    def set_ready(self, on):
        self.ready = bool(on)
        if self.conn:
            self.conn.send({"t": "ready", "on": self.ready})

    def send_password(self, text):
        """Şifre ağdan düz yazı olarak geçmez: Host'un sorusuna (nonce) şifreden üretilen kanıt gönderilir."""
        m = self.need_pw
        if m and self.conn:
            self.password = text
            inv = m.get("kind") == "invite"
            if inv:
                text = AC.norm(text)
            self.status = "Kod denetleniyor…" if inv else "Şifre denetleniyor…"
            self.conn.send({"t": "auth", "proof": AC.proof(AC.key(text, m["salt"]), m["nonce"])})

    def say(self, text):
        text = text.strip()[:200]
        if text and self.conn:
            self.chat.append((self.name, text, time.time()))
            self.conn.send({"t": "chat", "text": text})

    def rpc(self, m, *args):
        if self.conn and not self.conn.closed:
            self.conn.send({"t": "rpc", "m": m, "a": list(args)})

    # ------------------------------------------------------------ ana döngü
    def poll(self, dt, mx=0.0, my=0.0, run=False, held=False, blocking=False):
        c = self.conn
        if c is None:
            return
        for m in c.recv_all(400):
            if not valid(m, "c"):
                continue
            try:
                self._handle(m)
            except Exception as e:
                self.events.append("Hatalı Host verisi yok sayıldı: %s" % e)
        if c.closed or time.time() - c.last_recv > TIMEOUT:
            self._lost(c.error or "zaman aşımı")
            return
        g = self.game
        if g is not None:
            g.client_update(dt, mx, my, run)
            for rp in list(self.peers.values()):
                rp.update(dt)
            self._t_in -= dt
            if self._t_in <= 0:
                self._t_in = 1.0 / 15
                self._seq += 1
                p = g.player
                c.send({"t": "input", "x": round(p.x, 1), "y": round(p.y, 1), "fx": round(p.facing[0], 3),
                        "fy": round(p.facing[1], 3), "dir": p.dir, "mv": bool(p.moving), "run": bool(run and getattr(g, "running", run)),
                        "held": bool(held), "hb": g.hotbar_index, "blk": bool(blocking), "seq": self._seq})
            g.flush_local_changes()
        self._t_ping -= dt
        if self._t_ping <= 0:
            self._t_ping = 1.0
            self._ping_n += 1
            self._ping_sent[self._ping_n] = time.time()
            c.send({"t": "ping", "n": self._ping_n})

    def sync_peers(self, g, rows):
        """1.0.0.4: Host dışındaki oyuncular (ad -> görünüm)."""
        keep = {}
        for name, d in list(rows.items())[:MAX_PLAYERS]:
            if isinstance(d, dict):
                rp = self.peers.get(name)
                if rp is None or rp is self.host_peer:
                    rp = RemoteAvatar(clean_name(name))
                rp.apply(d)
                rp.look = self.looks.get(name)
                keep[name] = rp
        if self.host_peer is not None:
            self.host_peer.look = self.looks.get(self.host_peer.name)
            keep[self.host_peer.name] = self.host_peer
        if keep.keys() != self.peers.keys() or g.remote_players.keys() != keep.keys():
            g.remote_players = dict(keep)
        self.peers = keep

    def _lost(self, why):
        if self.ended:
            return
        if self._started_once and self.reconnecting < 5 and "Host" not in why:
            self.reconnecting += 1
            self.status = "Yeniden bağlanıyor… (%d/5)" % self.reconnecting
            self.conn = None
            threading.Timer(2.0, self._open).start()
            return
        self.ended = True
        self.end_reason = why
        self.status = "Bağlantı kesildi: %s" % why

    def _handle(self, m):
        t = m["t"]
        if t == "ping":
            self.conn.send({"t": "pong", "n": m["n"]})
        elif t == "pong":
            t0 = self._ping_sent.pop(m["n"], None)
            if t0:
                self.rtt = time.time() - t0
        elif t == "reject":
            self.ended = True
            self.end_reason = m["why"]
            self.status = "Reddedildi: %s" % m["why"]
        elif t == "need_pw":
            again = self.need_pw is not None
            self.need_pw = m
            if self.password and not again:
                self.send_password(self.password)
            elif self.game is not None:                  # yeniden bağlanırken şifre değişmiş
                self.ended = True
                self.end_reason = "Bu dünya artık davetli. Dünya sahibinden kod iste." if m["kind"] == "invite" else \
                    "Dünyanın şifresi değişmiş. Yeni şifreyle yeniden katıl."
            else:
                self.password = ""
                inv = m["kind"] == "invite"
                self.status = "%s, yeniden dene (%d hak)" % ("Kod geçersiz" if inv else "Şifre yanlış", m["left"]) \
                    if again else ("Bu dünya davetli" if inv else "Bu dünya şifreli")
        elif t == "welcome":
            self.need_pw = None
            self.welcome = m
            self.perms = m["perms"]
            self.status = "Bağlandı: %s (%s)" % (m["world"], m["host"])
            self.reconnecting = 0
            self.admin.on_welcome(m)
        elif t == "lobby":
            self.lobby = m["info"]
        elif t == "start":
            self.pending_start = m
            self._started_once = True
            self.status = "Dünya yükleniyor…"
        elif t == "perms":
            self.perms = m["perms"]
            if self.game:
                self.game.perms = self.perms
                self.game.msg("Host izinlerini değiştirdi.", 2)
        elif t == "adm":
            self.admin.on_msg(m)
        elif t == "rules":
            if self.game:
                self.game.apply_options(m["options"])
        elif t == "chat":
            text = "".join(ch for ch in m["text"] if ch.isprintable())[:200]
            host = clean_name(m["from"]) if isinstance(m.get("from"), str) else \
                (self.welcome["host"] if self.welcome else "Host")
            self.chat.append((host, text, time.time()))
            if self.game:
                self.game.msg("%s: %s" % (host, text), 5)
        elif t == "bye":
            self.ended = True
            self.end_reason = "Host kapandı: %s" % m["why"]
            self.status = self.end_reason
        elif self.game is not None:
            if t == "state":
                self.game.apply_state(m, self)
            elif t == "world":
                self.game.apply_world(m)
            elif t == "fix":
                self.game.player.x, self.game.player.y = float(m["x"]), float(m["y"])
            elif t == "layer":
                self.game.apply_layer(m["depth"], m["x"], m["y"], m.get("tiles") or [])

    def build_game(self):
        """start mesajı geldiğinde (ana iş parçacığında) misafir oyununu kurar."""
        from .client_game import ClientGame
        m = self.pending_start
        self.pending_start = None
        g = ClientGame.from_snapshot(m["world"], m["me"], self)
        g.perms = self.perms
        host = self.welcome["host"] if self.welcome else "Host"
        if (self.welcome or {}).get("srv"):          # sunucu programı: dünya sahibi oyuncu yok
            self.host_peer, self.peers = None, {}
        else:
            self.host_peer = RemoteAvatar(host)
            self.peers = {host: self.host_peer}
        g.remote_players = dict(self.peers)
        g.look = X40.clean_look(self.look)
        self.game = g
        self.status = "Oyunda"
        return g
