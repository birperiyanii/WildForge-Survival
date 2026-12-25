"""1.0.0.3.9 yüksekliğin dünyada çizimi (onaylı örnek v1.0.0.3.9/yukseklik-ornek/, ui/v1039_height.py)."""
import os
import unittest
import importlib.util as _ilu
HAS_KIVY = _ilu.find_spec("kivy") is not None     # CI'nin test işinde Kivy yok: çizim testleri orada atlanır

os.environ.setdefault("KIVY_NO_ARGS", "1")
os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")

from game.config import CHUNK, TILE  # noqa: E402
from game.biomes import GRASS, DIRT_FLOOR  # noqa: E402
from test_v1039_ground import fresh  # noqa: E402

TPX = 16
ROWB = CHUNK * TPX * 4


def S():
    import ui.sprites as sp
    return sp


def build(g, cx, cy, pack):
    """Chunk tamponu (alttan üste) yükseklik çizimi olmadan ve onunla."""
    sp = S()
    from ui.tileblend import chunk_rows
    from ui.v1039_height import stamp
    old = sp._PACK, sp._TILES
    sp._PACK, sp._TILES = pack, None
    try:
        tiles = sp._load_tiles()
        w = g.world
        name_at = lambda tx, ty: sp._tile_name(w, tx, ty, w.tile_at(tx, ty))      # noqa: E731
        base = chunk_rows(cx * CHUNK, cy * CHUNK, CHUNK, TPX, tiles, name_at)
        out = stamp(w, base, cx * CHUNK, cy * CHUNK, CHUNK, TPX, name_at, pack == "yenitarz", tiles)
    finally:
        sp._PACK, sp._TILES = old
    return base, out


def tile_rows(buf, cx, cy, tx, ty):
    """Karonun satırları (0 = güney kenarı)."""
    lx, ly = tx - cx * CHUNK, ty - cy * CHUNK
    return [bytes(buf[(ly * TPX + r) * ROWB + lx * TPX * 4:(ly * TPX + r) * ROWB + (lx + 1) * TPX * 4])
            for r in range(TPX)]


def setup(seed=7):
    g, tx, ty = fresh(seed)
    t = g.terrain()
    cx, cy = tx >> 4, ty >> 4
    # chunk'ın ortası ve çevresi düz çimen, düz zemin
    for y in range(cy * CHUNK - 2, cy * CHUNK + CHUNK + 2):
        for x in range(cx * CHUNK - 2, cx * CHUNK + CHUNK + 2):
            o = g.world.obj_at(x, y)
            if o:
                g.world.remove_object(o)
            g.world.set_tile(x, y, GRASS)
    for y in range(cy * CHUNK - 2, cy * CHUNK + CHUNK + 2):
        for x in range(cx * CHUNK - 2, cx * CHUNK + CHUNK + 2):
            assert t.h(x, y) == 0
    return g, t, cx, cy


class HeightRender(unittest.TestCase):
    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_flat_chunk_unchanged(self):
        g, t, cx, cy = setup()
        for pack in ("yenitarz", "klasik"):
            base, out = build(g, cx, cy, pack)
            self.assertEqual(bytes(base), bytes(out))

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_two_level_wall_face_on_south_side(self):
        from ui.v1039_height import _yeni_row, _klasik_row, OUTL, LEV
        g, t, cx, cy = setup()
        tx, ty = cx * CHUNK + 6, cy * CHUNK + 6
        t.set_h(tx, ty, 2)
        g.world.set_tile(tx, ty, DIRT_FLOOR)
        for pack in ("yenitarz", "klasik"):
            base, out = build(g, cx, cy, pack)
            self.assertNotEqual(bytes(base), bytes(out))
            rows = tile_rows(out, cx, cy, tx, ty)
            sp = S()
            sp._PACK, sp._TILES = pack, None
            tiles = sp._load_tiles()
            # yüz 2 seviye = 10 sanat pikseli, karonun ALT (güney) satırlarında: satır 9 yüzün üstü (k=0)
            for k in range(2 * LEV):
                lv = 2 - k // LEV
                want = _yeni_row("soil", k, lv, TPX) if pack == "yenitarz" else _klasik_row(tiles, "soil", k, TPX)
                self.assertEqual(rows[2 * LEV - 1 - k], want, (pack, k))
            line = bytes(OUTL + (255,)) * TPX if pack == "yenitarz" else bytes((40, 34, 30, 255)) * TPX
            self.assertEqual(rows[2 * LEV], line)                       # duvarın üst kenarı
            # kuzey (üst) satırlar yüzey: yüz yok (batı kenarındaki açık çizgi dışında aynı)
            b_rows = tile_rows(base, cx, cy, tx, ty)
            self.assertEqual(rows[TPX - 3][4:], b_rows[TPX - 3][4:])
            south = tile_rows(out, cx, cy, tx, ty - 1)
            if pack == "yenitarz":
                self.assertEqual(south[TPX - 1], line)                  # yüzün hemen altı (güney karonun üstü)
                east = tile_rows(out, cx, cy, tx + 1, ty)
                self.assertEqual(east[5][:4], bytes(OUTL + (255,)))     # doğu kenarı dış çizgi
            # gölge: doğu komşusunun sol kenarı koyulaşır
            e_base = tile_rows(base, cx, cy, tx + 1, ty)
            e_out = tile_rows(out, cx, cy, tx + 1, ty)
            self.assertLess(sum(e_out[8][4:8]), sum(e_base[8][4:8]))

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_dug_pit_face_inside_pit_top(self):
        from ui.v1039_height import _yeni_row, LEV, OUTL
        g, t, cx, cy = setup()
        tx, ty = cx * CHUNK + 8, cy * CHUNK + 8
        t.set_h(tx, ty, -2)
        g.world.set_tile(tx, ty, DIRT_FLOOR)
        base, out = build(g, cx, cy, "yenitarz")
        rows = tile_rows(out, cx, cy, tx, ty)
        # kuzey komşusu (0) yüksek: 0→-1 toprak, -1→-2 kil, çukurun ÜST (kuzey) satırlarında
        for k in range(2 * LEV):
            lv = -(k // LEV)
            self.assertEqual(rows[TPX - 1 - k], _yeni_row("soil" if lv == 0 else "clay", k, lv, TPX), k)
        north_o, north_b = tile_rows(out, cx, cy, tx, ty + 1), tile_rows(base, cx, cy, tx, ty + 1)
        self.assertEqual(north_o[0], bytes(OUTL + (255,)) * TPX)       # kuyunun üst kenarı: kuzey karonun alt satırı
        self.assertEqual(north_o[4:], north_b[4:])                      # kuzey karonun yüzeyi bozulmaz
        # kazılmış taban koyu
        b = tile_rows(base, cx, cy, tx, ty)
        self.assertLess(sum(rows[2][8:12]), sum(b[2][8:12]))

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_chunk_edge_neighbour(self):
        from ui.v1039_height import _yeni_row, LEV, OUTL
        g, t, cx, cy = setup()
        # alttaki chunk'ın en üst satırındaki karo -2, üstündeki karo (bu chunk'ın en alt satırı) 0
        tx, ty = cx * CHUNK + 5, cy * CHUNK - 1
        t.set_h(tx, ty, -2)
        g.world.set_tile(tx, ty, DIRT_FLOOR)
        base, out = build(g, cx, cy - 1, "yenitarz")
        rows = tile_rows(out, cx, cy - 1, tx, ty)
        for k in range(2 * LEV):                 # yüz kuzey komşusundan (başka chunk) geliyor
            lv = -(k // LEV)
            self.assertEqual(rows[TPX - 1 - k], _yeni_row("soil" if lv == 0 else "clay", k, lv, TPX), k)
        base2, out2 = build(g, cx, cy, "yenitarz")
        up = tile_rows(out2, cx, cy, tx, ty + 1)
        self.assertEqual(up[0], bytes(OUTL + (255,)) * TPX)       # bu chunk'ta: duvarın üst kenarı (alt satır)
        # komşu chunk'taki yüksek karo bu chunk'ın üst satırına gölge düşürür
        tx2, ty2 = cx * CHUNK + 9, cy * CHUNK + CHUNK          # üstteki chunk
        t.set_h(tx2, ty2, 2)
        base3, out3 = build(g, cx, cy, "klasik")
        below = tile_rows(out3, cx, cy, tx2, ty2 - 1)
        above_b = tile_rows(base3, cx, cy, tx2, ty2 - 1)
        self.assertLess(sum(below[TPX - 1][16:24]), sum(above_b[TPX - 1][16:24]))

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_one_level_natural_step_is_soft(self):
        from ui.v1039_height import OUTL
        g, t, cx, cy = setup()
        tx, ty = cx * CHUNK + 6, cy * CHUNK + 6
        t.set_h(tx, ty, 1)                           # çimen karo: yumuşak rampa, çizgisiz
        base, out = build(g, cx, cy, "yenitarz")
        rows = tile_rows(out, cx, cy, tx, ty)
        b = tile_rows(base, cx, cy, tx, ty)
        self.assertNotIn(bytes(OUTL + (255,)) * 2, b"".join(rows))
        self.assertLess(sum(rows[1]), sum(b[1]))     # alt satırlar koyulaşmış zemin

    @unittest.skipUnless(HAS_KIVY, "Kivy yok")
    def test_other_resolutions(self):
        from ui.v1039_height import stamp
        g, t, cx, cy = setup()
        tx, ty = cx * CHUNK + 6, cy * CHUNK + 6
        t.set_h(tx, ty, 2)
        t.set_h(tx + 3, ty, -3)
        w = g.world
        w.set_tile(tx, ty, DIRT_FLOOR)                  # çimen değil: üst yüzeyde ton yok
        sp = S()
        sp._PACK, sp._TILES = "klasik", None
        tiles = sp._load_tiles()
        name_at = lambda x, y: sp._tile_name(w, x, y, w.tile_at(x, y))        # noqa: E731
        for tpx in (8, 16, 32, 48, 64):
            for yeni in (True, False):
                buf = bytes((90, 140, 70, 255)) * (CHUNK * tpx) ** 2
                out = stamp(w, buf, cx * CHUNK, cy * CHUNK, CHUNK, tpx, name_at, yeni, tiles)
                self.assertEqual(len(out), len(buf))
                self.assertNotEqual(out, buf)
                self.assertTrue(all(v == 255 for v in out[3::4]))          # saydamlık korunur
                # yüz yüksek karonun alt satırlarında (sanat pikseli 0..9 -> tpx ölçeğinde)
                lx, ly = tx - cx * CHUNK, ty - cy * CHUNK
                rb = CHUNK * tpx * 4
                q_face = (ly * tpx + 1) * rb + (lx * tpx + tpx // 2) * 4
                q_top = (ly * tpx + tpx * 3 // 4) * rb + (lx * tpx + tpx // 2) * 4
                self.assertNotEqual(out[q_face:q_face + 3], buf[q_face:q_face + 3], (tpx, yeni))
                self.assertEqual(out[q_top:q_top + 3], bytes((90, 140, 70)), (tpx, yeni))

    def test_flat_underground_untouched_uneven_drawn(self):
        """1.0.0.4: mağaralarda da yükseklik var; düz bölümde çizim yine hiç değişmez."""
        from game.v1039.ground import terrain_of
        from ui.v1039_height import stamp
        g, _t, cx, cy = setup()
        cave = g.get_layer(1)
        t = terrain_of(cave)
        for y in range(cy * CHUNK - 2, (cy + 1) * CHUNK + 2):
            for x in range(cx * CHUNK - 2, (cx + 1) * CHUNK + 2):
                t.over[(x, y)] = 0
                cave.tile_over[(x, y)] = DIRT_FLOOR
        buf = bytes(b"\x50\x50\x50\xff" * (CHUNK * TPX * CHUNK * TPX))

        def draw():
            return stamp(cave, buf, cx * CHUNK, cy * CHUNK, CHUNK, TPX, lambda x, y: "dirt_floor", True)
        self.assertIs(draw(), buf)
        t.over[(cx * CHUNK + 4, cy * CHUNK + 4)] = -2
        self.assertNotEqual(draw(), buf)

    def test_height_change_marks_chunks_dirty(self):
        g, t, cx, cy = setup()
        w = g.world
        d = w.__dict__.setdefault("dirty_chunks", set())
        d.clear()
        tx, ty = cx * CHUNK + 15, cy * CHUNK            # chunk'ın sağ alt köşesi: doğu ve güney komşuları da
        t.set_h(tx, ty, -1)
        self.assertTrue({(cx, cy), (cx + 1, cy), (cx, cy - 1), (cx + 1, cy - 1)} <= d)
        d.clear()
        t.set_h(tx, ty, -1)                              # değişmeyen değer: iş yok
        self.assertEqual(d, set())
        t.apply_remote([[cx * CHUNK + 3, cy * CHUNK + 3, 2]])     # çok oyunculu eşitleme
        self.assertIn((cx, cy), d)
        d.clear()
        t.apply_remote([[0, 0, None]])                   # tam anlık görüntü: eski değişikliklerin chunk'ları
        self.assertIn((cx, cy), d)
        self.assertIn((cx + 1, cy), d)

    def test_dig_rebuilds_view(self):
        """Kazınca renderer eski dokuyu yenilenecek olarak işaretler (dirty_chunks -> _stale_tex)."""
        g, t, cx, cy = setup()
        from test_v1039_ground import hold
        hold(g, "shovel")
        p = g.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        g.world.__dict__.setdefault("dirty_chunks", set()).clear()
        for _ in range(6):
            g.player.action_cd = 0
            g.terrain_action()
        self.assertLess(t.h(tx + 1, ty), 0)
        self.assertIn(((tx + 1) >> 4, ty >> 4), g.world.dirty_chunks)


if __name__ == "__main__":
    unittest.main()
