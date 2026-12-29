"""v1.0.0.3.7 hata 1: yapı varyantları. Duvar, zemin, çatı ve çit odun türlerinin yanında Taş ve Tuğla ile de
yapılır. İnşa çubuğundaki Malzeme düğmesi sırayla: Otomatik → odun türleri → Taş → Tuğla.
Malzeme parçanın verisinde ("wood" alanı, eski kayıtlarla uyumlu) saklanır; çizimde kendi dokusuyla görünür."""

from ..items import ITEMS

MATS = {"stone": "Taş", "brick": "Tuğla"}
MAT_PIECES = ("wood_wall", "wood_floor", "wood_roof", "wood_fence")
# taş/tuğla parça başına dayanıklılık çarpanı (yıkmak için gereken vuruş)
MAT_HITS = {"stone": 2.0, "brick": 1.6}
PIECE_NAMES = {"wood_wall": "Duvar", "wood_floor": "Zemin", "wood_roof": "Çatı", "wood_fence": "Çit"}


def register():
    pass


def mat_label(mat):
    if mat in MATS:
        return MATS[mat]
    return ITEMS.get(mat, {}).get("name", mat) if mat else "Otomatik"


def piece_label(kind, mat):
    """Yerleştirilmiş parçanın gösterilen adı (ör. 'Taş Duvar', 'Çam Odunu Zemin')."""
    base = PIECE_NAMES.get(kind)
    if not base or not mat or mat == "wood":
        return ITEMS.get(kind, {}).get("name", kind)
    if mat in MATS:
        return "%s %s" % (MATS[mat], base)
    return "%s %s" % (ITEMS.get(mat, {}).get("name", "").replace(" Odunu", "").replace("Odun", "").strip() or "Ahşap",
                      base)


class MaterialMixin:
    def build_cycle_wood(self):
        from ..woods import WOOD_GROUP
        if self.build is None:
            return None
        opts = [None] + list(WOOD_GROUP)
        if self.build.get("piece") in MAT_PIECES:
            opts += [m for m in MATS if not m.startswith("rk_")]
        cur = self.build.get("wood")
        self.build["wood"] = opts[(opts.index(cur) + 1) % len(opts)] if cur in opts else None
        return self.build["wood"]

    def build_cost(self, item_id):
        b = self.build or {}
        mat = b.get("wood")
        if mat in MATS:
            if self.rules["creative"]:
                return {}
            if item_id not in MAT_PIECES:
                b["wood"] = None                    # taş/tuğla bu parçaya uymaz: otomatik odun
                try:
                    return self._build_cost_v1034(item_id)
                finally:
                    b["wood"] = mat if item_id in MAT_PIECES else None
            r = self.recipe_by_id.get(item_id)
            if not r:
                return None
            need = {k: -(-v // r["n"]) for k, v in r["needs"].items()}
            need[mat] = need.pop("wood", 0) + need.get(mat, 0)
            return need if self.inventory.has_all(need) else None
        return self._build_cost_v1034(item_id)

    def piece_mat(self, obj):
        m = (obj.get("data") or {}).get("wood")
        return m if m in MATS else None
