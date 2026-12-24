"""1.0.0.4 Yaratıcı mod: Biyom Değiştir aracında parmakla alan seçme (dokunuş ve çizim). Seçili alan, 4x4 inşa
seçimiyle aynı dilde (yarı saydam dolgu, çerçeve, parmağa giden çizgi, üstte yazı) gösterilir."""

from kivy.graphics import Color, InstructionGroup, Line, PopMatrix, Rectangle

from game.config import TILE

_DONE = []


def _on(view):
    g = view.game
    return (g is not None and g.build is None and g.rules.get("creative") and
            (g.__dict__.get("_creative") or {}).get("tool") == "biome")


def _starts(view, t):
    if not _on(view) or not view.collide_point(*t.pos) or getattr(view, "screen_ref", None) is None:
        return False
    if getattr(t, "button", "left") in ("scrollup", "scrolldown", "scrollleft", "scrollright", "middle"):
        return False
    scr = view.screen_ref
    if getattr(scr, "panel", None) is not None or getattr(scr, "edit", None) is not None:
        return False
    try:
        if scr._over_hud(t.pos):
            return False
    except Exception:
        pass
    bar = getattr(scr, "creative_bar", None)
    return not (bar is not None and bar.parent is not None and bar.collide_point(*t.pos))


def _groups(view):
    if view.__dict__.get("_bio_w") is None:
        wg, sg = InstructionGroup(), InstructionGroup()
        cv = view.canvas
        idx = max([i for i, ins in enumerate(cv.children) if isinstance(ins, PopMatrix)] or [-1])
        if idx < 0:
            cv.add(wg)
        else:
            cv.insert(idx, wg)
        cv.add(sg)
        view._bio_w, view._bio_s = wg, sg
    return view._bio_w, view._bio_s


def draw(view):
    from game.v1040 import biome_area as A
    st = view.__dict__.get("_bio")
    if st is None and view.__dict__.get("_bio_w") is None:
        return
    wg, sg = _groups(view)
    wg.clear()
    sg.clear()
    if st is None or not st["moved"]:
        return
    g = view.game
    x0, y0, x1, y1 = A.rect(st["start"], st["cur"])
    T = float(TILE)
    X, Y, W, H = x0 * T, y0 * T, (x1 - x0 + 1) * T, (y1 - y0 + 1) * T
    wg.add(Color(0.42, 1.0, 0.42, 0.28))
    wg.add(Rectangle(pos=(X, Y), size=(W, H)))
    wg.add(Color(0.42, 1.0, 0.42, 0.55))
    for i in range(1, x1 - x0 + 1):
        wg.add(Rectangle(pos=(X + i * T - 0.5, Y), size=(1, H)))
    for i in range(1, y1 - y0 + 1):
        wg.add(Rectangle(pos=(X, Y + i * T - 0.5), size=(W, 1)))
    wg.add(Color(0.42, 1.0, 0.42, 0.95))
    for r in ((X, Y, W, 2), (X, Y + H - 2, W, 2), (X, Y, 2, H), (X + W - 2, Y, 2, H)):
        wg.add(Rectangle(pos=r[:2], size=r[2:]))
    sx, sy = (st["start"][0] + 0.5) * T, (st["start"][1] + 0.5) * T
    fx, fy = st["wpos"]
    wg.add(Color(1, 1, 1, 0.85))
    wg.add(Line(points=[sx, sy, fx, fy], width=1.0))
    wg.add(Rectangle(pos=(fx - 4, fy - 4), size=(8, 8)))
    z = view.zoom
    tex = view._text_tex(A.label(g, st["start"], st["cur"]), 16)
    w_, h_ = tex.width / 2.0, tex.height / 2.0
    lx = max(4, min(view.width - w_ - 4, (X + W / 2 - view.cam_x) * z - w_ / 2.0))
    ly = max(4, min(view.height - h_ - 4, (Y + H - view.cam_y) * z + 6))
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

    def tile(self, pos):
        wx, wy = self.screen_to_world(*pos)
        return (int(wx // TILE), int(wy // TILE)), (wx, wy)

    def on_touch_down(self, t):
        if _starts(self, t):
            at, wp = tile(self, t.pos)
            self._bio = {"uid": t.uid, "start": at, "cur": at, "moved": False, "wpos": wp}
            t.grab(self)
            return True
        return _down(self, t)

    def on_touch_move(self, t):
        st = self.__dict__.get("_bio")
        if st is not None and t.uid == st["uid"]:
            if t.grab_current is self:
                st["cur"], st["wpos"] = tile(self, t.pos)
                if st["cur"] != st["start"]:
                    st["moved"] = True
            return True
        return _move(self, t)

    def on_touch_up(self, t):
        st = self.__dict__.get("_bio")
        if st is not None and t.uid == st["uid"]:
            if t.grab_current is not self:
                return True
            t.ungrab(self)
            self._bio = None
            if _on(self):
                if st["moved"] and st["cur"] != st["start"]:
                    from game.v1040 import biome_area as A
                    A.apply(self.game, st["start"], st["cur"])
                    self.screen_ref._creative_bar_sync()
                else:
                    self.screen_ref.creative_tap(*st["start"])      # kısa dokunuş: bugünkü fırça
            return True
        return _up(self, t)

    def render(self):
        _render(self)
        if self.__dict__.get("_bio") is not None and not _on(self):
            self._bio = None
        draw(self)

    WV.on_touch_down, WV.on_touch_move, WV.on_touch_up, WV.render = on_touch_down, on_touch_move, on_touch_up, render
