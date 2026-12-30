"""1.0.0.4.3 kalıntı blokları (kullanıcı 2026-12-29 22:33: "bu tarz yapıları kırdığımızda o yapı bloğu gelmeli eğer bunlar
sadece görselse hepsinin yapı bloğu olarak eklenmeli"; 22:34: "Kazma eli kırılacak her şey ekipmanda kazma varsa kırılacak bu
balta içinde geçerli").

* Dünyayla gelen yapıların (52 biyomun kalıntıları, kamplar, tek başına duran eski sütun ve heykeller) her parçasının eşyası
  var; kırınca o eşya gelir, yeniden konur ve Döndür ile çevrilir. Tapınakların düzenek parçaları ve sağlam duvarları hariç.
* Kalıntı duvarları gerçek duvardır (nesne "wood_wall", malzeme "rk_<biyom>"): birleşimleri planından gelir, tek tek kutu gibi
  durmaz. "Yıkık Duvar" aynı duvarın alçak ve kırık hâlidir (data["lo"]).
* İşlevi olan parça (sandık, sunak, kuyu...) önce kullanılır; işi bitince kazmayla kırılır. Her gün kullanılanlar (kuyu, taht,
  ateş) ve bütün kullanılan yapılar yalnız çekiçle ya da İnşa > Kaldır ile sökülür.
Saf Python; çizim: ui/v1043_ruins.py."""

from ..config import TILE
from ..items import ITEMS

MAT = "rk_"
NOT_BLOCK = {"wall_fake", "lever", "lever_on", "plate", "plate_on", "pushstone", "mirror_r", "mirror_d", "mirror_l", "mirror_u",
             "receiver", "receiver_on", "tdoor", "tdoor_lock", "vent", "spikes", "sunkchest", "tchest", "goldchest",
             "goldchest_open", "guard", "guard_1", "glyphstone", "brazier_on", "k_chest"}
WALLS = {"wall": "Eski Duvar", "corner": "Eski Köşe Duvar", "low": "Yıkık Duvar", "floor": "Eski Taş Zemin"}
AXE = {"barkwall", "stemwall", "stump", "bigtree", "rootarch", "shelf", "cart", "boat", "wreckship", "tent", "crate", "mooring",
       "totem", "hive", "flags", "nest", "vines", "bigshroom", "bloom", "shroomlet", "flower", "leaf", "webpost", "cocoon"}
HAND = {"flower", "shroomlet", "leaf", "bone", "pot", "pots", "crate", "webpost", "vines", "ember"}
SOFT_DROP = {"wall", "wall_low", "pillar", "pillar_low", "spire", "columns", "barkwall", "stemwall", "rockwall", "crystwall"}
COMMON = ("pillar", "pillar_low", "rubble", "pot", "pots", "crate", "bone", "lantern")
# öteki doğal yapılar: tür -> (alet, vuruş); nesnenin kendisi konur
NATIVE = {"ancient_pillar": ("pickaxe", 14), "ruin_statue": ("pickaxe", 14), "mine_lantern": ("pickaxe", 6),
          "mine_support": ("axe", 4), "adobe_ruin": ("pickaxe", 16), "sandstone_arch": ("pickaxe", 22), "inuksuk": ("pickaxe", 12)}
# elle kullanılmayan yapılar: takılı kazma/balta bunları kırar (kullanılanlar tek dokunuşla kırılmasın diye burada yok)
PASSIVE = {"wood_wall", "wood_corner", "block_wall", "wood_fence", "wood_window", "wood_pillar", "wood_step", "support_beam",
           "flower_pot", "painting", "camp_flag", "scarecrow", "electric_fence", "water_pipe",
           "battery43", "star_lantern", "rug", "spike_trap", "road_tunnel"}          # 1.0.0.4.4: dokununca iş gören sensör ve sulayıcı çıktı
WOODEN = {"wood_fence", "wood_pillar", "wood_step", "wood_window", "support_beam", "painting", "camp_flag", "scarecrow", "rug",
          "flower_pot", "wood_wall", "wood_corner", "block_wall"}
# biyomun taşına rengini veren malzeme (tarif: taş + bundan 1); temel taş yazılmadıysa Taş
TOUCH = {"green_forest": "moss", "meadow": "flower", "dense_forest": "fern_frond", "autumn_forest": "dry_leaves", "desert": "sand",
         "snowy_forest": "snow", "snowy_mountains": "ice", "swamp": "swamp_leaf", "rocky_mountains": "gravel",
         "tropical_forest": "broad_leaf", "savanna": "heat_leaf", "tundra": "lichen_tuft", "volcanic": "heatstone",
         "mushroom_forest": "shroom_wood", "ancient_forest": "root", "luminous_forest": "glow_mushroom", "ashlands": "ash",
         "blossom_valley": "poppy", "red_canyon": "clay", "coral_shores": "seashell", "deep_mire": "swamp_root",
         "forgotten_ruins": "vine_strand", "waterfall_valley": "reed", "starfall_fields": "stardust", "root_cave": "cave_root",
         "seep_pools": "clay", "bug_nests": "slime_gel", "clay_tunnels": "clay", "underground_garden": "moss", "coal_seams": "coal",
         "stalactite_forest": "gravel", "echo_canyon": "gravel", "salt_cave": "salt", "rust_gallery": "rust_dirt",
         "fossil_gallery": "bone", "underground_river": "reed", "spider_webs": "spider_silk", "mist_corridor": "dusk_moss",
         "silent_lake": "clay", "magma_chambers": "heatstone", "shadow_pits": "shadow_dirt", "bone_yard": "bone",
         "acid_lakes": "poison_herb", "petrified_forest": "root", "star_well": "stardust", "obsidian_keep": "obsidian",
         "molten_core": "heatstone", "diamond_cliffs": "glass", "ancient_vent": "ash", "crystal_caverns": "crystal_shard",
         "frozen_caverns": "ice", "mushroom_caverns": "glow_mushroom"}
BASE = {"desert": "sandstone", "red_canyon": "sandstone", "savanna": "sandstone"}
RB = {}                              # eşya -> (parça, biyom ya da None)
_BYP = {}                            # parça -> [biyomlar]


def _pieces():
    from ..v1042.sites import PIECES
    return PIECES


def blockable(p):
    return p in _pieces() and p not in NOT_BLOCK and not p.startswith("sf")


def tinted(p):
    """Parça biyomun rengini taşıyor mu (yalnız doğal renkli katmandan oluşuyorsa tek eşyadır)."""
    return any(c in _pieces()[p]["r"] for c in "mac")


def combos():
    """(parça, biyom) çiftleri: her biyomun sekiz yapısı, ortak parçalar ve kampı."""
    from ..v1042.struct_data import PAL, STRUCTS
    from .camp_data import CAMPS
    out = []
    for b in PAL:
        ps = list(COMMON)
        for q in STRUCTS.get(b, ()):
            ps += [x for x in q[1:] if x in _pieces()]
        c = CAMPS.get(b)
        if c:
            ps += ["k_" + c[1]] + ["k_" + x for x in c[2]]
        for p in dict.fromkeys(ps):
            if blockable(p) and p not in ("wall", "wall_low"):
                out.append((p, b))
    done = {p for p, _b in out}
    for p in _pieces():                                           # yalnız tapınaklarda geçenler: ilk biyomun rengiyle
        if blockable(p) and p not in done and p not in ("wall", "wall_low"):
            out.append((p, "forgotten_ruins"))
    return out


def _bname(b):
    from ..biomes import BIOMES
    return BIOMES.get(b, {}).get("name", b)


def register():
    from .. import creative, equipment as EQ, game_state as GS, world as W
    from ..nature import NATURE
    from ..v1037 import materials as M
    from ..v1042.layouts import OPEN, SOFT
    from ..v1042.sites import NAMES
    from ..v1042.struct_data import PAL
    if RB:
        return

    def add(iid, name, piece, b, block, desc, **spec):
        RB[iid] = (piece, b)
        _BYP.setdefault(piece, []).append(b)
        EQ._reg_item(iid, {"name": name, "cat": "placeable", "stack": 30, "place": iid, "value": 3, "desc": desc, "rb43": piece})
        W.OBJ_SPECS[iid] = dict({"hp": 10, "block": block}, **spec)
        creative.BUILD_IDS.add(iid)
    for b in PAL:
        M.MATS[MAT + b] = "Eski"
        M.MAT_HITS[MAT + b] = 2.0
        for k, nm in WALLS.items():
            add("rk_%s__%s" % (k, b), "%s (%s)" % (nm, _bname(b)), k, b, k != "floor",
                "%s yapılarından sökülmüş. İnşa'da Döndür ile çevrilir." % _bname(b), **({"floor": True} if k == "floor" else {}))
    for p, b in combos():
        t = tinted(p)
        iid = "rb_%s__%s" % (p, b) if t else "rb_" + p
        if iid in RB:
            continue
        nm = NAMES.get(p, "Eski Taş")
        add(iid, "%s (%s)" % (nm, _bname(b)) if t else nm, p, b if t else None, p not in SOFT and p not in OPEN,
            "Doğal yapılardan sökülen parça. Çiftliğini ya da üssünü süsler.")
    for k in NATIVE:
        if k in NATURE:
            add("rn_" + k, NATURE[k]["name"], "n:" + k, None, bool(NATURE[k].get("block")), "Doğal yapılardan sökülen parça.")


# parça -> (malzemeler, istasyon, adet). "S" biyomun temel taşı, "T" biyomun rengini veren malzeme; istasyon t: Taş Kesme
# Tezgâhı, m: Marangoz Tezgâhı (kullanıcı 2026-12-29 23:07: "Hepsi böyle olsun" + aynı mantık bütün yapı parçalarında)
_T, _M = "t", "m"
RECIPE = {
    "wall": ({"S": 4, "T": 1}, _T, 4), "corner": ({"S": 4, "T": 1}, _T, 4), "low": ({"S": 2, "T": 1}, _T, 4),
    "floor": ({"S": 2, "T": 1}, _T, 4),
    "pillar": ({"S": 4, "T": 1}, _T, 2), "pillar_low": ({"S": 2, "T": 1}, _T, 2), "rubble": ({"S": 2, "T": 1}, _T, 2),
    "pot": ({"clay": 2, "T": 1}, _T, 2), "pots": ({"clay": 4, "T": 1}, _T, 2), "crate": ({"wood": 4}, _M, 1),
    "bone": ({"bone": 2}, _T, 1), "lantern": ({"iron_ingot": 1, "torch": 1, "T": 1}, _T, 2),
    "rune": ({"S": 6, "T": 2}, _T, 1), "stump": ({"wood": 4, "T": 1}, _M, 1), "bigtree": ({"wood": 14, "T": 2}, _M, 1),
    "shroomlet": ({"mushroom": 2, "T": 1}, _M, 2), "rootarch": ({"wood": 8, "T": 2}, _M, 1),
    "tent": ({"wood": 4, "cloth": 3, "T": 1}, _M, 1), "firepit": ({"S": 4, "T": 1}, _T, 1),
    "well": ({"S": 8, "rope": 1, "T": 1}, _T, 1), "statue": ({"S": 8, "T": 1}, _T, 1),
    "hive": ({"wood": 4, "honey": 2, "T": 1}, _M, 1), "flower": ({"flower": 2, "T": 1}, _M, 2),
    "bloom": ({"flower": 4, "leaves": 4, "T": 1}, _M, 1), "flags": ({"wood": 2, "cloth": 2, "T": 1}, _M, 1),
    "cart": ({"wood": 8, "iron_ingot": 1, "T": 1}, _M, 1), "sundial": ({"S": 5, "gold_ingot": 1, "T": 1}, _T, 1),
    "vines": ({"fiber": 4, "T": 1}, _M, 2), "monolith": ({"S": 8, "T": 1}, _T, 1), "shelf": ({"wood": 6}, _M, 1),
    "idol": ({"S": 3, "gold_ingot": 3, "T": 1}, _T, 1), "nest": ({"wood": 3, "feather": 3, "T": 1}, _M, 1),
    "skull": ({"bone": 8, "T": 1}, _T, 1), "totem": ({"wood": 8, "T": 2}, _M, 1), "grave": ({"S": 3, "T": 1}, _T, 1),
    "arch": ({"S": 10, "T": 1}, _T, 1), "leaf": ({"leaves": 3, "T": 1}, _M, 2),
    "gears": ({"iron_ingot": 1, "gear": 2, "T": 1}, _T, 1), "bell": ({"copper_ingot": 4, "wood": 2, "T": 1}, _T, 1),
    "obelisk": ({"S": 10, "T": 1}, _T, 1), "head": ({"S": 14, "T": 2}, _T, 1), "coffin": ({"S": 8, "T": 1}, _T, 1),
    "fountain": ({"S": 10, "T": 1}, _T, 1), "ribs": ({"bone": 10, "T": 1}, _T, 1), "ice": ({"ice": 3, "T": 1}, _T, 1),
    "spire": ({"S": 4, "T": 1}, _T, 1), "tusks": ({"bone": 6, "T": 1}, _T, 1), "altar": ({"S": 8, "gold_ingot": 1, "T": 1}, _T, 1),
    "crystal": ({"crystal_shard": 3, "T": 1}, _T, 1), "cage": ({"iron_ingot": 4}, _T, 1), "kiln": ({"S": 6, "clay": 4, "T": 1}, _T, 1),
    "boat": ({"wood": 6, "T": 1}, _M, 1), "dolmen": ({"S": 12, "T": 1}, _T, 1), "columns": ({"S": 6, "T": 1}, _T, 1),
    "mound": ({"clay": 8, "T": 1}, _T, 1), "star": ({"S": 4, "stardust": 3, "T": 1}, _T, 1),
    "ember": ({"S": 2, "coal": 2, "T": 1}, _T, 2), "geyser": ({"S": 6, "T": 2}, _T, 1),
    "bigshroom": ({"shroom_wood": 6, "mushroom": 3, "T": 1}, _M, 1), "cocoon": ({"spider_silk": 5, "T": 1}, _M, 1),
    "shell": ({"seashell": 6, "T": 1}, _T, 1), "throne": ({"S": 8, "gold_ingot": 1, "T": 1}, _T, 1),
    "glow": ({"S": 3, "glow_mushroom": 2, "T": 1}, _T, 1), "orrery": ({"copper_ingot": 3, "gear": 2, "glass": 2, "T": 1}, _T, 1),
    "lens": ({"glass": 4, "gold_ingot": 1, "S": 2, "T": 1}, _T, 1), "wreckship": ({"wood": 16, "cloth": 4, "T": 1}, _M, 1),
    "coral": ({"coral": 3}, _T, 1), "clam": ({"seashell": 5, "T": 1}, _T, 1), "anchor": ({"iron_ingot": 5, "T": 1}, _T, 1),
    "mooring": ({"wood": 3, "rope": 1}, _M, 1), "hourglass": ({"glass": 4, "sand": 4, "wood": 2, "T": 1}, _T, 1),
    "salt": ({"salt": 3}, _T, 1), "fossil": ({"S": 4, "bone": 3, "T": 1}, _T, 1), "webpost": ({"wood": 2, "spider_silk": 2}, _M, 1),
    "brazier": ({"iron_ingot": 2, "coal": 1, "T": 1}, _T, 1), "barkwall": ({"wood": 4, "T": 1}, _M, 4),
    "stemwall": ({"shroom_wood": 4, "T": 1}, _M, 4), "rockwall": ({"S": 4, "T": 1}, _T, 4), "crystwall": ({"S": 3, "crystal_shard": 1, "T": 1}, _T, 4),
    "k_lean": ({"wood": 6, "leaves": 4, "T": 1}, _M, 1), "k_stew": ({"iron_ingot": 3, "wood": 2, "T": 1}, _T, 1),
    "k_log": ({"wood": 3}, _M, 1), "k_tools": ({"wood": 4, "iron_ingot": 1}, _M, 1), "k_pack": ({"leather": 3, "T": 1}, _M, 1),
    "k_yurt": ({"wood": 6, "wool": 4, "T": 1}, _M, 1), "k_roll": ({"cloth": 2, "wool": 1, "T": 1}, _M, 1),
    "k_barrel": ({"wood": 5, "iron_ingot": 1, "T": 1}, _M, 1), "k_flag": ({"wood": 1, "cloth": 1, "T": 1}, _M, 1),
    "k_root": ({"wood": 10, "T": 2}, _M, 1), "k_rack": ({"wood": 3, "hide": 1, "T": 1}, _M, 1),
    "k_lamp": ({"wood": 2, "torch": 1, "glass": 1, "T": 1}, _M, 1), "k_canvas": ({"wood": 4, "cloth": 4, "T": 1}, _M, 1),
    "k_awning": ({"wood": 4, "cloth": 3, "T": 1}, _M, 1), "k_table": ({"wood": 5, "cloth": 1, "T": 1}, _M, 1),
    "k_teepee": ({"wood": 5, "leather": 4, "T": 1}, _M, 1), "k_igloo": ({"snow": 12, "T": 2}, _T, 1),
    "k_scope": ({"copper_ingot": 2, "glass": 2, "wood": 2, "T": 1}, _M, 1), "k_stilt": ({"wood": 12, "T": 1}, _M, 1),
    "k_fish": ({"wood": 4, "rope": 1}, _M, 1), "k_rock": ({"S": 12, "T": 1}, _T, 1),
    "k_hammock": ({"wood": 4, "rope": 2, "cloth": 2, "T": 1}, _M, 1), "k_hut": ({"wood": 8, "reed": 6, "T": 1}, _M, 1),
    "k_bone": ({"bone": 8, "leather": 4, "T": 1}, _M, 1), "k_shroom": ({"shroom_wood": 10, "mushroom": 4, "T": 1}, _M, 1),
    "k_cryst": ({"crystal_shard": 6, "cloth": 2, "T": 1}, _T, 1), "k_mine": ({"wood": 10, "S": 4, "T": 1}, _M, 1),
    "k_bell": ({"wood": 4, "cloth": 5, "T": 1}, _M, 1), "k_boat": ({"wood": 10, "T": 1}, _M, 1),
    "k_dome": ({"glass": 8, "iron_ingot": 2, "T": 1}, _T, 1), "k_wagon": ({"wood": 10, "cloth": 3, "iron_ingot": 1, "T": 1}, _M, 1),
    "n:ancient_pillar": ({"stone": 6}, _T, 1), "n:ruin_statue": ({"stone": 8}, _T, 1), "n:mine_lantern": ({"iron_ingot": 1, "torch": 1}, _T, 1),
    "n:mine_support": ({"wood": 4}, _M, 1), "n:adobe_ruin": ({"clay": 6, "sand": 2}, _T, 1), "n:sandstone_arch": ({"sandstone": 10}, _T, 1),
    "n:inuksuk": ({"stone": 5}, _T, 1)}


def recipe_of(it):
    """(malzemeler, istasyon, adet): taş parçalar Taş Kesme Tezgâhı'nda, ahşap ve bezler Marangoz Tezgâhı'nda."""
    from .chests43 import CARP
    p, b = RB[it]
    needs, st, n = RECIPE[p]
    out = {}
    for k, v in needs.items():
        k = BASE.get(b, "stone") if k == "S" else TOUCH.get(b, "moss") if k == "T" else k
        out[k] = out.get(k, 0) + v
    return out, "stonecutter" if st == _T else CARP, n


def register_recipes():
    """Bütün yapı parçalarının tarifi. "grp": üretimde parça tek satırdır, biyomu içinden seçilir."""
    from .. import equipment as EQ
    if "rk_wall__green_forest" in EQ.RECIPE_BY_ID:
        return
    for it, (p, b) in RB.items():
        needs, st, n = recipe_of(it)
        r = EQ._reg_recipe(it, it, needs, st, 2.0 if n > 1 else 3.0, n)
        r = r or EQ.RECIPE_BY_ID[it]
        if b is not None and len(_BYP[p]) > 1:
            r["grp"], r["grp_b"] = "rb:" + p, _bname(b)


def item_for(p, b):
    """Parçanın eşyası; o biyomda kaydı yoksa rengi en yakın biyomunki."""
    b = b or "green_forest"
    if p in WALLS:
        return "rk_%s__%s" % (p, b)
    if not blockable(p):
        return None
    if not tinted(p):
        return "rb_" + p
    bs = _BYP.get(p)
    if not bs:
        return None
    if b not in bs:
        from ..v1042.struct_data import PAL
        c = PAL.get(b, (170, 166, 150))
        c = c[0] if isinstance(c[0], tuple) else c
        b = min(bs, key=lambda q: sum((PAL[q][0][i] - c[i]) ** 2 for i in range(3)))
    return "rb_%s__%s" % (p, b)


def is_corner(it):
    return it == "wood_corner" or RB.get(it, ("",))[0] == "corner"


def wall_like(it):
    """İnşa çubuğunda duvar gibi dönen parça: "corner", "wall" ya da None."""
    q = RB.get(it, ("",))[0]
    return "corner" if is_corner(it) else "wall" if it == "wood_wall" or q in ("wall", "low") else None


def cells(p, tx, ty):
    """Parçanın kapladığı karolar: [(x, y, engel mi)]."""
    from ..v1042.layouts import OPEN, SOFT, span
    if p in WALLS or p.startswith("n:"):
        return [(tx, ty, True)]
    n = span(p)
    out = [(tx - (n - 1) // 2 + i, ty) for i in range(n)]
    return [(x, y, not (p in SOFT or p in OPEN and (x, y) not in (out[0], out[-1]))) for x, y in out]


def piece_item(obj):
    """Dünyadaki nesnenin eşyası (kırılınca gelen) ya da None."""
    k, d = obj["kind"], obj.get("data") or {}
    m = d.get("wood") or ""
    if m.startswith(MAT) and k in ("wood_wall", "wood_floor"):
        if k == "wood_floor":
            return item_for("floor", m[3:])
        return item_for("low" if d.get("lo") else "wall" if d.get("v") in ("h", "v", None) else "corner", m[3:])
    if k.startswith("s42_"):
        p = k[4:]
        return item_for({"wall": "wall", "wall_low": "low"}.get(p, p), d.get("b"))
    if k in NATIVE:
        return "rn_" + k
    return None


def tool_for(g, obj):
    """Bu nesneyi kırmak için takılı aletlerden hangisi: "pickaxe" / "axe" (öncelik sırasıyla) ya da ()."""
    from ..v1042 import sites as S
    k, d = obj["kind"], obj.get("data") or {}
    if k.startswith("s42_"):
        o = S.parent(g.world, obj)
        if o is None or not breakable(g, o):
            return ()
        p = o["kind"][4:]
        if p in HAND and not o["data"].get("pl"):
            return ()
        return ("axe", "pickaxe") if p in AXE else ("pickaxe",)
    if k in NATIVE:
        return (NATIVE[k][0],)
    if k in PASSIVE:
        m = d.get("wood") or ""
        from ..v1037 import materials as M
        if m.startswith(MAT):
            return ("pickaxe",)
        return ("axe", "pickaxe") if k in WOODEN and m not in M.MATS else ("pickaxe", "axe")
    return ()


def locked(g, o):
    """Tapınağın sağlam duvarı bulmaca çözülünce kırılır (kullanıcı 2026-12-29 23:08); hazine odasınınkiler kilidi de açılınca.
    Bulmacası olmayan dev yapılarda hazine sandığı açılınca. Kırılabilir olunca "t" işareti kalkar."""
    d = o["data"]
    if not d.get("t"):
        return False
    from ..v1042 import mechanics as MC, sites as S
    p = S.at(g.world, o["tx"], o["ty"])
    if p is None:
        return True
    gold = [c for c, v in p["obj"].items() if v[0] == "goldchest"]
    if p["kind"] == "temple":
        if not MC.tst(g, p).get("solved"):
            return True
        if any(max(abs(o["tx"] - x), abs(o["ty"] - y)) <= 5 for x, y in gold) and MC.pieces(g, p, "tdoor_lock"):
            return True
    elif any((g.world.obj_at(*c) or {"data": {"open": 1}})["data"].get("open") is None for c in gold):
        return True
    d["t"] = 0
    return False


def breakable(g, o):
    """s42 parçası şu an kazma/baltayla kırılır mı (düzenek, sağlam duvar ve işi bitmemiş parça kırılmaz)."""
    from ..v1042 import sites as S
    p, d = o["kind"][4:], o["data"]
    if locked(g, o) or not blockable(p):
        return False
    if d.get("pl"):
        return S.DOES.get(p) not in S.DAILY
    if p in S.BREAK:
        return True
    e = S.DOES.get(p)
    if e is None:
        return p not in S.HANDLERS or bool(d.get("used") or d.get("done"))
    return e not in S.DAILY and bool(d.get("used"))


def give(g, iid, cx, cy):
    if iid is None:
        return
    g.world.spawn_drop([iid, 1], cx, cy, delay=0.35)


def _take_apart(g, obj):
    """s42 parçasını yan karolarıyla kaldırır, eşyasını düşürür."""
    w = g.world
    cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
    for dx in range(-3, 4):
        o = w.obj_at(obj["tx"] + dx, obj["ty"])
        if o is not None and o["kind"] == "s42_block" and o["data"].get("p") == [obj["tx"], obj["ty"]]:
            w.remove_object(o)
    w.remove_object(obj)
    give(g, piece_item(obj), cx, cy)
    g.sound("crumble")
    g.fx("dust", cx, cy, 0.9)
    return True


def strike(g, o, p):
    """İşi bitmiş ya da oyuncunun koyduğu parçaya vuruş."""
    from ..v1042 import sites as S
    d, tool = o["data"], g._demolish_tool()
    axe = p in AXE
    if tool is None:
        g.msg("%s: %s ile kırılır." % (S.NAMES.get(p, "Eski Taş"), "balta" if axe else "kazma"), 1.6)
        g.player.action_cd = 0.45
        return None
    if not axe and ITEMS[tool].get("tool") == "axe" and ITEMS[tool].get("sub") not in ("hammer", "war_axe"):
        g.msg("Bunu kırmak için kazma gerekli.", 1.6)
        g.player.action_cd = 0.45
        return None
    full = 3 if d.get("pl") else 6
    d["bh"] = int(d.get("bh", full)) - 1
    g.hit_fx[o["id"]] = 0.15
    g.health.spend(1.0)
    g.player.action_cd = 0.35
    cx, cy = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
    g.burst(cx, cy, (0.6, 0.55, 0.5), 3)
    g.sound("chop" if axe else "mine")
    g.world.mark_changed(o)
    if d["bh"] <= 0:
        t = g.current_tool()
        if t and t[2]:
            g._wear(t[1])
        return _take_apart(g, o)
    return None


# ====================================================================== oyun
def install(Game):
    register()
    register_recipes()
    from .. import game_state as GS, world as W
    from ..v1042 import sites as S
    from ..world import World
    from . import walls43 as W43

    # ------------------------------------------------ dünya üretimi: sağlam olmayan kalıntı duvarı gerçek duvar
    def as_wall(p, v):
        return v is not None and v[0] in ("wall", "wall_low") and not v[1].get("t") and not p.get("water")

    def wrap(cls):
        _go = cls.gen_object_kind

        def gen_object_kind(self, tx, ty, tile):
            k = _go(self, tx, ty, tile)
            if k in ("s42_wall", "s42_wall_low"):
                p = S.at(self, tx, ty)
                if p is not None and as_wall(p, p["obj"].get((tx, ty))):
                    return "wood_wall"
            return k
        cls.gen_object_kind = gen_object_kind
    from ..underground import CaveLayer
    wrap(W.World)
    wrap(CaveLayer)
    _var = World._variant

    def _variant(self, obj):
        if obj["kind"] != "wood_wall":
            return _var(self, obj)
        c = (obj["tx"], obj["ty"])
        p = S.at(self, *c)
        v = p["obj"].get(c) if p else None
        d = obj["data"]
        d["wood"], d["j"], d["nat"] = MAT + (p["b"] if p else "forgotten_ruins"), ["c", "c"], 1
        d["v"] = "h"
        if v is None:
            return None
        q = [int((p["obj"].get((c[0] + i, c[1] + j)) or ("",))[0] in ("wall", "wall_low", "wall_fake", "pillar", "pillar_low"))
             for i, j in ((-1, 0), (1, 0), (0, -1), (0, 1))]
        n = W43.MASK[tuple(q)]
        if n == "post":                                           # tek kalmış parça duvarının yönünü korur
            far = [(p["obj"].get((c[0] + i, c[1] + j)) or ("",))[0] in ("wall", "wall_low")
                   for i, j in ((0, -2), (0, 2), (0, -3), (0, 3))]
            n = "v" if any(far) else "h"
        d["v"] = {"end_l": "h", "end_r": "h", "end_t": "v", "end_b": "v"}.get(n, n)
        if v[0] == "wall_low":
            d["lo"] = 1
        return None
    World._variant = _variant

    # ------------------------------------------------ koyma
    _can = World.can_place

    def can_place(self, kind, tx, ty):
        q = RB.get(kind)
        if q is None:
            return _can(self, kind, tx, ty)
        p = q[0]
        if p == "floor":
            return _can(self, "wood_floor", tx, ty)
        if p in WALLS:
            return _can(self, "wood_wall", tx, ty)
        return all(_can(self, "table", x, y) for x, y, _b in cells(p, tx, ty))
    World.can_place = can_place
    _pl = World.place

    def place(self, kind, tx, ty, rot=0, *a, **k):
        q = RB.get(kind)
        if q is None:
            return _pl(self, kind, tx, ty, rot, *a, **k)
        p, b = q
        if p == "floor":
            o = _pl(self, "wood_floor", tx, ty)
            o["data"]["wood"] = MAT + b
            return o
        if p in WALLS:
            o = _pl(self, "wood_corner" if p == "corner" else "wood_wall", tx, ty, rot)
            o["data"]["wood"] = MAT + b
            if p == "low":
                o["data"]["lo"] = 1
            return o
        if p.startswith("n:"):
            o = _pl(self, p[2:], tx, ty)
        else:
            o = _pl(self, "s42_" + p, tx, ty)
            if b:
                o["data"]["b"] = b
            for x, y, blk in cells(p, tx, ty):
                if blk and (x, y) != (tx, ty):
                    _pl(self, "s42_block", x, y)["data"].update({"p": [tx, ty], "pl": 1})
        o["data"]["pl"] = 1
        if rot % 2:
            o["data"]["fl"] = 1
        return o
    World.place = place
    _ok = Game._placement_ok

    def _placement_ok(self, kind, tx, ty):
        if kind not in RB:
            return _ok(self, kind, tx, ty)
        if not _ok(self, kind, tx, ty):
            return False
        pl = self.player
        for x, y, blk in cells(RB[kind][0], tx, ty):
            if blk and (x, y) != (tx, ty) and x * TILE - pl.radius < pl.x < (x + 1) * TILE + pl.radius and \
                    y * TILE - pl.radius < pl.y < (y + 1) * TILE + pl.radius:
                return False
        return True
    Game._placement_ok = _placement_ok
    _ps = Game.place_selected

    def place_selected(self):
        if self.selected_item() in RB and not getattr(self, "is_guest_turn", False):
            it = self.selected_item()                             # yeri ve yönü inşa çubuğunda seçilir
            self.ui_request = ("build43", it)
            return True
        return _ps(self)
    Game.place_selected = place_selected

    # ------------------------------------------------ kırma
    _hint = S.hint

    def hint(g, obj):
        o = S.parent(g.world, obj)
        if o is not None and o["data"].get("t"):
            locked(g, o)                                          # bulmaca çözüldüyse "Kazma ile kırılır" yazar
        return _hint(g, obj)
    S.hint = hint
    _nature = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        k = obj["kind"]
        if k in NATIVE and (obj["data"].get("pl") or spec.get("type") == "decor" or k in ("adobe_ruin", "sandstone_arch", "inuksuk",
                                                                                         "mine_support")):
            tool, hp = NATIVE[k]
            if obj["data"].get("pl"):
                hp = 3
            if obj["hp"] > hp:
                obj["hp"] = hp
            if spec.get("type") == "decor" and self._demolish_tool() is None:
                return _nature(self, obj, spec, cx, cy)
            if not self._hit_resource(obj, tool, tool == "axe", "Bunu kırmak için kazma gerekli."):
                return None
            self.sound("mine" if tool == "pickaxe" else "chop")
            self.burst(cx, cy, (0.6, 0.55, 0.5), 3)
            if obj["hp"] <= 0:
                self.world.remove_object(obj)
                give(self, "rn_" + k, cx, cy)
                self.sound("crumble")
                self.fx("dust", cx, cy, 0.9)
            return True
        return _nature(self, obj, spec, cx, cy)
    Game._interact_nature = _interact_nature
    _touch = Game.site_touch

    def site_touch(self, obj):
        p, d = obj["kind"][4:], obj["data"]
        if d.get("pl"):
            if S.DOES.get(p) in S.DAILY and self._demolish_tool() is None:
                return _touch(self, obj)
            if S.DOES.get(p) in S.DAILY and ITEMS[self._demolish_tool()].get("sub") != "hammer":
                return _touch(self, obj)
            return strike(self, obj, p)
        if S.DOES.get(p) in S.DAILY and self._demolish_tool() and ITEMS[self._demolish_tool()].get("sub") == "hammer":
            return strike(self, obj, p)
        if blockable(p) and p not in S.BREAK and breakable(self, obj):
            return strike(self, obj, p)
        return _touch(self, obj)
    Game.site_touch = site_touch
    from ..v1042 import mechanics as MC
    _fk = MC.fake

    def fake(g, o, p):
        """Çatlak duvar yıkılınca bloğu da gelir (tapınak düzeneğindeki hariç)."""
        r = _fk(g, o, p)
        if g.world.objects.get(o["id"]) is None and not o["data"].get("t"):
            give(g, item_for("wall", o["data"].get("b")), (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE)
        return r
    MC.fake = fake
    if S.HANDLERS.get("wall_fake") is _fk:
        S.HANDLERS["wall_fake"] = fake
    _sb = Game._site_break

    def _site_break(self, obj, k, cx, cy):
        if obj["data"].get("t") and locked(self, obj):
            tp = S.at(self.world, obj["tx"], obj["ty"])
            self.msg("Bulmaca çözülmeden bu duvar kırılmaz." if tp is not None and tp["kind"] == "temple" else
                     "Hazinesi bulunmadan bu duvar kırılmaz.", 1.8)
            self.player.action_cd = 0.5
            return None
        it = None if obj["data"].get("t") else piece_item(obj)
        keep = S.BREAK[k]
        if it is not None and k in SOFT_DROP:                     # taş yerine bloğun kendisi
            S.BREAK[k] = (keep[0], keep[1], {}, keep[3])
        try:
            r = _sb(self, obj, k, cx, cy)
        finally:
            S.BREAK[k] = keep
        if r:
            give(self, it, cx, cy)
        return r
    Game._site_break = _site_break
    _dem = Game._demolish

    def _demolish(self, obj):
        k = obj["kind"]
        if k.startswith("s42_"):
            return _take_apart(self, obj)
        if k in NATIVE:
            self.world.remove_object(obj)
            give(self, "rn_" + k, (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE)
            return True
        it = piece_item(obj)
        if it is None:
            return _dem(self, obj)
        self.world.remove_object(obj)
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        if self.inventory.add(it, 1):
            self.world.spawn_drop([it, 1], cx, cy, delay=0.4)
        self.burst(cx, cy, (0.6, 0.55, 0.5), 6)
        self.msg("%s çantana geldi." % ITEMS[it]["name"], 1.5)
        self.sound("crumble")
        return True
    Game._demolish = _demolish
    _td = Game._try_demolish

    def _try_demolish(self, obj):
        d = obj.get("data") or {}
        if obj["kind"] == "wood_wall" and (d.get("wood") or "").startswith(MAT):
            it = self._demolish_tool()
            if it is None or ITEMS[it].get("tool") == "axe" and ITEMS[it].get("sub") not in ("hammer", "war_axe"):
                self.msg("Bunu kırmak için kazma gerekli.", 1.6)
                self.player.action_cd = 0.45
                return True
        return _td(self, obj)
    Game._try_demolish = _try_demolish
    _rt = Game.build_remove_target

    def build_remove_target(self):
        """İnşa > Kaldır: oyuncunun koyduğu kalıntı parçaları ve yapıların taş döşemesi de sökülür."""
        tx, ty = self.build_target()
        o = self.world.obj_at(tx, ty)
        if o is not None:
            if o["kind"].startswith("s42_"):
                o = S.parent(self.world, o)
                if o is not None and o["data"].get("pl"):
                    return o
            elif o["kind"] in NATIVE and o["data"].get("pl"):
                return o
            elif o["kind"] == "wood_wall" and o["data"].get("nat"):
                return None                                       # doğal duvar kazmayla kırılır
        o = _rt(self)
        if o is None and slab_at(self.world, tx, ty) is not None:
            return {"kind": "wood_floor", "slab43": (tx, ty), "tx": tx, "ty": ty, "data": {}, "id": "slab"}
        return o
    Game.build_remove_target = build_remove_target
    _rm = Game.build_remove

    def build_remove(self):
        o = self.build_remove_target()
        if o is not None and o.get("slab43"):
            b = slab_at(self.world, *o["slab43"])
            self.world.slab43.add(o["slab43"])
            it = item_for("floor", b)
            if self.inventory.add(it, 1):
                self.world.spawn_drop([it, 1], (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE, delay=0.4)
            self.sound("crumble")
            self.msg("%s çantana geldi." % ITEMS[it]["name"], 1.5)
            return True
        return _rm(self)
    Game.build_remove = build_remove

    # ------------------------------------------------ sökülen döşeme kayıtta
    _init, _save = World.__init__, World.to_save

    def __init__(self, seed, gen_version=None, scarcity=0.0, saved=None, opts=None):
        self.slab43 = {tuple(c) for c in (saved or {}).get("slab43", [])}
        _init(self, seed, gen_version, scarcity, saved, opts)

    def to_save(self):
        d = _save(self)
        if self.slab43:
            d["slab43"] = sorted(list(c) for c in self.slab43)
        return d
    World.__init__, World.to_save = __init__, to_save

    # ------------------------------------------------ takılı kazma ve balta
    _need = Game._kit_need

    def _kit_need(self):
        if self.player is None:
            return None
        o = self.find_target_object()
        if o is not None:
            q = tool_for(self, o)
            if q:
                if self._demolish_tool():                         # eldeki alet öncelikli
                    return None
                try:
                    if self.melee_target(30) is not None:         # önünde canlı varsa önce ona vurulur
                        return "melee"
                except Exception:
                    pass
                for n in q:
                    if self._kit_pick(n) is not None:
                        return n
                return None
        return _need(self)
    Game._kit_need = _kit_need
    _suit = Game._held_suits

    def _held_suits(self, need):
        o = self.find_target_object() if self.player is not None and need in ("axe", "pickaxe") else None
        if o is not None and tool_for(self, o):
            return self._demolish_tool() is not None
        return _suit(self, need)
    Game._held_suits = _held_suits
    _ns = Game.near_station

    def near_station(self, station):
        """Üretim listesi tazelenirken aynı istasyon bir kez aranır."""
        c = self.__dict__.get("_ns43")
        if c is None:
            return _ns(self, station)
        if station not in c:
            c[station] = _ns(self, station)
        return c[station]
    Game.near_station = near_station
    _ctx = Game.context_action

    def context_action(self):
        """Düğmede "Vur" yazsın: takılı ya da eldeki aletle kırılacak yapı."""
        c = _ctx(self)
        if c == "interact":
            o = self.find_target_object()
            if o is not None and (o["kind"] in PASSIVE or o["kind"].startswith("s42_")) and o["kind"] != "s42_block":
                q = tool_for(self, o)
                if q and (self._demolish_tool() or any(self._kit_pick(n) for n in q)):
                    return "gather"
        return c
    Game.context_action = context_action


def slab_at(w, tx, ty):
    """Bu karoda bir yapının taş döşemesi varsa biyomu."""
    from ..v1042 import sites as S
    if (tx, ty) in w.slab43 or w.floor_at(tx, ty) is not None:
        return None
    p = S.at(w, tx, ty)
    return p["b"] if p is not None and p["slab"].get((tx, ty)) in (0, 1, 2) else None
