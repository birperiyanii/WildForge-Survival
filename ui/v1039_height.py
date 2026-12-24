"""1.0.0.3.9 yüksekliğin dünyada görünüşü (kullanıcı onayı 2026-12-23 16:38 "Böyle olsun",
v1.0.0.3.9/yukseklik-ornek/ornek.py ve yukseklik-ornek.png).

Kurallar (onaylı örnekten):
* Üç çeyrek bakış, dağ ön yüzleriyle aynı: güney komşusundan yüksek karonun farkı ön yüz (yamaç/duvar) olarak görünür,
  seviye başına 5 sanat pikseli (en çok bir karo). Zemin dokusu kaydırılmaz: yüzün 0 üstündeki kısmı yüksek karonun
  alt satırlarına, 0 altındaki kısmı alçak karonun (çukurun) üst satırlarına çizilir; böylece tepeler, çukurlar ve
  kuyular örnekteki gibi okunur ve nesneler/karakter yerinde kalır.
* Yüz bantları kazı kuralındaki malzemeden: 0 üstü ve 0→-1 toprak (kumda kum, taşla yükseltilmişte taş), -1→-2 kil,
  daha aşağısı taş.
* Doğal 1 seviye fark yumuşak rampa (çizgisiz, zeminin koyulaşan hâli); 2 ve üstü duvar (Yeni Tarz'da koyu dış çizgi,
  Klasik'te üst kenarda koyu çizgi). Kazılmış/yükseltilmiş 1 seviye basamak bantlı, Yeni Tarz'da altında koyu çizgi.
* Işık sol üstten: yüksek karo doğu ve güney komşusuna gölge düşer (gölge karonun sol/üst kenarında). Yeni Tarz'da
  yüksek karonun kuzey ve batı kenarı açık çizgi. Kazılmış (0 altı) tabanlar derinleştikçe koyu, çimenli tepeler
  hafif açık. Çukur suyu kıyıya kadar çıkar: su karosuna yüz ve gölge çizilmez (örnekte yalnız 2 piksellik bir şerit
  görünüyordu; oyundaki kıvrımlı kıyıda o şerit çimenin üstünde kalıyordu).
* Yalnız çizim: chunk dokusu çizilirken bir kez (zemin detaylarından sonra) eklenir; her karede maliyet yok.
  Komşuluğu tamamen düz (her yer 0) chunk'ta hiçbir iş yapılmaz. Yükseklik değişince (kazı, yükseltme, çökme, çok
  oyunculu eşitleme) terrain.py değişen karonun ve komşularının chunk'larını dirty_chunks'a ekler.
Tampon satırları alttan üste (satır 0 = karonun güney kenarı); karo komşuları: güney ty-1, kuzey ty+1."""

_DONE = []
LEV = 5                       # seviye başına sanat pikseli
ART = 16                      # karo başına sanat pikseli
OUTL = (38, 26, 38)           # Yeni Tarz dış çizgi
KL_LINE = (40, 34, 30)        # Klasik duvar üst kenarı

# Yeni Tarz bant paleti (koyu, orta, açık, en açık) — onaylı örnekten
NEW_PAL = {"soil": ((70, 46, 32), (104, 70, 46), (134, 94, 60), (166, 124, 82)),
           "clay": ((92, 48, 38), (128, 70, 52), (156, 96, 68), (186, 128, 92)),
           "stone": ((62, 62, 72), (92, 92, 104), (124, 124, 136), (160, 160, 172)),
           "sand": ((150, 120, 72), (186, 154, 100), (212, 184, 128), (232, 210, 160))}
SAND_N = frozenset(("sand", "dune"))
STONE_N = frozenset(("cave_floor", "rocky", "basalt", "ash", "cracked", "cracked_hot", "rubble", "deep_floor",
                     "crystal_floor", "ancient_floor"))
DUG_N = frozenset(("dirt_floor", "cave_floor", "clay_floor"))
VEG_N = frozenset(("grass", "forest", "meadow", "jungle", "moss", "leaves", "mycel"))
DARK = {-1: 0.9, -2: 0.8, -3: 0.7, -4: 0.62}

_TBL = {}
_ROWS = {}


def _tbl(k, add=0.0):
    """Çarpım tablosu (bytes.translate): v -> v*k + add."""
    key = (round(k, 3), add)
    t = _TBL.get(key)
    if t is None:
        t = _TBL[key] = bytes(max(0, min(255, int(v * k + add))) for v in range(256))
    return t


def _mat(lv, a_name, sandy):
    """lv: bandın üst seviyesi (bant lv → lv-1)."""
    if lv >= 1:
        if a_name in SAND_N or sandy:
            return "sand"
        if a_name in STONE_N:
            return "stone"
        return "soil"
    if lv == 0:
        return "sand" if sandy else "soil"
    if lv == -1:
        return "clay"
    return "stone"


def _yeni_row(mat, k, lv, tpx):
    key = ("y", mat, k, lv, tpx)
    r = _ROWS.get(key)
    if r is None:
        pal = NEW_PAL[mat]
        sc = tpx / float(ART)
        out = bytearray()
        for x in range(tpx):
            i = min(ART - 1, int(x / sc))
            t = i / float(ART - 1)
            c = pal[2] if t < 0.18 else (pal[1] if t < 0.8 else pal[0])        # sol üstten ışık
            if k == 0:
                c = pal[3] if mat != "stone" else pal[2]
            if (i * 7 + k * 3 + lv * 5) % 11 == 0:
                c = pal[0]
            out += bytes((c[0], c[1], c[2], 255))
        r = _ROWS[key] = bytes(out)
    return r


def _klasik_row(tiles, mat, k, tpx):
    key = ("k", id(tiles), mat, k, tpx)
    r = _ROWS.get(key)
    if r is None:
        src = {"stone": "mountain_face", "soil": "cliff_face", "clay": "cliff_face", "sand": "sand"}[mat]
        rows = (tiles.get(src) or tiles.get("cliff_face") or tiles["grass"])[0]
        sc = tpx / float(ART)
        art = (k * 3) % ART                                 # örnekteki gibi: yüz satırı dokudan seçilir
        if mat == "sand":
            art = (k * 5) % ART
        ri = max(0, min(len(rows) - 1, len(rows) - 1 - int(art * sc)))   # depoda satırlar alttan üste
        row = bytearray(rows[ri])
        if len(row) != tpx * 4:                             # doku boyutu farklıysa en yakın komşu ile
            n = len(row) // 4
            row = bytearray(b"".join(bytes(row[(x * n // tpx) * 4:(x * n // tpx) * 4 + 4]) for x in range(tpx)))
        if mat == "clay":
            row[0::4] = row[0::4].translate(_tbl(0.95, 18))
            row[1::4] = row[1::4].translate(_tbl(0.95, -4))
            row[2::4] = row[2::4].translate(_tbl(0.95, -8))
        elif mat == "sand":
            row[0::4] = row[0::4].translate(_tbl(0.8 - 0.03 * (k % LEV)))
            row[1::4] = row[1::4].translate(_tbl(0.8 - 0.03 * (k % LEV)))
            row[2::4] = row[2::4].translate(_tbl(0.8 - 0.03 * (k % LEV)))
        row[3::4] = b"\xff" * tpx
        r = _ROWS[key] = bytes(row)
    return r


def _grid(world, ter, x0, y0, n):
    """(n+2)×(n+2) yükseklik ızgarası (chunk ve bir karo çevresi), chunk başına bir kez. Duvar karoları (dağ, kaya;
    sıvı değil) None: kendi ön yüzleri var, yükseklik çiziminde yok sayılır. None dönüş = komşuluk tamamen düz."""
    from game.world import BLOCKING_TILES
    from game.liquids import LIQUID_TILES
    walls = BLOCKING_TILES - LIQUID_TILES
    hh = ter.h
    nz = False
    H = []
    for ty in range(y0 - 1, y0 + n + 1):
        row = []
        for tx in range(x0 - 1, x0 + n + 1):
            try:
                v = int(hh(tx, ty))
            except Exception:
                v = 0
            if v:
                nz = True
            row.append(v)
        H.append(row)
    if not nz:
        return None
    tile_at = world.tile_at
    for j, ty in enumerate(range(y0 - 1, y0 + n + 1)):
        row = H[j]
        for i, tx in enumerate(range(x0 - 1, x0 + n + 1)):
            if tile_at(tx, ty) in walls:
                row[i] = None
    return H


def stamp(world, buf, x0, y0, n, tpx, name_at, yeni, tiles=None):
    """Chunk satır tamponuna (alttan üste, karo başına tpx piksel) yükseklik yüzlerini, gölgeleri ve tonları basar."""
    from game.v1039.ground import terrain_of
    ter = terrain_of(world)
    if ter is None or getattr(ter, "disabled", False):
        return buf
    H = _grid(world, ter, x0, y0, n)
    if H is None:
        return buf
    from game.liquids import LIQUID_TILES
    tile_at = world.tile_at
    out = bytearray(buf)
    size = n * tpx
    rowb = size * 4
    sc = tpx / float(ART)

    def px(a):                                   # sanat pikseli -> tampon pikseli
        return 0 if a <= 0 else max(1, int(round(a * sc)))
    one = px(1)
    names = {}

    def nm(tx, ty):
        k = (tx, ty)
        v = names.get(k)
        if v is None:
            v = names[k] = name_at(tx, ty)
        return v

    def hv(tx, ty):
        return H[ty - y0 + 1][tx - x0 + 1]

    def mul_rows(lx, ly, r0, r1, c0, c1, tbl):
        """Karonun [r0, r1) satırları, [c0, c1) sütunları: renk tablosuyla (saydamlık korunur)."""
        if r1 <= r0 or c1 <= c0:
            return
        L = (c1 - c0) * 4
        base = ly * tpx * rowb + (lx * tpx + c0) * 4
        for r in range(max(0, r0), min(tpx, r1)):
            q = base + r * rowb
            seg = out[q:q + L]
            a = seg[3::4]
            seg = seg.translate(tbl)
            seg[3::4] = a
            out[q:q + L] = seg

    def put_row(lx, ly, r, data, c0=0):
        if 0 <= r < tpx:
            q = ly * tpx * rowb + r * rowb + (lx * tpx + c0) * 4
            out[q:q + len(data)] = data

    def solid(c):
        return bytes((c[0], c[1], c[2], 255))

    def col_line(lx, ly, c, r0, r1, colr):
        if 0 <= c < tpx:
            d = solid(colr)
            for r in range(max(0, r0), min(tpx, r1)):
                q = ly * tpx * rowb + r * rowb + (lx * tpx + c) * 4
                out[q:q + 4] = d

    def split(ha, hb):
        """(a üst kısım, a alt kısım) sanat pikseli: 0 üstü yüksek karoda, 0 altı alçak karoda."""
        up = min(ART, LEV * (max(ha, 0) - max(hb, 0)))
        dn = min(ART, LEV * (min(ha, 0) - min(hb, 0)))
        return up, dn

    sh_k = _tbl(0.725 if yeni else 0.765)        # gölge (örnekte alfa 70 / 60)
    sh_k2 = _tbl(0.86 if yeni else 0.88)
    light = _tbl(1.22, 26)                       # Yeni Tarz açık kenar
    dline = solid(OUTL) * tpx
    kline = solid(KL_LINE) * tpx
    # 1) ton: kazılmış tabanlar koyu, çimenli tepeler açık (aynı tonlu karolar satır satır birlikte)
    for ly in range(n):
        ty = y0 + ly
        runs = []
        for lx in range(n):
            tx = x0 + lx
            h = hv(tx, ty)
            k = None
            if h and tile_at(tx, ty) not in LIQUID_TILES:
                if h < 0:
                    k = DARK.get(h, 0.6)
                elif nm(tx, ty) in VEG_N:
                    k = 1.0 + 0.07 * h
            if runs and runs[-1][2] == k and runs[-1][1] == lx:
                runs[-1][1] = lx + 1
            else:
                runs.append([lx, lx + 1, k])
        for a, b, k in runs:
            if k is None:
                continue
            tbl = _tbl(k)
            L = (b - a) * tpx * 4
            for r in range(tpx):
                q = (ly * tpx + r) * rowb + a * tpx * 4
                seg = out[q:q + L]
                al = seg[3::4]
                seg = seg.translate(tbl)
                seg[3::4] = al
                out[q:q + L] = seg
    # 2) karo karo: gölge, yüz, çizgiler (örnekteki sıra: gölge, kenar çizgileri, yüz)
    for ly in range(n):
        ty = y0 + ly
        for lx in range(n):
            tx = x0 + lx
            h = hv(tx, ty)
            if h is None:
                continue
            hs, hn, hw, he, hnw = hv(tx, ty - 1), hv(tx, ty + 1), hv(tx - 1, ty), hv(tx + 1, ty), hv(tx - 1, ty + 1)
            if all(v is None or v == h for v in (hs, hn, hw, he, hnw)):
                continue
            liq = tile_at(tx, ty) in LIQUID_TILES
            name = nm(tx, ty)
            # güney sınırı (bu karo yüksekse): yüzün 0 üstü kısmı bu karonun alt satırlarında
            sf = None
            up_b = 0
            if hs is not None and h > hs:
                up, dn = split(h, hs)
                if liq:
                    up = 0
                up_b = px(up)
                sf = (h - hs, up, dn, tile_at(tx, ty - 1) in LIQUID_TILES,
                      h - hs == 1 and name not in DUG_N and nm(tx, ty - 1) not in DUG_N)
            # kuzey sınırı (kuzey yüksekse): yüzün 0 altı kısmı bu karonun üst satırlarında
            nf = None
            dn_b = 0
            if hn is not None and hn > h and not liq:      # sıvı: su yüzü kıyıya kadar çıkar, yüz görünmez
                up, dn = split(hn, h)
                dn_b = px(dn)
                n_name = nm(tx, ty + 1)
                nf = (hn - h, up, dn, tile_at(tx, ty + 1) in LIQUID_TILES, n_name,
                      hn - h == 1 and n_name not in DUG_N and name not in DUG_N)
            top = tpx - dn_b                                # yüzey satırları: [up_b, top)
            if not liq:
                # gölgeler (ışık sol üstten): batı / kuzey / kuzeybatı komşusu yüksekse
                if hw is not None and hw > h:
                    mul_rows(lx, ly, up_b, top, 0, px(min(7, 2 + 2 * (hw - h))), sh_k)
                if hn is not None and hn > h:
                    mul_rows(lx, ly, max(up_b, top - px(min(7, 2 + 2 * (hn - h)))), top, 0, tpx, sh_k)
                if hnw is not None and hnw > h:
                    sw = px(min(7, 2 + 2 * (hnw - h)))
                    mul_rows(lx, ly, max(up_b, top - sw), top, 0, sw, sh_k2)
                if yeni:
                    if hn is not None and h > hn:            # yüksek karonun kuzey ve batı kenarı açık
                        mul_rows(lx, ly, tpx - one, tpx, 0, tpx, light)
                    if hw is not None and h > hw:
                        mul_rows(lx, ly, up_b, top, 0, one, light)
                    # 2+ farkta dış çizgi alçak karonun kenarında (örnek: px0-1, px0+T, py0-1)
                    if hs is not None and hs - h >= 2:
                        for q_ in range(one):
                            put_row(lx, ly, q_, dline)
                    if he is not None and he - h >= 2:
                        for c in range(tpx - one, tpx):
                            col_line(lx, ly, c, 0, tpx, OUTL)
                    if hw is not None and hw - h >= 2:
                        for c in range(one):
                            col_line(lx, ly, c, 0, tpx, OUTL)
            if sf is not None:
                diff, up, dn, s_liq, soft = sf
                sandy = name in SAND_N
                for j in range(up_b):                       # j: yüzün üstünden aşağı
                    r = up_b - 1 - j
                    k = min(up - 1, int(j / sc))
                    if soft:
                        mul_rows(lx, ly, r, r + 1, 0, tpx, _tbl(_soft(k, yeni)))
                    else:
                        lv = h - k // LEV
                        m = _mat(lv, name, sandy)
                        put_row(lx, ly, r, _yeni_row(m, k, lv, tpx) if yeni else _klasik_row(tiles, m, k, tpx))
                if not liq and not s_liq:
                    if diff >= 2:                           # duvarın üst kenarı (yüzün hemen üstü)
                        if up_b < tpx:
                            for q_ in range(one):
                                put_row(lx, ly, up_b + q_, dline if yeni else kline)
                    elif yeni and not soft and up_b and px(dn) == 0:
                        for q_ in range(one):               # basamağın alt çizgisi (yüzün son satırı)
                            put_row(lx, ly, q_, solid(NEW_PAL[_mat(hs + 1, name, sandy)][0]) * tpx)
            if nf is not None:
                diff, up, dn, n_liq, n_name, soft = nf
                sandy = n_name in SAND_N or name in SAND_N
                k0 = LEV * (max(hn, 0) - max(h, 0))
                for j in range(dn_b):
                    r = tpx - 1 - j
                    k = k0 + int(j / sc)
                    if soft and not liq:
                        mul_rows(lx, ly, r, r + 1, 0, tpx, _tbl(_soft(k, yeni)))
                    else:
                        lv = hn - k // LEV
                        m = _mat(lv, n_name, sandy)
                        put_row(lx, ly, r, _yeni_row(m, k, lv, tpx) if yeni else _klasik_row(tiles, m, k, tpx))
                if not liq and not n_liq and yeni:
                    if diff >= 2:                           # duvarın alt kenarı (yüzün hemen altı)
                        for q_ in range(one):
                            put_row(lx, ly, tpx - 1 - dn_b - q_, dline)
                    elif not soft and dn_b:
                        for q_ in range(one):               # basamağın alt çizgisi
                            put_row(lx, ly, tpx - dn_b + q_, solid(NEW_PAL[_mat(h + 1, n_name, sandy)][0]) * tpx)
    return bytes(out)


def _soft(k, yeni):
    """Doğal yumuşak rampa: zeminin kendisi, satır satır koyulaşır (örnekte çimenli yamaç)."""
    if yeni:
        return 0.92 if k == 0 else 0.7
    return 0.72 - 0.05 * min(4, k)


def install():
    if _DONE:
        return
    _DONE.append(True)
    from . import sprites as S
    _lg = S._liquid_gradient

    def _liquid_gradient(world, x0, y0, n, tpx, buf, tiles, name_at):
        buf = _lg(world, x0, y0, n, tpx, buf, tiles, name_at)     # sıvı tonları + zemin detayları önce
        try:
            pk = (S._PACK or "klasik").split("_")[0]
            buf = stamp(world, buf, x0, y0, n, tpx, name_at, yeni=(pk == "yenitarz"), tiles=tiles)
        except Exception:                 # görsel iyileştirme: hata zemin çizimini durdurmasın
            pass
        return buf
    S._liquid_gradient = _liquid_gradient
