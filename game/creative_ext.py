"""v0.6.0 (PDF §10, §11, §20) Yaratıcı Mod eklentileri.

1) Gerçek yükseklik: Yükselt / Alçalt / Düzleştir artık yalnız karo türünü değiştirmez; her karonun bir yükseklik
   seviyesi vardır (-3 … 6). Karo türü seviyeden çıkar: ≤-2 derin su, -1 su, 0 kumsal, 1–2 zemin (biyomun kendi
   zemini), 3 kayalık, ≥4 kaya duvarı. Aynı türdeki farklı seviyeler (ör. 1 ve 2, 4 ile 6) harita üzerinde gölge
   ve yamaç kenarıyla görünür. Seviyeler dünya kaydında saklanır ve geri al/yinele ile birlikte geri yüklenir.
2) Biyom Değiştir aracı özel biyomları da içerir (Antik Orman, Işıltılı Orman, Küllü Topraklar, Çiçek Vadisi,
   Kızıl Kanyon, Mercan Kıyıları, Derin Batak, Unutulmuş Harabeler, Şelale Vadisi, Yıldız Tarlaları, Volkanik
   Bölge, Mantar Ormanı ...); yeraltı biyomları hariç.
3) Kalıcı düzenleme geçmişi: geri al / yinele geçmişi oyundan çıkınca kaybolmaz. Bellek ve kayıt boyutu için
   sınırlıdır (son SAVE_LIMIT işlem, en fazla SAVE_CELLS değişiklik)."""

SAVE_LIMIT = 30
SAVE_CELLS = 12000
H_MIN, H_MAX = -3, 6


def _B():
    from . import biomes as B
    return B


def level_of_tile(t):
    B = _B()
    if t == B.DEEP:
        return -2
    if t in (B.WATER, B.MARSH):
        return -1
    if t in (B.SAND, getattr(B, "DUNE", -99), getattr(B, "MUD", -99)):
        return 0
    if t == B.ROCKY:
        return 3
    if t == B.MOUNTAIN:
        return 4
    return 1


def tile_for_level(level, ground):
    B = _B()
    if level <= -2:
        return B.DEEP
    if level == -1:
        return B.WATER
    if level == 0:
        return B.SAND
    if level <= 2:
        return ground
    if level == 3:
        return B.ROCKY
    return B.MOUNTAIN


def heights(g, depth=None):
    """Katmanın yükseklik sözlüğü {(tx, ty): seviye}."""
    allh = g.__dict__.setdefault("_heights", {})
    d = getattr(g, "depth", 0) if depth is None else depth
    return allh.setdefault(int(d or 0), {})


def level_at(g, tx, ty):
    h = heights(g).get((tx, ty))
    if h is not None:
        return h
    return level_of_tile(g.world.tile_at(tx, ty))


def ground_for(g, tx, ty):
    """Seviye 1–2'ye dönen karonun zemini: dünyanın doğal zemini kara ise o, değilse biyom zemini."""
    from .creative import BIOME_GROUND
    B = _B()
    w = g.world
    try:
        nat = w.gen_tile(tx, ty)
    except Exception:
        nat = B.GRASS
    if level_of_tile(nat) in (1, 2) and nat not in (B.MOUNTAIN,):
        return nat
    try:
        bid = (w.__dict__.get("biome_over") or {}).get((tx, ty)) or w.biome_at(tx, ty)
    except Exception:
        bid = None
    return BIOME_GROUND.get(bid, B.GRASS)


def change_height(g, rec, cells, delta=None, target=None):
    """Seçili karoların seviyesini değiştirir (delta) ya da sabitler (target). Kayıt rec['heights']'a yazılır."""
    hs = heights(g)
    w = g.world
    rec.setdefault("heights", [])
    for x, y in cells:
        old = level_at(g, x, y)
        new = old + delta if target is None else target
        new = max(H_MIN, min(H_MAX, int(new)))
        if new == old:
            continue
        o = w.obj_at(x, y)
        if o is not None and new <= 0:
            g._remove_obj(rec, o)                  # suya / kumsala dönen yerdeki nesne kaldırılır
        rec["heights"].append((x, y, hs.get((x, y)), new))
        hs[(x, y)] = new
        t = tile_for_level(new, ground_for(g, x, y))
        if w.tile_at(x, y) != t:
            g._set_tile(rec, x, y, t)
        _dirty_around(w, x, y)
    return True


def _dirty_around(w, x, y):
    d = w.__dict__.setdefault("dirty_chunks", set())
    for dx, dy in ((0, 0), (0, 1), (0, -1)):
        d.add(((x + dx) >> 4, (y + dy) >> 4))


def apply_heights(g, rec, reverse):
    hs = heights(g)
    items = rec.get("heights") or []
    for x, y, old, new in (reversed(items) if reverse else items):
        v = old if reverse else new
        if v is None:
            hs.pop((x, y), None)
        else:
            hs[(x, y)] = v


def height_overlay(g, tx0, ty0, tx1, ty1):
    """Çizim için: [(tx, ty, (r, g, b, a), yamaç_mı)] — yalnız elle değiştirilmiş seviyeler (az sayıda)."""
    hs = heights(g)
    if not hs:
        return []
    out = []
    n = 0
    for (x, y), lv in hs.items():
        if tx0 <= x <= tx1 and ty0 <= y <= ty1:
            base = level_of_tile(g.world.tile_at(x, y))
            d = lv - base
            if d > 0:
                out.append((x, y, (1, 1, 1, min(0.28, 0.1 * d)), False))
            elif d < 0:
                out.append((x, y, (0, 0, 0, min(0.35, 0.12 * -d)), False))
            below = hs.get((x, y - 1))
            if below is None:
                below = level_of_tile(g.world.tile_at(x, y - 1))
            if lv - below >= 1 and lv >= 1:
                out.append((x, y, (0.12, 0.08, 0.05, min(0.55, 0.18 * (lv - below))), True))
            n += 1
            if n > 1500:
                break
    return out


# --------------------------------------------------------------------------- kalıcı geçmiş
def _clean(rec):
    out = {}
    for k, v in rec.items():
        if isinstance(v, tuple):
            v = list(v)
        if isinstance(v, list):
            v = [list(x) if isinstance(x, tuple) else x for x in v]
        out[k] = v
    return out


def history_dump(st):
    def pick(lst):
        keep, cells = [], 0
        for r in reversed(lst):
            n = int(r.get("n", 0))
            if cells + n > SAVE_CELLS or len(keep) >= SAVE_LIMIT:
                break
            keep.append(_clean(r))
            cells += n
        keep.reverse()
        return keep
    return {"undo": pick(st.get("undo", [])), "redo": pick(st.get("redo", []))}


def history_load(st, data):
    if not isinstance(data, dict):
        return
    for k in ("undo", "redo"):
        lst = data.get(k)
        if isinstance(lst, list):
            st[k] = [r for r in lst if isinstance(r, dict) and "label" in r and "tiles" in r]


def heights_dump(g):
    out = {}
    for d, hs in (g.__dict__.get("_heights") or {}).items():
        if hs:
            out[str(d)] = [[x, y, v] for (x, y), v in hs.items()]
    return out


def heights_load(g, data):
    allh = {}
    if isinstance(data, dict):
        for d, lst in data.items():
            try:
                allh[int(d)] = {(int(x), int(y)): max(H_MIN, min(H_MAX, int(v))) for x, y, v in lst}
            except (TypeError, ValueError):
                continue
    g._heights = allh


# --------------------------------------------------------------------------- özel biyomlar
def paint_biomes():
    """Biyom aracının listesi: ana biyomlar + yeraltı olmayan özel biyomlar (zemini biyomun kendi zemini)."""
    from .biomes import BIOMES, available
    from .creative import BIOME_GROUND
    out = []
    try:
        live = set(available())
    except Exception:
        live = set(BIOMES)
    for b, info in BIOMES.items():
        if info.get("underground") or b not in live:
            continue
        if b not in BIOME_GROUND:
            gr = info.get("ground") or []
            if not gr:
                continue
            BIOME_GROUND[b] = gr[0]
        out.append((b, info["name"]))
    return tuple(out)
