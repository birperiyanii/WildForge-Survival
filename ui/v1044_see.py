"""1.0.0.4.4 çatı altı ve yapı arkası görüşü (kullanıcı 2026-12-31: "Yapının dışına çıkan çatıların altındayken kendimizi
ve çevreyi görmemiz gerekmez mi").

Oyuncunun üstünü örten çatı parçası, oyuncunun çevresinde yumuşak kenarlı bir alanda saydamlaşır; uzaklaşınca kapanır.
Girilmemiş odaların üstü düz çatı rengiyle kapalı kalır, yani dışarıdan içerisi görünmez. Ağaç, ev gibi yüksek nesneler
oyuncunun önündeyken yarı saydam olur. Yalnız bu ekranın oyuncusuna bakılır (çok oyunculuda herkes kendi çevresini görür)."""
import math

from game.config import TILE

R0, R1 = 1.7, 3.9               # karo: buraya kadar tam açık, buradan sonra kapalı
STEP = 0.10                     # kare başına açılma / kapanma
TALL = 42                       # bundan alçak nesne oyuncuyu örtmez
BEHIND = 0.42                   # önde duran yüksek nesnenin saydamlığı


def body(p):
    """Oyuncunun ekrandaki gövdesi (dünya birimi)."""
    return p.x - 11, p.y - 8, p.x + 11, p.y + 36


def _hits(b, x, y, w, h):
    return x < b[2] and x + w > b[0] and y < b[3] and y + h > b[1]


def strength(r, key):
    return r.__dict__.setdefault("_see44", {}).get(key, 0.0)


def ease(r, key, on):
    q = r.__dict__.setdefault("_see44", {})
    v = q.get(key, 0.0)
    v = min(1.0, v + STEP) if on else max(0.0, v - STEP)
    if v:
        q[key] = v
    else:
        q.pop(key, None)
    return v


def clear_at(px, py, x, y, w, h):
    """Parçanın oyuncuya uzaklığına göre 0 (tam açık) - 1 (kapalı)."""
    dx = max(x - px, 0.0, px - x - w) + min(w, 40) * 0.25
    dy = max(y - py, 0.0, py - y - h) + min(h, 40) * 0.25
    k = (math.hypot(dx, dy) / TILE - R0) / (R1 - R0)
    k = max(0.0, min(1.0, k))
    return k * k * (3 - 2 * k)


class RoofPool:
    """Çatı çizimini aynen geçirir; açık alandaki parçaların saydamlığını azaltır, oyuncuyu örten parça var mı bakar."""
    __slots__ = ("op", "b", "px", "py", "s", "hit")

    def __init__(self, op, p, s):
        self.op, self.b, self.s, self.hit = op, body(p), s, False
        self.px, self.py = p.x, p.y + 12

    def draw(self, t, x, y, w, h, c=(1, 1, 1, 1), flip=False):
        if c[3] > 0.3 and not self.hit and _hits(self.b, x + w * 0.1, y + h * 0.1, w * 0.8, h * 0.8):
            self.hit = True
        if self.s:
            k = 1.0 - self.s * (1.0 - clear_at(self.px, self.py, x, y, w, h))
            if k < 0.02:
                return
            if k < 1.0:
                c = (c[0], c[1], c[2], c[3] * k)
        self.op.draw(t, x, y, w, h, c, flip)


class FrontPool:
    """Oyuncunun önündeki yüksek nesne: gövdeyi örtüyorsa bütünüyle yarı saydam olur."""
    __slots__ = ("op", "b", "a", "hit")

    def __init__(self, op, p, a):
        self.op, self.b, self.a, self.hit = op, body(p), a, False

    def draw(self, t, x, y, w, h, c=(1, 1, 1, 1), flip=False):
        if h >= TALL and _hits(self.b, x + w * 0.16, y, w * 0.68, h * 0.94):
            self.hit = True
        self.op.draw(t, x, y, w, h, (c[0], c[1], c[2], c[3] * self.a) if self.a < 1.0 else c, flip)

    def __getattr__(self, k):
        return getattr(self.op, k)


def draw_front(r, op, o, y):
    """Nesneyi çizer; oyuncunun önünde ve onu örtecek kadar yakınsa saydamlaştırarak. o: nesne, y: sıralama y'si."""
    p = r.game.player
    if y >= p.y - p.radius or p.y - y > 230 or abs((o["tx"] + 0.5) * TILE - p.x) > 130:
        q = r.__dict__.get("_see44")
        if not q or ("o", o["id"]) not in q:
            return r._draw_obj(op, o)
    k = ("o", o["id"])
    s = strength(r, k)
    roof = r.__dict__.get("_roofsee44", 0.0)
    if roof and o["kind"].startswith("s42_") and y < p.y - p.radius:       # çatı açıkken arka duvarın yakın kısmı da saydam
        s = max(s, roof * (1.0 - clear_at(p.x, p.y + 12, o["tx"] * TILE, o["ty"] * TILE, TILE, TILE)))
    f = FrontPool(op, p, 1.0 - (1.0 - BEHIND) * s)
    r._draw_obj(f, o)
    ease(r, k, f.hit and y < p.y - p.radius)
