"""Çok oyunculu oturumlar (Beta): HostSession (dünya sahibi, yetkili) ve ClientSession (misafir).

Mimari: Host yetkili (host-authoritative). Dünyanın tek gerçek kopyası Host'tadır. Misafirin hareketi
yerelde tahmin edilir ve Host'ta hız/çarpışma denetiminden geçer; toplama, üretim, savaş, inşa, sandık,
envanter işlemleri Host'a istek olarak gider ve Host'ta misafirin kendi durumu üzerinde (aktör) aynı oyun
kurallarıyla çalıştırılır. Host misafire 15 Hz durum, 2.5 Hz dünya farkı (chunk bazlı) gönderir.
Kivy'den bağımsızdır; arayüz her karede poll() çağırır."""

import math
import random
import secrets
import string
import threading
import time

from .. import config as C
from ..config import TILE
from ..items import ITEMS
from ..recipes import RECIPE_BY_ID
from .protocol import PROTO_VERSION, valid, clean_name
from .migration import MIG_INTERVAL
from .transport import Server, Beacon, Conn, connect, relay_open, relay_wait_pair, local_ips

MP_MODES = ("infinite", "peaceful", "creative", "custom")
MP_BLOCKED = {"brutal": "Acımasız Hayatta Kalma'da ölüm kalıcıdır ve dünya silinir; iki oyuncuda bu kural "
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


def room_code():
    return "".join(secrets.choice(string.ascii_uppercase.replace("O", "") + "23456789") for _ in range(6))


def mp_allowed(mode):
    return mode in MP_MODES


# ---------------------------------------------------------------------- uzak oyuncu çizimi

def _mod_sig():
    """v1.1.1: bu oturumda uygulanan veri modlarının imzası (çok oyunculu uyum denetimi)."""
    try:
        from .. import mods
        return mods.data_signature(mods._applied)
    except Exception:
        return ""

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
        self.ghost = bool(d.get("gh"))
        if isinstance(d.get("look"), dict):                  # v1.1.1 diğer oyuncunun karakter görünümü
            self.look = d["look"]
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

    def update(self, dt):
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
        look = getattr(g, "look", None)                    # v1.1.1 karakter görünümü (oyuncu başına)
        p = g.player
        it = g.selected_item()
        eq = {s: v[0] for s, v in g.equipment.items() if v and s in ("head", "chest", "offhand")}
        return {"x": round(p.x, 1), "y": round(p.y, 1), "dir": p.dir, "f": [round(p.facing[0], 2), round(p.facing[1], 2)],
                "mv": bool(p.moving), "hp": round(p.health, 1), "mhp": p.max_health, "dead": bool(g.dead),
                "held": it, "eq": eq, "blk": bool(g.blocking), "atk": round(getattr(g, "attack_anim", 0), 2),
                "hurt": round(p.hurt_flash, 2), "acd": round(p.action_cd, 2), "layer": getattr(g, "depth", 0),
                "gh": bool(getattr(p, "ghost", False)),                     # v1.1.1 hayalet/seyirci görünmez
                "look": dict(look) if isinstance(look, dict) else None}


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
            a.variant or "", 1 if a.age == "baby" else 0, a.pet["name"] if a.pet else "", round(a.hidden, 1)]


def npc_row(n):
    return [n.id, n.prof, round(n.x, 1), round(n.y, 1), n.dir, 1 if n.moving else 0, n.name, n.state,
            1 if n.inside else 0]


# ====================================================================== HOST
class HostSession:
    def __init__(self, game, host_name, accept="ask", lobby=True, save_fn=None):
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
        self.conn = None
        self.guest = None
        self.peer = None               # RemoteAvatar (Host ekranında misafir)
        self.peer_ready = False
        self.host_ready = False
        self.status = "Kapalı"
        self.chat = []                 # (kimden, metin, zaman)
        self.events = []               # arayüz bildirimleri
        self._t_state = self._t_world = self._t_ping = 0.0
        self._ping_n = 0
        self._ping_sent = {}
        self.rtt = None
        self.bad = 0
        self.sent_chunks = {}
        self.last_input = None
        self._last_inv = None
        self._last_eq = None
        self._last_health_t = 0.0
        self._msg_seen = set()
        self.lost_tokens = {}          # bağlantısı kopan misafir: ad -> token (yeniden bağlanma)
        self.history = []
        self.closed = False
        game.world.tile_log = []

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
            try:
                self.relay_status = "Aracı sunucuya bağlanılıyor…"
                s = relay_open(relay_host, self.code, "host", port or RELAY_PORT)
                self.relay_status = "Oda açık, kod: %s — arkadaşın bekleniyor" % self.code
                if relay_wait_pair(s, lambda: self.closed):
                    self.incoming.append([Conn(s, "relay"), None, time.time()])
                    self.relay_status = "Arkadaşın aracı sunucu üzerinden bağlandı"
            except OSError as e:
                self.relay_status = "Aracı sunucu hatası: %s" % e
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
                "players": 1 + (1 if self.conn else 0), "max": 2, "ver": C.VERSION_LABEL,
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
        c = self.conn
        if c is not None:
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
            if c.closed or time.time() - c.last_recv > TIMEOUT:
                self._drop(c.error or "zaman aşımı")
                return
            if self.peer is not None:
                self.peer.update(dt)
            if self.started and self.guest is not None:
                self._t_state -= dt
                if self._t_state <= 0:
                    self._t_state = 1.0 / STATE_HZ
                    if self.peer is not None:          # Host ekranındaki misafir görüntüsü
                        self.peer.apply(avatar_state(g, self.guest))
                        self.peer.connected = True
                    self._send_state()
                self._t_world -= dt
                if self._t_world <= 0:
                    self._t_world = 1.0 / WORLD_HZ
                    self._send_world()
                self._t_mig = getattr(self, "_t_mig", 5.0) - dt     # v1.1.1 Host devri (Beta)
                if self._t_mig <= 0:
                    self._t_mig = MIG_INTERVAL
                    self._send_mig()
            self._t_ping -= dt
            if self._t_ping <= 0:
                self._t_ping = 1.0
                self._ping_n += 1
                self._ping_sent[self._ping_n] = time.time()
                c.send({"t": "ping", "n": self._ping_n})
        dep = getattr(g, "depth", 0)
        if dep != getattr(self, "_last_depth", dep):
            self.on_layer_change()
        self._last_depth = dep
        if self.guest is not None:
            g.surface.extra_centers = [(self.guest.state["player"].x, self.guest.state["player"].y)] \
                if self.guest is not g._cur_actor else []
            g.world.extra_centers = g.surface.extra_centers

    def _handle_incoming(self):
        now = time.time()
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

    def _consider(self, c, m):
        g = self.g
        name = clean_name(m["name"])
        why = None
        if m["proto"] != PROTO_VERSION:
            why = "Ağ protokolü uyumsuz (Host %d, sen %d). Aynı oyun sürümünü kullanın." % (PROTO_VERSION, m["proto"])
        elif m["ver"] != C.VERSION:
            why = "Oyun sürümü farklı (Host %s, sen %s). İki cihazda aynı sürüm olmalı." % (C.VERSION, m["ver"])
        elif m["save"] != C.SAVE_VERSION or m["gen"] != C.WORLDGEN_VERSION:
            why = "Kayıt/dünya üretim sürümü uyumsuz."
        elif m.get("mods", "") != _mod_sig():
            why = ("Modlar farklı. İki cihazda aynı veri modları açık olmalı (Ayarlar > Modlar). Host: %s"
                   % (_mod_sig() or "mod yok"))
        elif not mp_allowed(g.mode):
            why = MP_BLOCKED.get(g.mode, "Bu modda çok oyunculu yok.")
        elif self.conn is not None and not self.conn.closed:
            why = "Dünya dolu (en fazla 2 oyuncu)."
        elif name == self.name:
            why = "Bu ad Host tarafından kullanılıyor; başka bir ad seç."
        if why:
            self._reject(c, why)
            return
        known = self.lost_tokens.get(name) or (g.saved_guests.get(name, {}).get("token"))
        if known and secrets.compare_digest(str(known), str(m["token"])):
            self._accept(c, m)              # yeniden bağlanma: önceki oturum kimliği doğrulandı
        elif self.accept == "auto":
            self._accept(c, m)
        else:
            self.requests.append([c, m])
            self.events.append("%s katılmak istiyor." % name)

    def answer_request(self, idx, ok):
        if not (0 <= idx < len(self.requests)):
            return
        c, m = self.requests.pop(idx)
        if ok and (self.conn is None or self.conn.closed):
            self._accept(c, m)
        else:
            self._reject(c, "Host isteğini reddetti." if not ok else "Dünya dolu.")

    def _reject(self, c, why):
        c.send({"t": "reject", "why": why})
        threading.Timer(0.5, c.close).start()

    def _accept(self, c, m):
        g = self.g
        name = clean_name(m["name"])
        self.conn = c
        self.bad = 0
        self.peer = RemoteAvatar(name)
        self.peer_name = name
        self.token = m["token"]
        self.history.append((time.strftime("%d.%m %H:%M"), name, c.label))
        c.send({"t": "welcome", "host": self.name, "world": g.world_name, "mode": g.mode, "seed": g.seed,
                "perms": self.perms, "lobby": not self.started})
        self.status = "%s bağlandı" % name
        self.events.append("%s bağlandı." % name)
        if self.started:
            self._start_guest()
        else:
            self._send_lobby()

    def _send_lobby(self):
        if self.conn:
            self.conn.send({"t": "lobby", "info": self.lobby_info()})

    def lobby_info(self):
        g = self.g
        return {"world": g.world_name, "host": self.name, "mode": g.mode, "seed": g.seed,
                "players": [self.name] + ([self.peer.name] if self.peer else []), "max": 2,
                "ready": {"host": self.host_ready, "guest": self.peer_ready}, "method": self.method_name(),
                "status": self.status, "loaded": True}

    def method_name(self):
        if self.conn is not None and self.conn.label == "relay":
            return "İnternet (aracı sunucu)"
        return "LAN / IP"

    def set_ready(self, on):
        self.host_ready = bool(on)
        self._send_lobby()

    def can_start(self):
        return self.conn is not None and self.peer_ready and self.host_ready and not self.started

    def start_game(self):
        if self.started:
            return True
        if not self.can_start():
            return False
        self.started = True
        self._start_guest()
        return True

    def _start_guest(self):
        g = self.g
        name = self.peer.name
        saved = g.saved_guests.pop(name, None)
        if name in g.guests:
            self.guest = g.guests[name]
            self.guest.connected = True
        else:
            hp = g.actor_player(g.host_actor)
            self.guest = g.new_guest(name, self.token, saved=saved)
            gp = self.guest.state["player"]
            if not saved or math.hypot(gp.x - hp.x, gp.y - hp.y) > 6000 or getattr(g, "depth", 0) > 0:
                gp.x, gp.y = g._free_spot(g.world, int(hp.x // TILE) + 1, int(hp.y // TILE)) \
                    if hasattr(g, "_free_spot") else (hp.x + 40, hp.y)
        self.guest.token = self.token
        g.remote_players = {name: self.peer}
        with g.acting(g.host_actor):
            world = g._to_save()
        world.pop("guests", None)
        self.sent_chunks = {}
        self._last_inv = self._last_eq = None
        self.conn.send({"t": "start", "world": world, "me": self._me_full()})
        g.msg("%s dünyana katıldı." % name, 4)
        g.journal_event("%s ile birlikte oynandı" % name)

    def _me_full(self):
        g = self.g
        d = g.guest_dump(self.guest)
        d["perms"] = self.perms
        d["dead"] = self.guest.state["dead"]
        return d

    def _drop(self, why, kick=False):
        g = self.g
        c = self.conn
        if c is not None:
            if kick:
                c.send({"t": "bye", "why": why})
            c.close(flush=True)
        self.conn = None
        for c2, _ in self.requests:
            c2.close()
        self.requests = []
        if self.guest is not None:
            name = self.guest.name
            g.saved_guests[name] = g.guest_dump(self.guest)        # misafir durumu Host dünyasında korunur
            self.lost_tokens[name] = self.guest.token
            g.guests.pop(name, None)
            self.guest = None
            g.surface.extra_centers = []
            g.world.extra_centers = []
            if self.peer:
                self.peer.connected = False
            g.msg("%s ile bağlantı koptu (%s). Tekrar bağlanabilir." % (name, why), 5)
            if self.save_fn:
                self.save_fn()
        self.peer_ready = False
        self.status = "Bağlantı kesildi: %s" % why
        self.events.append(self.status)

    def kick(self):
        self._drop("Host seni dünyadan çıkardı", kick=True)
        self.g.remote_players = {}

    def close(self):
        if self.conn:
            self.conn.send({"t": "bye", "why": "Host oturumu kapattı."})
        self._drop("oturum kapandı", kick=False)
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
        if self.conn:
            self.conn.send({"t": "perms", "perms": self.perms})

    def say(self, text):
        text = text.strip()[:200]
        if not text:
            return
        self.chat.append((self.name, text, time.time()))
        if self.conn:
            self.conn.send({"t": "chat", "text": text})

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
            return
        if t == "ready":
            self.peer_ready = m["on"]
            self._send_lobby()
            return
        if t == "bye":
            self._drop(m["why"][:80] or "ayrıldı")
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
        if st.get("ride"):                          # v1.1.1 misafir arabada: konumu Host belirler, istemci yön verir
            jx, jy = m.get("jx", 0.0), m.get("jy", 0.0)
            ok_ = all(isinstance(v, (int, float)) and not isinstance(v, bool) and v == v for v in (jx, jy))
            a.ride_in = (max(-1.0, min(1.0, float(jx))), max(-1.0, min(1.0, float(jy)))) if ok_ else (0.0, 0.0)
            self.last_input = (time.time(), p.x, p.y)
            return
        now = time.time()
        nx, ny = float(m["x"]), float(m["y"])
        last = self.last_input or (now - 0.1, p.x, p.y)
        el = max(0.03, min(1.0, now - last[0]))
        speed = C.PLAYER_SPEED * (1.7 if st["running"] else 1.0) * 1.6
        if st["dodge_t"] > 0 or st.get("_dodge_recent", 0) > now:
            speed += 700
        max_d = speed * el + 24
        d = math.hypot(nx - p.x, ny - p.y)
        ok = d <= max_d and not g.world.collides(nx, ny, p.radius * 0.8)
        if ok:
            p.x, p.y = nx, ny
        else:                                  # imkânsız hız ya da duvar içi: Host konumu düzeltir
            self.conn.send({"t": "fix", "x": round(p.x, 1), "y": round(p.y, 1)})
        self.last_input = (now, p.x, p.y)

    RPC = {"interact": (), "use_selected": (), "craft": (str,), "cancel_craft": (int,), "equip": (int,),
           "unequip": (str,), "drop_slot": (int, int), "fill_bowl": (int,), "eat": (int,), "use_scroll": (int,),
           "campfire_action": (str, str), "upgrade": (list, str), "repair": (list,), "dodge": (float, float),
           "respawn": (), "close_ui": (), "creative_supply": (), "build": (str, int, int, int),
           "build_remove": (int, int), "set_hotbar": (int,), "use_slot": (int,), "destroy_slot": (int,),
           "equip_to": (int, str), "coop": (str, int), "mark": (int, int, int, str),
           # v1.1.0 savaş ve büyü (Host doğrular ve uygular)
           "cast": (str,), "power": (), "target": (), "spell_up": (str, str), "quick": (int, str),
           "socket": (list, int), "unsocket": (list, int), "quality": (list,), "block": (int,),
           "look": (list,),                                   # v1.1.1 misafirin karakter görünümü
           "npc": (str, str, int)}                            # v1.1.1 misafir köylü konuşması/ticaret

    def _send_mig(self):
        """v1.1.1: Host devri için tam dünya kaydı (misafir bağlantısı şifreli; ayrıntı net/migration.py)."""
        if self.conn is None or self.conn.closed or self.g.dead:
            return
        try:
            save = self.g.to_save()
        except Exception:
            return
        self.conn.send({"t": "mig", "save": save})

    GUEST_TOPICS = ("greet", "chat", "self", "news", "gift", "trade", "bye")

    def _npc_snap(self, g, npc, topic):
        """Misafir için köylü penceresi: konuşma metni + seçenekler + (ticaret) stok ve fiyatlar.
        Görevler ve köy yönetimi Host'a özel kalır (dünya geneli kayıtlar)."""
        from ..npcs import PROFS, tier, TIER_NAMES, buy_price, will_buy
        d = npc.d
        snap = {"kind": "npc", "id": npc.id, "name": npc.name, "prof": npc.prof,
                "pname": PROFS[npc.prof]["name"], "rel": TIER_NAMES[tier(d["friend"])],
                "friend": round(d["friend"], 1), "mode": "talk"}
        if topic == "trade":
            st = g.vstates[d["vid"]]
            snap["mode"] = "trade"
            snap["stock"] = [[it, left, buy_price(it, st["level"], d["friend"])] for it, left in (d.get("stock") or [])]
            snap["sell"] = sorted({i for i, s_ in enumerate(g.inventory.slots) if s_ and len(s_) <= 2 and will_buy(d, s_[0])})
            snap["purse"] = d.get("purse", 0)
            return snap
        text, opts = g.talk(npc, topic)
        if topic == "bye" or (not opts and not text):
            return {"kind": "npc", "id": npc.id, "mode": "close"}
        snap["text"] = text
        snap["opts"] = [[lbl, t] for lbl, t in opts if t in self.GUEST_TOPICS]
        return snap

    def _npc_rpc(self, g, a, topic, nid, arg):
        npc = g.npc_by_id(nid)
        if npc is None or npc not in g.active_npcs or npc.inside:
            return
        p = a.state["player"]
        if (npc.x - p.x) ** 2 + (npc.y - p.y) ** 2 > 90 ** 2:     # uzaklaştıysa pencere kapanır
            self._npc_ui = {"kind": "npc", "id": nid, "mode": "close"}
            return
        with g.acting(a):
            if topic == "buy":
                ok, m = g.trade_buy(npc, arg) if arg >= 0 else (False, "")
                m and g.msg(m, 2)
                self._npc_ui = self._npc_snap(g, npc, "trade")
            elif topic == "sell":
                if 0 <= arg < g.inventory.size and g.inventory.slots[arg]:
                    ok, m = g.trade_sell(npc, arg, 1)
                    m and g.msg(m, 2)
                self._npc_ui = self._npc_snap(g, npc, "trade")
            elif topic in self.GUEST_TOPICS:
                self._npc_ui = self._npc_snap(g, npc, topic)

    def _rpc(self, name, args):
        g = self.g
        sig = self.RPC.get(name)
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
            g.share_marker(conv[0], conv[1], conv[2], conv[3], a.name)
            return
        if name == "look":                                 # v1.1.1 görünüm: yalnız bilinen anahtarlar, kısa değerler
            from ..transport import DEFAULT_LOOK
            lk = {}
            for pair in conv[0][:40]:
                if isinstance(pair, list) and len(pair) == 2 and pair[0] in DEFAULT_LOOK and \
                        isinstance(pair[1], (str, int)) and not isinstance(pair[1], bool) and len(str(pair[1])) < 40:
                    lk[pair[0]] = pair[1]
            st["look"].update(lk)
            return
        with g.acting(a):
            if name == "coop":                             # v1.0.0 eşya ver / iyileştir (sunucuda doğrulanır)
                if conv[0] in ("give", "heal") and (conv[0] != "give" or 0 <= conv[1] < inv_n):
                    g.coop_action(conv[0], conv[1])
                return
            if name == "npc":
                self._npc_rpc(g, a, *conv)
                return
            if name == "interact":
                if self._interact_allowed():
                    g.interact()
                    req = g.ui_request
                    if req and req[0] == "npc":            # v1.1.1 köylü penceresi misafire gönderilir
                        g.ui_request = None
                        npc = g.npc_by_id(req[1])
                        if npc is not None:
                            self._npc_ui = self._npc_snap(g, npc, "greet")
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
                    g.craft(conv[0])
            elif name == "cancel_craft":
                if 0 <= conv[0] < len(g.craft_queue):
                    g.cancel_craft(conv[0])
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
                    st["_dodge_recent"] = time.time() + 0.5
            elif name == "cast":                                       # v1.1.0
                from ..magic import SPELLS
                if conv[0] in SPELLS:
                    g.cast_spell(conv[0])
            elif name == "power":
                g.power_attack()
            elif name == "target":
                g.cycle_target()
            elif name == "block":
                g.set_blocking(bool(conv[0]))
            elif name == "spell_up":
                g.choose_upgrade(conv[0], conv[1])
            elif name == "quick":
                if 0 <= conv[0] < 4:
                    g.set_quick(conv[0], conv[1] or None)
            elif name in ("socket", "unsocket", "quality"):
                where = self._where(conv[0])
                if where and (g.rules.get("creative") or g.near_kind("crystal_table", 2.6)):
                    if name == "socket" and 0 <= conv[1] < inv_n and g.inventory.slots[conv[1]]:
                        g.socket_rune(where, conv[1])
                    elif name == "unsocket":
                        g.unsocket_rune(where, conv[1])
                    elif name == "quality":
                        g.upgrade_quality(where)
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
                    g.build["rot"] = rot % 2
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
            other = g.actor_state(g.host_actor, "open_chest")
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
            if not self._near(chest, 3.5):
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
        g = self.g
        a = self.guest
        st = a.state
        p = st["player"]
        h = st["health"]
        me = {"hp": round(p.health, 2), "mhp": p.max_health, "hu": round(p.hunger, 2), "th": round(p.thirst, 2),
              "dead": st["dead"], "cause": st["death_cause"], "hb": st["hotbar_index"],
              "cq": st["craft_queue"], "inv_cd": round(p.action_cd, 2), "inv": None, "eq": None, "buffs": st["buffs"],
              "blk": st["blocking"], "dodge": round(st["dodge_t"], 3), "invuln": round(p.invuln, 2),
              "hurt": round(p.hurt_flash, 2), "slow": round(st["slow_t"], 2), "pcd": round(st["potion_cd"], 2),
              # v1.1.0 mana, büyüler, durum etkileri, uzmanlık, hedef
              "mana": round(st["mana"], 1), "spells": st["spells"], "quick": st["quick"],
              "pst": {k: [round(v[0], 2), v[1], v[2]] for k, v in st["pstatus"].items()},
              "ward": [round(st["ward"][0], 1), round(st["ward"][1], 2)],
              "scd": {k: round(v, 2) for k, v in st["spell_cd"].items()}, "spec": st["spec_xp"],
              "lock": st["lock_uid"], "pwcd": round(st["power_cd"], 2),
              "sbuf": {k: [round(v[0], 1), v[1]] for k, v in st["spell_buffs"].items()},
              "ds": [int(st.get("ds_on", False)), st.get("ds_free", 3)],                # v1.1.0 derin uyku
              "ride": [round(p.x, 1), round(p.y, 1)] if st.get("ride") else None}       # v1.1.1 maden arabası
        now = time.time()
        if now - getattr(self, "_last_prog_t", 0.0) > 2.0:         # v1.1.1 kişisel ilerleme (2 sn'de bir)
            self._last_prog_t = now
            me["prog"] = {"stats": {k: round(v, 1) for k, v in getattr(a, "stats", {}).items()},
                          "ach": dict(getattr(a, "achievements", {})),
                          "cos": sorted(getattr(a, "cosmetics", set()))}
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
            st["open_craft"] = False
        if getattr(self, "_npc_ui", None):                   # v1.1.1 köylü penceresi
            ui = self._npc_ui
            self._npc_ui = None
        if ui:
            me["ui"] = ui
        # dünya geneli
        px, py = p.x, p.y
        rx, ry = VIEW_W * TILE, VIEW_H * TILE
        an = [anim_row(x) for x in g.animals.animals if x.alive and abs(x.x - px) < rx and abs(x.y - py) < ry]
        dr = [[i, d["item"], d["n"], round(d["x"], 1), round(d["y"], 1)] for i, d in enumerate(g.world.drops)
              if abs(d["x"] - px) < rx and abs(d["y"] - py) < ry][:80]
        bo = [{"bid": b.bid, "x": round(b.x, 1), "y": round(b.y, 1), "hp": round(b.hp, 1), "max_hp": b.max_hp,
               "phase": b.phase, "face": list(b.face), "hurt": round(b.hurt, 2), "alive": b.alive,
               "zones": [[round(v, 1) if isinstance(v, float) else v for v in z] if isinstance(z, (list, tuple)) else z
                         for z in getattr(b, "zones", [])][:12], "anim": round(getattr(b, "anim", 0), 2)}
              for b in g.bosses if b.alive]
        pr = [[q["kind"], round(q["x"], 1), round(q["y"], 1), round(q["vx"], 1), round(q["vy"], 1), q["owner"]]
              for q in g.projectiles if abs(q["x"] - px) < rx and abs(q["y"] - py) < ry][:40]
        host = avatar_state(g, g.host_actor)
        fl = [[round(f[0], 1), round(f[1], 1), f[2], round(f[3], 2)] for f in g.floaters
              if abs(f[0] - px) < rx and abs(f[1] - py) < ry][-12:]
        self.conn.send({"t": "state", "tm": round(g.time, 5), "day": g.day, "pt": round(g.play_time, 2),
                        "depth": getattr(g, "depth", 0), "me": me, "host": host, "an": an, "dr": dr, "bo": bo,
                        "pr": pr, "fl": fl, "ping": round((self.rtt or 0) * 1000), "mk": g.shared_markers_rows(),
                        "np": [npc_row(n) for n in getattr(g, "active_npcs", [])
                               if abs(n.x - px) < rx and abs(n.y - py) < ry][:14]})

    def _send_world(self):
        """Chunk bazlı dünya farkı: misafirin görüş alanındaki her chunk'ın nesne listesi değiştiyse gönderilir."""
        g = self.g
        w = g.world
        p = self.guest.state["player"]
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        put = {}
        cx0, cx1 = (ptx - VIEW_W) >> 4, (ptx + VIEW_W) >> 4
        cy0, cy1 = (pty - VIEW_H) >> 4, (pty + VIEW_H) >> 4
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
        tiles = getattr(w, "tile_log", None) or []
        w.tile_log = []
        if len(self.sent_chunks) > 600:
            self.sent_chunks = {}
        if put or tiles:
            self.conn.send({"t": "world", "chunks": put, "tiles": [[x, y, t] for x, y, t in tiles[-4000:]],
                            "depth": layer, "removed": []})

    def on_layer_change(self):
        """Host katman değiştirdi: misafire bildir (misafir de aynı katmana geçer)."""
        g = self.g
        if self.conn and self.started and self.guest is not None:
            p = self.guest.state["player"]
            g.world.tile_log = []
            self.sent_chunks = {}
            self.conn.send({"t": "layer", "depth": g.depth, "x": round(p.x, 1), "y": round(p.y, 1),
                            "tiles": [[k[0], k[1], v] for k, v in list(g.world.tile_over.items())[:20000]]})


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
        self.ended = False
        self.end_reason = ""
        self.mig_save, self.mig_time = None, 0.0          # v1.1.1 Host devri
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
                c.send({"t": "hello", "name": self.name, "token": self.token, "ver": C.VERSION,
                        "proto": PROTO_VERSION, "save": C.SAVE_VERSION, "gen": C.WORLDGEN_VERSION,
                        "mods": _mod_sig()})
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
            if self.host_peer:
                self.host_peer.update(dt)
            self._t_in -= dt
            if self._t_in <= 0:
                self._t_in = 1.0 / 15
                self._seq += 1
                p = g.player
                c.send({"t": "input", "x": round(p.x, 1), "y": round(p.y, 1), "fx": round(p.facing[0], 3),
                        "fy": round(p.facing[1], 3), "dir": p.dir, "mv": bool(p.moving), "run": bool(run),
                        "held": bool(held), "hb": g.hotbar_index, "blk": bool(blocking), "seq": self._seq,
                        "jx": round(float(mx), 2), "jy": round(float(my), 2)})      # v1.1.1 araba yönü
            g.flush_local_changes()
        self._t_ping -= dt
        if self._t_ping <= 0:
            self._t_ping = 1.0
            self._ping_n += 1
            self._ping_sent[self._ping_n] = time.time()
            c.send({"t": "ping", "n": self._ping_n})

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
        elif t == "welcome":
            self.welcome = m
            self.perms = m["perms"]
            self.status = "Bağlandı: %s (%s)" % (m["world"], m["host"])
            self.reconnecting = 0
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
        elif t == "chat":
            text = "".join(ch for ch in m["text"] if ch.isprintable())[:200]
            host = self.welcome["host"] if self.welcome else "Host"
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
            elif t == "mig":                                   # v1.1.1 Host devri: son tam kayıt
                self.mig_save = m["save"]
                self.mig_time = time.time()

    def build_game(self):
        """start mesajı geldiğinde (ana iş parçacığında) misafir oyununu kurar."""
        from .client_game import ClientGame
        m = self.pending_start
        self.pending_start = None
        g = ClientGame.from_snapshot(m["world"], m["me"], self)
        g.perms = self.perms
        host = self.welcome["host"] if self.welcome else "Host"
        self.host_peer = RemoteAvatar(host)
        g.remote_players = {host: self.host_peer}
        self.game = g
        self.status = "Oyunda"
        return g
