"""1.0.0.4.3 yönetim pencereleri: oyun tarafı pencereyi satır satır tarif eder, arayüz (ui/v1043_view.py) yalnız çizer.

* view(tür)(işlev): işlev(g, sekme, seçim) -> {"title", "tabs": [[id, ad, simge]], "tab", "rows": [...]}
* act(tür, ad)(işlev): düğme isteği; dönen yazı oyuncuya bildirim olur.
* Satırlar: h başlık · p yazı · kv kutular [[ad, değer, 0-1 ya da None]] · row {ic, s, b, bar} · btns {b} · map {cells, marks}.
  Düğme: [yazı, simge, istek, [değerler], renk]. Misafir aynı tarifi Host'tan alır (sync43 "mv"), bu yüzden pencere iki
  oyuncuda da aynıdır. Kivy kullanmaz."""
from ..net import sync43 as X

VIEWS, ACTS = {}, {}
EVERY = 0.7                             # misafirin açık penceresi bu aralıkla yeniden kurulur (sn)


def view(kind):
    def d(fn):
        VIEWS[kind] = fn
        return fn
    return d


def act(kind, name):
    def d(fn):
        ACTS[(kind, name)] = fn
        return fn
    return d


def h(s):
    return {"t": "h", "s": s}


def p(s):
    return {"t": "p", "s": s}


def kv(*c):
    return {"t": "kv", "c": [list(x) + [None] * (3 - len(x)) for x in c]}


def row(s, ic=None, b=(), bar=None):
    return {"t": "row", "s": s, "ic": ic, "b": [list(q) for q in b], "bar": bar}


def btns(*b):
    return {"t": "btns", "b": [list(q) for q in b]}


def b(text, icon, name, *args, **kw):
    return [text, icon, name, list(args), kw.get("k", "wood")]


def build(g, kind, tab, sel=None):
    fn = VIEWS.get(kind)
    return fn(g, tab or "", sel) if fn else None


@X.command("mv_open")
def _open(g, kind, tab, sel=None):
    if kind in VIEWS:
        a = g._cur_actor
        a.mv43, a.mv43_c = [kind, tab, sel], None


@X.command("mv_close")
def _close(g):
    g._cur_actor.mv43 = g._cur_actor.mv43_c = None


@X.command("mv")
def _do(g, kind, name, *args):
    fn = ACTS.get((kind, name))
    if fn is None:
        return None
    if not X.allowed(g, "build"):
        g.msg("Bu dünyada yönetim izni sana kapalı.", 2.5)
        return None
    r = fn(g, *args)
    a = g._cur_actor
    if getattr(a, "mv43_c", None):
        a.mv43_c = None
    if isinstance(r, str) and r:
        g.msg(r, 3)
    return r


def _read(g):
    a = g._cur_actor
    m = getattr(a, "mv43", None)
    if not m:
        return None
    c = getattr(a, "mv43_c", None)
    if c is None or g.play_time - c[0] > EVERY or g.play_time < c[0]:
        c = a.mv43_c = (g.play_time, build(g, *m))
    return c[1]


def _write(g, v):
    g.mv43_in = v
    fn = g.__dict__.get("mv43_listener")
    if fn:
        fn(v)


X.state("mv", _read, _write)
