"""1.0.0.4.4: arayüz simgelerinin çizimi karesinin ortasında değildi (çoğu yukarı ve sola kayık), düğmelerde simge kaymış
görünüyordu. Her ui_ic_*.png'nin dolu alanı karesinin ortasına taşınır; boyutu ve çizimi değişmez. Yeniden çalıştırmak zararsız."""
import glob
import os
import sys

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def center(p, test=False):
    m = Image.open(p).convert("RGBA")
    b = m.getchannel("A").point(lambda a: 255 if a > 40 else 0).getbbox()
    if not b:
        return False
    dx = (m.width - b[0] - b[2]) // 2 if (m.width - b[0] - b[2]) >= 0 else -((b[0] + b[2] - m.width) // 2)
    dy = (m.height - b[1] - b[3]) // 2 if (m.height - b[1] - b[3]) >= 0 else -((b[1] + b[3] - m.height) // 2)
    if not dx and not dy:
        return False
    if not test:
        o = Image.new("RGBA", m.size, (0, 0, 0, 0))
        o.paste(m, (dx, dy))
        o.save(p, optimize=True)
    return True


if __name__ == "__main__":
    fs = glob.glob(os.path.join(ROOT, "assets", "sprites", "ui_ic_*.png")) + \
        glob.glob(os.path.join(ROOT, "assets", "themes", "**", "ui_ic_*.png"), recursive=True)
    print(sum(center(p, "--test" in sys.argv) for p in fs), "simge ortalandı,", len(fs), "simge")
