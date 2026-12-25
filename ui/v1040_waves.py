"""1.0.0.4 Kıyı dalgası (onaylı örnek: dalga-ornek/). Kumun üstüne gelip çekilen ince su tabakası, dantel gibi kırık
köpük çizgisi, çekilince bir süre koyu kalan ıslak kum, kıyıya koşan dalga sırtı, açıkta küçük parıltılar.

Nasıl: her chunk için kıyıya olan uzaklık (sanat pikseli) bir kez hesaplanıp küçük bir dokuya yazılır; hareketin
tamamını gölgelendirici (shader) çizer. Uzaklık hesabı kareye yayılır (BUDGET), telefonda takılma yapmaz. Hazır
olmayan chunk'ta ve düşük kalitede ya da shader derlenmezse eski köpük çizimi sürer. Klasik: 2×2 blok, az ton."""

import os
import time

from kivy.core.image import Image as CoreImage
from kivy.graphics import BindTexture, Color, InstructionGroup, Rectangle, RenderContext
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
# 1.0.0.4 Kırmızı Sıvı (dipte ışık ağı) ve karışım sıvıları: her sıvının kendi hareketi (onaylı: sivi-gaz-ornek/)
POOL_KIND = {"vital_pool": 1, "mix_me_pool": 2, "mix_es_pool": 3, "mix_eh_pool": 4, "mix_sh_pool": 5, "mix_hr_pool": 6}
FRAG_POOL = """$HEADER$
uniform sampler2D t_tile;
uniform sampler2D t_noise;
uniform sampler2D t_grain;
uniform float u_t;
uniform float u_kl;

vec3 C;
float T;
void over(vec3 c, float a) { C = mix(C, c, a); T *= 1.0 - a; }
float na(vec2 p, float k) { return texture2D(t_noise, p * k / 128.0).r; }
float nb(vec2 p, float k) { return texture2D(t_noise, p * k / 128.0).g; }
vec2 wab() { float a = 1.0 - abs(2.0 * u_t - 1.0); return vec2(a, 1.0 - a) / sqrt(a * a + (1.0 - a) * (1.0 - a)); }
float df1(vec2 p, float k, vec2 d) {
    vec2 w = wab(); vec2 q = vec2(37.0, 91.0);
    return (na(p - d * u_t, k) - 0.5) * w.x + (na(p + q - d * fract(u_t + 0.5), k) - 0.5) * w.y + 0.5;
}
float df2(vec2 p, float k, vec2 d) {
    vec2 w = wab(); vec2 q = vec2(53.0, 17.0);
    return (nb(p - d * u_t, k) - 0.5) * w.x + (nb(p + q - d * fract(u_t + 0.5), k) - 0.5) * w.y + 0.5;
}

void main(void) {
    vec2 px = tex_coord0 * 256.0;
    float blk = 1.0 + u_kl;
    px = (floor(px / blk) + 0.5) * blk;
    float s = (texture2D(texture0, (px + 16.0) / 512.0).r * 255.0 - 128.0) / 6.0;
    vec2 cel = floor(px / 16.0);
    vec4 tl = texture2D(t_tile, (cel + 1.5) / 32.0);
    float kd = floor(tl.b * 255.0 / 16.0 + 0.5);
    if (kd < 0.5) discard;
    float land = step(s, 0.0);
    float d = -s + 0.5;
    float e = s + 0.5;
    vec2 rel = px - (cel + 0.5 + (tl.rg * 255.0 - 128.0) / 8.0) * 16.0;
    C = vec3(0.0);
    T = 1.0;
    if (kd < 1.5) {
        if (land > 0.5) discard;
        float A = df1(px, 2.5, vec2(20.0, 6.0));
        float B = df2(px, 2.5, vec2(-8.0, 20.0));
        float c = clamp(1.0 - abs(A - B) * (u_kl > 0.5 ? 5.0 : 9.0), 0.0, 1.0);
        c = c * c * clamp((e - 1.0) / 5.0, 0.0, 1.0);
        float n = u_kl > 0.5 ? 2.0 : 3.0;
        c = floor(c * n + 0.5) / n;
        over(vec3(1.0, 0.769, 0.784), c * 0.55);
    } else if (kd < 2.5) {
        if (land > 0.5) discard;
        vec2 r = rel * vec2(0.75, 1.0);
        float rr = length(r);
        float band = 0.5 + 0.5 * sin(2.0 * atan(r.y, r.x) - rr / 3.2 + 6.2832 * u_t);
        band *= clamp(e / 5.0, 0.0, 1.0) * clamp(1.2 - rr / 70.0, 0.0, 1.0);
        if (band > 0.62) over(vec3(1.0, 0.839, 0.47), 0.33);
        if (band > 0.8) over(vec3(1.0, 0.965, 0.784), 0.6);
        if (rr < 4.5) over(vec3(1.0, 0.965, 0.784), 0.5 + 0.3 * sin(12.5664 * u_t));
    } else if (kd < 3.5) {
        if (land > 0.5 || e < 1.5) discard;
        float n = df1(px, 3.0, vec2(17.6, 8.8));
        if (n > 0.7) {
            over(vec3(1.0, 0.941, 0.87), 0.85);
            if (texture2D(t_grain, px / 128.0).g > 0.92) over(vec3(1.0, 1.0, 0.98), 1.0);
        } else if (n > 0.66) over(vec3(0.925, 0.745, 0.627), 0.55);
    } else if (kd < 4.5) {
        if (land > 0.5 || e < 2.0) discard;
        float n = df1(px, 2.5, vec2(16.8, 12.0));
        float q = abs(n - 0.62);
        float hue = fract(n * 3.0 + u_t);
        if (q < 0.035) over(hue < 0.33 ? vec3(0.925, 0.47, 0.863) : hue < 0.66 ? vec3(0.431, 0.863, 0.941) : vec3(0.965, 0.925, 0.47), 0.6);
        else if (q < 0.07) over(vec3(0.784, 1.0, 0.667), 0.25);
    } else if (kd < 5.5) {
        float b = 0.5 + 0.5 * sin(12.5664 * u_t - length(rel) / 9.0);
        b *= b;
        if (u_kl > 0.5) b = floor(b * 3.0 + 0.5) / 3.0;
        if (land > 0.5) {
            float h = pow(clamp(1.0 - d / 9.0, 0.0, 1.0), 1.4) * 0.55 * (0.55 + 0.45 * b);
            if (u_kl > 0.5) h = floor(h * 4.0 + 0.5) / 4.0;
            over(vec3(0.275, 0.102, 0.204), h);
        } else over(vec3(0.965, 0.784, 0.886), 0.45 * b * clamp(e / 12.0, 0.0, 1.0));
    } else {
        float n = df2(px, 1.5, vec2(28.0, 0.0));
        float reg = land > 0.5 ? clamp(1.0 - d / 10.0, 0.0, 1.0) : 1.0;
        float k = clamp((n - 0.48) / 0.35, 0.0, 1.0) * reg;
        float st = u_kl > 0.5 ? 2.0 : 4.0;
        k = floor(k * st + 0.5) / st;
        over(vec3(0.839, 0.494, 0.541), k * 0.36);
    }
    float A_ = 1.0 - T;
    if (A_ < 0.004) discard;
    gl_FragColor = vec4(C / A_, A_) * frag_color;
}
"""
KINDS = {"pool": (tuple(POOL_KIND), FRAG_POOL, 6.0),
         "water": (("water", "deep"), FRAG, 4.0), "shadow": (("shadow_pool",), FRAG_SHADE, 6.0)}


def _pool_tiles(names, x0, y0, name_at):
    """Karo dokusu (havuz katmanı): R, G = havuzun ortasına uzaklık (karo / 8), B = sıvı türü. Kıyıdaki kara karosu
    en yakın havuzu gösterir (halka ve sis kıyıya taşar)."""
    own = {}
    seen = set()
    for p, n in names.items():
        if n not in POOL_KIND or p in seen:
            continue
        comp, todo = [], [p]
        seen.add(p)
        while todo:
            q = todo.pop()
            comp.append(q)
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                r = (q[0] + dx, q[1] + dy)
                if r in seen or len(seen) > 900:              # göletin tamamı: ortası chunk sınırında kaymasın
                    continue
                if (names[r] if r in names else name_at(*r)) == n:
                    seen.add(r)
                    todo.append(r)
        cx = sum(q[0] for q in comp) / float(len(comp))
        cy = sum(q[1] for q in comp) / float(len(comp))
        for q in comp:
            own[q] = (cx, cy, POOL_KIND[n])
    tb = bytearray()
    for ly in range(M):
        for lx in range(M):
            tx, ty = x0 + lx, y0 + ly
            o = own.get((tx, ty))
            if o is None:
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0), (-1, -1), (1, 1), (-1, 1), (1, -1)):
                    o = own.get((tx + dx, ty + dy))
                    if o:
                        break
            if o is None:
                tb += bytes((128, 128, 0, 255))
            else:
                tb += bytes((max(0, min(255, int(128 + (o[0] - tx) * 8))), max(0, min(255, int(128 + (o[1] - ty) * 8))),
                             o[2] * 16, 255))
    return bytes(tb)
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


def field(world, cx, cy, name_at, liq=("water", "deep"), prev=None, seen=None):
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
    fp = hash(tuple(names.values()))             # çevresi değişmemiş chunk yeniden hesaplanmaz
    if seen is not None:
        seen[None] = fp
    if fp == prev:
        yield True
        return
    if not water:
        yield False
        return
    INF = 99.0
    pool = liq[0] in POOL_KIND
    if not land:
        yield bytes((248,)) * (G * G), _pool_tiles(names, x0, y0, name_at) if pool else bytes((90, 0, 0, 255)) * (M * M), not pool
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
    if pool:
        yield bytes(out), _pool_tiles(names, x0, y0, name_at), False
        return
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
        self.nearest = kind == "pool"
        self.data = {}              # chunk -> (uzaklık dokusu, karo dokusu) | False (su yok)
        self.jobs = {}
        self.stale = set()
        self.fp = {}
        self.prints = {}            # chunk -> karo adlarının özeti
        self.sig = None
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
            self.group = InstructionGroup()
            self.rc.add(self.group)
            self.ok = True
        except Exception:
            self.rc = None

    def reset(self):
        self.data.clear()
        self.jobs.clear()
        self.stale.clear()
        self.prints.clear()

    def active(self, key):
        return self.ok and bool(self.data.get(key))

    def _tex(self, buf, n, fmt, k):
        size = 256 if n == G else 32
        t = Texture.create(size=(size, size), colorfmt=fmt)
        t.blit_buffer(buf, size=(n, n), colorfmt=fmt, bufferfmt="ubyte")
        t.min_filter = t.mag_filter = "nearest" if self.nearest and n == M else "linear"
        t.wrap = "clamp_to_edge"
        return t

    def work(self, world, keys):
        t0 = time.perf_counter()
        for key in keys:
            if key in self.data and key not in self.stale and key not in self.jobs:
                continue
            job = self.jobs.get(key)
            if job is None:                     # süren iş kesilmez: chunk her kare kirlense de sonuç çıkar, sonra yinelenir
                self.stale.discard(key)
                w = world
                job = self.jobs[key] = field(w, key[0], key[1],
                                             lambda a, b: S._tile_name(w, a, b, w.tile_at(a, b)), self.liq,
                                             self.prints.get(key) if key in self.data and self.liq[0] != "water" else None,
                                             self.fp.setdefault(key, {}))
            for r in job:
                if r is not None:
                    del self.jobs[key]
                    self.prints[key] = self.fp.pop(key, {}).get(None)
                    if r is True:
                        pass
                    elif r is False:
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
        if not low:
            keys = [(cx, cy) for cy in range(cy0, cy1 + 1) for cx in range(cx0, cx1 + 1)]
            mx, my = (cx0 + cx1) / 2.0, (cy0 + cy1) / 2.0       # önce ekranın ortası yenilenir
            self.work(world, sorted((k for k in keys if k in chunk_tex), key=lambda k: abs(k[0] - mx) + abs(k[1] - my)))
            self.rc["u_t"] = float((t / self.period) % 1.0)
            self.rc["u_kl"] = 1.0 if pk == "klasik" else 0.0
            self.color.rgba = tint
            want = [(k, self.data[k]) for k in keys if k in chunk_tex and self.data.get(k)]
        else:
            want = []
        sig = [(k, id(d[0]), id(d[1])) for k, d in want]
        if sig != self.sig:                              # görünen parça değişti: çizim listesi yeniden kurulur
            self.sig = sig
            self.group.clear()
            cs = CHUNK * TILE
            for k, d in want:
                self.group.add(BindTexture(texture=d[1], index=1))
                r = Rectangle(size=(cs, cs), pos=(k[0] * cs, k[1] * cs), texture=d[0])
                r.tex_coords = (0, 0, 1, 0, 1, 1, 0, 1)
                self.group.add(r)
        if len(self.data) > 160:
            pcx, pcy = (cx0 + cx1) // 2, (cy0 + cy1) // 2
            for k in [k for k in self.data if max(abs(k[0] - pcx), abs(k[1] - pcy)) > 6]:
                del self.data[k]


def install():
    S.LIQ_TONES["water"] = NEW_TONES
