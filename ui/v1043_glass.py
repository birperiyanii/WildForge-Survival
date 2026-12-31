"""1.0.0.4.3 Liquid Glass (kullanıcı: "Gerçek cam mercek gibi olacak"). Kendi yöntemimiz, özel gölgelendirici gerekmez.

1.0.0.4.4'te baştan kuruldu (kullanıcı, gerçek telefon: siyah ekran, "Blur efekti cam etkisinden ayrı çalışmalı", "Cam etkisi
stabil çalışmıyor ve etkili değil", "Cam ve bulanıklık ayrı ayrı ayarlanabilir olmalı"):
- Shot: ekranın küçük kopyaları. Pencereler ("win") ve oyun içi düğmeler ("hud") ayrı kopya kullanır; biri öbürünü bozmaz.
- Tap: kopyayı alan görünmez öğe. Pencere açıkken arkası durduğu için saniyede birkaç kez alır (WIN_EVERY), her karede değil.
- Cam etkisi (power): kenardaki bükülme ve ışık. Bulanıklık (blur): arkadaki görüntünün netliği. İkisinin de kendi anahtarı var;
  ikisi de kapalıyken kopya hiç alınmaz, pencere koyu saydam bir tonla okunur kalır.
- Oyun içi düğmeler yalnız Yüksek kalitede mercektir; öbürlerinde temiz saydam camdır (her karede ekran kopyası telefonda pahalı).
- Çizim hata verirse fail(): oturum boyunca kopya alınmaz, oyun kararmaz.
Cam olmayan temalarda her şey eskisi gibidir (GlassBorder düz BorderImage gibi davranır)."""

import math
import os

import kivy.graphics as KG
from kivy.clock import Clock
from kivy.graphics import Color, Mesh, Callback, Fbo, ClearColor, ClearBuffers
from kivy.graphics.texture import Texture
from kivy.metrics import dp

_BI = KG.vertex_instructions.BorderImage
_RECT, _LINE = KG.Rectangle, KG.Line
# ad -> (köşe yarıçapı dp, mercek mi)
KIND = {"ui_panel": (26, 1), "ui_panel_wood": (28, 1), "ui_menu_frame": (28, 1), "ui_pause_frame": (28, 1),
        "ui_enter_frame": (28, 1), "ui_parchment": (24, 1), "ui_plate": (14, 1), "ui_pause_banner": (18, 0),
        "ui_panel_dark": (18, 0), "ui_mode_card": (16, 0), "ui_mode_card_sel": (16, 0), "ui_world_card": (16, 0),
        "ui_pause_inset": (14, 0), "ui_parch_inset": (12, 0), "ui_enter_desc": (14, 0), "ui_enter_input": (12, 0),
        "ui_input": (14, 0), "ui_btn_wood": (16, 1), "ui_plank_wood": (20, 1), "ui_plank_green": (20, 0), "ui_plank_blue": (20, 0),
        "ui_plank_red": (20, 0), "ui_square": (16, 1), "ui_pbtn_wood": (16, 1), "ui_menu_iconbox": (12, 0)}
IMG_R, IMG_B, IMG_M = 40.0, 45.0, 2.0         # görseldeki köşe yarıçapı, 9 dilim kenarı, gölge payı (px, 96'lık görsel)
STATE = {"on": False, "power": 0.7, "blur": 0.6, "hud": False, "mat": False, "failed": False, "tint": (40, 48, 60)}
WIN_EVERY = 0.2                               # pencere arkasının yenilenme aralığı (sn)
HUD_EVERY = 0.085               # 1.0.0.4.4: düğme camının bulanık arkası saniyede ~12 kez tazelenir (eskiden her karede: ekran kopyası kareyi yavaşlatıyordu)
_MESHES = []
_BUILD_HUD = [False]                          # oyun ekranının parçaları kurulurken True: "hud" kopyasını kullanır


def is_glass():
    return STATE["on"]


def fail():
    """Cam çizimi bu telefonda hata verdi: oturum boyunca kopya alınmaz, sade yarı saydam görünüm kalır."""
    STATE["failed"] = True
    refresh()


def capture_on(which="win"):
    """Bu kopya gerekli mi (bükülme ya da bulanıklık açık)?"""
    return STATE["on"] and not STATE["failed"] and not STATE["mat"] and (which == "win" or STATE["hud"]) and \
        (STATE["power"] > 0.01 or STATE["blur"] > 0.01)


def lens_on():
    return capture_on("win")


def _name(src):
    return os.path.basename(src)[:-4] if isinstance(src, str) and src.endswith(".png") else ""


def radius_of(name, w, h):
    r = KIND.get(name, (18, 0))[0]
    return min(dp(r), min(w, h) / 2.0)


# ====================================================================== arka plan kopyaları
class _Pass(object):
    """Küçük çözünürlükte bir bulanıklık adımı: kaynak birkaç kaydırmayla üst üste ortalanır."""

    def __init__(self, src, size, off):
        self.fbo = Fbo(size=size, with_stencilbuffer=False, noadd=True)
        self.tex = self.fbo.texture
        self.tex.min_filter = self.tex.mag_filter = "linear"
        self.tex.wrap = "clamp_to_edge"
        w, h = size
        with self.fbo:
            ClearColor(0, 0, 0, 1)
            ClearBuffers()
            for i, (dx, dy) in enumerate(((0, 0), (off, off), (-off, off), (off, -off), (-off, -off))):
                Color(1, 1, 1, 1.0 / (i + 1))
                _RECT(texture=src, pos=(dx, dy), size=(w, h))


class _Mix(object):
    """İki komşu bulanıklık düzeyinin karışımı: kaydırıcı basamak atlamadan ilerler."""

    def __init__(self, a, b):
        self.fbo = Fbo(size=(int(a.width), int(a.height)), with_stencilbuffer=False, noadd=True)
        self.tex = self.fbo.texture
        self.tex.min_filter = self.tex.mag_filter = "linear"
        self.tex.wrap = "clamp_to_edge"
        with self.fbo:
            Color(1, 1, 1, 1)
            _RECT(texture=a, pos=(0, 0), size=self.fbo.size)
            self.col = Color(1, 1, 1, 0)
            _RECT(texture=b, pos=(0, 0), size=self.fbo.size)

    def draw(self, f):
        self.col.a = f
        self.fbo.ask_update()
        self.fbo.draw()


class Shot(object):
    """Ekranın kopyası ve gittikçe bulanıklaşan küçükleri. levels[0] net, levels[4] en bulanık."""

    def __init__(self):
        self.size, self.levels, self.passes, self.at, self.mixes = (0, 0), None, (), -9.0, {}

    def ensure(self):
        from kivy.core.window import Window
        W, H = (max(2, int(v)) for v in Window.system_size)
        if self.size == (W, H) and self.levels:
            return
        cap = Texture.create(size=(W, H), colorfmt="rgb")
        cap.min_filter = cap.mag_filter = "linear"
        cap.wrap = "clamp_to_edge"
        sz = lambda k: (max(2, W // k), max(2, H // k))
        a = _Pass(cap, sz(3), 0.8)
        b = _Pass(a.tex, sz(6), 1.0)
        c = _Pass(b.tex, sz(12), 1.2)
        d = _Pass(c.tex, sz(12), 1.6)
        self.size, self.passes, self.levels, self.at = (W, H), (a, b, c, d), (cap, a.tex, b.tex, c.tex, d.tex), -9.0
        self.mixes = {}

    def grab(self, now):
        from kivy.graphics.opengl import glBindTexture, glCopyTexSubImage2D, glGetIntegerv, GL_TEXTURE_2D, GL_TEXTURE_BINDING_2D
        W, H = self.size
        old = glGetIntegerv(GL_TEXTURE_BINDING_2D)[0]
        try:
            glBindTexture(GL_TEXTURE_2D, self.levels[0].id)
            glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, W, H)
            for p in self.passes[:blur_need()]:
                p.fbo.ask_update()
                p.fbo.draw()
            i, f = split_level(blur_level())
            if f and i in self.mixes:
                self.mixes[i].draw(f)
        finally:
            glBindTexture(GL_TEXTURE_2D, old)            # Kivy kendi bağladığını sanıyor: geri konur
        self.at = now


SHOTS = {"win": Shot(), "hud": Shot()}


def blur_level():
    return 4.0 * STATE["blur"]


def split_level(lv):
    """(alt düzey, üst düzeyin payı); pay 0 ise karışım gerekmez."""
    i = min(4, int(lv + 0.0005))
    f = lv - i
    return (i, f) if i < 4 and f > 0.01 else (i, 0.0)


def blur_need():
    """Kaç bulanıklık adımı çizilsin."""
    return max(int(math.ceil(blur_level() - 0.001)), 3 if STATE["hud"] else 0)


def shot_tex(which):
    s = SHOTS[which]
    s.ensure()
    if which == "hud":
        return s.levels[max(3, int(round(blur_level())))]
    i, f = split_level(blur_level())
    if not f:
        return s.levels[i]
    if i not in s.mixes:
        s.mixes[i] = _Mix(s.levels[i], s.levels[i + 1])
    return s.mixes[i].tex


class Tap(object):
    """Çizim sırasında ekranı kopyalayan öğe. backdrop: pencerenin arkasını bulanık gösterir. over: başka pencerenin üstündeki
    küçük pencere; alttaki pencere kopyayı tazeliyorsa kendisi almaz (kendi görüntüsünü bükmesin)."""

    def __init__(self, canvas, which="win", backdrop=False, over=False):
        import weakref
        self.which, self.over, self.canvas, self.alpha, self.burst = which, over, canvas, 1.0, 3
        # reset_context KULLANILMAZ: Kivy 2.3.0 onu yaparken silinmeyi bekleyen gölgelendirici varsa (tema/cam değişince hep var)
        # çizimin ortasında TypeError atar, her kare yarım kalır, ekran kararır.
        self.cb = Callback(self._grab)
        canvas.add(self.cb)
        self.rects = []
        if backdrop:
            for i in (0, 1):                             # iki komşu bulanıklık düzeyi üst üste: kaydırıcı basamaksız ilerler
                col, r = Color(1, 1, 1, 0), _RECT(pos=(0, 0), size=(0, 0))
                canvas.add(col)
                canvas.add(r)
                self.rects.append((col, r))
        TAPS.append(weakref.ref(self))
        self.sync()

    def set_alpha(self, a):
        self.alpha = a
        self._cols()

    def _cols(self):
        if not self.rects:
            return
        on, lv = capture_on(self.which) and STATE["blur"] > 0.01, blur_level()
        f = lv - int(lv)
        self.rects[0][0].a = self.alpha if on else 0
        self.rects[1][0].a = self.alpha * f if on and f > 0.01 else 0

    def sync(self):
        """Ayar ya da ekran boyu değişince."""
        self.burst = 3
        if capture_on(self.which):
            s = SHOTS[self.which]
            s.ensure()
            if self.rects:
                i = int(blur_level())
                for (col, r), k in zip(self.rects, (i, min(4, i + 1))):
                    r.texture, r.size = s.levels[k], s.size
        self._cols()

    def _grab(self, instr):
        if not capture_on(self.which):
            return
        try:
            s, now = SHOTS[self.which], Clock.get_boottime()
            if self.which == "win" and not self.burst and now - s.at < WIN_EVERY:
                return
            if self.which == "hud" and not self.burst and now - s.at < HUD_EVERY:
                return
            if self.over and now - s.at < WIN_EVERY * 3:
                return
            if self.burst:
                self.burst -= 1
            s.ensure()
            s.grab(now)
        except Exception:
            import traceback
            try:
                from kivy.app import App
                App.get_running_app().log_crash("cam: " + traceback.format_exc())
            except Exception:
                pass
            Clock.schedule_once(lambda dt: fail(), 0)


TAPS = []


def _live(refs):
    out = [m for m in (r() for r in refs) if m is not None]
    refs[:] = [r for r in refs if r() is not None]
    return out


_PIX = {}


def _pixels(key, make, size):
    if key not in _PIX:
        if len(_PIX) > 40:
            _PIX.clear()
        t = Texture.create(size=size, colorfmt="rgba")
        data = bytes(make())
        t.blit_buffer(data, colorfmt="rgba", bufferfmt="ubyte")
        t.mag_filter = t.min_filter = "linear"
        t.wrap = "clamp_to_edge"
        t.add_reload_observer(lambda q, d=data: q.blit_buffer(d, colorfmt="rgba", bufferfmt="ubyte"))
        _PIX[key] = t
    return _PIX[key]


def tint_tex(which):
    """Camın altındaki koyu ton: arkadaki görüntü ne kadar netse o kadar koyu (yazılar her ayarda okunur)."""
    if which == "hud":
        a = 0.16
    elif STATE["mat"]:
        a = 0.90
    elif not capture_on(which):
        a = 0.66
    else:
        a = 0.46 * (1.0 - min(1.0, STATE["blur"] * 1.6))
    a = int(a * 240)
    c = tuple(int(v * 0.55) for v in STATE["tint"][:3])
    return _pixels(("t", c, a), lambda: bytes(c + (a,)) * 4, (2, 2)) if a else None


def sheen_tex():
    """Kenardan içeri sönen ışık; cam etkisiyle artar."""
    k = int(round(STATE["power"] * 100))
    if k <= 0 or STATE["mat"]:
        return None
    n = 32

    def make():
        out = bytearray()
        for i in range(n):
            t = i / float(n - 1)
            v = math.exp(-((t - 0.10) / 0.10) ** 2) * 0.55 + (1 - t) ** 3 * 0.30
            out += bytes((255, 255, 255, int(255 * min(1.0, v * k / 100.0))))
        return bytes(out) * 2
    return _pixels(("s", k), make, (n, 2))


# ====================================================================== mercek ağı
RINGS = (0.0, 0.10, 0.22, 0.36, 0.52, 0.70, 0.86, 1.0)
CORNER = 7


def lens_mesh(x, y, w, h, r, size, power=1.0):
    """Yuvarlak köşeli camın köşe noktaları ve üçgenleri: (mercek, ton, ışık köşeleri, indeksler). power 0: arkası bükülmez."""
    W, H = size
    bev = min(dp(16 + 22 * power), 0.34 * min(w, h), max(r, dp(8)) * (1.1 + 0.6 * power))      # merceğin kavis genişliği
    disp = bev * 2.6 * power
    pts = []
    for cx, cy, a0 in ((x + w - r, y + h - r, 0.0), (x + r, y + h - r, 90.0), (x + r, y + r, 180.0), (x + w - r, y + r, 270.0)):
        for i in range(CORNER + 1):
            a = math.radians(a0 + 90.0 * i / CORNER)
            pts.append((cx, cy, math.cos(a), math.sin(a)))
    n = len(pts)
    vs, ts, ss, ix = [], [], [], []
    for t in RINGS:
        d = bev * t
        rr = r - d                                    # içteki halkanın köşesi küçülür; 0'ın altında köşe merkezi içeri kayar
        s = disp * (1.0 - t) ** 2
        for cx, cy, nx, ny in pts:
            if rr >= 0:
                px, py = cx + nx * rr, cy + ny * rr
            else:
                px = cx + (rr if nx > 0.001 or (abs(nx) <= 0.001 and cx > x + w / 2) else -rr)
                py = cy + (rr if ny > 0.001 or (abs(ny) <= 0.001 and cy > y + h / 2) else -rr)
            vs += [px, py, (px - nx * s) / W, (py - ny * s) / H]
            ts += [px, py, 0.5, 0.5]
            k = 0.35 + 0.65 * max(0.0, ny * 0.8 - nx * 0.35)         # ışık sol üstten
            ss += [px, py, 1.0 - (1.0 - t) * k, 0.5]
    for k in range(len(RINGS) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            ix += [a + i, a + j, b + i, a + j, b + j, b + i]
    c = len(vs) // 4
    mx, my = x + w / 2.0, y + h / 2.0
    vs += [mx, my, mx / W, my / H]
    ts += [mx, my, 0.5, 0.5]
    ss += [mx, my, 1.0, 0.5]
    b = (len(RINGS) - 1) * n
    for i in range(n):
        ix += [b + i, b + (i + 1) % n, c]
    return vs, ts, ss, ix


class _Glass(object):
    """Bir cam yüzeyin üç ağı: arkadaki görüntü, koyu ton ve (üstte) ışık."""

    def __init__(self):
        self.which = "hud" if _BUILD_HUD[0] else "win"
        self.lens, self.tint = Mesh(mode="triangles"), Mesh(mode="triangles")
        self.sheen = None

    def top(self):
        self.sheen = Mesh(mode="triangles")

    def clear(self):
        for m in (self.lens, self.tint, self.sheen):
            if m is not None and m.indices:
                m.vertices, m.indices = [], []

    def set(self, x, y, w, h, r):
        if not STATE["on"] or w < 8 or h < 8:
            return self.clear()
        cap, tint, sheen = capture_on(self.which), tint_tex(self.which), sheen_tex()
        from kivy.core.window import Window
        vs, ts, ss, ix = lens_mesh(x, y, w, h, r, SHOTS[self.which].size if cap and SHOTS[self.which].levels else Window.size, STATE["power"])
        if cap:
            tex = shot_tex(self.which)
        for m, on, v in ((self.lens, cap, vs), (self.tint, tint is not None, ts), (self.sheen, sheen is not None, ss)):
            if m is None:
                continue
            if on:
                m.texture = tex if m is self.lens else tint if m is self.tint else sheen
                m.vertices, m.indices = v, ix
            elif m.indices:
                m.vertices, m.indices = [], []


class GlassBorder(_BI):
    """BorderImage yerine: cam temada köşe yarıçapı türüne göre, gerekiyorsa arkasında cam yüzey."""

    def __init__(self, **kw):
        import weakref
        self._gm = self._gname = None
        self._gb = (kw.get("border", (10, 10, 10, 10)), kw.get("display_border", ()))
        nm = _name(kw.get("source"))
        if not nm or KIND.get(nm, (0, 0))[1]:            # kv kuralında görsel sonradan verilir
            self._gm = _Glass()
            _MESHES.append(weakref.ref(self))
            if len(_MESHES) > 600:
                _MESHES[:] = [m for m in _MESHES if m() is not None]
        super().__init__(**kw)
        if self._gm is not None:
            self._gm.top()
        self._gname = nm
        self.refit()

    def refit(self):
        nm = self._gname
        if not nm:
            return
        if not STATE["on"]:
            if getattr(self, "_gon", False):
                self._gon = False
                _BI.border.__set__(self, self._gb[0])
                _BI.display_border.__set__(self, self._gb[1])
                if self._gm is not None:
                    self._gm.clear()
            return
        self._gon = True
        x, y = _BI.pos.__get__(self)
        w, h = _BI.size.__get__(self)
        r = radius_of(nm, w, h)
        _BI.border.__set__(self, (IMG_B,) * 4)
        _BI.display_border.__set__(self, (min(r * IMG_B / IMG_R, min(w, h) / 2.0),) * 4)
        if self._gm is None:
            return
        if not KIND.get(nm, (0, 0))[1]:
            return self._gm.clear()
        k = IMG_M * r / IMG_R
        self._gm.set(x + k, y + k, w - 2 * k, h - 2 * k, max(2.0, r - k))

    @property
    def pos(self):
        return _BI.pos.__get__(self)

    @pos.setter
    def pos(self, v):
        _BI.pos.__set__(self, v)
        if self._gname and STATE["on"]:
            self.refit()

    @property
    def size(self):
        return _BI.size.__get__(self)

    @size.setter
    def size(self, v):
        _BI.size.__set__(self, v)
        if self._gname and STATE["on"]:
            self.refit()

    @property
    def source(self):
        return _BI.source.__get__(self)

    @source.setter
    def source(self, v):
        _BI.source.__set__(self, v)
        self._gname = _name(v)
        self.refit()

    @property
    def border(self):
        return _BI.border.__get__(self)

    @border.setter
    def border(self, v):
        self._gb = (v, self._gb[1])
        if not STATE["on"] or not self._gname:
            _BI.border.__set__(self, v)

    @property
    def display_border(self):
        return _BI.display_border.__get__(self)

    @display_border.setter
    def display_border(self, v):
        self._gb = (self._gb[0], v)
        if not STATE["on"] or not self._gname:
            _BI.display_border.__set__(self, v)


_SOFT = []


class SoftRect(KG.RoundedRectangle):
    """Arayüzdeki düz renkli kutular: cam temada yumuşak köşeli, öteki temalarda eskisi gibi köşeli. Doku verilirse düz."""

    def __init__(self, **kw):
        import weakref
        self._tx = False
        super().__init__(radius=[0], **kw)
        self._tx = False                              # Kivy kurarken boş dokuyu da atar
        self.refit()
        _SOFT.append(weakref.ref(self))
        if len(_SOFT) > 600:
            _SOFT[:] = [m for m in _SOFT if m() is not None]

    def refit(self):
        w, h = KG.RoundedRectangle.size.__get__(self)
        r = min(dp(10), w / 2.0, h / 2.0) if STATE["on"] and not self._tx else 0
        if r != getattr(self, "_r43", None):
            self._r43 = r
            self.radius = [r]

    @property
    def size(self):
        return KG.RoundedRectangle.size.__get__(self)

    @size.setter
    def size(self, v):
        KG.RoundedRectangle.size.__set__(self, v)
        self.refit()

    @property
    def texture(self):
        return KG.RoundedRectangle.texture.__get__(self)

    @texture.setter
    def texture(self, v):
        KG.RoundedRectangle.texture.__set__(self, v)
        if (v is not None) != self._tx:
            self._tx = v is not None
            self.refit()

    @property
    def source(self):
        return KG.RoundedRectangle.source.__get__(self)

    @source.setter
    def source(self, v):
        KG.RoundedRectangle.source.__set__(self, v)
        if bool(v) != self._tx:
            self._tx = bool(v)
            self.refit()


def soft_rect(**kw):
    if kw.get("texture") is not None or kw.get("source") is not None:
        return _RECT(**kw)
    kw.pop("texture", None)
    kw.pop("source", None)
    return SoftRect(**kw)


class SoftLine(_LINE):
    """Dikdörtgen çerçeve çizgisi: cam temada köşeleri kutusuyla aynı yumuşaklıkta."""

    def __init__(self, **kw):
        self._box43 = None
        super().__init__(**kw)

    @property
    def rectangle(self):
        return self._box43

    @rectangle.setter
    def rectangle(self, v):
        import weakref
        if self.__dict__.get("_box43") is None:
            _SOFT.append(weakref.ref(self))
        self._box43 = tuple(v)
        self.refit()

    def refit(self):
        v = self._box43
        if not v:
            return
        r = min(dp(10), v[2] / 2.0, v[3] / 2.0) if STATE["on"] and len(v) >= 4 else 0
        if r > 1:
            _LINE.rounded_rectangle.__set__(self, (v[0], v[1], v[2], v[3], r, 8))
        else:
            _LINE.rectangle.__set__(self, v)


WORLD = ("renderer", "v1040_biome_area", "v1039_build_area", "v1040_waves", "v1043_hp", "v1043_blocks", "v1039_blocks",
         "v1040_walls", "sprites", "v1040_gear", "v1039_height")


def install_late():
    """Dünya çizimi eski (hızlı, köşeli) dikdörtgeni kullanır."""
    import sys
    for n in WORLD:
        m = sys.modules.get("ui." + n)
        if m is not None and getattr(m, "Rectangle", None) is soft_rect:
            m.Rectangle = _RECT
        if m is not None and getattr(m, "Line", None) is SoftLine:
            m.Line = _LINE


class Disc(object):
    """Yuvarlak düğmelerin arkasındaki cam. with canvas içinde, görselden önce kurulur; görselden sonra top() çağrılabilir."""

    def __init__(self):
        import weakref
        self.g = _Glass()
        self.box = (0, 0, 0, 0)
        _MESHES.append(weakref.ref(self))

    def top(self):
        self.g.top()

    def set(self, x, y, w, h):
        self.box = (x, y, w, h)
        self.refit()

    def refit(self):
        x, y, w, h = self.box
        k = min(w, h) * 0.03
        self.g.set(x + k, y + k, w - 2 * k, h - 2 * k, max(1.0, min(w, h) / 2.0 - k - 0.5))


# ====================================================================== kurulum
def refresh():
    """Açık olan her pencere ve düğme yeni ayara hemen uyar; hiçbir çizim öğesi silinip yeniden kurulmaz."""
    if not STATE["on"] and not STATE.get("_was"):
        return
    STATE["_was"] = STATE["on"]
    for t in _live(TAPS):
        t.sync()
    for m in _live(_SOFT):
        m.refit()
    for m in _live(_MESHES):
        m.refit()


def set_state(on, power=0.7, blur=0.6, quality="high", mat=False, tint=None):
    """Tema ya da ayar değişince. power: 0..1 cam etkisi; blur: 0..1 bulanıklık (kapalı olan 0 gelir)."""
    c = lambda v: max(0.0, min(1.0, float(v)))
    STATE.update(on=bool(on), power=c(power), blur=c(blur), hud=quality == "high" and not mat, mat=bool(mat))
    if tint:
        STATE["tint"] = tuple(int(v) for v in tint[:3])
    refresh()


def install_early():
    """ui modüllerinden önce: from kivy.graphics import BorderImage artık GlassBorder'ı verir."""
    if KG.BorderImage is GlassBorder:
        return
    KG.BorderImage = GlassBorder
    KG.Rectangle = soft_rect
    KG.Line = SoftLine
    from kivy.factory import Factory
    Factory.unregister("BorderImage")
    Factory.register("BorderImage", cls=GlassBorder)
    from kivy.uix.modalview import ModalView
    _init, _open = ModalView.__init__, ModalView.on_pre_open

    def __init__(self, **kw):
        _init(self, **kw)
        over = getattr(self, "OVER43", False)                          # başka pencerenin üstünde açılan küçük pencere
        self._tap43 = Tap(self.canvas.before, backdrop=not over, over=over)
        if not over:
            self.fbind("_anim_alpha", lambda w, a: w._tap43.set_alpha(a))
            self._tap43.set_alpha(self._anim_alpha)
        if STATE["on"]:
            o = self.overlay_color
            self.overlay_color = (o[0], o[1], o[2], o[3] * 0.45)

    ModalView.__init__ = __init__


def tap_widget(which="win"):
    """Arka plandan sonra, pencereden ya da oyun düğmelerinden önce eklenecek görünmez öğe."""
    from kivy.uix.widget import Widget

    class GlassTap(Widget):
        def __init__(self, **kw):
            super().__init__(size_hint=(None, None), size=(0, 0), **kw)
            self.tap = Tap(self.canvas, which)
    return GlassTap()


class hud_parts(object):
    """with hud_parts(): kurulan cam parçalar oyun içi düğmedir (ayrı kopya, sade cam)."""

    def __enter__(self):
        _BUILD_HUD[0] = True

    def __exit__(self, *a):
        _BUILD_HUD[0] = False
