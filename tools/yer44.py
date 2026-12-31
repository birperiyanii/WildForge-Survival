"""Yerleşim ölçümü (kullanıcı 2026-12-31 05:31: "Bazı arayüzlerde yerleştirme hatası var sanki slot ve buton yerleşimleri gibi").
Görünen düğme ve kareler ölçülür: sıradaki/sütundaki aralıklar eşit mi, kareler pencerede ortalı mı, kenara ya da yuvarlak köşeye
binen var mı, dokunma alanı çizimle aynı yerde mi. scan44 her pencerede çağırır (SCAN_YER=1)."""
import math

from kivy.core.window import Window
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.scrollview import ScrollView


def rect(w):
    x, y = w.to_window(*w.pos)
    return x, y, x + w.width, y + w.height


def is_slot(w):
    from ui.hud import SlotView
    from ui.v1043_inv import NameSlot
    return isinstance(w, (SlotView, NameSlot))


def walk(w, clip, out):
    if getattr(w, "opacity", 1) <= 0.01 or w.width < 2 or w.height < 2:
        return
    r = rect(w)
    if isinstance(w, ScrollView):
        clip = (max(clip[0], r[0]), max(clip[1], r[1]), min(clip[2], r[2]), min(clip[3], r[3]))
    if isinstance(w, ButtonBehavior) or is_slot(w):
        if r[2] > clip[0] + 1 and r[0] < clip[2] - 1 and r[3] > clip[1] + 1 and r[1] < clip[3] - 1:
            out.append((w, r, clip))
        return
    for c in w.children:
        walk(c, clip, out)


def name(w):
    t = getattr(w, "text", "") or getattr(w, "icon", "") or getattr(getattr(w, "name_lbl", None), "text", "")
    return "%s'%s'" % (type(w).__name__, str(t).replace("\n", "/")[:22])


def groups(vals, tol=2.0):
    out = []
    for v in sorted(vals, key=lambda q: q[0]):
        if out and abs(out[-1][-1][0] - v[0]) <= tol:
            out[-1].append(v)
        else:
            out.append([v])
    return out


def leaves(w, clip, out):
    """Gözle görülen her parça (yazı, simge, düğme, kutu)."""
    from kivy.uix.label import Label
    from kivy.uix.image import Image
    if getattr(w, "opacity", 1) <= 0.01 or w.width < 2 or w.height < 2:
        return
    r = rect(w)
    if isinstance(w, ScrollView):
        clip = (max(clip[0], r[0]), max(clip[1], r[1]), min(clip[2], r[2]), min(clip[3], r[3]))
    if isinstance(w, Label) and w.text.strip() and not isinstance(w, ButtonBehavior):
        cx, cy = (r[0] + r[2]) / 2.0, (r[1] + r[3]) / 2.0
        tw, th = min(w.texture_size[0], w.width), min(w.texture_size[1], w.height)
        x0 = r[0] if w.halign in ("left", "auto") and w.text_size[0] else r[2] - tw if w.halign == "right" and w.text_size[0] else cx - tw / 2.0
        r = (x0, cy - th / 2.0, x0 + tw, cy + th / 2.0)
        out.append((max(r[0], clip[0]), max(r[1], clip[1]), min(r[2], clip[2]), min(r[3], clip[3]), name(w)))
    elif isinstance(w, ButtonBehavior) and type(w).__name__ != "CloseButton" or is_slot(w) or type(w).__name__ in ("Box", "Frame", "Bar", "TextInput"):
        out.append((max(r[0], clip[0]), max(r[1], clip[1]), min(r[2], clip[2]), min(r[3], clip[3]), name(w)))
        return
    for c in w.children:
        leaves(c, clip, out)


def check(where, root, say):
    R = rect(root)
    lv = []
    for c in root.children:
        leaves(c, (0, 0, Window.width, Window.height), lv)
    lv = [q for q in lv if q[2] - q[0] > 1 and q[3] - q[1] > 1 and not (q[2] - q[0] > 0.985 * (R[2] - R[0]))]
    if lv:
        a, b, c, d = (min(lv, key=lambda q: q[0]), min(lv, key=lambda q: q[1]), max(lv, key=lambda q: q[2]), max(lv, key=lambda q: q[3]))
        say("PAY sol %.0f sağ %.0f alt %.0f üst %.0f (%s, %s, %s, %s)" % (a[0] - R[0], R[2] - c[2], b[1] - R[1], R[3] - d[3], a[4], c[4], b[4], d[4]))
    out = []
    for c in root.children:
        walk(c, (0, 0, Window.width, Window.height), out)
    W, H = R[2] - R[0], R[3] - R[1]
    if W > Window.width * 0.98 and H > Window.height * 0.98:
        full = True
    else:
        full = False
    rad = 34.0
    out = [q for q in out if type(q[0]).__name__ != "CloseButton"]         # yeri v1044_close'da bilerek kaydırılır
    for w, r, clip in out:
        cl = clip != (0, 0, Window.width, Window.height)
        v = (max(r[0], clip[0]), max(r[1], clip[1]), min(r[2], clip[2]), min(r[3], clip[3])) if cl else r
        d = (v[0] - R[0], v[1] - R[1], R[2] - v[2], R[3] - v[3])
        if not full:
            for q, n in zip(d, ("sol", "alt", "sağ", "üst")):
                if q < 11 and not (cl and n in ("alt", "üst")):
                    say("KENAR %s %s %.0f" % (name(w), n, q))
            ax, ay = min(d[0], d[2]), min(d[1], d[3])
            in_ = min(v[2] - v[0], v[3] - v[1]) * 0.18                       # düğmenin kendi yuvarlaklığı
            if ax + in_ < rad and ay + in_ < rad:
                q = rad - math.hypot(rad - ax - in_, rad - ay - in_)
                if q < 9:
                    say("KÖŞE %s %.0f (yandan %.0f, dikey %.0f)" % (name(w), q, ax, ay))
        bg = getattr(w, "_bg", None)
        if bg is not None and hasattr(bg, "size") and hasattr(bg, "pos"):
            x, y = w.to_window(*bg.pos)
            if max(abs(x - r[0]), abs(y - r[1]), abs(x + bg.size[0] - r[2]), abs(y + bg.size[1] - r[3])) > 3:
                say("ÇİZİM DOKUNMADAN AYRI %s çizim %s dokunma %s" % (name(w), [int(t) for t in (x, y, bg.size[0], bg.size[1])],
                                                                    [int(t) for t in (r[0], r[1], w.width, w.height)]))
    par = {}
    for w, r, clip in out:
        par.setdefault((clip, is_slot(w)), []).append((w, r))
    for (clip, sl), ws in par.items():
        for ax, ay in ((0, 1), (1, 0)):
            for g in groups([((r[ay] + r[ay + 2]) / 2.0, w, r) for w, r in ws]):
                hs = groups([(r[ay + 2] - r[ay], w, r) for _, w, r in g])
                if len(hs) > 1 and ax == 0 and any(abs(hs[i + 1][0][0] - hs[i][-1][0]) < 9 for i in range(len(hs) - 1)):
                    say("BOY FARKLI %s" % " | ".join("%s %.0f" % (name(q[1]), q[0]) for h in hs for q in h)[:150])
                for h in hs:
                    q = sorted(h, key=lambda t: t[2][ax])
                    if len(q) < 3:
                        continue
                    gp = [q[i + 1][2][ax] - q[i][2][ax + 2] for i in range(len(q) - 1)]
                    big = [t for t in gp if t < 60]
                    if big and max(big) - min(big) > 3:
                        say("ARALIK %s %s: %s" % ("sıra" if ax == 0 else "sütun", name(q[0][1]) + ".." + name(q[-1][1]),
                                                " ".join("%.0f" % t for t in gp)))
        if sl and len(ws) > 3:
            x0, x1 = min(r[0] for _, r in ws), max(r[2] for _, r in ws)
            c = clip if clip != (0, 0, Window.width, Window.height) else R
            say("KARE sol %.0f sağ %.0f (pencereye %.0f / %.0f)" % (x0 - c[0], c[2] - x1, x0 - R[0], R[2] - x1))
