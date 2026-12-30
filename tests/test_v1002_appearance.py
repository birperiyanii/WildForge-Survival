"""v1.0.0.2 görünüm sistemi: üretilen paketler (tarz × çözünürlük) ve arayüz temaları eksiksiz mi.
Paketler tools/make_appearance.py ile üretilir (CI'da); üretilmemişse bu testler atlanır."""
import json
import os
import sys
import unittest

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
PACKS = os.path.join(ROOT, "assets", "packs")
SPR = os.path.join(ROOT, "assets", "sprites")


def _gen():
    import make_appearance as MA
    return MA


def _sheet(name):
    from ui.packsheet import Sheet
    return Sheet(os.path.join(PACKS, name))


class Upscalers(unittest.TestCase):
    def test_scale_shapes_and_alpha(self):
        MA = _gen()
        a = np.zeros((24, 16, 4), np.uint8)
        a[4:20, 3:12] = (200, 80, 40, 255)
        a[4, 3] = (0, 0, 0, 0)
        self.assertEqual(MA.scale2x(a).shape, (48, 32, 4))
        self.assertEqual(MA.scale3x(a).shape, (72, 48, 4))
        self.assertEqual(MA.pixel_up(a, 4).shape, (96, 64, 4))
        self.assertEqual(MA.smooth_up(a, 3).shape, (72, 48, 4))
        h = MA.half_res(a)
        self.assertEqual(h.shape, a.shape)
        self.assertTrue(np.all(h[0::2, 0::2] == h[1::2, 1::2]))           # 2×2 iri piksel
        # büyütmede saydam alan saydam kalır
        self.assertEqual(MA.scale2x(a)[0, 0, 3], 0)

    def test_pack_names(self):
        MA = _gen()
        self.assertEqual(MA.pack_name("retro", 16), "retro")
        self.assertEqual(MA.pack_name("retro", 64), "retro_64")


@unittest.skipUnless(os.path.isdir(os.path.join(PACKS, "bit8_64")), "paketler üretilmemiş")
class GeneratedPacks(unittest.TestCase):
    def test_every_pack_complete(self):
        MA = _gen()
        need = {fn for fn in os.listdir(SPR) if fn.endswith(".png") and not fn.startswith(("ui_", "cube_"))}
        for st in MA.STYLES:
            for r in MA.RESOLUTIONS:
                name = MA.pack_name(st, r)
                if name in ("klasik", "dogal"):
                    continue
                d = os.path.join(PACKS, name)
                have = set(os.listdir(d)) | {n + ".png" for n in _sheet(name).names()}
                self.assertEqual(need - have, set(), name)
                if r in (8, 16):
                    self.assertTrue(os.path.exists(os.path.join(d, "tiles.bin")), name)
                else:
                    with open(os.path.join(d, "base.txt")) as f:
                        self.assertEqual(f.read().strip(), MA.pack_name(st, 16))
                    k = r // 16
                    with open(os.path.join(d, "hd%d.txt" % k)) as f:
                        names = f.read().split()
                    self.assertIn("workbench", names, name)

    def test_hd_size_matches_density(self):
        from PIL import Image
        base = Image.open(os.path.join(SPR, "workbench.png")).size
        for r in (32, 48, 64):
            sz = _sheet("cizgi_%d" % r).rgba("workbench")[:2]
            self.assertEqual(sz, (base[0] * r // 16, base[1] * r // 16))

    def test_tint_layers_stay_gray(self):
        for pk in ("kiyamet", "gece", "bit8", "pastel", "retro"):
            w, h, d = _sheet(pk).rgba("pc_body_down_0")
            a = np.frombuffer(d, np.uint8).reshape(h, w, 4).astype(int)
            m = a[..., 3] > 0
            self.assertTrue(np.all(np.abs(a[..., 0] - a[..., 1])[m] <= 2) and
                            np.all(np.abs(a[..., 1] - a[..., 2])[m] <= 2), pk)

    def test_tiles_valid(self):
        for pk in ("bit8", "minimalist_8"):
            d = json.load(open(os.path.join(PACKS, pk, "tiles.json")))
            blob = os.path.getsize(os.path.join(PACKS, pk, "tiles.bin"))
            self.assertEqual(blob, sum(len(v) for v in d["tiles"].values()) * d["size"] ** 2 * 4)

    def test_ui_themes(self):
        MA = _gen()
        ui = {fn for fn in os.listdir(SPR) if fn.startswith("ui_")}
        for th in MA.UI_THEMES:
            self.assertEqual(ui - set(os.listdir(os.path.join(ROOT, "assets", "themes", th))), set(), th)


if __name__ == "__main__":
    unittest.main()
