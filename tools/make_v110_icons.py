"""v1.1.0: yeni eşyaların 16×16 ikonları, yeni yaratık/boss/istasyon dokuları (temel paket, assets/sprites).

Mevcut piksel sanatı dokular yeniden renklendirilerek ve birleştirilerek üretilir (aynı görsel dil); rün taşı ve
büyü kitabı ikonları piksel piksel çizilir. Harici kütüphane gerekmez (PNG okuma/yazma saf Python).
Çalıştır: python tools/make_v110_icons.py   (var olan dosyaların üzerine yazmaz; --force ile yazar)"""
import os
import struct
import sys
import zlib

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SPR = os.path.join(ROOT, "assets", "sprites")
sys.path.insert(0, ROOT)
FORCE = "--force" in sys.argv


# ------------------------------------------------------------------ PNG
def read_png(path):
    with open(path, "rb") as f:
        data = f.read()
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    pos = 8
    idat = b""
    w = h = None
    ct = bd = None
    pal = None
    trns = None
    while pos < len(data):
        n, = struct.unpack(">I", data[pos:pos + 4])
        typ = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + n]
        pos += 12 + n
        if typ == b"IHDR":
            w, h, bd, ct, _c, _f, il = struct.unpack(">IIBBBBB", body)
            assert bd == 8 and il == 0, "yalnızca 8 bit, taramasız PNG"
        elif typ == b"PLTE":
            pal = [tuple(body[i:i + 3]) for i in range(0, len(body), 3)]
        elif typ == b"tRNS":
            trns = body
        elif typ == b"IDAT":
            idat += body
    raw = zlib.decompress(idat)
    bpp = {6: 4, 2: 3, 3: 1, 0: 1, 4: 2}[ct]
    stride = w * bpp
    rows = []
    prev = bytearray(stride)
    i = 0
    for _y in range(h):
        ft = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        for x in range(stride):
            a = line[x - bpp] if x >= bpp else 0
            b = prev[x]
            c = prev[x - bpp] if x >= bpp else 0
            if ft == 1:
                line[x] = (line[x] + a) & 255
            elif ft == 2:
                line[x] = (line[x] + b) & 255
            elif ft == 3:
                line[x] = (line[x] + (a + b) // 2) & 255
            elif ft == 4:
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pr = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pr) & 255
        rows.append(line)
        prev = line
    px = []
    for line in rows:
        row = []
        for x in range(w):
            if ct == 6:
                row.append(tuple(line[x * 4:x * 4 + 4]))
            elif ct == 2:
                row.append(tuple(line[x * 3:x * 3 + 3]) + (255,))
            elif ct == 3:
                k = line[x]
                a = trns[k] if trns and k < len(trns) else 255
                row.append(pal[k] + (a,))
            elif ct == 0:
                row.append((line[x],) * 3 + (255,))
            else:
                row.append((line[x * 2],) * 3 + (line[x * 2 + 1],))
        px.append(row)
    return px


def write_png(path, px):
    h = len(px)
    w = len(px[0])
    raw = b"".join(b"\x00" + bytes(c for p in row for c in p) for row in px)

    def chunk(t, b):
        return struct.pack(">I", len(b)) + t + b + struct.pack(">I", zlib.crc32(t + b) & 0xffffffff)
    with open(path, "wb") as f:
        f.write(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)) +
                chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


# ------------------------------------------------------------------ dönüşümler
def blank(w=16, h=16):
    return [[(0, 0, 0, 0)] * w for _ in range(h)]


def tint(px, rgb, k=0.6, keep_dark=True):
    """Parlaklığı koruyarak renge çeker. k: 0 (değişmez) … 1 (tam renk)."""
    out = []
    for row in px:
        r2 = []
        for (r, g, b, a) in row:
            if a == 0:
                r2.append((r, g, b, a))
                continue
            lum = (0.3 * r + 0.59 * g + 0.11 * b) / 255.0
            if keep_dark and lum < 0.16:
                r2.append((r, g, b, a))
                continue
            tr, tg, tb = (int(c * (0.35 + 0.9 * lum)) for c in rgb)
            r2.append((min(255, int(r * (1 - k) + tr * k)), min(255, int(g * (1 - k) + tg * k)),
                       min(255, int(b * (1 - k) + tb * k)), a))
        out.append(r2)
    return out


def scale(px, f):
    h, w = len(px), len(px[0])
    out = blank(w, h)
    nw, nh = max(1, int(w * f)), max(1, int(h * f))
    ox, oy = (w - nw) // 2, (h - nh) // 2
    for y in range(nh):
        for x in range(nw):
            out[oy + y][ox + x] = px[min(h - 1, int(y / f))][min(w - 1, int(x / f))]
    return out


def shift(px, dx, dy):
    h, w = len(px), len(px[0])
    out = blank(w, h)
    for y in range(h):
        for x in range(w):
            sx, sy = x - dx, y - dy
            if 0 <= sx < w and 0 <= sy < h:
                out[y][x] = px[sy][sx]
    return out


def mirror(px):
    return [list(reversed(r)) for r in px]


def over(base, top):
    out = [list(r) for r in base]
    for y, row in enumerate(top):
        for x, p in enumerate(row):
            if p[3] > 0:
                out[y][x] = p
    return out


def outline(px, rgb=(20, 14, 10), glow=None):
    """Boşluklara 1 px dış hat; glow verilirse renkli parıltı."""
    h, w = len(px), len(px[0])
    out = [list(r) for r in px]
    for y in range(h):
        for x in range(w):
            if px[y][x][3]:
                continue
            for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and px[ny][nx][3] > 0:
                    out[y][x] = (glow or rgb) + ((150,) if glow else (255,))
                    break
    return out


def bolder(px):
    """Ağır sürüm: dolu pikselleri sağa/aşağı bir kez daha çizer (kalın)."""
    darker = tint(px, (60, 60, 70), 0.35)
    return over(shift(darker, 1, 1), px)


# ------------------------------------------------------------------ piksel çizimler
def rune_icon(color, tier):
    px = blank()
    stone, dark, light = (120, 116, 128, 255), (60, 56, 70, 255), (168, 164, 176, 255)
    for y in range(2, 14):
        for x in range(4, 12):
            px[y][x] = stone
    for x in range(4, 12):
        px[2][x] = light
        px[13][x] = dark
    for y in range(2, 14):
        px[y][3] = (40, 34, 44, 255)
        px[y][12] = (40, 34, 44, 255)
    for x in range(3, 13):
        px[1][x] = (40, 34, 44, 255)
        px[14][x] = (40, 34, 44, 255)
    c = tuple(color) + (255,)
    for (x, y) in ((7, 4), (8, 4), (6, 5), (9, 5), (7, 6), (8, 6), (7, 7), (8, 7), (6, 8), (9, 8), (7, 9), (8, 9)):
        px[y][x] = c
    for k in range(tier):
        px[11][5 + k * 2] = (255, 230, 120, 255)
    return px


def book_icon(color, master):
    px = blank()
    c = tuple(color) + (255,)
    d = tuple(int(v * 0.55) for v in color) + (255,)
    edge = (40, 26, 18, 255)
    for y in range(2, 14):
        for x in range(3, 13):
            px[y][x] = c
        px[y][3] = d
        px[y][4] = d
    for x in range(3, 13):
        px[1][x] = edge
        px[14][x] = edge
    for y in range(1, 15):
        px[y][2] = edge
        px[y][13] = edge
    for y in range(3, 13):
        px[y][12] = (236, 228, 204, 255)
    gold = (240, 200, 90, 255)
    for (x, y) in ((8, 6), (7, 7), (8, 7), (9, 7), (8, 8)):
        px[y][x] = gold if master else (250, 245, 230, 255)
    if master:
        for x in range(5, 12):
            px[3][x] = gold
            px[12][x] = gold
    return px


# ------------------------------------------------------------------ üretim
def load(name):
    p = os.path.join(SPR, name + ".png")
    return read_png(p) if os.path.exists(p) else None


def save(name, px):
    p = os.path.join(SPR, name + ".png")
    if os.path.exists(p) and not FORCE:
        return False
    write_png(p, px)
    return True


def main():
    import game.game_state  # noqa: F401  (v110 kayıtları)
    from game.items import ITEMS
    from game.v110 import arms as A, potions as P, runes as R, spells as SP, elements as E, enemies as EN
    made = 0
    MATC = {"bronze": (205, 127, 50), "steel": (190, 200, 215), "silver": (225, 230, 240), "crystal": (190, 140, 255),
            "star": (255, 225, 120), "copper": (210, 120, 70), "iron": (150, 150, 160), "gold": (250, 205, 70),
            "diamond": (200, 245, 255), "emerald": (70, 200, 110), "ruby": (230, 60, 70), "sapphire": (70, 110, 235),
            "storm": (240, 230, 90), "tide": (60, 160, 220), "amethyst": (170, 90, 220), "obsidian": (70, 50, 90),
            "starstone": (255, 230, 150), "nomad": (220, 190, 130), "polar": (230, 240, 250), "jungle": (90, 150, 60),
            "wyrm": (220, 90, 40), "wood": (150, 100, 55), "leather": (150, 100, 60)}
    ELC = {k: tuple(int(c * 255) for c in v) for k, v in E.COLORS.items()}

    def put(iid, px):
        nonlocal made
        if px is not None and save("icon_" + iid, px):
            made += 1

    base_of = {"heavy_sword": ("sword", bolder), "dual_daggers": ("dagger", None), "hand_axe": ("war_axe", None),
               "two_hand_axe": ("war_axe", None), "long_spear": ("spear", None), "light_hammer": ("hammer", None)}
    for mat in ("bronze", "steel", "silver", "crystal", "star"):
        for wt, (b, fn) in base_of.items():
            src = load("icon_%s_%s" % (mat, b)) or load("icon_steel_%s" % b)
            if src is None:
                continue
            if wt == "heavy_sword":
                px = bolder(src)
            elif wt == "dual_daggers":
                px = over(shift(src, -2, 0), shift(mirror(src), 2, 0))
            elif wt == "hand_axe":
                px = scale(src, 0.75)
            elif wt == "two_hand_axe":
                px = over(src, mirror(src))
            elif wt == "long_spear":
                px = over(shift(src, -2, 2), src)
            else:
                px = scale(src, 0.78)
            put("%s_%s" % (mat, wt), px)
    rng = {"short_bow": ("icon_wood_bow", (170, 120, 70), 0.3, 0.82), "long_bow": ("icon_wood_bow", (110, 70, 40), 0.4, 1),
           "light_crossbow": ("icon_steel_crossbow", (200, 200, 210), 0.3, 0.85),
           "heavy_crossbow": ("icon_steel_crossbow", (90, 90, 100), 0.45, 1),
           "repeater": ("icon_steel_crossbow", (210, 140, 70), 0.5, 1), "rune_wand": ("icon_crystal_staff",
                                                                             (170, 200, 255), 0.5, 0.8),
           "elemental_bow": ("icon_composite_bow", (190, 110, 240), 0.55, 1),
           "throwing_knife": ("icon_steel_dagger", (210, 215, 225), 0.2, 0.68),
           "throwing_axe": ("icon_steel_axe", (180, 180, 190), 0.2, 0.7)}
    for iid, (src, col, k, f) in rng.items():
        s = load(src)
        if s is not None:
            px = tint(s, col, k)
            if f != 1:
                px = scale(px, f)
            if iid in ("heavy_crossbow", "long_bow"):
                px = bolder(px)
            put(iid, px)
    arrow, bolt = load("icon_arrow"), load("icon_bolt")
    AC = {"pierce_arrow": (170, 190, 220), "heavy_arrow": (90, 60, 40), "fire_arrow": ELC["fire"],
          "ice_arrow": ELC["ice"], "poison_arrow": (90, 200, 70), "storm_arrow": ELC["lightning"],
          "thorn_arrow": (110, 150, 60), "crystal_arrow": ELC["crystal"], "rune_arrow": (180, 200, 255),
          "obsidian_arrow": (70, 50, 90), "frost_shard_arrow": (200, 240, 255), "pierce_bolt": (170, 190, 220),
          "frost_bolt": ELC["ice"], "fire_bolt": ELC["fire"]}
    for iid, col in AC.items():
        s = bolt if iid.endswith("_bolt") else arrow
        if s is not None:
            px = tint(s, col, 0.6)
            put(iid, bolder(px) if iid in ("heavy_arrow",) else px)
    for iid, sd in A.NEW_SHIELDS.items():
        src = load("icon_crystal_shield" if iid in ("rune_shield",) else
                   "icon_wood_shield" if iid in ("leather_shield", "desert_shield", "jungle_shield") else
                   "icon_steel_shield")
        col = {"fire_shield": ELC["fire"], "frost_shield": ELC["ice"], "storm_shield": ELC["lightning"],
               "desert_shield": (220, 190, 130), "jungle_shield": (90, 150, 60), "leather_shield": (150, 100, 60),
               "rune_shield": (180, 200, 255)}.get(iid, MATC.get(sd.get("mat"), (180, 180, 180)))
        if src is not None:
            put(iid, tint(src, col, 0.55))
    piece_src = {"light": "leather", "medium": "steel", "heavy": "steel", "mage": "leather", "elemental": "steel",
                 "crystal": "crystal", "rune": "star", "biome": "leather"}
    for sid, row in A.NEW_ARMOR_SETS.items():
        cls = row[1]
        for pk in A.PIECE_IDS:
            iid = "%s_%s" % (sid, pk)
            if iid not in ITEMS or os.path.exists(os.path.join(SPR, "icon_%s.png" % iid)) and not FORCE:
                continue
            src = load("icon_%s_%s" % (piece_src[cls], pk))
            if src is None:
                continue
            px = tint(src, MATC.get(sid, (200, 200, 200)), 0.6)
            if cls == "heavy":
                px = bolder(px)
            put(iid, px)
    for iid, b in A.BIOME_WEAPONS.items():
        sub = b["sub"]
        src = load("icon_steel_%s" % sub) or load("icon_steel_%s" % base_of.get(sub, (sub,))[0])
        if src is None:
            continue
        col = ELC.get((b.get("el") or ("crystal", 0))[0], (200, 200, 200))
        if iid.startswith("rune_"):
            col = (180, 200, 255)
        if iid == "jungle_machete":
            col = (90, 150, 60)
        put(iid, tint(src, col, 0.5))
    uq = {"ember_fang": ("icon_obsidian_dagger", ELC["fire"]), "stoneheart": ("icon_steel_shield", (150, 140, 130)),
          "silk_whisper": ("icon_composite_bow", (220, 230, 240)), "warden_staff": ("icon_star_staff", (200, 120, 255))}
    for iid, (src, col) in uq.items():
        s = load(src)
        if s is not None:
            put(iid, outline(tint(s, col, 0.55), glow=(255, 90, 90)))
    hp = load("icon_health_potion")
    PC = {"mana_potion": (80, 110, 240), "greater_mana_potion": (60, 70, 220), "greater_health_potion": (220, 30, 60),
          "mana_tonic": (140, 120, 255), "endurance_potion": (250, 220, 60), "guard_potion": (160, 160, 175),
          "speed_potion": (120, 230, 200), "fire_ward": ELC["fire"], "frost_ward": ELC["ice"],
          "storm_ward": ELC["lightning"], "shadow_ward": ELC["dark"], "prismatic_ward": (240, 200, 255),
          "purifying_draught": (250, 250, 235), "arcane_elixir": ELC["crystal"]}
    for iid, col in PC.items():
        if hp is not None:
            px = tint(hp, col, 0.7)
            put(iid, bolder(px) if iid.startswith("greater") else px)
    put("blank_rune", rune_icon((150, 145, 160), 0))
    for rtype, rd in R.RUNES.items():
        col = ELC.get(rd.get("elem"), {"power": (230, 70, 60), "defense": (160, 170, 190), "mana": (120, 120, 255),
                                         "durability": (210, 170, 90)}.get(rtype, (230, 230, 230)))
        for tier in (1, 2, 3):
            put(R.rune_item(rtype, tier), rune_icon(col, tier))
    scroll = load("icon_recipe_scroll")
    for sc, sd in SP.SCHOOLS.items():
        col = ELC.get(sc, (200, 200, 200))
        put("spellbook_" + sc, book_icon(col, False))
        put("grimoire_" + sc, book_icon(col, True))
        for sid in SP.spells_of(sc):
            if scroll is not None:
                put("scroll_" + sid, tint(scroll, col, 0.45))
    if scroll is not None:
        put("ancient_scroll", tint(scroll, (170, 140, 90), 0.5))
    alch, ct, shrine = load("alchemy"), load("icon_alchemy"), load("fire_shrine")
    if alch is not None and save("arcane_desk", tint(alch, (150, 100, 230), 0.5)):
        made += 1
    if ct is not None:
        put("arcane_desk", tint(ct, (150, 100, 230), 0.5))
    if shrine is not None and save("element_altar", tint(shrine, (170, 130, 255), 0.55)):
        made += 1
    if shrine is not None:
        put("element_altar", scale(tint(shrine, (170, 130, 255), 0.55), 16.0 / max(len(shrine), len(shrine[0]))))
    CC = {"ember_imp": (255, 90, 30), "frost_wisp": (170, 230, 255), "storm_lizard": (240, 220, 70),
          "thorn_crawler": (90, 170, 60), "shade_stalker": (55, 35, 95), "crystal_sentinel": (180, 120, 255),
          "marsh_wraith": (80, 170, 160)}
    for k, sp in EN.NEW_SPECS.items():
        for fr in (0, 1):
            s = load("%s_%d" % (sp["base"], fr))
            if s is not None and save("%s_%d" % (k, fr), tint(s, CC[k], 0.85 if k == "shade_stalker" else 0.65)):
                made += 1
    for fr in (0, 1):
        s = load("boss_golem_%d" % fr)
        if s is not None and save("boss_warden_%d" % fr, outline(tint(s, (150, 120, 255), 0.6), glow=(255, 220, 120))):
            made += 1
    missing = [i for i, d in ITEMS.items() if not os.path.exists(os.path.join(SPR, "icon_%s.png" % i))]
    print("üretilen: %d dosya · ikonu olmayan eşya: %d" % (made, len(missing)))
    if missing:
        print(" ", ", ".join(sorted(missing)[:60]))


if __name__ == "__main__":
    main()
