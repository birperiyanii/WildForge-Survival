"""31 gerçek kayanın 16×16 karosu (tools/make_v1043_blocks.py çağırır): her taş kendi dokusuyla, yalnız renkle değil, ayrılır."""
import math

N = 16


def noise(t, n, d, size=1):
    for _ in range(n):
        x, y = t.r.randrange(N), t.r.randrange(N)
        for i in range(size):
            t.add(x + i, y, d)


def veins(t, col, col2, n=3):
    """Mermer damarı: karo kenarından kenarına kesintisiz akar."""
    for _i in range(n):
        x, y = t.r.randrange(N), t.r.randrange(N)
        d = t.r.choice((-1, 1))
        for _k in range(t.r.randrange(13, 20)):
            t.c(int(x), int(y), col if t.r.random() < 0.7 else col2)
            y += 1
            x += d * t.r.choice((1, 1, 0, 0, 1))
            if t.r.random() < 0.12:
                d = -d


def blobs(t, cols, n, w, h, sharp=False):
    """Yuvarlak çakıl (sharp: köşeli kırık) parçalar, altı gölgeli."""
    done = []
    for _ in range(500):
        if len(done) >= n:
            break
        a, b = t.r.randint(*w), t.r.randint(*h)
        x, y, cut = t.r.randrange(N), t.r.randrange(N), t.r.randrange(4)
        cells = set()
        for j in range(b):
            for i in range(a):
                if not sharp and i in (0, a - 1) and j in (0, b - 1):
                    continue
                if sharp and (i + j < 2 if cut == 0 else i - j > a - 3 if cut == 1 else j - i > b - 3 if cut == 2 else i + j > a + b - 4):
                    continue
                cells.add(((x + i) % N, (y + j) % N))
        ring = {((p + dx) % N, (q + dy) % N) for p, q in cells for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        if any(ring & o for o in done):
            continue
        done.append(cells)
        col = cols[len(done) % len(cols)]
        for p, q in cells:
            f = 1.16 if (p, (q - 1) % N) not in cells else 0.8 if (p, (q + 1) % N) not in cells else 1.0
            t.c(p, q, tuple(min(255, int(c * f)) for c in col))
            if (p, (q + 1) % N) not in cells:
                t.set(p, q + 1, 0.0)


BANDS = {"rhyolite": ((2.2, 2.7, 1.4, 1.0, 2.0, 2.9, 2.2, 0.7), 1.4, 1), "travertine": ((2.7, 2.2, 2.4, 1.2, 2.0, 2.8, 2.3, 0.9), 0.4, 1),
         "red_sandstone": ((2.3, 1.8, 1.2, 2.0, 2.8, 2.4, 1.0, 0.5), 0.5, 1), "gneiss": ((2.9, 2.6, 0.3, 0.2, 2.2, 3.0, 1.0, 0.1), 0.9, 2),
         "migmatite": ((3.0, 2.8, 1.8, 0.3, 0.0, 0.8, 2.4, 3.0), 2.4, 1)}
HOLES = ((2, 2, 2), (8, 1, 1), (12, 4, 2), (5, 7, 1), (9, 8, 2), (1, 10, 1), (13, 11, 1), (5, 13, 2), (10, 14, 1), (15, 8, 1), (7, 4, 0),
         (7, 11, 0), (15, 1, 0), (0, 14, 0))


def draw(t, m, voronoi):
    r = t.r
    if m == "basalt":                                             # sütunlar
        for y in range(N):
            for x in range(N):
                c, a = x // 4, x % 4
                yy = (y + (c * 5) % 8) % 8
                t.set(x, y, 0.0 if a == 3 or yy == 7 else 2.8 if yy == 0 else (2.2, 1.7, 1.3)[a])
        noise(t, 10, -0.4)
    elif m == "gabbro":
        t.fill(lambda x, y: 1.2); noise(t, 26, -0.9, 2); noise(t, 12, 1.8, 2)
    elif m in BANDS:
        rows, amp, per = BANDS[m]
        t.fill(lambda x, y: rows[int(math.floor(y + amp * math.sin(x / 16.0 * 2 * math.pi * per))) % 8])
        noise(t, 14, -0.5, 2)
        if m == "travertine":
            for x, y, n in ((2, 3, 3), (9, 3, 2), (6, 7, 4), (13, 7, 2), (1, 11, 2), (10, 11, 4), (5, 15, 2)):
                for i in range(n):
                    t.set(x + i, y, 0.0)
        if m == "rhyolite":
            for _ in range(7):
                t.c(r.randrange(N), r.randrange(N), (150, 74, 58))
    elif m == "peridotite":                                       # sıkışık taneler
        voronoi(t, 16, 0.5); noise(t, 12, 0.9)
        for _ in range(8):
            t.c(r.randrange(N), r.randrange(N), (34, 42, 14))
    elif m == "tuff":
        t.fill(lambda x, y: 1.8); noise(t, 34, -0.5, 2)
        for _ in range(7):
            x, y = r.randrange(N), r.randrange(N)
            t.c(x, y, (112, 74, 48)); t.c(x + 1, y, (138, 96, 62))
        for _ in range(6):
            t.c(r.randrange(N), r.randrange(N), (238, 230, 190))
    elif m in ("pumice", "scoria"):                               # kabarcıklar
        t.fill(lambda x, y: 2.1 if m == "pumice" else 1.7)
        for x, y, q in HOLES:
            for j in range(q + 1):
                for i in range(q + 1):
                    t.set(x + i, y + j, 0.0 if j == 0 or i == 0 else 0.7)
            for i in range(q + 1):
                t.set(x + i, y + q + 1, 3.0)
    elif m == "limestone":                                        # deniz kabuğu izleri
        t.fill(lambda x, y: 2.1); noise(t, 16, -0.4, 3)
        for cx, cy in ((4, 4), (11, 11)):
            for x, y in ((0, -2), (1, -2), (2, -1), (2, 0), (1, 1), (0, 1), (-1, 0), (-1, -1), (0, -1), (1, 0)):
                t.set(cx + x, cy + y, 0.2 if (x, y) not in ((0, -1), (1, 0)) else 1.2)
        for x, y in ((11, 2), (12, 3), (13, 2), (12, 2), (3, 12), (4, 13), (5, 12), (4, 12)):
            t.set(x, y, 0.5)
    elif m == "dolomite":                                         # eşkenar dörtgen taneler
        t.fill(lambda x, y: 0.7 if not (x + y) % 8 or not (x - y) % 8 else 2.7 if (x + y) % 8 == 1 or (x - y) % 8 == 1 else 1.9)
        noise(t, 14, 0.5)
    elif m == "chalk":
        t.fill(lambda x, y: 2.3); noise(t, 9, -1.0, 3); noise(t, 8, 0.7, 2)
        for x, y in ((3, 9), (12, 4), (8, 13)):
            t.c(x, y, (120, 124, 128)); t.c(x + 1, y, (156, 160, 162))
    elif m == "shale":                                            # yaprak yaprak katman
        t.fill(lambda x, y: (2.4, 1.2, 0.2)[y % 3] if y != 15 else 0.3)
        for y in range(0, 15, 3):
            s = r.randrange(N)
            for i in range(r.randrange(4, 8)):
                t.set(s + i, y, 3.0); t.set(s + i, y + 2, 1.0)
            t.set(r.randrange(N), y, 0.2)
    elif m == "flint":                                            # midye kabuğu kırığı: yay yay parlar
        for y in range(N):
            for x in range(N):
                d = min(math.hypot(((x - a + 8) % N) - 8, ((y - b + 8) % N) - 8) for a, b in ((3, 3), (12, 10)))
                t.set(x, y, (1.5, 2.6, 1.3, 0.8, 2.0, 0.9, 0.5, 0.3, 0.3, 0.3, 0.3, 0.3)[int(d)])
        for x, y in ((2, 2), (3, 2), (11, 9), (12, 9)):
            t.set(x, y, 3.0)
    elif m == "gypsum":                                           # ipeksi dikey lifler
        cols = [2.6, 1.4, 2.2, 3.0, 0.9, 2.4, 1.6, 2.8, 2.0, 0.7, 2.6, 2.2, 3.0, 1.2, 2.4, 1.5]
        t.fill(lambda x, y: cols[x] - (0.5 if (y + x * 5) % 7 == 0 else 0))
    elif m == "conglomerate":
        t.fill(lambda x, y: 0.8); noise(t, 20, 0.5)
        blobs(t, ((176, 88, 70), (206, 188, 156), (112, 124, 134), (152, 136, 82), (228, 222, 210), (94, 110, 92)), 12, (3, 5), (3, 4))
    elif m == "breccia":
        t.fill(lambda x, y: 0.6); noise(t, 16, 0.6)
        blobs(t, ((222, 196, 150), (166, 74, 52), (126, 130, 140), (232, 226, 214), (198, 140, 78)), 10, (4, 6), (4, 5), True)
    elif m == "marble":
        t.fill(lambda x, y: 2.4); noise(t, 12, -0.5, 3)
        veins(t, (170, 172, 188), (204, 206, 218), 2); veins(t, (206, 166, 90), (226, 200, 146), 1)
    elif m == "black_marble":
        t.fill(lambda x, y: 1.1); noise(t, 12, 0.5, 3); veins(t, (236, 236, 240), (150, 150, 160), 3)
    elif m == "green_marble":
        t.fill(lambda x, y: 1.4); noise(t, 18, 0.8, 3); noise(t, 12, -0.8, 2); veins(t, (226, 244, 228), (142, 196, 152), 3)
    elif m == "red_marble":
        t.fill(lambda x, y: 1.6); noise(t, 18, 0.7, 3); noise(t, 10, -0.7, 2); veins(t, (250, 224, 214), (226, 150, 148), 3)
    elif m == "slate":                                            # üst üste kaymış levhalar
        t.fill(lambda x, y: 1.8)
        for y0, x0 in ((0, 0), (4, 6), (8, 2), (12, 9)):
            for x in range(N):
                t.set(x, y0, 2.8); t.set(x, y0 + 3, 0.3)
            for j in range(4):
                t.set(x0, y0 + j, 0.2); t.set(x0 + 1, y0 + j, 2.4)
        noise(t, 10, -0.4, 3)
    elif m == "schist":                                           # eğik pullar, gümüş parıltı
        t.fill(lambda x, y: (2.2, 1.6, 0.6, 1.8)[(x + 2 * y) % 8 // 2])
        for _ in range(12):
            x, y = r.randrange(N), r.randrange(N)
            t.c(x, y, (240, 236, 250)); t.set(x + 1, y, 2.8)
    elif m == "quartzite":
        voronoi(t, 11, 0.9); noise(t, 9, 1.0)
        for x, y in ((3, 4), (11, 2), (7, 10), (13, 13)):
            t.c(x, y, (255, 250, 250))
    elif m == "serpentine":                                       # yılan derisi pulları
        for y in range(N):
            for x in range(N):
                a, b = (x + (4 if (y // 4) % 2 else 0)) % 8, y % 4
                t.set(x, y, 0.1 if a == b or a == 7 - b else 2.7 if 2 < a < 5 and b < 2 else 1.6)
        noise(t, 8, 0.7)
    elif m == "larvikite":                                        # mavi parıldayan iri tane
        voronoi(t, 9, 0.2); noise(t, 8, -0.6, 2)
        for x, y in ((2, 3), (9, 2), (13, 7), (5, 9), (11, 12), (2, 14)):
            t.c(x, y, (128, 186, 246)); t.c(x + 1, y, (92, 142, 206)); t.c(x, y + 1, (74, 116, 176))
    elif m == "syenite":
        t.fill(lambda x, y: 1.7); noise(t, 26, 0.8, 2); noise(t, 16, -0.6, 2)
        for _ in range(11):
            x, y = r.randrange(N), r.randrange(N)
            t.c(x, y, (58, 48, 56)); t.c(x, y + 1, (84, 70, 76))
    elif m == "soapstone":
        t.fill(lambda x, y: 1.9 + 0.7 * math.sin((x + y) / 8.0 * math.pi) + 0.4 * math.sin((x - 2 * y) / 8.0 * math.pi))
        noise(t, 8, -0.7, 3)
    elif m == "eclogite":                                         # kırmızı granat benekleri
        t.fill(lambda x, y: 1.6); noise(t, 24, 0.7, 2); noise(t, 18, -0.7, 2)
        for x, y in ((3, 3), (10, 1), (13, 6), (6, 8), (1, 11), (11, 12), (7, 14)):
            for a, b, c in ((0, 0, (216, 62, 64)), (1, 0, (176, 34, 48)), (0, 1, (176, 34, 48)), (1, 1, (116, 16, 34))):
                t.c(x + a, y + b, c)
