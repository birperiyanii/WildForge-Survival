"""1.0.0.4 diyar ekipmanının çizimi: karakter üstünde zırh, silah türüne göre saldırı animasyonu, mermiler, büyü
alanları, yardımcılar, gizlenme ve algı işaretleri. Dokular: assets/fx/{armor24,arms24,shots24,minions24}.png
(tools/make_v1040_armor.py, make_v1040_minions.py)."""
import math
import os

from game.v110 import elements as E
from game.v1040 import gear24 as D
from game.v1040 import gear24_reg as RG
from game.v1040.spells24 import MINIONS
from game.v1043.look43 import SETS43B

TILE = 32
PS = 2
SHAPES = ("arrow", "bolt", "shard", "orb", "stone", "ball", "slash", "star")
_sheet = {}
_reg = {}
SET_ROW = {g["armor"]["id"]: j for j, g in enumerate(D.GEAR.values())}
WPN_ROW = {w["id"]: j for j, w in enumerate(w for g in D.GEAR.values() for w in g["weapons"])}
MIN_ROW = {k: j for j, k in enumerate(MINIONS)}
# 1.0.0.4.3: 7 maden silahı ve özel silahlar (tools/make_v1043_gear.py) → satır, vuruş biçimi, element
METALS43 = ("copper", "iron", "gold", "amethyst", "diamond", "emerald", "star")
_SPEC43 = {"copper_hook_spear": "spear", "iron_flail": "chain", "gold_dual_daggers": "dual_daggers",
           "amethyst_scythe": "scythe", "diamond_war_axe": "war_axe", "emerald_bow": "bow", "star_heavy_sword": "heavy_sword",
           "scattergun": "blaster", "flame_whip": "chain"}
ARMS43 = {m + "_" + p: t for m in METALS43 for p, t in (("sword", "sword"), ("halberd", "war_axe"), ("hammer", "hammer"))}
ARMS43.update(_SPEC43)
ROW43 = {k: j for j, k in enumerate(ARMS43)}
EL43 = {"flame_whip": "fire", "emerald_bow": "nature"}
DIRS = {"down": 0, "up": 1, "left": 2, "right": 3}
PROJ = {"bow": "arrow", "crossbow": "bolt", "sling": "stone", "blaster": "ball", "staff": "orb", "orb": "orb"}
DUR = {"dagger": 0.2, "dual_daggers": 0.24, "claws": 0.22, "hammer": 0.36, "heavy_sword": 0.32, "two_hand_axe": 0.34,
       "scythe": 0.34, "chain": 0.34, "tome": 0.5, "totem": 0.5, "staff": 0.34, "orb": 0.34}


def _tex(name):
    t = _sheet.get(name)
    if t is None and "#" in name:                        # sayfanın kadın bedenine oturan (#f) ya da boyanacak gri (#g) hâli
        from .v1043_look import sheet_variant
        t = _sheet[name] = sheet_variant(name)
    if t is None:
        from kivy.core.image import Image as CoreImage
        p = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "fx", name + ".png")
        t = CoreImage(p).texture
        t.mag_filter = t.min_filter = "nearest"
        _sheet[name] = t
    return t


def cell(name, col, row, w, h):
    k = (name, col, row)
    r = _reg.get(k)
    if r is None:
        t = _tex(name)
        r = _reg[k] = t.get_region(col * w, t.height - (row + 1) * h, w, h)
    return r


def ang16(x, y):
    return int(round(math.atan2(y, x) / (math.pi / 8))) % 16


def elc(el):
    return E.COLORS.get(E.norm(el) if el else "physical", (0.9, 0.9, 0.9))


# ------------------------------------------------------------------ zırh
def has_layer(item):
    from game.items import ITEMS
    k = ITEMS.get(item, {}).get("set_key")
    return k in SET_ROW or k in METALS43 or k in SETS43B


def armor_layer(r, pool, slot, slot_item, p, f, rgba, x, by):
    """Diyar zırhının katmanını çizer; bu setlerden değilse False (eski çizim sürer)."""
    from game.items import ITEMS
    k = ITEMS.get(slot_item[0], {}).get("set_key")
    row, sheet = SET_ROW.get(k), "armor24"
    if row is None:
        if k in SETS43B:                                 # 1.0.0.4.3: eskiden giyilince görünmeyen 8 takım
            row, sheet = SETS43B.index(k), "armor43b"
        elif k in METALS43:
            row, sheet = METALS43.index(k), "armor43"
        else:
            return False
    part = {"head": 0, "chest": 1, "legs": 2}[slot]
    from .v1037_liquids import tint, _meta_dye
    dye = _meta_dye(slot_item)
    if (getattr(p if hasattr(p, "look") else r.game, "look", None) or {}).get("gender") == "female":
        sheet += "#f"
    if dye and sheet.startswith("armor43b"):
        sheet += "#g"
    t = cell(sheet, part * 12 + DIRS.get(p.dir, 0) * 3 + (f if part else 0), row, 16, 28)
    pool.draw(t, round((x - 16) / PS) * PS, by, 32, 56, tint(rgba, dye) if dye else rgba)
    return True


# ------------------------------------------------------------------ saldırı animasyonu
def anim_of(g, remote=False):
    """(silah, tür, ilerleme 0..1) ya da None."""
    it = g.selected_item()
    w = RG.WEAPONS.get(it)
    if w is None:
        ty = ARMS43.get(it)
        if ty is None:
            return None
        t = getattr(g, "attack_anim", 0.0)
        if not remote:
            s0 = getattr(g, "_anim43", None)
            if t > 0 and (s0 is None or t > s0[1]):
                s0 = g._anim43 = [g.play_time, t]
            elif s0 is not None:
                s0[1] = t
            k = (g.play_time - s0[0]) / DUR.get(ty, 0.28) if s0 else 1.0
        else:
            k = 1.0 - t / 0.18 if t > 0 else 1.0
        return (it, {"id": it, "type": ty, "el": EL43.get(it)}, k) if 0 <= k < 1 else None
    a = getattr(g, "anim24", None)
    if a:
        d = DUR.get(a[0], 0.28)
        k = (g.play_time - a[1]) / d
        if 0 <= k < 1:
            return it, w, k
    t = getattr(g, "attack_anim", 0.0)
    if remote and t > 0:
        return it, w, max(0.0, min(0.99, 1.0 - t / 0.18))
    return None


def _arm(pool, it, x, y, ang, a=1.0, size=44, rgb=(1, 1, 1)):
    t = cell("arms43", ang % 16, ROW43[it], 24, 24) if it in ROW43 else cell("arms24", ang % 16, WPN_ROW[it], 24, 24)
    pool.draw(t, round(x - size / 2), round(y - size / 2), size, size, (rgb[0], rgb[1], rgb[2], a))


def _shot(pool, shape, x, y, ang, c, a=1.0, size=30):
    pool.draw(cell("shots24", ang % 16, SHAPES.index(shape), 16, 16), x - size / 2, y - size / 2, size, size,
              (min(1, c[0] * 1.15 + 0.08), min(1, c[1] * 1.15 + 0.08), min(1, c[2] * 1.15 + 0.08), a))


def draw_attack(r, pool, p, an):
    it, w, k = an
    ty = w["type"]
    fx, fy = p.facing
    base = ang16(fx, fy)
    c = elc(w["el"])
    ox, oy = p.x, p.y + 6
    wh = r.sprites.white
    th = math.atan2(fy, fx)

    def at(dist, da=0.0):
        return ox + math.cos(th + da) * dist, oy + math.sin(th + da) * dist * 0.85

    def trail(rad, a0, a1, n=5, size=26):
        for i in range(n):
            q = a0 + (a1 - a0) * i / float(n)
            x, y = at(rad, q)
            _shot(pool, "slash", x, y, base + int(round(q / (math.pi / 8))), c, 0.18 + 0.55 * (i + 1) / n, size)
    if ty in ("sword", "light_hammer", "hand_axe", "guard_blade"):
        s = 1.15 - 2.3 * min(1.0, k * 1.35)
        trail(30, 1.15, s, 4)
        x, y = at(24, s)
        _arm(pool, it, x, y, base + int(round(s / (math.pi / 8))))
        if ty == "guard_blade" and k > 0.6:
            x, y = at(20)
            _shot(pool, "slash", x, y, base, (0.8, 0.9, 1.0), 1.0 - k, 40)
    elif ty in ("heavy_sword", "war_axe", "scythe"):
        wide = 2.3 if ty == "scythe" else 1.7
        e = min(1.0, max(0.0, (k - 0.18) / 0.6))
        s = wide - 2 * wide * e * e * (3 - 2 * e)
        trail(38 if ty == "scythe" else 34, wide, s, 8, 32)
        x, y = at(30, s)
        _arm(pool, it, x, y, base + int(round(s / (math.pi / 8))), size=56)
    elif ty in ("hammer", "two_hand_axe"):
        if k < 0.45:                                          # kaldırır
            s = k / 0.45
            _arm(pool, it, ox - fx * 8 * s, oy + 16 + 14 * s, 4, size=56)
        else:                                                 # indirir, yer sarsılır
            s = min(1.0, (k - 0.45) / 0.2)
            x, y = at(12 + 18 * s)
            _arm(pool, it, x, y - 4 * s, base, size=56)
            if s >= 1:
                q = (k - 0.65) / 0.35
                for i in range(8):
                    a = i * math.pi / 4
                    pool.draw(wh, x + math.cos(a) * (8 + 26 * q) - 2, y - 8 + math.sin(a) * (5 + 15 * q) - 2, 5, 5,
                              (c[0], c[1], c[2], 0.9 * (1 - q)))
    elif ty in ("dagger", "dual_daggers"):
        for n, da in enumerate((0.35, -0.35) if ty == "dual_daggers" else (0.0,)):
            q = (k * 2 + n * 0.5) % 1.0
            s = math.sin(q * math.pi)
            x, y = at(12 + 20 * s, da)
            _shot(pool, "shard", x + fx * 14, y + fy * 12, base, c, 0.7 * s, 26)
            _arm(pool, it, x, y, base, size=36)
    elif ty == "claws":
        s = 0.9 - 1.8 * min(1.0, k * 1.3)
        for n in range(3):
            x, y = at(22 + n * 7, s * 0.9)
            _shot(pool, "slash", x, y, base + int(round(s / (math.pi / 8))), c, 0.95 - 0.5 * k, 22)
        x, y = at(16, s)
        _arm(pool, it, x, y, base, size=34)
    elif ty in ("spear", "long_spear"):
        s = math.sin(min(1.0, k * 1.15) * math.pi)
        reach = 46 if ty == "long_spear" else 32
        x, y = at(8 + reach * s)
        for i in range(3):
            xx, yy = at(8 + reach * s * (0.45 + 0.2 * i))
            pool.draw(wh, xx - 2, yy - 2, 4, 4, (c[0], c[1], c[2], 0.35 * s))
        _arm(pool, it, x, y, base, size=52)
        if s > 0.8:
            xx, yy = at(8 + reach * s + 24)
            _shot(pool, "shard", xx, yy, base, c, 0.9, 24)
    elif ty == "chain":
        s = math.sin(k * math.pi)
        sw = 0.5 * math.cos(k * math.pi)
        n = 7
        for i in range(n):
            x, y = at(78 * s * (i + 1) / (n + 1.0), sw * (i + 1) / n)
            pool.draw(wh, x - 2.5, y - 2.5, 5, 5, (0.22, 0.2, 0.24, 1))
            pool.draw(wh, x - 1.5, y - 1.5, 3, 3, (0.72, 0.72, 0.78, 1))
        x, y = at(78 * s, sw)
        _arm(pool, it, x, y, base + int(k * 24), size=42)
    elif ty in ("bow", "crossbow", "blaster", "sling", "thrown_set", "javelin", "boomerang"):
        back = 7 * math.sin(k * math.pi)
        x, y = at(20 - back)
        if ty in ("thrown_set", "javelin", "boomerang"):
            if k < 0.4:
                _arm(pool, it, ox - fx * 10, oy + 14, base, 1.0 - k, 40)
        elif ty == "sling":
            _arm(pool, it, ox + math.cos(k * 14) * 12, oy + 16 + math.sin(k * 14) * 8, int(k * 32), size=36)
        else:
            _arm(pool, it, x, y, base, size=46)
            if ty == "blaster" and k < 0.4:
                xx, yy = at(46)
                _shot(pool, "star", xx, yy, int(k * 20), (1.0, 0.86, 0.45), 1.0 - k * 2, 38)
    elif ty in ("staff", "orb"):
        s = math.sin(k * math.pi)
        if ty == "staff":
            x, y = ox + fx * 12, oy + 14 + 6 * s
            _arm(pool, it, x, y, 4 if abs(fy) > abs(fx) else (3 if fx > 0 else 5), size=48)
            gx, gy = x + fx * 6, y + 22
        else:
            gx, gy = at(20 + 10 * s)
            _arm(pool, it, gx, gy, 2, size=40)
        for i in range(6):
            a = i * math.pi / 3 + k * 6
            pool.draw(wh, gx + math.cos(a) * (6 + 14 * s) - 2, gy + math.sin(a) * (6 + 14 * s) - 2, 4, 4,
                      (c[0], c[1], c[2], 0.9 * (1 - k)))
    elif ty in ("tome", "totem"):
        s = math.sin(min(1.0, k * 1.4) * math.pi / 2)
        if ty == "tome":
            _arm(pool, it, ox + fx * 14, oy + 18 + 6 * s, 2, size=42)
            for i in range(8):                                # sayfalardan yükselen harfler
                q = (k + i * 0.125) % 1.0
                pool.draw(wh, ox + fx * 14 + math.sin(i * 2.4 + k * 5) * 14 - 2, oy + 24 + q * 34, 3, 4,
                          (c[0], c[1], c[2], 0.95 * (1 - q)))
        else:
            _arm(pool, it, ox + fx * 26, oy + 30 - 26 * s, 2, size=44)
        for i in range(12):
            a = i * math.pi / 6 + k * 2
            pool.draw(wh, ox + math.cos(a) * 24 * s - 2, p.y - 6 + math.sin(a) * 12 * s - 2, 4, 4,
                      (c[0], c[1], c[2], 0.85 * (1 - k)))


# ------------------------------------------------------------------ mermiler
def draw_shot(r, xp, pr):
    """Oyuncunun fırlattığı her şey. True: çizildi."""
    if pr.get("zone"):
        draw_zone(r, xp, pr)
        return True
    if pr.get("delay", 0) > 0:
        return True
    k = pr["kind"]
    g = r.game
    x, y = pr["x"], pr["y"] + 8
    a = ang16(pr["vx"], pr["vy"])
    if k.startswith("w24_"):
        ty = k[4:]
        it = pr.get("it")
        c = elc(pr.get("el"))
        if ty in ("boomerang", "javelin", "thrown_set") and it in WPN_ROW:
            spin = int(g.play_time * 34) if ty != "javelin" else a
            _arm(xp, it, x, y, spin, size=44 if ty != "thrown_set" else 30)
            return True
        shape = PROJ.get(ty, "shard")
        if it == "star_cannon":
            shape, a = "star", int(g.play_time * 24)
        if ty == "sling":
            a = int(g.play_time * 24)
            c = (0.62, 0.46, 0.32) if it == "mud_sling" else (0.72, 0.7, 0.68)
        if pr.get("el") is None and ty in ("bow", "crossbow"):
            c = (0.78, 0.62, 0.42)
        if pr.get("el") and r.show_effects:
            L = math.hypot(pr["vx"], pr["vy"]) or 1.0
            for i in range(1, 4):
                xp.draw(r.sprites.white, x - pr["vx"] / L * 9 * i - 2, y - pr["vy"] / L * 9 * i - 2, 4, 4,
                        (c[0], c[1], c[2], 0.6 - 0.16 * i))
        _shot(xp, shape, x, y, a, c, 1.0, 34 if ty != "orb" else 38)
        return True
    if k.startswith(("shard_", "spell_")):
        el = k.split("_", 1)[1]
        c = elc(el)
        if r.show_effects:
            L = math.hypot(pr["vx"], pr["vy"]) or 1.0
            for i in range(1, 4):
                xp.draw(r.sprites.white, x - pr["vx"] / L * 8 * i - 2, y - pr["vy"] / L * 8 * i - 2, 4, 4,
                        (c[0], c[1], c[2], 0.55 - 0.15 * i))
        _shot(xp, "shard" if k[1] == "h" else "orb", x, y, a, c, 1.0, 26 if k[1] == "h" else 32)
        return True
    if k in ("arrow", "bolt", "knife", "spell"):
        d = pr.get("drop")
        if d:
            t = r.sprites.icons.get(d)
            if t is not None:
                xp.draw(t, x - 10, y - 10, 20, 20, (1, 1, 1, 1), flip=pr["vx"] < 0)
                return True
        st = pr.get("st") or {}
        el = max(st.get("elem") or {}, key=lambda e: st["elem"][e], default=None)
        _shot(xp, {"arrow": "arrow", "bolt": "bolt", "spell": "orb"}.get(k, "shard"), x, y, a,
              elc(el) if el else (0.78, 0.62, 0.42), 1.0, 32)
        return True
    return False


RISE = ("fire", "light", "nature", "arcane", "crystal", "spirit")
FALL = ("ice", "toxin", "water", "lightning")


def draw_zone(r, xp, z):
    g = r.game
    t = g.play_time
    el = z["el"] if "el" in z else z["kind"][5:]
    c = elc(el)
    x, y, R = z["x"], z["y"], z["r"]
    T = z.get("T") or 4.0
    left = z.get("t", 1.0)
    k = max(0.0, min(1.0, left / 0.6, (T - left) / 0.3 + 0.15))
    circ = r.sprites.tex.get("zone_circle")
    if circ is not None:
        q = 1.0 + 0.03 * math.sin(t * 3)
        xp.draw(circ, x - R * q, y - R * q * 0.8, R * 2 * q, R * 1.6 * q, (c[0], c[1], c[2], 0.26 * k))
        xp.draw(circ, x - R * 0.6, y - R * 0.48, R * 1.2, R * 0.96, (c[0], c[1], c[2], 0.16 * k))
    wh = r.sprites.white
    n = (10 if r.quality == "low" else 20) if r.show_effects else 6
    seed = int(x * 3 + y * 7) & 255
    for i in range(n):
        h = (i * 73 + seed * 31) % 997 / 997.0
        h2 = (i * 151 + seed * 17) % 991 / 991.0
        a, d = h * math.tau, math.sqrt(h2) * R * 0.94
        px, py = x + math.cos(a) * d, y + math.sin(a) * d * 0.8
        ph = (t * (0.7 + 0.5 * h2) + h) % 1.0
        al = k * math.sin(ph * math.pi)
        if z.get("swirl") or el == "wind":
            a += t * 3.2
            px, py = x + math.cos(a) * d, y + math.sin(a) * d * 0.8 + (i % 3) * 10
            _shot(xp, "shard", px, py, ang16(-math.sin(a), math.cos(a)), c, 0.85 * k, 18)
        elif el in RISE:
            _shot(xp, "star" if el in ("light", "arcane") else "shard", px, py + ph * 30, 4 if el != "light" else int(t * 9 + i),
                  c, al, 16 if el != "fire" else 22)
        elif el in FALL:
            sz = (3, 12) if el != "ice" else (4, 4)
            xx = px + (math.sin(t * 2 + i) * 6 if el == "ice" else 0)
            xp.draw(wh, xx, py + (1 - ph) * 62, sz[0], sz[1], (c[0] * 0.6 + 0.4, c[1] * 0.6 + 0.4, c[2] * 0.6 + 0.4, 0.9 * al))
            if ph > 0.85:
                xp.draw(wh, px - 5, py, 12, 2, (c[0], c[1], c[2], 0.8 * k))
        else:                                                 # karanlık, toprak: ağır ağır dönen sis ve toz
            rr = 12 + 16 * h
            if circ is not None:
                xp.draw(circ, px - rr + math.sin(t + i) * 8, py - rr * 0.7 + ph * 6, rr * 2, rr * 1.4,
                        (c[0] * 0.5, c[1] * 0.5, c[2] * 0.5, 0.3 * k))
    if z.get("heal"):
        for i in range(5):
            ph = (t * 0.6 + i * 0.2) % 1.0
            px, py = x + math.cos(i * 2.4) * R * 0.55, y + math.sin(i * 2.4) * R * 0.4 + ph * 34
            al = k * math.sin(ph * math.pi)
            xp.draw(wh, px - 1.5, py - 5, 3, 10, (0.5, 1.0, 0.5, al))
            xp.draw(wh, px - 5, py - 1.5, 10, 3, (0.5, 1.0, 0.5, al))


# ------------------------------------------------------------------ halkalar, şimşekler, düşen yıldız, yardımcılar
def draw_over(r, xp):
    g = r.game
    t = g.play_time
    wh = r.sprites.white
    for x, y, R, el, t0 in g.__dict__.get("rings24", ()):
        k = (t - t0) / 0.35
        if 0 <= k < 1:
            c = elc(el)
            n = max(12, int(R / 5))
            for i in range(n):
                a = i * math.tau / n
                rr = R * (0.25 + 0.75 * k)
                s = 6 * (1 - k) + 2
                xp.draw(wh, x + math.cos(a) * rr - s / 2, y + math.sin(a) * rr * 0.8 - s / 2, s, s, (c[0], c[1], c[2], 1 - k))
    for x0, y0, x1, y1, el, t0 in g.__dict__.get("lines24", ()):
        k = (t - t0) / 0.25
        if 0 <= k < 1:
            c = elc(el)
            L = math.hypot(x1 - x0, y1 - y0)
            n = max(3, int(L / 6))
            nx, ny = -(y1 - y0) / (L or 1), (x1 - x0) / (L or 1)
            for i in range(n + 1):
                q = i / float(n)
                j = math.sin(i * 2.9 + int(t * 30)) * 7 * math.sin(q * math.pi)
                xp.draw(wh, x0 + (x1 - x0) * q + nx * j - 2, y0 + (y1 - y0) * q + ny * j + 6, 4, 4,
                        (c[0], c[1], c[2], 1 - k * 0.7))
    for x, y, t0 in g.__dict__.get("falls24", ()):
        k = (t - t0) / 0.45
        if 0 <= k < 1:
            px, py = x + 120 * (1 - k), y + 260 * (1 - k)
            for i in range(6):
                xp.draw(wh, px + i * 7 - 4, py + i * 15 - 4, 8 - i, 8 - i, (1.0, 0.75, 0.4, 0.8 - i * 0.12))
            _shot(xp, "star", px, py, int(t * 30), (1.0, 0.86, 0.6), 1.0, 40)
    for a in g.animals.animals:                              # işaretli ve cana bakılan hedefler
        if getattr(a, "mark24", 0.0) > t:
            c = elc("spirit")
            for i in range(4):
                q = i * math.pi / 2 + t * 2
                xp.draw(wh, a.x + math.cos(q) * (a.radius + 10) - 3, a.y + math.sin(q) * (a.radius + 7) - 3, 6, 6, (c[0], c[1], c[2], 0.9))
        if getattr(a, "show_hp", 0.0) > t and a.alive:
            h = max(0.0, min(1.0, a.hp / float(a.max_hp or 1)))
            tx_ = r._animal_tex(a, 0)                     # çubuk her canlının başının üstünde
            yy = a.y - a.radius + tx_.height * PS * getattr(a, "size_k", 1.0) / r._dk(tx_) + 3
            xp.draw(wh, a.x - 16, yy, 32, 5, (0.08, 0.06, 0.1, 0.9))
            xp.draw(wh, a.x - 15, yy + 1, 30 * h, 3, (0.62, 0.92, 0.95, 1))
    if not hasattr(g, "st24"):
        return
    s = g.g24 or {}
    p = g.player
    if s.get("absorb", 0) > 0 or s.get("fly", 0) > 0:
        c = elc("arcane") if s.get("absorb", 0) > 0 else elc("wind")
        for i in range(10):
            q = i * math.tau / 10 + t * 3
            xp.draw(wh, p.x + math.cos(q) * 22 - 2, p.y + 8 + math.sin(q) * (16 if s.get("absorb", 0) > 0 else 6) - 2, 4, 4,
                    (c[0], c[1], c[2], 0.85))
    col = {"ore": (1.0, 0.85, 0.3), "trap": (1.0, 0.3, 0.25), "chest": (0.5, 0.9, 1.0)}
    for tx, ty, kd in g.sense24():
        c = col.get(kd)
        if c:
            q = 0.5 + 0.5 * math.sin(t * 5 + tx * 1.3 + ty)
            _shot(xp, "star", (tx + 0.5) * TILE, (ty + 0.5) * TILE + 6, 0, c, 0.35 + 0.65 * q, 12 + 8 * q)


def draw_minion(r, pool, q):
    m = MINIONS[q["k"]]
    t = r.game.play_time
    f = int(t * (8 if m.get("fly") else 4)) % 2
    tex = cell("minions24", f, MIN_ROW[q["k"]], 20, 20)
    bob = math.sin(t * 3 + q["x"] * 0.05) * 3 + 8 if m.get("fly") else 0
    hop = 5 * math.sin(min(1.0, q["hit"] / 0.25) * math.pi)
    c = (1, 1, 1)
    if q["k"] == "elemental":
        c = elc(q["el"])
    a = min(1.0, q["t"] / 1.0) * (0.86 if m.get("fly") else 1.0)
    pool.draw(r.sprites.shadow, q["x"] - 9, q["y"] - 5, 18, 7, (1, 1, 1, 0.7 * a))
    pool.draw(tex, round(q["x"] - 20), round(q["y"] - 4 + bob + hop), 40, 40, (c[0], c[1], c[2], a), flip=q["f"])


def map_dots(g):
    """Mini harita: algılanan canlı (sarı), cevher, tuzak, sandık ve krater."""
    if not hasattr(g, "sense24"):
        return ()
    col = {"ore": (255, 214, 80), "trap": (255, 80, 60), "chest": (120, 230, 255), "foe": (255, 150, 40), "star": (250, 170, 250)}
    return [(tx, ty, col[k]) for tx, ty, k in g.sense24()]
