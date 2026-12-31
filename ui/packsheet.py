"""1.0.0.4.3.0: üretilen doku paketleri tek dosyada (doku.bin).

Tarz × çözünürlük 60'tan fazla paket eder; her çizim ayrı PNG iken APK'da 450 bin küçük dosya oluyor, ilk açılışta telefona
tek tek çıkarılıyordu. Burada bir paketin bütün çizimleri renk paleti + piksel sırası olarak art arda dizilip birlikte
sıkıştırılır. Kayıpsızdır: okunan RGBA, PNG'dekiyle aynıdır.

Biçim: b"WFS2", 4 bayt başlık uzunluğu, zlib(JSON [[ad, en, boy, renk], ...]), LZMA2(bütün paletler + bütün piksel sıraları).
renk = 0: 256'dan çok renk var, çizim ikinci bölümde düz RGBA durur. Kivy ve numpy gerekmez.
1.0.0.4.4: zlib yerine LZMA (büyük sözlük: aynı kalıbın biyom çeşitleri birbirine bakarak saklanır). Yine kayıpsızdır, dosya
dörtte bir ile üçte bir küçülür. Android'de liblzma gerekir (buildozer.spec). Eski WFS1 dosyaları da okunur."""
import json
import os
import struct
import zlib

try:
    import lzma
    CHAIN = [{"id": lzma.FILTER_LZMA2, "preset": 9 | lzma.PRESET_EXTREME, "dict_size": 1 << 26}]
except ImportError:                                        # derlemede liblzma yoksa: paket açılmaz, temel çizimler görünür
    lzma = None

FILE = "doku.bin"
MAGIC, MAGIC1 = b"WFS2", b"WFS1"
KEEP = 16 * 1024 * 1024          # açılmış verisi bundan küçük paket bellekte kalır (16×16 için yaklaşık 4 MB)


def write(folder, items):
    """items: (ad, en, boy, palet baytları | b"", sıra ya da RGBA baytları)."""
    head, pals, body = [], [], []
    for name, w, h, pal, data in items:
        head.append([name, w, h, len(pal) // 4])
        pals.append(pal)
        body.append(data)
    h = zlib.compress(json.dumps(head, separators=(",", ":")).encode(), 9)
    raw = b"".join(pals) + b"".join(body)
    f_ = [dict(CHAIN[0], dict_size=max(1 << 16, min(CHAIN[0]["dict_size"], len(raw))))]      # sözlük veriden büyük olmasın (bellek)
    with open(os.path.join(folder, FILE), "wb") as f:
        f.write(MAGIC + struct.pack("<II", len(h), f_[0]["dict_size"]) + h + lzma.compress(raw, format=lzma.FORMAT_RAW, filters=f_))


class Sheet:
    def __init__(self, folder):
        self.path = os.path.join(folder, FILE)
        self.dict = 0
        with open(self.path, "rb") as f:
            m = f.read(4)
            if m not in (MAGIC, MAGIC1) or m == MAGIC and lzma is None:
                raise OSError("doku.bin tanınmadı")
            n = struct.unpack("<I", f.read(4))[0]
            if m == MAGIC:
                self.dict = struct.unpack("<I", f.read(4))[0]
            head = json.loads(zlib.decompress(f.read(n)).decode())
            self.start = f.tell()
        self.index = {}                                    # ad -> (palet yeri, piksel yeri, en, boy, renk)
        pal, pos = 0, sum(k * 4 for _n, _w, _h, k in head) if self.dict else 0
        for name, w, h, k in head:
            if self.dict:
                self.index[name] = (pal, pos, w, h, k)
                pal += k * 4
            else:
                self.index[name] = (pos, pos + k * 4, w, h, k)
                pos += k * 4
            pos += w * h if k else w * h * 4
        self.size = pos
        self.blob = None

    def names(self):
        return self.index.keys()

    def _data(self):
        if self.blob is None:
            with open(self.path, "rb") as f:
                f.seek(self.start)
                d = f.read()
            self.blob = lzma.decompress(d, format=lzma.FORMAT_RAW, filters=[{"id": lzma.FILTER_LZMA2, "dict_size": self.dict}]) \
                if self.dict else zlib.decompress(d)
        return self.blob

    def rgba(self, name):
        """(en, boy, RGBA); ilk satır üstte (PNG gibi)."""
        pp, pos, w, h, k = self.index[name]
        b, n = self._data(), w * h
        if not k:
            return w, h, b[pos:pos + n * 4]
        pal, idx = b[pp:pp + k * 4], b[pos:pos + n]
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
