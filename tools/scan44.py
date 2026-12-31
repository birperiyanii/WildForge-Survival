"""1.0.0.4.4 görsel tarama: bütün pencereleri ve sekmelerini açar, resmini alır ve yerleşimi ölçer.
Kullanım: SCAN=oyun|menu WF_THEMES=liquid WF_SHOT_OUT=/tmp/tara python tools/scan44.py
Ölçülen: yazısı kutusuna sığmayan etiketler, üst üste binen düğmeler, pencerenin ya da ekranın dışına taşan parçalar,
simgesi düğmesinden taşan ya da yazısının altında kalan düğmeler."""
import os
import sys
os.environ.setdefault("WF_ONLY", "tara")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shots_v1044 as S4
from shots_v1044 import fill
from kivy.core.window import Window
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.modalview import ModalView

OUT = os.environ.get("WF_SHOT_OUT", "/tmp/tara")
LOG = []
FAST = bool(os.environ.get("SCAN_FAST"))              # yalnız ölçüm: resim yok, bulanıklık yok


def rect(w):
    x, y = w.to_window(*w.pos)
    return x, y, x + w.width, y + w.height


def walk(w, clip, out, btn=None):
    if getattr(w, "opacity", 1) <= 0.01 or w.width < 2 or w.height < 2:
        return
    r = rect(w)
    if isinstance(w, ScrollView):
        clip = (max(clip[0], r[0]), max(clip[1], r[1]), min(clip[2], r[2]), min(clip[3], r[3]))
    out.append((w, r, clip, btn))
    b = w if isinstance(w, ButtonBehavior) else btn
    for c in w.children:
        walk(c, clip, out, b)


def need(w):
    """Etiketin kesilmeden isteyeceği boy (text_size kesiyorsa gizlenen kısım da sayılır)."""
    ts = w.text_size
    if ts[0] is None and ts[1] is None:
        return w.texture_size
    q = Label(text=w.text, font_size=w.font_size, font_name=w.font_name, bold=w.bold, markup=w.markup, text_size=(ts[0], None),
              padding=w.padding, line_height=w.line_height, max_lines=w.max_lines, shorten=w.shorten)
    q.texture_update()
    return q.texture_size


def name(w):
    t = getattr(w, "text", "") or getattr(w, "icon", "")
    return "%s '%s'" % (type(w).__name__, str(t).replace("\n", "/")[:44])


def check(where, root):
    W, H = Window.width, Window.height
    out = []
    R = rect(root)
    walk(root, (0, 0, W, H), out)
    bad = set()
    btns = []
    for w, r, clip, btn in out:
        vis = r[2] > clip[0] + 1 and r[0] < clip[2] - 1 and r[3] > clip[1] + 1 and r[1] < clip[3] - 1
        if not vis:
            continue
        scrolled = clip != (0, 0, W, H)
        if isinstance(w, Label) and w.text.strip():
            tw, th = need(w)
            if tw > w.width + 3 and w.halign or th > w.height + 4:
                if tw > w.width + 3 or th > w.height + 4:
                    # komşusuna ya da pencerenin dışına taşıyor mu
                    bad.add("YAZI SIĞMIYOR %s yazı %dx%d kutu %dx%d" % (name(w), tw, th, w.width, w.height))
            if w.font_size < 9.5:
                bad.add("YAZI KÜÇÜK %s %.1f" % (name(w), w.font_size))
        if not scrolled and w is not root and isinstance(w, (Label, ButtonBehavior)):
            if r[0] < R[0] - 3 or r[2] > R[2] + 3 or r[1] < R[1] - 3 or r[3] > R[3] + 3:
                bad.add("PENCEREDEN TAŞIYOR %s %s pencere %s" % (name(w), tuple(int(v) for v in r), tuple(int(v) for v in R)))
            if r[0] < -2 or r[2] > W + 2 or r[1] < -2 or r[3] > H + 2:
                bad.add("EKRANDAN TAŞIYOR %s %s" % (name(w), tuple(int(v) for v in r)))
        if isinstance(w, ButtonBehavior) and btn is None:
            btns.append((w, r, clip))
            ic = getattr(w, "_ic", None)
            lb = getattr(w, "lbl", None)
            if ic is not None and hasattr(ic, "size") and ic.size[0] > 1 and lb is not None and getattr(ic, "source", None):
                x, y = w.to_window(*ic.pos)
                if x < r[0] - 1 or y < r[1] - 1 or x + ic.size[0] > r[2] + 1 or y + ic.size[1] > r[3] + 1:
                    bad.add("SİMGE DÜĞMEDEN TAŞIYOR %s" % name(w))
                if getattr(w, "text", "") and lb.opacity and getattr(w, "kind", "") in ("wood", "green", "red", "sel", "gold"):
                    cy = y + ic.size[1] / 2.0
                    if abs(cy - (r[1] + r[3]) / 2.0) > 2.5:
                        bad.add("SİMGE ORTADA DEĞİL %s %.1f" % (name(w), cy - (r[1] + r[3]) / 2.0))
            if min(r[2] - r[0], r[3] - r[1]) < 26:
                bad.add("DÜĞME KÜÇÜK %s %dx%d" % (name(w), r[2] - r[0], r[3] - r[1]))
    for i, (a, ra, ca) in enumerate(btns):
        for b, rb, cb in btns[i + 1:]:
            if ca != cb:
                continue
            dx = min(ra[2], rb[2]) - max(ra[0], rb[0])
            dy = min(ra[3], rb[3]) - max(ra[1], rb[1])
            if dx > 3 and dy > 3:
                bad.add("ÜST ÜSTE %s / %s  %dx%d" % (name(a), name(b), dx, dy))
    for q in sorted(bad):
        LOG.append("%s: %s" % (where, q))
        print("TARA %s: %s" % (where, q), flush=True)
    if os.environ.get("SCAN_YER"):
        import yer44
        got = set()
        yer44.check(where, root, lambda t: got.add(t))
        for t in sorted(got):
            print("YER %s z%s: %s" % (where, zz[0], t), flush=True)


zz = ["1"]


def top_modal():
    return next((w for w in Window.children if isinstance(w, ModalView)), None)


@S4.scene("tara")
def _tara(s):
    th = os.environ.get("WF_THEMES", "liquid")
    md = os.environ.get("WF_MODE", "klasik")
    what = os.environ.get("SCAN", "oyun")
    gs = s.game_screen
    st = {}

    def bas():
        s.set_setting("ui_mode37", md)
        s.set_setting("ui_theme37", th)
        s.set_setting("ui_glass", os.environ.get("SCAN_GLASS", "off"))
        s.set_setting("ui_scale", 0.9)
        s.settings["inner_scale"] = float(os.environ.get("SCAN_Z", "1").split(",")[0])
        for k, v in (("glass_on", True), ("blur_on", not FAST), ("glass_power", .7), ("glass_blur", .6), ("inv_names", True)):
            s.set_setting(k, v)

    def yeni_dunya():
        bas()
        g = s.world("creative" if what == "yaratici" else "infinite", seed=12345)
        fill(g)
        st["g"] = g
    yield (None, yeni_dunya, 2.5)
    from scan44_list import windows
    sec = [x for x in os.environ.get("SCAN_ONLY", "").split(",") if x]           # yalnız adı verilen pencereler, sekmesiz
    zs = os.environ.get("SCAN_Z", "1").split(",")
    for z in zs:
        yield (None, lambda z=z: (s.settings.__setitem__("inner_scale", float(z)), zz.__setitem__(0, z)), .05)
        for nm, mk, tabs in windows(s, st, what):
            if sec:
                if nm not in sec:
                    continue
                tabs = 0
            def ac(mk=mk, nm=nm):
                st["w"] = None
                try:
                    w = mk()
                    st["w"] = w or top_modal()
                    if st["w"] is not None and st["w"].parent is None and isinstance(st["w"], ModalView):
                        gs.open_panel(st["w"]) if gs.panel is None and s.sm.current == "game" else st["w"].open()
                except Exception as e:
                    import traceback
                    print("TARA AÇILMADI %s %r" % (nm, e), flush=True)
                    traceback.print_exc()
            yield (None, ac, .75)
            w0 = {}

            def ilk(nm=nm):
                w = st["w"]
                w0["tabs"] = []
                if w is not None:
                    check(nm, w)
            yield (nm if not FAST else None, lambda: None, .1)
            yield (None, ilk, .02)
            for i in range(tabs):
                def sek(i=i):
                    w = st["w"]
                    tb = list((getattr(w, "tab_btns", None) or {}).keys())
                    if i < len(tb):
                        try:
                            w.show(tb[i])
                        except Exception as e:
                            import traceback
                            print("TARA SEKME HATASI %s %s %r" % (nm, tb[i], e), flush=True)
                            traceback.print_exc()
                yield (None, sek, .3)
                yield ("%s_%02d" % (nm, i) if not FAST else None, lambda: None, .05)
                yield (None, lambda i=i, nm=nm: st["w"] is not None and check("%s_%02d" % (nm, i), st["w"]), .02)
            yield (None, lambda: (s.close_all(), setattr(gs.game, "open_chest", None), setattr(gs.game, "open_campfire", None)), .3)
    yield (None, lambda: open(os.path.join(OUT, "_rapor.txt"), "w").write("\n".join(LOG)), .1)


if __name__ == "__main__":
    S4.T.Shots().run()
