"""1.0.0.4 mağarada görünmeyen engeller (kullanıcı 2026-12-24: "Mağarada görünmeyen şeyler var geçişi engelliyor
kırınca taş çıkıyor").

Nedeni: moloz (çöken tavan) zemin dokusuyla çiziliyordu (rengi mağara zemininden yalnız 6 birim farklı); kaya
duvarların ve tek kaya sütunlarının rengi de bazalt, kömür, obsidyen ve gölge zeminiyle neredeyse aynıydı.
* Moloz artık zeminin üstünde duran bir kaya yığını (rubble_pile_0..2, iki tarzda).
* Her duvarın açık üst kenarı, aydınlık ön yüzü ve koyu dış çizgisi var: hangi zeminde olursa olsun seçilir.
Yalnız çizim; chunk dokusu çizilirken bir kez eklenir."""

_DONE = []
_T = {}


def _tbl(k, add):
    t = _T.get((k, add))
    if t is None:
        t = _T[(k, add)] = bytes(max(0, min(255, int(v * k + add))) for v in range(256))
    return t


def stamp(world, buf, x0, y0, n, tpx, yeni):
    from game.world import BLOCKING_TILES
    from game.liquids import LIQUID_TILES
    from game.biomes import RUBBLE
    walls = (BLOCKING_TILES - LIQUID_TILES) - {RUBBLE}
    ta = world.tile_at
    G = [[ta(x0 - 1 + i, y0 - 1 + j) in walls for i in range(n + 2)] for j in range(n + 2)]
    if not any(any(r) for r in G) or all(all(r) for r in G):
        return buf
    out = bytearray(buf)
    rowb = n * tpx * 4
    one = max(1, tpx // 16)
    faceh = tpx - 3 * one                       # ön yüzün üst sınırı (üstü: kayanın tepesi)

    def mul(lx, ly, r0, r1, c0, c1, tb):
        for r in range(r0, r1):
            q = (ly * tpx + r) * rowb + (lx * tpx + c0) * 4
            seg = out[q:q + (c1 - c0) * 4]
            a = seg[3::4]
            seg = seg.translate(tb)
            seg[3::4] = a
            out[q:q + (c1 - c0) * 4] = seg
    lit = _tbl(1.38, 16) if yeni else _tbl(1.34, 12)
    rim = _tbl(1.7, 46) if yeni else _tbl(1.5, 34)
    dark = _tbl(0.34, 0)
    soft = _tbl(0.6, 0)
    for ly in range(n):
        R, S, N = G[ly + 1], G[ly], G[ly + 2]
        for lx in range(n):
            i = lx + 1
            if R[i]:
                w_, e_, s_, n_ = R[i - 1], R[i + 1], S[i], N[i]
                if w_ and e_ and s_ and n_:
                    continue
                if not s_:                       # görünen ön yüz: aydınlık, altı koyu, üstünde açık sırt
                    mul(lx, ly, one, faceh, 0, tpx, lit)
                    mul(lx, ly, 0, one, 0, tpx, dark)
                    mul(lx, ly, faceh, faceh + one, 0, tpx, rim)
                if not n_:
                    mul(lx, ly, tpx - one, tpx, 0, tpx, rim)
                if not w_:
                    mul(lx, ly, 0 if s_ else one, tpx, 0, one, rim)
                if not e_:
                    mul(lx, ly, 0 if s_ else one, tpx, tpx - one, tpx, soft)
            else:                                # duvarın zemindeki dış çizgisi
                if N[i]:
                    mul(lx, ly, tpx - one, tpx, 0, tpx, dark)
                if R[i - 1]:
                    mul(lx, ly, 0, tpx, 0, one, dark)
                if R[i + 1]:
                    mul(lx, ly, 0, tpx, tpx - one, tpx, dark)
                if S[i]:
                    mul(lx, ly, 0, one, 0, tpx, soft)
    return bytes(out)


def pile_tex(sp, tx, ty):
    return sp.tex.get("rubble_pile_%d" % ((tx * 7 + ty * 13) % 3)) or sp.tex.get("boulder")


def install():
    if _DONE:
        return
    _DONE.append(True)
    from . import sprites as S
    from game.biomes import RUBBLE, CAVE_WALLS
    from game.world import BLOCKING_TILES
    _nm = S._tile_name

    def _tile_name(world, tx, ty, t):
        if t == RUBBLE:                          # yığının altında çevredeki zemin görünür
            for dx, dy in ((0, -1), (1, 0), (-1, 0), (0, 1)):
                q = world.tile_at(tx + dx, ty + dy)
                if q not in CAVE_WALLS and q not in BLOCKING_TILES:
                    return _nm(world, tx + dx, ty + dy, q)
            return "cave_floor"
        return _nm(world, tx, ty, t)
    S._tile_name = _tile_name
    _lg = S._liquid_gradient

    def _liquid_gradient(world, x0, y0, n, tpx, buf, tiles, name_at):
        buf = _lg(world, x0, y0, n, tpx, buf, tiles, name_at)
        if getattr(world, "depth", 0):
            try:
                buf = stamp(world, buf, x0, y0, n, tpx, (S._PACK or "klasik").split("_")[0] == "yenitarz")
            except Exception:                    # görsel iyileştirme: hata zemin çizimini durdurmasın
                pass
        return buf
    S._liquid_gradient = _liquid_gradient
