"""1.0.0.4.3 Liquid Glass (kullanıcı: "Gerçek cam mercek gibi olacak"). Kendi yöntemimiz, özel gölgelendirici gerekmez:

1. GlassTap: çizimin o anındaki ekran küçük dokulara alınır (1/3 hafif bulanık, 1/12 çok bulanık).
2. Mercek: camın yuvarlak köşeli yüzeyi halka halka bir ağdır; kenar halkaları arkadaki görüntüyü içeri doğru bükerek
   gösterir (kenarda tersine döner, ortada düz). Yazı ve simgeler üstte ayrı çizildiği için bükülmez.
3. Işık: kenar parıltısı, iç ışıma, renk tonu ve gölge tema görsellerindedir (tools/make_v1043_glass.py).

Dokular bir karede pencere sayısı + 1 kez yenilenir. Düşük kalitede ya da cam etkisi 0 iken yalnız yarı saydam,
yumuşak köşeli görseller kalır. Kivy'nin BorderImage'ı GlassBorder ile değişir: cam olmayan temalarda birebir eskisi."""

import math
import os

import kivy.graphics as KG
from kivy.graphics import Color, Rectangle, Mesh, Callback, Fbo, ClearColor, ClearBuffers
from kivy.graphics.texture import Texture
from kivy.metrics import dp

_BI = KG.vertex_instructions.BorderImage
# ad -> (köşe yarıçapı dp, mercek mi)
KIND = {"ui_panel": (26, 1), "ui_panel_wood": (28, 1), "ui_menu_frame": (28, 1), "ui_pause_frame": (28, 1),
        "ui_enter_frame": (28, 1), "ui_parchment": (24, 1), "ui_plate": (14, 1), "ui_pause_banner": (18, 0),
        "ui_panel_dark": (18, 0), "ui_mode_card": (16, 0), "ui_mode_card_sel": (16, 0), "ui_world_card": (16, 0),
        "ui_pause_inset": (14, 0), "ui_parch_inset": (12, 0), "ui_enter_desc": (14, 0), "ui_enter_input": (12, 0),
        "ui_input": (14, 0), "ui_btn_wood": (16, 1), "ui_plank_wood": (20, 1), "ui_plank_green": (20, 0), "ui_plank_blue": (20, 0),
        "ui_plank_red": (20, 0), "ui_square": (16, 1), "ui_pbtn_wood": (16, 1), "ui_menu_iconbox": (12, 0)}
IMG_R, IMG_B, IMG_M = 40.0, 45.0, 2.0         # görseldeki köşe yarıçapı, 9 dilim kenarı, gölge payı (px, 96'lık görsel)
STATE = {"on": False, "lens": True, "power": 0.7}
_TEX = {"cap": None, "light": None, "heavy": None, "size": (0, 0)}
_MESHES = []


def is_glass():
    return STATE["on"]


def fail():
    """Cam çizimi bu telefonda hata verdi: oturum boyunca mercek ve bulanıklık kapanır, sade yarı saydam görünüm kalır."""
    STATE["failed"] = True
    set_state(STATE["on"], STATE["power"])
    from kivy.clock import Clock
    Clock.schedule_once(lambda dt: sync_taps(), 0)


def lens_on():
    return not STATE.get("failed") and STATE["on"] and STATE["lens"] and STATE["power"] > 0.01


def _name(src):
    return os.path.basename(src)[:-4] if isinstance(src, str) and src.endswith(".png") else ""


def radius_of(name, w, h):
    r = KIND.get(name, (18, 0))[0]
    return min(dp(r), min(w, h) / 2.0)


# ====================================================================== arka plan dokuları
def _ensure():
    from kivy.core.window import Window
    W, H = (int(v) for v in Window.system_size)
    if _TEX["size"] == (W, H) and _TEX["cap"] is not None:
        return False
    cap = Texture.create(size=(W, H), colorfmt="rgb")
    cap.min_filter = cap.mag_filter = "linear"
    cap.wrap = "clamp_to_edge"
    _TEX.update(cap=cap, size=(W, H))
    return True


class _Pass(object):
    """Küçük çözünürlükte bir bulanıklık adımı: kaynak birkaç kaydırmayla üst üste ortalanır."""

    def __init__(self, src, size, off):
        self.fbo = Fbo(size=size, with_stencilbuffer=False)
        self.fbo.texture.min_filter = self.fbo.texture.mag_filter = "linear"
        self.fbo.texture.wrap = "clamp_to_edge"
        w, h = size
        with self.fbo:
            ClearColor(0, 0, 0, 1)
            ClearBuffers()
            for i, (dx, dy) in enumerate(((0, 0), (off, off), (-off, off), (off, -off), (-off, -off))):
                Color(1, 1, 1, 1.0 / (i + 1))
                Rectangle(texture=src, pos=(dx, dy), size=(w, h))


def _build():
    W, H = _TEX["size"]
    a = _Pass(_TEX["cap"], (max(2, W // 3), max(2, H // 3)), 0.8)
    b = _Pass(a.fbo.texture, (max(2, W // 6), max(2, H // 6)), 1.0)
    c = _Pass(b.fbo.texture, (max(2, W // 12), max(2, H // 12)), 1.2)
    d = _Pass(c.fbo.texture, (max(2, W // 12), max(2, H // 12)), 1.4)
    _TEX["passes"] = (a, b, c, d)
    _TEX["light"], _TEX["mid"], _TEX["heavy"] = a.fbo.texture, c.fbo.texture, d.fbo.texture
    for m in list(_MESHES):
        q = m()
        if q is not None:
            q.refit()


def light_tex(name=""):
    """HUD parçaları hafif, pencereler ve içlerindeki düğmeler daha bulanık görüntüyü büker."""
    if _TEX["light"] is None:
        _ensure()
        _build()
    return _TEX["light" if name in ("", "ui_plate") else "mid"]


class Tap(object):
    """Çizim sırasında ekranı dokulara alan grup. canvas: eklenecek tuval."""

    def __init__(self, canvas, blur_rect=False):
        light_tex()
        # 1.0.0.4.4 (kullanıcının telefonunda siyah ekran): reset_context KULLANILMAZ. Kivy 2.3.0 onu yaparken silinmeyi bekleyen
        # gölgelendirici varsa (tema/cam değişince hep var) çizimin ortasında TypeError atar, her kare yarım kalır, ekran kararır.
        # Dokunduğumuz tek GL durumu bağlı dokudur; _grab onu kendisi geri koyar.
        self.cb = Callback(self._grab)
        canvas.add(self.cb)
        self.passes = _TEX["passes"]
        for p in self.passes:
            canvas.add(p.fbo)
        self.rect = None
        if blur_rect:
            self.col = Color(1, 1, 1, 1)
            self.rect = Rectangle(texture=_TEX["heavy"], pos=(0, 0), size=_TEX["size"])
            canvas.add(self.col)
            canvas.add(self.rect)
        self.canvas = canvas

    def _grab(self, instr):
        if not lens_on():
            return
        from kivy.graphics.opengl import glBindTexture, glCopyTexSubImage2D, glGetIntegerv, GL_TEXTURE_2D, GL_TEXTURE_BINDING_2D
        cap = _TEX["cap"]
        W, H = _TEX["size"]
        old = glGetIntegerv(GL_TEXTURE_BINDING_2D)[0]
        glBindTexture(GL_TEXTURE_2D, cap.id)
        glCopyTexSubImage2D(GL_TEXTURE_2D, 0, 0, 0, 0, 0, W, H)
        glBindTexture(GL_TEXTURE_2D, old)
        for p in _TEX["passes"]:
            p.fbo.ask_update()


# ====================================================================== mercek ağı
RINGS = (0.0, 0.10, 0.22, 0.36, 0.52, 0.70, 0.86, 1.0)
CORNER = 7


def lens_mesh(x, y, w, h, r, power=1.0):
    """Yuvarlak köşeli camın köşe noktaları ve üçgenleri: (vertices [x, y, u, v], indices). u, v ekran oranıdır."""
    W, H = _TEX["size"]
    bev = min(dp(30), 0.30 * min(w, h), max(r, dp(8)) * 1.35)      # merceğin kavis genişliği
    disp = bev * 1.75 * power
    pts = []
    for cx, cy, a0 in ((x + w - r, y + h - r, 0.0), (x + r, y + h - r, 90.0), (x + r, y + r, 180.0), (x + w - r, y + r, 270.0)):
        for i in range(CORNER + 1):
            a = math.radians(a0 + 90.0 * i / CORNER)
            pts.append((cx, cy, math.cos(a), math.sin(a)))
    n = len(pts)
    vs, ix = [], []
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
    for k in range(len(RINGS) - 1):
        a, b = k * n, (k + 1) * n
        for i in range(n):
            j = (i + 1) % n
            ix += [a + i, a + j, b + i, a + j, b + j, b + i]
    c = len(vs) // 4
    vs += [x + w / 2.0, y + h / 2.0, (x + w / 2.0) / W, (y + h / 2.0) / H]
    b = (len(RINGS) - 1) * n
    for i in range(n):
        ix += [b + i, b + (i + 1) % n, c]
    return vs, ix


class GlassBorder(_BI):
    """BorderImage yerine: cam temada köşe yarıçapı türüne göre, gerekiyorsa arkasında mercek ağı."""

    def __init__(self, **kw):
        import weakref
        self._gm = self._gname = None
        self._gb = (kw.get("border", (10, 10, 10, 10)), kw.get("display_border", ()))
        nm = _name(kw.get("source"))
        if not nm or KIND.get(nm, (0, 0))[1]:            # kv kuralında görsel sonradan verilir
            self._gm = Mesh(mode="triangles")
            _MESHES.append(weakref.ref(self))
            if len(_MESHES) > 400:
                _MESHES[:] = [m for m in _MESHES if m() is not None]
        super().__init__(**kw)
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
            if self._gm is not None and self._gm.indices:
                self._gm.vertices, self._gm.indices = [], []
            return
        self._gon = True
        x, y = _BI.pos.__get__(self)
        w, h = _BI.size.__get__(self)
        r = radius_of(nm, w, h)
        _BI.border.__set__(self, (IMG_B,) * 4)
        _BI.display_border.__set__(self, (min(r * IMG_B / IMG_R, min(w, h) / 2.0),) * 4)
        m = self._gm
        if m is None:
            return
        if not lens_on() or w < 8 or h < 8 or not KIND.get(nm, (0, 0))[1]:
            if m.indices:
                m.vertices, m.indices = [], []
            return
        k = IMG_M * r / IMG_R
        m.texture = light_tex(nm)
        m.vertices, m.indices = lens_mesh(x + k, y + k, w - 2 * k, h - 2 * k, max(2.0, r - k), 0.35 + 0.95 * STATE["power"])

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


_RECT, _LINE = KG.Rectangle, KG.Line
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
    """Yuvarlak düğmelerin arkasındaki mercek. with canvas içinde, görselden önce kurulur."""

    def __init__(self):
        self.m = Mesh(mode="triangles")
        self.box = (0, 0, 0, 0)
        import weakref
        _MESHES.append(weakref.ref(self))

    def set(self, x, y, w, h):
        self.box = (x, y, w, h)
        self.refit()

    def refit(self):
        x, y, w, h = self.box
        if not lens_on() or w < 8 or h < 8:
            if self.m.indices:
                self.m.vertices, self.m.indices = [], []
            return
        k = min(w, h) * 0.03
        self.m.texture = light_tex()
        self.m.vertices, self.m.indices = lens_mesh(x + k, y + k, w - 2 * k, h - 2 * k, min(w, h) / 2.0 - k - 0.5,
                                                    0.35 + 0.95 * STATE["power"])


# ====================================================================== kurulum
def set_state(on, power=0.7, quality="high"):
    """Tema ya da ayar değişince. power: 0..1 cam etkisi."""
    STATE.update(on=bool(on), power=max(0.0, min(1.0, power)), lens=quality != "low")
    for m in list(_SOFT):
        q = m()
        if q is not None:
            q.refit()
    for m in list(_MESHES):
        q = m()
        if q is not None:
            q.refit()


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
        if STATE["on"]:
            o = self.overlay_color
            self.overlay_color = (o[0], o[1], o[2], o[3] * 0.45)
            if lens_on():
                over = getattr(self, "OVER43", False)              # başka pencerenin üstünde açılan küçük pencere
                self._tap43 = Tap(self.canvas.before, blur_rect=not over)
                if not over:
                    self.fbind("_anim_alpha", lambda w, a: setattr(w._tap43.col, "a", a))
                    self._tap43.col.a = self._anim_alpha

    ModalView.__init__ = __init__


def tap_widget():
    """Arka plandan sonra, HUD'dan önce eklenecek görünmez öğe."""
    from kivy.uix.widget import Widget

    class GlassTap(Widget):
        def __init__(self, **kw):
            super().__init__(size_hint=(None, None), size=(0, 0), **kw)
            self.tap = None
            self.sync()

        def sync(self):
            if lens_on() and (self.tap is None or self.tap.passes is not _TEX.get("passes")):
                self.canvas.clear()
                self.tap = Tap(self.canvas)
            elif not lens_on() and self.tap is not None:
                self.canvas.clear()
                self.tap = None
    w = GlassTap()
    TAPS.append(w)
    return w


TAPS = []


def sync_taps():
    for w in TAPS:
        w.sync()
