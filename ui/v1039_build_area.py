"""1.0.0.3.9 inşa modunda parmakla 4x4 alan seçme: dokunuş ve çizim (kullanıcı seçimi "Parmakla alan seç",
onaylı örnek v1.0.0.3.9/insa-4x4/insa-4x4-ornek.png orta sütun).

* İnşa modunda dünyadaki bir karoya dokunup sürükleyince başlangıçtan parmağa en çok 4x4 karo seçilir; seçili
  karolar yarı saydam dolgu ve çerçeveyle gösterilir: yerleştirilebilen yeşil, olmayan (menzil dışı, engelli, yanlış
  yükseklik/eğim, dolu, malzeme yok) kırmızı. Kaldırma modunda kaldırılacak yapılar kırmızı, boş karolar soluk
  (tek karodaki kaldırma vurgusuyla aynı dil). Başlangıçtan parmağa ince beyaz çizgi ve parmakta nokta; alanın
  üstünde "4x4 alan (16 karo)" yazısı.
* Parmak kalkınca game/v1039/build_area.area_apply tek dokunuşun yoluyla yerleştirir ya da kaldırır.
* Kısa dokunuş (başlangıç karosundan çıkmayan) bugünkü gibi yalnız hedef karoyu seçer. HUD düğmesinde ya da
  yön çubuğunda başlayan dokunuş alan seçimi başlatmaz (o dokunuşu zaten düğmeler alır; ayrıca _over_hud ve inşa
  çubuğu denetlenir).
WorldView'a install() ile bağlanır; renderer.py'ye dokunulmaz."""

from kivy.graphics import Color, Rectangle, Line, InstructionGroup, PopMatrix

from game.config import TILE

_DONE = []

OK_RGBA = (0.42, 1.0, 0.42)
BAD_RGBA = (1.0, 0.3, 0.3)


def _tile_of(view, pos):
    wx, wy = view.screen_to_world(*pos)
    return int(wx // TILE), int(wy // TILE), wx, wy


def _starts_area(view, t):
    g = view.game
    if g is None or g.build is None or getattr(g, "dead", False) or not view.collide_point(*t.pos):
        return False
    if getattr(t, "button", "left") in ("scrollup", "scrolldown", "scrollleft", "scrollright", "middle"):
        return False
    scr = getattr(view, "screen_ref", None)
    if scr is not None:
        if getattr(scr, "panel", None) is not None or getattr(scr, "edit", None) is not None:
            return False
        try:
            if scr._over_hud(t.pos):
                return False
        except Exception:
            pass
        bb = getattr(scr, "build_bar", None)
        if bb is not None and bb.parent is not None and bb.collide_point(*t.pos):
            return False
    return True


def _groups(view):
    grp = view.__dict__.get("_ba_world")
    if grp is None:
        grp = InstructionGroup()
        cv = view.canvas
        idx = None
        for i, ins in enumerate(cv.children):           # dünya koordinatlarında: PopMatrix'ten hemen önce
            if isinstance(ins, PopMatrix):
                idx = i
        if idx is None:
            cv.add(grp)
        else:
            cv.insert(idx, grp)
        scr = InstructionGroup()                         # ekran koordinatlarında yazı (karanlık katmanın üstünde)
        cv.add(scr)
        view._ba_world, view._ba_screen = grp, scr
    return view._ba_world, view._ba_screen


def draw_area(view):
    """Her karede: sürükleme sürüyorsa ızgarayı çizer, yoksa temizler."""
    from game.v1039.build_area import area_preview, area_rect, area_label
    wg, sg = _groups(view)
    wg.clear()
    sg.clear()
    st = view.__dict__.get("_ba")
    g = view.game
    if not st or not st.get("moved") or g is None or g.build is None:
        return
    start, cur = st["start"], st["cur"]
    cells = area_preview(g, start, cur)
    remove = bool(g.build.get("remove"))
    T = float(TILE)
    o = 1.5                                          # çerçeve kalınlığı (dünya pikseli)
    for (tx, ty, ok, _why) in cells:
        x, y = tx * T, ty * T
        if remove:
            fill = (1, 0.25, 0.25, 0.42) if ok else (1, 1, 1, 0.14)
            edge = (1, 0.2, 0.2, 0.95) if ok else (1, 1, 1, 0.45)
        else:
            c = OK_RGBA if ok else BAD_RGBA
            fill, edge = (c[0], c[1], c[2], 0.28), (c[0], c[1], c[2], 0.95)
        wg.add(Color(*fill))
        wg.add(Rectangle(pos=(x, y), size=(T, T)))
        wg.add(Color(*edge))
        for (ax, ay, aw, ah) in ((x, y, T, o), (x, y + T - o, T, o), (x, y, o, T), (x + T - o, y, o, T)):
            wg.add(Rectangle(pos=(ax, ay), size=(aw, ah)))
    # başlangıçtan parmağa ince çizgi ve parmakta nokta (onaylı örnekteki gibi)
    sx, sy = (start[0] + 0.5) * T, (start[1] + 0.5) * T
    fx, fy = st.get("wpos", (sx, sy))
    wg.add(Color(1, 1, 1, 0.85))
    wg.add(Line(points=[sx, sy, fx, fy], width=1.0))
    wg.add(Rectangle(pos=(fx - 4, fy - 4), size=(8, 8)))
    # yazı: alanın üstünde, ekran koordinatlarında
    x0, y0, x1, y1 = area_rect(start, cur)
    z = view.zoom
    lx = ((x0 + x1 + 1) / 2.0 * T - view.cam_x) * z
    ly = ((y1 + 1) * T - view.cam_y) * z + 6
    tex = view._text_tex(area_label(g, start, cur, cells), 16)
    w_, h_ = tex.width / 2.0, tex.height / 2.0
    lx = max(4, min(view.width - w_ - 4, lx - w_ / 2.0))
    ly = max(4, min(view.height - h_ - 4, ly))
    sg.add(Color(0, 0, 0, 0.45))
    sg.add(Rectangle(pos=(lx - 6, ly - 2), size=(w_ + 12, h_ + 4)))
    sg.add(Color(1, 1, 1, 1))
    sg.add(Rectangle(texture=tex, pos=(lx, ly), size=(w_, h_)))


def install():
    if _DONE:
        return
    _DONE.append(True)
    from . import renderer as R
    WV = R.WorldView
    _down, _move, _up, _render = WV.on_touch_down, WV.on_touch_move, WV.on_touch_up, WV.render

    def on_touch_down(self, t):
        if _starts_area(self, t):                # yeni parmak eski (kaybolmuş) seçimin yerini alır
            from game.v1039.build_area import in_range
            tx, ty, wx, wy = _tile_of(self, t.pos)
            g = self.game
            near = in_range(g, tx, ty)
            self._ba = {"uid": t.uid, "start": (tx, ty), "cur": (tx, ty), "moved": False, "near": near,
                        "wpos": (wx, wy)}
            t.grab(self)
            if near:
                return _down(self, t)            # bugünkü gibi: hedef karo hemen seçilir
            return True                          # menzil dışı: sürüklenmezse kalkışta bugünkü uyarı
        return _down(self, t)

    def on_touch_move(self, t):
        st = self.__dict__.get("_ba")
        if st is not None and t.uid == st["uid"]:
            if t.grab_current is self:
                tx, ty, wx, wy = _tile_of(self, t.pos)
                st["wpos"] = (wx, wy)
                if (tx, ty) != st["cur"]:
                    st["cur"] = (tx, ty)
                    if (tx, ty) != st["start"]:
                        st["moved"] = True
            return True
        return _move(self, t)

    def on_touch_up(self, t):
        st = self.__dict__.get("_ba")
        if st is not None and t.uid == st["uid"]:
            if t.grab_current is not self:
                return True
            t.ungrab(self)
            self._ba = None
            g = self.game
            if g is None or g.build is None:
                return True
            from game.v1039.build_area import area_apply
            if st["moved"] and st["cur"] != st["start"]:
                area_apply(g, st["start"], st["cur"])
                bb = getattr(getattr(self, "screen_ref", None), "build_bar", None)
                if bb is not None:
                    bb._sig = None                 # malzeme sayıları yenilensin
            elif not st["near"]:
                g.build_set_cursor(*st["start"])   # kısa dokunuş, menzil dışı: bugünkü "Çok uzak" uyarısı
            return True
        return _up(self, t)

    def render(self):
        _render(self)
        try:
            g = self.game
            if self.__dict__.get("_ba") is not None and (g is None or g.build is None):
                self._ba = None                   # inşa modu kapandı: seçim bırakılır
            draw_area(self)
        except Exception:                          # yalnız çizim: hata oyunu durdurmasın
            import traceback
            traceback.print_exc()

    WV.on_touch_down = on_touch_down
    WV.on_touch_move = on_touch_move
    WV.on_touch_up = on_touch_up
    WV.render = render
