"""1.0.0.3.9 yapı bloğu çeşitleri (kullanıcı kararları, 2026-12-23 16:40-16:56).

* 11 odun türünün hepsi (Meşe = Odun, Çam, Palmiye, Tropik, Bataklık, Akçaağaç, Huş, Kayın, Kuru, Akasya, Baobab)
  inşada malzeme olarak seçilir: zemin, duvar bloğu, ince duvar, kapı, çit, çatı ve sandık o odundan yapılır ve o
  odunun renginde görünür (önceden yalnız 7 odun vardı ve renk çarpanıyla boyanırdı).
* Duvar Bloğu: yeni, tek karoluk dolu duvar. Bugünkü ince kenar duvarı ayrı parça olarak kalır ("İnce duvar da
  kalsın"); eski kayıtlar değişmez.
* Taş Kesme'den 7 taş: Kaba Taş (Taş), Taş Tuğla, Döşeme Taşı (yeni, taştan), Tuğla, Kumtaşı (yeni, kumdan),
  Cilalı Obsidyen, Yıldız Taşı. Taştan zemin, duvar bloğu, ince duvar, çit ve çatı yapılır; taş kapı ve taş sandık
  yoktur.
* Sal ve tekne her odun türünden yapılır; özellikleri bugünkü gibi ("Hepsi aynı kalsın"). Tarifler bugünkü
  miktarlarla seçilen odundan ("Önerildiği gibi"): sal 9 odun + 3 ip, tekne 18 odun + 4 ip + 1 demir külçe. Meşe
  salı ve teknesi bugünkü "Sal" ve "Ahşap Tekne" eşyalarıdır.
Çizim: ui/v1039_blocks.py (parçanın dokusu malzemenin 4 tonlu paletine boyanır)."""

from ..items import ITEMS

# odun türü -> (kısa ad, koyudan açığa 4 ton). Onaylı örnek: v1.0.0.3.9/yapi-bloklari/ornek.py
WOOD_PAL = {
    "wood": ("Meşe", [(86, 50, 26), (134, 84, 44), (176, 118, 64), (208, 150, 88)]),
    "pine_wood": ("Çam", [(150, 104, 56), (206, 160, 102), (236, 200, 146), (250, 228, 186)]),
    "palm_wood": ("Palmiye", [(118, 92, 31), (164, 133, 53), (199, 165, 80), (229, 198, 120)]),
    "jungle_wood": ("Tropik", [(50, 24, 10), (80, 40, 18), (110, 60, 30), (142, 86, 50)]),
    "swamp_wood": ("Bataklık", [(48, 46, 34), (74, 70, 50), (100, 96, 68), (130, 124, 90)]),
    "maple_wood": ("Akçaağaç", [(84, 22, 36), (130, 38, 54), (170, 64, 78), (206, 104, 112)]),
    "birch_wood": ("Huş", [(168, 150, 122), (222, 206, 172), (244, 232, 204), (253, 248, 232)]),
    "beech_wood": ("Kayın", [(116, 72, 56), (162, 110, 86), (196, 146, 116), (222, 180, 150)]),
    "dry_wood": ("Kuru", [(88, 86, 80), (126, 124, 116), (160, 158, 148), (192, 190, 178)]),
    "acacia_wood": ("Akasya", [(140, 64, 12), (202, 104, 24), (238, 144, 44), (252, 186, 92)]),
    "baobab_wood": ("Baobab", [(98, 62, 66), (140, 98, 102), (174, 132, 134), (206, 170, 168)]),
}
EXTRA_WOODS = ("beech_wood", "dry_wood", "acacia_wood", "baobab_wood")
# taş malzemesi -> (ad, taban doku "stone"/"brick", palet ya da None = taban doku olduğu gibi)
STONE_PAL = {
    "stone": ("Kaba Taş", "stone", None),
    "stone_brick": ("Taş Tuğla", "stone", [(78, 80, 90), (118, 120, 132), (152, 154, 166), (190, 192, 202)]),
    "paving_stone": ("Döşeme Taşı", "stone", [(96, 92, 86), (140, 134, 124), (176, 170, 158), (208, 204, 192)]),
    "brick": ("Tuğla", "brick", None),
    "sandstone": ("Kumtaşı", "stone", [(150, 116, 66), (196, 160, 100), (224, 194, 136), (244, 224, 180)]),
    "polished_obsidian": ("Cilalı Obsidyen", "stone", [(18, 14, 28), (40, 30, 60), (70, 56, 100), (150, 130, 200)]),
    "starstone": ("Yıldız Taşı", "stone", [(110, 96, 56), (168, 150, 90), (214, 198, 132), (255, 246, 196)]),
}
STONE_HITS = {"stone": 2.0, "brick": 1.6, "stone_brick": 2.2, "paving_stone": 2.0, "sandstone": 1.6,
              "polished_obsidian": 3.0, "starstone": 3.0}
BLOCK = "block_wall"
STONE_PIECES = ("wood_wall", "wood_floor", "wood_roof", "wood_fence", BLOCK)
BOAT_KINDS = ("raft", "boat")
BOAT_NEEDS = {"raft": {"rope": 3}, "boat": {"rope": 4, "iron_ingot": 1}}
BOAT_WOOD = {"raft": 9, "boat": 18}
BOAT_NAME = {"raft": "%s Salı", "boat": "%s Teknesi"}


def variant_id(base, wood):
    """Sal/tekne çeşidinin eşya kimliği. Meşe (Odun) bugünkü eşyadır."""
    return base if wood == "wood" else "%s__%s" % (base, wood)


def boat_wood(item_id):
    """Sal/tekne eşyasının odun türü (bugünkü Sal ve Ahşap Tekne = Meşe)."""
    if item_id in BOAT_KINDS:
        return "wood"
    if "__" in item_id:
        b, w = item_id.split("__", 1)
        if b in BOAT_KINDS and w in WOOD_PAL:
            return w
    return None


def boat_base(item_id):
    w = boat_wood(item_id)
    return item_id.split("__", 1)[0] if w else None


def mat_name(mat):
    if mat in WOOD_PAL:
        return WOOD_PAL[mat][0]
    if mat in STONE_PAL:
        return STONE_PAL[mat][0]
    return None


def register():
    from .. import equipment as EQ
    from .. import woods
    from ..world import OBJ_SPECS, STRUCTURES
    from ..v1037 import materials as M
    from .. import game_state as GS
    if BLOCK in ITEMS:
        return
    # 1) dört odun daha inşa malzemesi ve "Odun" grubunda
    for w in EXTRA_WOODS:
        if w in ITEMS:
            ITEMS[w]["wood"] = True
            if w not in woods.WOOD_GROUP:
                woods.WOOD_GROUP.append(w)
    ITEMS["wood"]["group"] = list(woods.WOOD_GROUP)
    # 2) taş malzemeleri
    EQ._reg_item("paving_stone", {"name": "Döşeme Taşı", "cat": "resource", "stack": 50, "material": True,
                                  "value": 2, "desc": "Taş Kesme Tezgâhı'nda taştan kesilir. Zemin, duvar, çit ve "
                                                      "çatı yapılır."})
    EQ._reg_item("sandstone", {"name": "Kumtaşı", "cat": "resource", "stack": 50, "material": True, "value": 2,
                               "desc": "Taş Kesme Tezgâhı'nda kumdan sıkıştırılır. Zemin, duvar, çit ve çatı "
                                       "yapılır."})
    EQ._reg_recipe("cut_paving", "paving_stone", {"stone": 2}, "stonecutter", 2.0)
    EQ._reg_recipe("cut_sandstone", "sandstone", {"sand": 2}, "stonecutter", 2.0)
    for m, (name, _b, _p) in STONE_PAL.items():
        M.MATS[m] = name
        M.MAT_HITS[m] = STONE_HITS[m]
    M.MAT_PIECES = STONE_PIECES
    M.PIECE_NAMES[BLOCK] = "Duvar Bloğu"
    # 3) duvar bloğu (tek karo, dolu)
    EQ._reg_item(BLOCK, {"name": "Duvar Bloğu", "cat": "placeable", "stack": 30, "place": BLOCK,
                         "desc": "Tek karoluk dolu duvar. İnşa modunda Malzeme ile odun ya da taş seçilir."})
    OBJ_SPECS[BLOCK] = {"hp": 24, "block": True}
    STRUCTURES.add(BLOCK)
    EQ._reg_recipe(BLOCK, BLOCK, {"wood": 5}, "workbench", 3.0)
    if BLOCK not in GS.BUILD_PIECES:
        GS.BUILD_PIECES.insert(GS.BUILD_PIECES.index("wood_wall") + 1, BLOCK)
    # 4) her odun türünden sal ve tekne
    from ..recipes import RECIPE_BY_ID
    for base in BOAT_KINDS:
        bi = ITEMS[base]
        for w, (short, _pal) in WOOD_PAL.items():
            iid = variant_id(base, w)
            if iid != base:
                d = dict(bi)
                d["name"] = BOAT_NAME[base] % short
                d["boat_wood"] = w
                d["place"] = base
                EQ._reg_item(iid, d)
            needs = {w: BOAT_WOOD[base]}
            needs.update(BOAT_NEEDS[base])
            rid = "v39_%s_%s" % (base, w)
            if rid not in RECIPE_BY_ID:
                EQ._reg_recipe(rid, iid, needs, "workbench", 3.0)
    for old, out in (("palm_raft", "raft__palm_wood"), ("jungle_canoe", "boat__jungle_wood")):
        r = RECIPE_BY_ID.get(old)                        # bugünkü palmiye salı / tropik tekne tarifi
        if r is not None:
            r["out"] = out


class BlocksMixin:
    """Sal/tekne çeşitleri: suya indirilince odun türü nesnede saklanır, toplanınca aynı eşya geri gelir."""

    def place_boat(self, slot_idx):
        s = self.inventory.slots[slot_idx]
        it = s[0] if s else None
        base = boat_base(it) if it else None
        if base is None or base == it:
            return self._place_boat_v1039(slot_idx)
        s[0] = base                                      # bugünkü indirme kuralı (yer, su derinliği) aynı
        try:
            ok = self._place_boat_v1039(slot_idx)
        finally:
            if self.inventory.slots[slot_idx] is s:
                s[0] = it
        if ok:
            tx, ty = self.front_tile()
            o = self.world.obj_at(tx, ty)
            if o is not None and o["kind"] == base:
                o.setdefault("data", {})["wood"] = boat_wood(it)
                self.world.mark_changed(o)
        return ok

    def give(self, items, *a, **kw):
        pend = getattr(self, "_v39_boat_give", None)
        if pend and isinstance(items, dict) and list(items) == [pend[0]] and items[pend[0]] == 1:
            items = {pend[1]: 1}
            self._v39_boat_give = None
        return self._give_v1039(items, *a, **kw)

    def _interact_v050(self, obj):
        k = obj["kind"]
        w = (obj.get("data") or {}).get("wood")
        if k in BOAT_KINDS and w and w != "wood":
            self._v39_boat_give = (k, variant_id(k, w))
            try:
                return self._interact_v050_v1039(obj)
            finally:
                self._v39_boat_give = None
        return self._interact_v050_v1039(obj)


def install(Game):
    register()
    from ..world import World
    for name in ("place_boat", "give", "_interact_v050"):
        keep = ("%s_v1039" if name.startswith("_") else "_%s_v1039") % name
        if not hasattr(Game, keep):
            setattr(Game, keep, getattr(Game, name))
            setattr(Game, name, getattr(BlocksMixin, name))
    if not hasattr(World, "_wall_mask_v1039"):
        World._wall_mask_v1039 = World.wall_mask

        def wall_mask(self, tx, ty):
            m = World._wall_mask_v1039(self, tx, ty)
            out = []
            for i, (x, y) in enumerate(((tx - 1, ty), (tx + 1, ty), (tx, ty - 1), (tx, ty + 1))):
                o = self.obj_at(x, y)
                out.append(m[i] or bool(o and o["kind"] == BLOCK))
            return tuple(out)
        World.wall_mask = wall_mask
