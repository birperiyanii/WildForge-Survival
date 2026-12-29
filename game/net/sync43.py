"""1.0.0.4.3 çok oyunculu eşitlemesi: yeni pencerelerin istekleri ve durumları tek kapıdan geçer.

* command(ad)(işlev): işlev(g, *değerler) bir pencerenin isteğidir. Arayüz her zaman g.do43(ad, ...) çağırır; tek oyunculuda ve
  Host'ta hemen işler, misafirde "do43" isteği olarak Host'a gider ve orada misafirin durumuyla (g.acting) çalışır.
* state(ad)(oku, yaz): Host her misafire oku(g) sonucunu yalnız değişince gönderir; misafir yaz(g, veri) ile uygular.
* window(ad): misafirde de açılan pencere istekleri. Hiçbiri Kivy kullanmaz."""
import json

X43_RPC = {"do43": (str, str)}
COMMANDS, STATES, WINDOWS = {}, {}, {}
MAX = 6000


def command(name):
    def d(fn):
        COMMANDS[name] = fn
        return fn
    return d


def state(name, read, write):
    STATES[name] = (read, write)


def window(name, ok=None):
    WINDOWS[name] = ok or (lambda g, arg: True)


def _plain(v, depth=0):
    if v is None or isinstance(v, (bool, int, float)):
        return True
    if isinstance(v, str):
        return len(v) <= 400
    if isinstance(v, list):
        return depth < 4 and len(v) <= 300 and all(_plain(q, depth + 1) for q in v)
    return False


def run(g, name, args):
    fn = COMMANDS.get(name)
    if fn is None or not isinstance(args, list) or not _plain(args):
        return None
    return fn(g, *args)


# ====================================================================== Host
def open_window(g, a, kind, arg):
    f = WINDOWS.get(kind)
    return bool(f and f(g, arg))


def state_for(g, sess, a, last, put, out):
    for k, (read, _w) in STATES.items():
        v = read(g)
        if v is not None or last.get("x43" + k) not in (None, "null"):
            put("x43" + k, v)


def host_rpc(g, sess, name, conv):
    if len(conv[1]) > MAX:
        return
    try:
        args = json.loads(conv[1])
    except ValueError:
        return
    try:
        run(g, conv[0], args)
    except (TypeError, ValueError, KeyError, IndexError, AttributeError):       # bozuk istek oyunu düşürmez
        return


# ====================================================================== misafir
class Client43Mixin:
    def _x43_apply(self, x):
        for k, (_r, write) in STATES.items():
            if "x43" + k in x:
                write(self, x["x43" + k])

    def do43(self, name, *a):
        self._rpc("do43", str(name), json.dumps(list(a)))
        return None


def install(Game):
    def do43(self, name, *a):
        return run(self, name, list(a))
    Game.do43 = do43
