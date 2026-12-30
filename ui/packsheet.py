"""1.0.0.4.3.0: üretilen doku paketleri tek dosyada (doku.bin).

Tarz × çözünürlük 60'tan fazla paket eder; her çizim ayrı PNG iken APK'da 450 bin küçük dosya oluyor, ilk açılışta telefona
tek tek çıkarılıyordu. Burada bir paketin bütün çizimleri renk paleti + piksel sırası olarak art arda dizilip birlikte
sıkıştırılır. Kayıpsızdır: okunan RGBA, PNG'dekiyle aynıdır.

Biçim: b"WFS1", 4 bayt başlık uzunluğu, zlib(JSON [[ad, en, boy, renk], ...]), zlib(her çizim: renk*4 bayt palet + en*boy sıra).
renk = 0: 256'dan çok renk var, çizim düz RGBA durur. Kivy ve numpy gerekmez."""
import json
import os
import struct
import zlib

FILE = "doku.bin"
MAGIC = b"WFS1"
KEEP = 16 * 1024 * 1024          # açılmış verisi bundan küçük paket bellekte kalır (16×16 için yaklaşık 4 MB)


def write(folder, items):
    """items: (ad, en, boy, palet baytları | b"", sıra ya da RGBA baytları)."""
    head, body = [], []
    for name, w, h, pal, data in items:
        head.append([name, w, h, len(pal) // 4])
        body.append(pal)
        body.append(data)
    h = zlib.compress(json.dumps(head, separators=(",", ":")).encode(), 9)
    with open(os.path.join(folder, FILE), "wb") as f:
        f.write(MAGIC + struct.pack("<I", len(h)) + h + zlib.compress(b"".join(body), 9))


class Sheet:
    def __init__(self, folder):
        self.path = os.path.join(folder, FILE)
        with open(self.path, "rb") as f:
            if f.read(4) != MAGIC:
                raise OSError("doku.bin tanınmadı")
            n = struct.unpack("<I", f.read(4))[0]
            head = json.loads(zlib.decompress(f.read(n)).decode())
        self.start = 8 + n
        self.index, pos = {}, 0
        for name, w, h, k in head:
            self.index[name] = (pos, w, h, k)
            pos += k * 4 + w * h if k else w * h * 4
        self.size = pos
        self.blob = None

    def names(self):
        return self.index.keys()

    def _data(self):
        if self.blob is None:
            with open(self.path, "rb") as f:
                f.seek(self.start)
                self.blob = zlib.decompress(f.read())
        return self.blob

    def rgba(self, name):
        """(en, boy, RGBA); ilk satır üstte (PNG gibi)."""
        pos, w, h, k = self.index[name]
        b, n = self._data(), w * h
        if not k:
            return w, h, b[pos:pos + n * 4]
        pal, idx = b[pos:pos + k * 4], b[pos + k * 4:pos + k * 4 + n]
        out = bytearray(n * 4)
        for c in range(4):
            out[c::4] = idx.translate(pal[c::4].ljust(256, b"\0"))
        return w, h, bytes(out)

    def release(self):
        """Yükleme bitince büyük paketin açılmış verisi bırakılır; gerekirse yeniden açılır."""
        if self.size > KEEP:
            self.blob = None


_CACHE = {}


def sheet(folder):
    """Klasörün paketi ya da None. Aynı anda en çok üç klasör (paket zinciri) tutulur."""
    s = _CACHE.get(folder, 0)
    if s == 0:
        try:
            s = Sheet(folder)
        except OSError:
            s = None
        while len(_CACHE) >= 3:
            _CACHE.pop(next(iter(_CACHE)))
        _CACHE[folder] = s
    return s
