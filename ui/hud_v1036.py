"""v1.0.0.3.6 HUD eki (kullanıcı isteği): zırh giyilince sağ üstte dayanıklılığı gösteren zırh barı.
Snoblin Pixel-RPG Animated HUD'un gümüş/altın kalkan kaplarıyla: 10 kalkan, her biri %10; yarım kalkan %5.
Altın kalkanlar zırhın savunması 20'yi geçince. Zırh yoksa görünmez."""
from kivy.graphics import Color, Rectangle
from kivy.metrics import dp
from kivy.uix.widget import Widget


def armor_state(g):
    """(kalan dayanıklılık oranı 0..1, toplam savunma) ya da None (zırh yok)."""
    from game.v1036 import armor_durability
    cur, mx = armor_durability(g)
    if mx <= 0:
        return None
    try:
        df = g.defense()
    except Exception:
        df = 0.0
    return cur / float(mx), df


class ArmorBar(Widget):
    N = 10

    def __init__(self, sprites, **kw):
        super().__init__(**kw)
        self.sp = sprites
        self.state = None
        self.opacity = 0
        self.bind(pos=self._draw, size=self._draw)

    def set(self, g):
        st = armor_state(g)
        key = None if st is None else (round(st[0] * 20), st[1] > 20)
        if key == self.state:
            return
        self.state = key
        self.opacity = 0 if key is None else 1
        self._draw()

    def _draw(self, *a):
        self.canvas.clear()
        if self.state is None:
            return
        n, gold = self.state
        pre = "armor_gold_" if gold else "armor_"
        full, half, empty = (self.sp.hud.get(pre + k) for k in ("full", "half", "empty"))
        if full is None:
            return
        s = min(self.height, self.width / (self.N * 1.02))
        with self.canvas:
            for i in range(self.N):
                x = (self.x + self.width) - (self.N - i) * s * 1.02
                tex = full if n >= (i + 1) * 2 else (half if n == i * 2 + 1 else empty)
                Color(1, 1, 1, 1)
                Rectangle(texture=tex, pos=(x, self.y), size=(s, s))


def place_armor_bar(bar, anchor, visible_anchor=True):
    """Koordinat levhasının (yoksa mini haritanın) hemen altına, sağa yaslı yerleştirir."""
    h = dp(18)
    w = h * 10.2
    bar.size = (w, h)
    bar.pos = (anchor.right - w, anchor.y - h - dp(4))
