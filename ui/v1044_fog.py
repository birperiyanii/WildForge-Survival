"""1.0.0.4.4 görünür sis (kullanıcı 30 Aralık 2026: "Sis var ama var olduğu görünmüyor sadece görüşü kısıtlıyor").

Yoğun Sis bölgesi, sisli hava ve sisli biyomlarda ekran kararmaz: oyuncunun çevresi açık kalır, uzak beyaz pusla örtülür,
üstünden ağır ağır sis öbekleri geçer. Meşale ve Sonsuz Fener açık alanı belli bir kareye kadar büyütür, Görüş İksiri
sisi kaldırır."""

import math

_TEX = {}
MID = 0.35                    # halkada sisin yarıya indiği yer (yarıçapın oranı): açık alanın sınırı


def _ring(n=224, steps=14):
    """Ortası boş, dışa doğru basamak basamak yoğunlaşan pus (piksel dokusu, noktalı geçiş)."""
    t = _TEX.get("ring")
    if t is not None:
        return t
    from kivy.graphics.texture import Texture
    bay = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)
    c, buf = (n - 1) / 2.0, bytearray()
    for y in range(n):
        for x in range(n):
            a = math.atan2(y - c, x - c)
            d = math.hypot(x - c, y - c) / c + 0.018 * math.sin(a * 5) + 0.012 * math.sin(a * 11 + 1.3)
            v = max(0.0, min(1.0, (d - 0.17) / 0.36))
            v = v * v * (3 - 2 * v) * steps
            v = (int(v) + (1 if v - int(v) > (bay[(y % 4) * 4 + x % 4] + .5) / 16.0 else 0)) / float(steps)
            buf += bytes((255, 255, 255, int(255 * min(1.0, v))))
    t = Texture.create(size=(n, n), colorfmt="rgba")
    t.blit_buffer(bytes(buf), colorfmt="rgba", bufferfmt="ubyte")
    t.min_filter = t.mag_filter = "nearest"
    _TEX["ring"] = t
    return t


def level(g, biome_fog=0.0):
    """(yoğunluk 0..1, açık alan: kare sayısı; 0 = ekrana göre)."""
    if getattr(g, "depth", 0):
        return 0.0, 0.0
    f = g.fog_level() if hasattr(g, "fog_level") else 0.0
    s = 0.0
    wid = g.weather_id() if hasattr(g, "weather_id") else None
    if wid == "fog":
        s = 0.45 + f
    s = max(s, 0.22 * min(1.0, biome_fog))
    r = 0.0
    try:
        from game.v1044.lights44 import fog_tiles
        if g.zone39() == "fog":
            s, r = 1.0, fog_tiles(g)                 # Meşale ve Sonsuz Fener çevreyi belli bir kareye kadar açar
        if g._fog_cleared():
            s *= 0.12                                # Görüş İksiri: sis neredeyse kalkar
    except Exception:
        pass
    return min(1.0, s), r


def draw(v, g, rp, W, H, t, biome_fog):
    """v: WorldView, rp: ekran havuzu."""
    p, z = g.player, v.zoom
    st = v.__dict__.setdefault("_fog44", [0.0, 0.0])
    s, r = level(g, biome_fog)
    r = r or 0.46 * max(W, H) / (32.0 * z)          # sisli hava: ekranın kenarları
    st[1] = st[1] or r
    k = 1.0 - math.exp(-v.__dict__.get("_fx_last_dt", 1 / 60.0) / 1.6)
    st[0] += (s - st[0]) * k
    st[1] += (r - st[1]) * k
    s, r = st
    if s < 0.02:
        return
    night = 1.0
    try:
        night = 1.0 - 0.45 * min(1.0, g.darkness())
    except Exception:
        pass
    col = (0.86 * night, 0.9 * night, 0.93 * night)
    px, py = (p.x - v.cam_x) * z, (p.y - v.cam_y) * z
    m = 2 * r * 32.0 * z / MID
    puff = getattr(v.sprites, "puff_steps", None) or v.sprites.puff
    n = 6 if v.quality == "low" else 11
    for i in range(n):                                          # dünyaya bağlı öbekler: yürüyünce yanından geçersin
        fx, fy, sp = v._drops[i * 3]
        size = (0.5 + fy * 0.4) * max(W, H)
        span = W + size
        x = (fx * span + t * (9 + 7 * sp) - v.cam_x * z * 0.8) % span - size
        y = (fy * (H + size * .5) - v.cam_y * z * 0.8 + math.sin(t * 0.08 + i) * 14) % (H + size * .5) - size * 0.4
        rp.draw(puff, x, y, size, size * 0.5, (col[0], col[1], col[2], 0.2 * s))
    c = (col[0], col[1], col[2], min(0.93, 0.93 * s))
    x0, y0 = px - m / 2.0, py - m / 2.0
    rp.draw(_ring(), x0, y0, m, m, c)
    wh = v.sprites.white
    for x, y, w, h in ((0, 0, x0, H), (x0 + m, 0, W - x0 - m, H), (max(0, x0), 0, min(W, x0 + m) - max(0, x0), y0),
                       (max(0, x0), y0 + m, min(W, x0 + m) - max(0, x0), H - y0 - m)):      # halkanın dışında kalan kenarlar
        if w > 0 and h > 0:
            rp.draw(wh, x, y, w, h, c)
