"""1.0.0.4 Kıyı dalgası (onaylı örnek: dalga-ornek/). Kumun üstüne gelip çekilen ince su tabakası, dantel gibi kırık
köpük çizgisi, çekilince bir süre koyu kalan ıslak kum, kıyıya koşan dalga sırtı, açıkta küçük parıltılar.

Nasıl: her chunk için kıyıya olan uzaklık (sanat pikseli) bir kez hesaplanıp küçük bir dokuya yazılır; hareketin
tamamını gölgelendirici (shader) çizer. Uzaklık hesabı kareye yayılır (BUDGET), telefonda takılma yapmaz. Hazır
olmayan chunk'ta ve düşük kalitede ya da shader derlenmezse eski köpük çizimi sürer. Klasik: 2×2 blok, az ton."""

import os
import time

from kivy.core.image import Image as CoreImage
from kivy.graphics import BindTexture, Color, Rectangle, RenderContext
from kivy.graphics.texture import Texture

from game import liquids as L
from game.config import CHUNK, TILE
from . import sprites as S
from . import tileblend as TB

NEW_TONES = ((132, 222, 212), (58, 176, 198), (30, 112, 176), (16, 56, 118))   # kıyıda turkuaz, açıkta koyu mavi
BUDGET = 0.004              # kare başına uzaklık hesabına ayrılan süre (sn)
M = CHUNK + 2               # bir karo pay: komşu chunk'taki kıyı da hesaba girer
G = M * 8                   # yarım çözünürlük ızgarası (1 hücre = 2 sanat pikseli)
FAR = 20.0                  # bu uzaklıktan sonrası önemsiz (sanat pikseli)
SAND_LIKE = {"sand": 1.0, "dune": 1.0, "mud": 0.5, "ash": 0.5, "basalt_path": 0.4}
OTHER_REACH = 0.34          # çimen, orman, kar... kıyısı: küçük çalkantı

FRAG = """$HEADER$
uniform sampler2D t_tile;
uniform sampler2D t_noise;
uniform sampler2D t_grain;
uniform float u_t;
uniform float u_kl;

vec3 C;
float T;
void over(vec3 c, float a) { C = mix(C, c, a); T *= 1.0 - a; }

void main(void) {
    vec2 px = tex_coord0 * 256.0;
    float blk = 1.0 + u_kl;
    px = (floor(px / blk) + 0.5) * blk;
    float s = (texture2D(texture0, (px + 16.0) / 512.0).r * 255.0 - 128.0) / 6.0;
    vec4 tl = texture2D(t_tile, (px + 16.0) / 512.0);
    float fac = tl.r;
    float calm = tl.g;
    vec3 n = texture2D(t_noise, px / 128.0).rgb;
    vec3 gr = texture2D(t_grain, px / 128.0).rgb;
    float land = step(s, 0.0);
    float d = -s + 0.5;
    float e = s + 0.5;
    float reach = (7.0 + 6.0 * n.g) * fac;
    float u = fract(u_t - n.r * 0.35);
    float inb = step(u, 0.32);
    float a1 = u / 0.32;
    float a2 = (u - 0.32) / 0.68;
    float sw = inb > 0.5 ? 1.0 - (1.0 - a1) * (1.0 - a1) : pow(max(0.0, 1.0 - a2), 1.6);
    float R = reach * sw;
    float age = inb > 0.5 ? 0.0 : a2;
    vec3 foam = vec3(0.965, 0.988, 0.98);
    C = vec3(0.0);
    T = 1.0;
    float A = 0.0;
    if (land > 0.5) {
        if (d < reach && d >= R) {
            float k = clamp((reach - d) / 3.0, 0.0, 1.0);
            k *= inb > 0.5 ? 0.3 : 1.0 - age * 0.7;
            if (u_kl > 0.5) k = floor(k * 2.0 + 0.5) / 2.0;
            over(vec3(0.0, 0.0, 0.06), k * 0.29);
        }
        if (d < 2.5 && fac > 0.05) over(vec3(0.0, 0.0, 0.06), 0.17);
        if (d < R - 0.01) {
            float th = clamp(1.0 - d / max(R, 0.001), 0.0, 1.0) * 0.25 + (u_kl > 0.5 ? 0.6 : 0.55);
            over(vec3(0.588, 0.886, 0.839), th);
        }
        float th2 = u_kl > 0.5 ? 2.0 : 2.2;
        if (R > 0.8 && d < R + 0.6 && d >= R - th2 && n.b > (u_kl > 0.5 ? 0.4 : 0.28)) over(foam, 1.0);
        if (u_kl < 0.5) {
            if (R > 2.0 && d < R - 2.2 && d >= R - 3.4 && gr.r > 0.55) over(vec3(0.769, 0.925, 0.91), 1.0);
            if (d < R - 0.01 && d > R - 6.0 && gr.g > 0.93) over(foam, 0.6);
        }
    } else {
        float w = 0.45 + 0.55 * clamp(fac * 1.4, 0.0, 1.0);
        w *= 1.0 - calm * 0.7;
        if (inb > 0.5) {
            float crest = 16.0 * (1.0 - a1);
            float ca = clamp(1.0 - crest / 16.0, 0.25, 1.0);
            if (abs(e - crest) < 1.0 && n.b > 0.35) over(foam, ca * 0.75 * w);
            if (e > crest && e - crest < 4.0) over(vec3(0.706, 0.941, 0.925), 0.12 * w);
        }
        if (e < 1.8 && gr.r > 0.45) over(foam, 0.55 * (0.6 + 0.4 * w));
        if (e > 10.0 && gr.g > 0.994 && fract(gr.b * 7.0 + u_t * 2.0) < 0.3) over(vec3(0.863, 0.96, 1.0), 0.65);
    }
    A = 1.0 - T;
    if (A < 0.004) discard;
    gl_FragColor = vec4(C / A, A) * frag_color;
}
"""

# siyah sıvı: kıyıdan dışarı uzanıp geri çekilen koyu gölgeler, ucunda ince mor çizgi
FRAG_SHADE = FRAG[:FRAG.index("    float land =")] + """    float d = -s + 0.5;
    if (s > 0.0 || fac < 0.01) discard;
    float a = px.x * 0.075 - px.y * 0.06 + n.r * 7.0;
    float w1 = 0.5 + 0.5 * sin(a + 6.2832 * u_t);
    float w2 = 0.5 + 0.5 * sin(a * 1.7 - 12.5664 * u_t + 1.3);
    float R = 13.0 * (w1 * w1 * w1 * 0.8 + w2 * w2 * w2 * w2 * 0.5) + 1.5 + n.b * 2.0;
    C = vec3(0.0);
    T = 1.0;
    if (d < R) {
        float k = 0.35 + 0.55 * clamp(1.0 - d / max(R, 0.1), 0.0, 1.0);
        if (u_kl > 0.5) k = floor(k * 2.0 + 0.5) / 2.0;
        over(vec3(0.047, 0.031, 0.078), k);
    }
    if (R > 3.0 && d < R + 1.0 && abs(d - R) < 1.0 + u_kl * 0.5) over(vec3(0.376, 0.235, 0.588), 0.5);
    float A = 1.0 - T;
    if (A < 0.004) discard;
    gl_FragColor = vec4(C / A, A) * frag_color;
}
"""
KINDS = {"water": (("water", "deep"), FRAG, 4.0), "shadow": (("shadow_pool",), FRAG_SHADE, 6.0)}
_ROWS = {}


def _marks(tpx):
    r = _ROWS.get(tpx)
    if r is None:
        r = _ROWS[tpx] = ([bytes((255, 0, 0, 255)) * tpx] * tpx, [bytes((0, 0, 0, 255)) * tpx] * tpx)
    return r


def _tile_mask(names, tx, ty, _is_water):
    """Karonun 8×8 yarım çözünürlüklü su maskesi: True/False (tek parça) ya da 8 satır bytes."""
    n = names[(tx, ty)]
    me = _is_water(n)
    if n not in TB.BLEND_PRIO:
        return me
    nb = []
    mixed = False
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            m = names[(tx + dx, ty + dy)]
            if m not in TB.BLEND_PRIO:
                m = None
            elif _is_water(m) != me:
                mixed = True
            nb.append(m)
    if not mixed:
        return me
    W, D = _marks(16)
    rows = TB.warped_tile(n, W if me else D, tuple(nb), [None if m is None else (W if _is_water(m) else D) for m in nb],
                          tx, ty, 16)
    return [bytes(rows[r][x * 4] and 1 for x in range(0, 16, 2)) for r in range(0, 16, 2)]


def field(world, cx, cy, name_at, liq=("water", "deep")):
    """Adım adım hesap (üretici): son değer (uzaklık baytları, karo dokusu baytları) ya da su yoksa None."""
    x0, y0 = cx * CHUNK - 1, cy * CHUNK - 1
    names = {}
    water = land = False
    _is_water = liq.__contains__
    for ty in range(y0 - 1, y0 + M + 1):
        for tx in range(x0 - 1, x0 + M + 1):
            n = names[(tx, ty)] = name_at(tx, ty)
            if _is_water(n):
                water = True
            else:
                land = True
        yield None
    if not water:
        yield False
        return
    INF = 99.0
    if not land:
        yield bytes((248,)) * (G * G), bytes((90, 0, 0, 255)) * (M * M), True
        return
    grid = []
    for ly in range(M):
        cells = [_tile_mask(names, x0 + lx, y0 + ly, _is_water) for lx in range(M)]
        for r in range(8):
            row = bytearray()
            for c in cells:
                row += (b"\x01" * 8 if c else b"\0" * 8) if isinstance(c, bool) else c[r]
            grid.append(row)
        yield None
    # sınır hücreleri 1 (iki tarafta), dışarı doğru iki geçişli chamfer; yalnız kıyı bandındaki satır aralığı
    D = []
    lim = FAR
    for j in range(G):
        g = grid[j]
        gu = grid[j + 1] if j + 1 < G else g
        gd = grid[j - 1] if j else g
        if g == gu and g == gd and (g.count(0) == G or g.count(1) == G):
            D.append(None)
            continue
        row = [INF] * G
        for i in range(G):
            v = g[i]
            if v != gu[i] or v != gd[i] or (i and v != g[i - 1]) or (i + 1 < G and v != g[i + 1]):
                row[i] = 1.0
        D.append(row)
        if j % 12 == 0:
            yield None
    blank = [INF] * G
    for order, step in ((range(G), 1), (range(G - 1, -1, -1), -1)):
        prev = blank
        for j in order:
            row = D[j]
            if row is None:
                if min(prev) > lim:
                    prev = blank
                    continue
                row = D[j] = list(blank)
            q = INF                                   # soldan sağa
            if prev is not blank:
                for i in range(1, G - 1):
                    v = row[i]
                    a = prev[i] + 2.0
                    if a < v:
                        v = a
                    a = prev[i - 1] + 2.83
                    if a < v:
                        v = a
                    a = prev[i + 1] + 2.83
                    if a < v:
                        v = a
                    row[i] = v
                row[0] = min(row[0], prev[0] + 2.0)
                row[-1] = min(row[-1], prev[-1] + 2.0)
            for i in range(G):
                q += 2.0
                v = row[i]
                if v < q:
                    q = v
                else:
                    row[i] = q
            q = INF
            for i in range(G - 1, -1, -1):
                q += 2.0
                v = row[i]
                if v < q:
                    q = v
                else:
                    row[i] = q
            prev = row
            if j % 6 == 0:
                yield None
    out = bytearray()
    for j in range(G):
        g, row = grid[j], D[j]
        if row is None:
            out += bytes(248 if v else 8 for v in g)
        else:
            out += bytes([128 + int(min(FAR, d) * 6) if v else 128 - int(min(FAR, d) * 6) for v, d in zip(g, row)])
        if j % 24 == 0:
            yield None
    # karo dokusu: R varış katsayısı, G sakinlik (nehir)
    ter = None
    try:
        from game.v1039.ground import terrain_of
        ter = terrain_of(world)
        if ter is not None and getattr(ter, "disabled", False):
            ter = None
    except Exception:
        pass
    under = bool(getattr(world, "depth", 0))
    reach = {}
    for (tx, ty), n in names.items():
        if _is_water(n):
            continue
        f = 0.0 if n not in TB.BLEND_PRIO else (1.0 if liq[0] != "water" else OTHER_REACH if under else SAND_LIKE.get(n, OTHER_REACH))
        if f and ter is not None:
            try:
                if ter.h(tx, ty):
                    f = 0.0
            except Exception:
                pass
        reach[(tx, ty)] = f
    flow = getattr(world, "river_flow", None)
    tb = bytearray()
    for ly in range(M):
        for lx in range(M):
            tx, ty = x0 + lx, y0 + ly
            f = reach.get((tx, ty))
            calm = 0
            near = [reach.get((tx + dx, ty + dy)) for dy in (-1, 0, 1) for dx in (-1, 0, 1)]
            near = [v for v in near if v is not None]
            if f is None:
                f = sum(near) / len(near) if near else 0.6
            if len(near) < 9 and flow is not None and near:
                for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
                    if _is_water(names.get((tx + dx, ty + dy))) and flow(tx + dx, ty + dy) is not None:
                        calm = 255
                        f = min(f, 0.3)
                        break
            tb += bytes((int(f * 255), calm, 0, 255))
        yield None
    yield bytes(out), bytes(tb), False


def _fx_tex(name):
    t = CoreImage(os.path.join(S.ROOT, "assets", "fx", name + ".png")).texture
    t.wrap = "repeat"
    t.min_filter = t.mag_filter = "nearest"
    return t


class WaveLayer:
    """Bir WorldView'in dalga katmanı."""

    def __init__(self, view, kind="water"):
        self.view = view
        self.liq, fs, self.period = KINDS[kind]
        self.data = {}              # chunk -> (uzaklık dokusu, karo dokusu) | False (su yok)
        self.jobs = {}
        self.stale = set()
        self.items = []
        self.ok = False
        self.world = None
        self.pack = None
        self._open = None
        try:
            self.rc = RenderContext(use_parent_projection=True, use_parent_modelview=True)
            self.rc.shader.fs = fs
            if not self.rc.shader.success:
                raise ValueError("shader")
            self.noise, self.grain = _fx_tex("wave_noise"), _fx_tex("wave_grain")
            self.rc.add(BindTexture(texture=self.noise, index=2))
            self.rc.add(BindTexture(texture=self.grain, index=3))
            self.rc["texture0"] = 0
            self.rc["t_tile"] = 1
            self.rc["t_noise"] = 2
            self.rc["t_grain"] = 3
            self.color = Color(1, 1, 1, 1)
            self.rc.add(self.color)
            self.ok = True
        except Exception:
            self.rc = None

    def reset(self):
        self.data.clear()
        self.jobs.clear()
        self.stale.clear()

    def active(self, key):
        return self.ok and bool(self.data.get(key))

    def _tex(self, buf, n, fmt, k):
        size = 256 if n == G else 32
        t = Texture.create(size=(size, size), colorfmt=fmt)
        t.blit_buffer(buf, size=(n, n), colorfmt=fmt, bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "linear"
        t.wrap = "clamp_to_edge"
        return t

    def work(self, world, keys):
        t0 = time.perf_counter()
        for key in keys:
            if key in self.data and key not in self.stale:
                continue
            job = self.jobs.get(key)
            if job is None or key in self.stale:
                self.stale.discard(key)
                w = world
                job = self.jobs[key] = field(w, key[0], key[1],
                                             lambda a, b: S._tile_name(w, a, b, w.tile_at(a, b)), self.liq)
            for r in job:
                if r is not None:
                    del self.jobs[key]
                    if r is False:
                        self.data[key] = False
                    elif r[2]:
                        if self._open is None:
                            self._open = (self._tex(r[0], G, "luminance", 0), self._tex(r[1], M, "rgba", 0))
                        self.data[key] = self._open
                    else:
                        self.data[key] = (self._tex(r[0], G, "luminance", 0), self._tex(r[1], M, "rgba", 0))
                    break
                if time.perf_counter() - t0 > BUDGET:
                    return
            if time.perf_counter() - t0 > BUDGET:
                return

    def draw(self, world, cx0, cx1, cy0, cy1, tint, t, low, chunk_tex):
        if not self.ok:
            return
        pk = (S._PACK or "klasik").split("_")[0]
        if world is not self.world or pk != self.pack:
            self.reset()
            self.world, self.pack = world, pk
        n = 0
        if not low:
            keys = [(cx, cy) for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)]
            self.work(world, [k for k in keys if k in chunk_tex])
            self.rc["u_t"] = float((t / self.period) % 1.0)
            self.rc["u_kl"] = 1.0 if pk == "klasik" else 0.0
            self.color.rgba = tint
            cs = CHUNK * TILE
            for k in keys:
                d = self.data.get(k)
                if not d or k not in chunk_tex:
                    continue
                if n >= len(self.items):
                    b = BindTexture(texture=d[1], index=1)
                    r = Rectangle(size=(cs, cs))
                    r.tex_coords = (0, 0, 1, 0, 1, 1, 0, 1)
                    self.rc.add(b)
                    self.rc.add(r)
                    self.items.append((b, r))
                b, r = self.items[n]
                n += 1
                b.texture = d[1]
                if r.texture is not d[0]:
                    r.texture = d[0]
                    r.tex_coords = (0, 0, 1, 0, 1, 1, 0, 1)
                r.pos = (k[0] * cs, k[1] * cs)
                r.size = (cs, cs)
        for b, r in self.items[n:]:
            if r.size != (0, 0):
                r.size = (0, 0)
        if len(self.data) > 160:
            pcx, pcy = (cx0 + cx1) // 2, (cy0 + cy1) // 2
            for k in [k for k in self.data if max(abs(k[0] - pcx), abs(k[1] - pcy)) > 6]:
                del self.data[k]


def install():
    S.LIQ_TONES["water"] = NEW_TONES
