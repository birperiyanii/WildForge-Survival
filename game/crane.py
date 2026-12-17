"""v1.1.1 Vinç (önceden yalnız asansörle yapılan dikey eşya taşıması için ayrı nesne).

- Atölyede: 8 odun + 3 demir cevheri + 6 bitki lifi + 2 taş.  Yerleştirilir (İnşa / elde Kullan), 8 yuvalı deposu var.
- Dokununca sandık gibi açılır; pencerede "Yukarı gönder" / "Aşağı gönder" ile içindeki her şey bir üst / alt
  katmanda AYNI karodaki vince taşınır. Orada vinç yoksa otomatik kurulur (asansör gibi; o katman önceden
  keşfedilmiş olmalı). Sığmayanlar bu vinçte kalır. Oyuncu taşınmaz (oyuncu için asansör)."""
from .config import TILE
from .underground import MAX_DEPTH

SLOTS = 8


def register():
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    from .world import OBJ_SPECS, STRUCTURES, STORAGE
    ITEMS.setdefault("crane", {"name": "Vinç", "cat": "placeable", "stack": 4, "place": "crane", "price": 40,
                               "desc": "Eşyaları bir üst/alt katmandaki aynı yerdeki vince taşır (8 yuva). "
                                       "Orada vinç yoksa kurulur."})
    OBJ_SPECS.setdefault("crane", {"hp": 12, "block": True})
    STRUCTURES.add("crane")
    STORAGE["crane"] = SLOTS
    if "crane" not in RECIPE_BY_ID:
        r = {"id": "crane", "out": "crane", "n": 1, "needs": {"wood": 8, "iron_ore": 3, "fiber": 6, "stone": 2},
             "station": "workbench", "time": 4.0}
        RECIPES.append(r)
        RECIPE_BY_ID["crane"] = r


register()


class CraneMixin:
    def crane_send(self, obj, step):
        """step = -1 (yukarı) / +1 (aşağı). Taşınan yığın sayısını döner."""
        if obj is None or obj.get("kind") != "crane" or step not in (-1, 1):
            return 0
        d = getattr(self, "depth", 0) + step
        if d < 0 or d > MAX_DEPTH:
            self.msg("Bu yönde katman yok.", 2)
            return 0
        if d not in self.elevator_floors():
            self.msg("O katmanı önce bir mağara yoluyla keşfet.", 3)
            return 0
        src = self.chest_inventory(obj)
        if not any(src.slots):
            self.msg("Vinç boş: önce eşya koy.", 2)
            return 0
        tx, ty = obj["tx"], obj["ty"]
        dst = self.get_layer(d) if d > 0 else self.surface
        dst.ensure_chunks((tx + 0.5) * TILE, (ty + 0.5) * TILE, 1, 3, budget=0)
        o = dst.obj_at(tx, ty)
        if not (o and o["kind"] == "crane"):
            if o is not None and o["kind"] in ("cave_entrance", "cave_hole", "cave_up", "elevator"):
                self.msg("Karşı katmanda bu karo dolu (geçit/asansör).", 3)
                return 0
            if d > 0:
                dst.carve_landing(tx, ty, 1)
                o = dst.obj_at(tx, ty)
            if o is not None:
                dst.remove_object(o)
            if d == 0 and dst.tile_blocked(tx, ty):
                from .biomes import GRASS
                dst.set_tile(tx, ty, GRASS)
            o = dst.place("crane", tx, ty)
        tgt = self.chest_inventory(o)
        moved = 0
        for i in range(src.size):
            if src.slots[i] and src.transfer_slot_to(i, tgt):
                moved += 1
        o["data"]["items"] = tgt.to_list()
        dst.mark_changed(o)
        self.store_chest(obj, src)
        self.sound("place")
        left = sum(1 for s in src.slots if s)
        self.msg("Vinç: %d yığın %s taşındı%s." % (moved, "yukarı" if step < 0 else "aşağı",
                                                  (", %d yığın sığmadı" % left) if left else ""), 2.5)
        return moved
