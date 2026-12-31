"""1.0.0.4.4 çocuk köylüler (kullanıcı 2026-12-30: "işi olmayan çocuk köylüler"; 12-31: "Biyomlara göre değişecek").

Her köyde 2-3 çocuk: işi, ticareti ve görevi yok; gündüz meydanda koşar, kovalamaca ve top oynar, oyuncuyu merak eder,
akşam ve tehlikede evine girer. Kimlikleri köyün tohumundan çıkar, kayda yazılmaz. Köylü listelerine (npcs) karışmazlar:
satış, görev, savunma ve yerleşim kodları yalnız yetişkinleri görür. Misafire konumları ayrı satırla gider."""
import math
import random

from ..config import TILE
from ..npcs import NPC

NAMES_B = ("Arda", "Deniz", "Efe", "Umut", "Kerem", "Mete", "Poyraz", "Toprak", "Çınar", "Baran", "Doruk", "Rüzgâr")
NAMES_G = ("Ada", "Defne", "Mavi", "Nehir", "Lale", "Papatya", "Masal", "Duru", "Çiçek", "Yaprak", "Mina", "Bahar")
LINES = {
    "play": ("Yakalayamazsın ki!", "Beni kovalar mısın?", "Bugün hiç yorulmadım!", "Ebe sensin!"),
    "ball": ("Topu bana at!", "Topumuz dereye kaçmıştı, kurtardık.", "Kaleye kim geçecek?"),
    "ask": ("Sen dışarıdan mı geldin?", "Madende gerçekten canavar var mı?", "Çantanda ne var?", "Kılıcın ağır mı?",
            "Ben de büyüyünce kâşif olacağım!"),
    "eve": ("Annem hava kararmadan gel dedi.", "Yıldızları saymaya başladım bile.", "Eve kadar yarışalım mı?"),
    "wet": ("Yağmurda su birikintisine basmak çok güzel!", "Islandım ama olsun."),
    "cold": ("Kardan adam yaptık, gördün mü?", "Burnum dondu!"),
}
SPEED = 74.0                                               # yetişkinden hızlı, oyuncudan yavaş
PLAY_R = 5                                                 # meydanın çevresinde bu kadar karo


class Kid(NPC):
    kid = True

    def __init__(self, vid, i, name, girl, look, home):
        super().__init__({"id": "%s~%d" % (vid, i), "vid": vid, "name": name, "prof": "child", "female": girl,
                          "home": home, "friends": [], "family": []})
        self.look = look
        self.mode, self.mode_t, self.it = "idle", 0.0, False
        self.line_t = 0.0


def make(game, vid, lay, st):
    """Köyün çocukları (aynı köyde hep aynı kişiler)."""
    if st.get("abandoned") or not st.get("npcs") or not lay.get("homes"):
        return []
    from ..village_life import shash
    rng = random.Random(shash(vid, "kids44") ^ game.seed)
    homes = [h["data"]["door"] for h in lay["homes"] if h.get("min", 1) <= st.get("level", 1)] or [lay["homes"][0]["data"]["door"]]
    n = 2 + (rng.random() < 0.5)
    used, out = set(), []
    for i in range(n):
        girl = bool((i + (shash(vid) & 1)) % 2)
        name = rng.choice([q for q in (NAMES_G if girl else NAMES_B) if q not in used])
        used.add(name)
        home = list(homes[i % len(homes)])
        k = Kid(vid, i, name, girl, (i + rng.randrange(3)) % 3, home)
        k.x, k.y = (home[0] + 0.5) * TILE, (home[1] + 0.5) * TILE
        out.append(k)
    return out


def _spot(g, lay, rng):
    """Meydanın yanında boş bir karo."""
    cx, cy = lay["plaza"]
    for _ in range(12):
        tx, ty = cx + rng.randint(-PLAY_R, PLAY_R), cy + rng.randint(-PLAY_R, PLAY_R)
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        if not g.world.collides(x, y, 9) and not g.world.tile_blocked(tx, ty):
            return x, y
    return (cx + 0.5) * TILE, (cy + 0.5) * TILE


def _go(g, k, x, y, dt, sp):
    from ..pathfind import waypoint
    if (k.x - x) ** 2 + (k.y - y) ** 2 < 81:
        k.moving, k.vx, k.vy, k.stuck = False, 0.0, 0.0, 0.0
        return True
    k.target = (x, y)
    wx, wy = waypoint(g.world, k, x, y, g.play_time, radius=18)
    d = math.hypot(wx - k.x, wy - k.y) or 1.0
    g._npc_move(k, (wx - k.x) / d * sp, (wy - k.y) / d * sp, dt)
    k.anim += dt * 3                                       # küçük bacaklar daha sık adım atar
    return False


def _face(k, x, y):
    dx, dy = x - k.x, y - k.y
    k.dir = ("right" if dx > 0 else "left") if abs(dx) > abs(dy) else ("up" if dy > 0 else "down")


def step(g, vid, grp, lay, st, dt):
    """Bir köyün çocukları: oyun kümeye aittir (kovalamaca, top, dinlenme)."""
    hour = (g.time * 24.0) % 24
    home_time = hour >= 19.5 or hour < 7 or st.get("alert", 0) > 0
    game = g.__dict__.setdefault("_play44", {}).setdefault(vid, {"mode": "tag", "t": 0.0, "ball": None})
    rng = g.rng
    if home_time:
        game["ball"] = None
        for k in grp:
            k.bubble_t = max(0.0, k.bubble_t - dt)
            if k.inside:
                continue
            hx, hy = (k.d["home"][0] + 0.5) * TILE, (k.d["home"][1] + 0.5) * TILE
            if _go(g, k, hx, hy, dt, SPEED * (1.35 if st.get("alert", 0) > 0 else 0.8)):
                k.inside, k.state = True, "home"
        return
    game["t"] -= dt
    out = [k for k in grp if not k.inside]
    if game["t"] <= 0 or len(out) < len(grp):
        for k in grp:
            k.inside, k.state, k.it, k.mode_t = False, "play", False, 0.0
        game["mode"] = rng.choice(("tag", "tag", "ball", "rest"))
        game["t"] = rng.uniform(18, 34)
        game["ball"] = None
        if game["mode"] == "tag":
            grp[rng.randrange(len(grp))].it = True
        elif game["mode"] == "ball":
            x, y = _spot(g, lay, rng)
            game["ball"] = [x, y, 0.0, 0.0, 0.0]
    p = g.player
    ball = game["ball"]
    if ball is not None:
        _ball(g, ball, lay, dt)
    it = next((k for k in grp if k.it), None)
    for k in grp:
        k.bubble_t = max(0.0, k.bubble_t - dt)
        k.line_t = max(0.0, k.line_t - dt)
        k.mode_t -= dt
        if k.line_t > 0:                                   # konuşurken durur ve oyuncuya bakar
            k.moving = False
            _face(k, p.x, p.y)
            continue
        if game["mode"] == "tag" and it is not None:
            if k is it:
                o = min((q for q in grp if q is not k), key=lambda q: (q.x - k.x) ** 2 + (q.y - k.y) ** 2, default=None)
                if o is None:
                    continue
                if (o.x - k.x) ** 2 + (o.y - k.y) ** 2 < 20 * 20 and k.mode_t <= 0:
                    k.it, o.it, o.mode_t = False, True, 1.6          # ebe değişti, yenisi biraz bekler
                    o.bubble, o.bubble_t = "!", 1.2
                    it = o
                    k.mode_t = 0.0
                    k.target = None
                elif k.mode_t <= 0:
                    _go(g, k, o.x, o.y, dt, SPEED)
                else:
                    k.moving = False
            else:
                if k.mode_t <= 0 or k.target is None:
                    k.goal = _far(g, lay, it, rng)
                    k.mode_t = rng.uniform(1.6, 3.2)
                if _go(g, k, k.goal[0], k.goal[1], dt, SPEED * 0.92):
                    k.mode_t = min(k.mode_t, 0.3)
        elif game["mode"] == "ball" and ball is not None:
            if k.mode_t <= 0 or getattr(k, "goal", None) is None:
                near = min(grp, key=lambda q: (q.x - ball[0]) ** 2 + (q.y - ball[1]) ** 2)
                k.goal = None if k is near else _spot(g, lay, rng)
                k.mode_t = 0.4 if k is near else rng.uniform(1.4, 2.6)
            if k.goal is None:
                if (k.x - ball[0]) ** 2 + (k.y - ball[1]) ** 2 < 17 * 17:
                    o = rng.choice([q for q in grp if q is not k] or [k])
                    dx, dy = o.x - ball[0], o.y - ball[1]
                    n = math.hypot(dx, dy) or 1.0
                    v = min(190.0, 70 + n * 1.1)
                    ball[2], ball[3], ball[4] = dx / n * v, dy / n * v, 1.0
                    _face(k, o.x, o.y)
                    k.goal, k.mode_t = (k.x, k.y), 1.2
                else:
                    _go(g, k, ball[0], ball[1], dt, SPEED * 0.85)
            else:
                if _go(g, k, k.goal[0], k.goal[1], dt, SPEED * 0.6):
                    _face(k, ball[0], ball[1])
        else:                                              # dinlenme: oyuncu yakındaysa merakla yanına gelir
            d2 = (k.x - p.x) ** 2 + (k.y - p.y) ** 2
            if d2 < 190 * 190 and not g.dead:
                if d2 > 52 * 52:
                    _go(g, k, p.x, p.y, dt, SPEED * 0.7)
                else:
                    k.moving = False
                    _face(k, p.x, p.y)
            else:
                if k.mode_t <= 0 or getattr(k, "goal", None) is None:
                    k.goal, k.mode_t = _spot(g, lay, rng), rng.uniform(3, 6)
                _go(g, k, k.goal[0], k.goal[1], dt, SPEED * 0.45)


def _far(g, lay, it, rng):
    """Ebeden uzak bir yer."""
    c = [_spot(g, lay, rng) for _ in range(4)]
    return max(c, key=lambda q: (q[0] - it.x) ** 2 + (q[1] - it.y) ** 2)


def _ball(g, b, lay, dt):
    w = g.world
    nx, ny = b[0] + b[2] * dt, b[1] + b[3] * dt
    if w.collides(nx, b[1], 5):
        b[2] = -b[2] * 0.5
    else:
        b[0] = nx
    if w.collides(b[0], ny, 5):
        b[3] = -b[3] * 0.5
    else:
        b[1] = ny
    f = max(0.0, 1.0 - 1.5 * dt)
    b[2], b[3] = b[2] * f, b[3] * f
    b[4] = max(0.0, b[4] - dt * 1.2)                       # havada kalma (çizimde yükseklik)
    cx, cy = (lay["plaza"][0] + 0.5) * TILE, (lay["plaza"][1] + 0.5) * TILE
    if (b[0] - cx) ** 2 + (b[1] - cy) ** 2 > (TILE * 9) ** 2 or w.tile_blocked(int(b[0] // TILE), int(b[1] // TILE)):
        b[0], b[1], b[2], b[3] = cx, cy, 0.0, 0.0


def kid_near(g, r=34):
    """Önündeki çocuk (Konuş düğmesi)."""
    ks = g.__dict__.get("kids44")
    if not ks or getattr(g, "depth", 0):
        return None
    fx, fy = g.front_point(18)
    p, best, bd = g.player, None, r * r
    for k in ks:
        if k.inside:
            continue
        d = min((k.x - fx) ** 2 + (k.y - fy) ** 2, ((k.x - p.x) ** 2 + (k.y - p.y) ** 2) * 1.4)
        if d < bd:
            best, bd = k, d
    return best


def talk(g, k):
    """Pencere açılmaz: çocuk başının üstünde bir cümle söyler."""
    hour = (g.time * 24.0) % 24
    kind = "eve" if hour >= 17.5 else None
    if kind is None:
        try:
            b = g.world.biome_at(int(k.x // TILE), int(k.y // TILE))
        except Exception:
            b = ""
        opts = ["play", "ask", "ask"]
        if (g.__dict__.get("_play44", {}).get(k.d["vid"]) or {}).get("mode") == "ball":
            opts.append("ball")
        if "snow" in b or b == "tundra":
            opts.append("cold")
        try:
            if g.weather()[0] in ("rain", "storm"):
                opts = ["wet"]
        except Exception:
            pass
        kind = g.rng.choice(opts)
    c = [q for q in LINES[kind] if q != k.bubble] or LINES[kind]
    k.bubble, k.bubble_t, k.line_t = g.rng.choice(c), 3.6, 2.6


def rows(g, px, py, rx, ry):
    """Misafire giden satırlar (en çok 8 çocuk, 1 top)."""
    ks = [[k.id, k.d["vid"], k.name, 1 if k.d["female"] else 0, k.look, round(k.x, 1), round(k.y, 1), k.dir, 1 if k.moving else 0]
          for k in g.__dict__.get("kids44") or () if not k.inside and abs(k.x - px) < rx and abs(k.y - py) < ry][:8]
    bs = [[round(b[0], 1), round(b[1], 1), round(b[4], 2)] for b in balls(g) if abs(b[0] - px) < rx and abs(b[1] - py) < ry][:2]
    return [ks, bs] if ks or bs else None


def apply_rows(g, m):
    """Misafir: yalnız görüntü ve yerel selamlaşma."""
    cache, out = g.__dict__.setdefault("_kidview44", {}), []
    ks, bs = m if isinstance(m, list) and len(m) == 2 and all(isinstance(q, list) for q in m) else ([], [])
    for r in ks[:8]:
        try:
            k = cache.get(r[0])
            if k is None:
                k = cache[r[0]] = Kid(str(r[1])[:24], 0, str(r[2])[:20], bool(r[3]), int(r[4]) % 3, [0, 0])
                k.id = str(r[0])[:32]
            k.x, k.y, k.moving = float(r[5]), float(r[6]), bool(r[8])
            k.dir = r[7] if r[7] in ("up", "down", "left", "right") else "down"
        except (TypeError, ValueError, IndexError):
            continue
        k.bubble_t = max(0.0, k.bubble_t - 0.1)
        if k.moving:
            k.anim += 0.35
        out.append(k)
    g.kids44 = out
    g._balls44 = [q for q in bs[:2] if isinstance(q, list) and len(q) == 3 and all(isinstance(v, (int, float)) for v in q)]


def balls(g):
    if getattr(g, "is_client", False):
        return [[q[0], q[1], 0, 0, q[2]] for q in g.__dict__.get("_balls44") or ()]
    return [q["ball"] for q in g.__dict__.get("_play44", {}).values() if q.get("ball")]


def install(Game):
    up, it = Game.update_villages, Game.interact

    def update_villages(self, dt):
        up(self, dt)
        reg = self.__dict__.setdefault("_kids44", {})
        if getattr(self, "depth", 0):
            self.kids44 = []
            return
        out, vids = [], {n.d["vid"] for n in self.active_npcs if n.d.get("vid")}
        for vid in vids:
            st = self.vstates.get(vid)
            lay = self.lay_of(vid) if st else None
            if not lay or not lay.get("homes"):
                continue
            grp = reg.get(vid)
            if grp is None:
                grp = reg[vid] = make(self, vid, lay, st)
            if grp:
                step(self, vid, grp, lay, st, dt)
                out += grp
        for vid in [q for q in self.__dict__.get("_play44", {}) if q not in vids]:
            self._play44.pop(vid)                          # uzaklaşınca oyun biter, top ortada kalmaz
        self.kids44 = out

    def interact(self, *a, **kw):
        if self.player.action_cd <= 0 and not self.dead and not getattr(self, "ghost", False) and self.boat is None and \
                self.npc_in_front() is None:
            k = kid_near(self)
            if k is not None and not self.build:
                talk(self, k)
                self.player.action_cd = 0.4
                return None
        return it(self, *a, **kw)

    Game.update_villages, Game.interact, Game.kid_near44 = update_villages, interact, kid_near
