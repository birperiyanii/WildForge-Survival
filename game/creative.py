"""v0.6.0 Yaratıcı Mod: yaratıcı envanter (merkezi veriden otomatik kategoriler), dünya düzenleme araçları,
geri alma/yineleme, zaman ve hava kontrolü, canlı/NPC yönetimi, uçuş.

Kategoriler eşya/canlı/meslek/nesne verisinden otomatik üretilir: yeni bir eşya eklendiğinde yaratıcı
menü için ayrıca kod yazmak gerekmez. Bütün düzenlemeler geri alınabilir değişiklik kayıtlarıdır
(karo: eski/yeni değer; nesne: tam kopya) ve geçmiş sınırlıdır."""
import copy
import random

from .biomes import (BIOMES, WATER, DEEP, GRASS, FOREST, SAND, SNOW, ROCKY, MOUNTAIN, MEADOW, DIRT_FLOOR)
from .config import TILE
from .items import ITEMS

HISTORY_LIMIT = 60            # geri alınabilir işlem sayısı
HISTORY_CELLS = 30000         # geçmişteki toplam değişiklik sınırı (bellek)
MAX_RADIUS = 6                # alan araçlarının en büyük yarıçapı (13x13)
CONFIRM_RADIUS = 4            # bu yarıçaptan büyük silme/temizleme onay ister

# ---------------------------------------------------------------- yaratıcı envanter kategorileri
BUILD_IDS = {"wood_floor", "wood_wall", "wood_door", "wood_roof", "wood_fence", "rail", "mech_door", "pressure_plate"}
MINERAL_WORDS = ("ore", "ingot", "alloy", "coal", "diamond", "emerald", "ruby", "sapphire", "amethyst", "obsidian",
                 "crystal_shard", "starstone", "refined_crystal")
PLANT_WORDS = ("seed_", "flower", "herb", "moss", "acorn", "sapling", "mushroom", "glowcap")
VEHICLES = {"boat", "raft", "minecart"}


def item_category(iid):
    """Eşyanın yaratıcı envanter kategorisi (eşya verisinden türetilir)."""
    it = ITEMS[iid]
    cat = it.get("cat")
    if iid in VEHICLES:
        return "vehicles"
    if iid in FARM_PRODUCE:
        return "farm"
    if cat == "placeable":
        return "build" if iid in BUILD_IDS else "furniture"
    if cat in ("weapon", "ammo"):
        return "weapons"
    if cat == "armor":
        return "armor"
    if cat == "accessory":
        return "special"
    if cat == "tool":
        return "tools"
    if cat in ("potion", "medical"):
        return "potions"
    if cat in ("food", "drink"):
        return "farm" if iid in FARM_PRODUCE else "food"
    if any(w in iid for w in MINERAL_WORDS):
        return "minerals"
    if any(iid.startswith(w) or w in iid for w in PLANT_WORDS):
        return "plants"
    if cat in ("resource", "material"):
        return "resources"
    return "special"


FARM_PRODUCE = {"wheat", "corn", "potato", "carrot", "onion", "tomato", "pumpkin", "beans", "rice", "strawberry",
                "blueberry", "grape", "watermelon", "melon", "cotton", "ember_pepper", "egg", "bowl_milk", "wool"}

CATEGORIES = (                      # (id, ad) — PDF'teki yaratıcı envanter kategorileri
    ("blocks", "Bloklar"), ("build", "İnşa"), ("furniture", "Mobilya ve Dekor"), ("tools", "Araçlar"), ("weapons", "Silahlar"),
    ("armor", "Zırhlar"), ("resources", "Kaynaklar"), ("minerals", "Mineraller"), ("plants", "Bitkiler"),
    ("farm", "Tarım Ürünleri"), ("food", "Yiyecekler"), ("potions", "İksirler"), ("vehicles", "Su Araçları"),
    ("special", "Özel"), ("creatures", "Canlılar"), ("mounts", "Binekler"), ("npcs", "NPC'ler"),
    ("nature", "Doğa Nesneleri"), ("structures", "Hazır Yapılar"),
)


def _items_in(cat):
    return sorted((i for i in ITEMS if not i.startswith("any_") and not ITEMS[i].get("hidden") and item_category(i) == cat),
                  key=lambda i: ITEMS[i]["name"])


MOUNT_KINDS = ("horse", "camel")
NATURE_KINDS = ("tree", "oak", "beech", "maple_red", "maple_orange", "birch_yellow", "palm", "pine_snow", "fir_snow",
                "jungle_tree", "banana_tree", "swamp_tree", "dead_tree", "giant_mushroom", "bush", "tall_grass",
                "fern", "flower_red", "flower_yellow", "flower_blue", "mushroom", "rock", "boulder", "pebble",
                "cactus", "reeds", "lily", "crystal_cluster", "stalagmite", "fallen_log")
NATURE_TR = {"tree": "Ihlamur Ağacı", "bush": "Çalı", "tall_grass": "Uzun Ot", "mushroom": "Mantar", "rock": "Kaya",
             "boulder": "Büyük Kaya", "pebble": "Çakıl"}


def nature_name(k):
    from .nature import NATURE
    return NATURE_TR.get(k) or (NATURE.get(k) or {}).get("name") or OBJ_SPECS.get(k, {}).get("name") or \
        k.replace("_", " ").title()


STRUCT_PREFABS = (  # (ad, nesne türü, görsel) — köy yapı parçaları
    ("Ahşap Ev", "v_house", "vh_wood"), ("Taş Ev", "v_house", "vh_stone"), ("Kulübe", "v_house", "vh_cabin"),
    ("Çiftlik Evi", "v_house", "vh_farm"), ("Vaha Evi", "v_house", "vh_oasis"), ("Mantar Evi", "v_house", "vh_glow"),
    ("Ahır", "v_barn", "v_barn_wood"), ("Gözetleme Kulesi", "v_tower", "v_tower_wood"), ("Kuyu", "v_well", "v_well"),
    ("Pazar Tezgâhı", "v_stall", "v_stall_wood"), ("İlan Panosu", "v_board", "v_board"), ("Totem", "v_totem", "v_totem"),
    ("Mangal", "v_brazier", "v_brazier"), ("Sancak", "v_banner", "v_banner"),
)


def entry_name(key):
    """Bir yaratıcı envanter anahtarının görünen adı."""
    for c, _ in CATEGORIES:
        for e in entries(c):
            if e[0] == key:
                return e[1]
    return key.partition(":")[2]


def entries(cat, query=""):
    """Kategori (ya da arama) için [(anahtar, ad, ikon türü, ikon adı)]. Arama bütün kategorilerde yapılır."""
    from .entities import SPECS
    from .npcs import PROFS
    from .world import OBJ_SPECS
    q = (query or "").strip().lower()
    out = []

    def add(key, name, kind, icon):
        if not q or q in name.lower() or q in key.lower():
            out.append((key, name, kind, icon))
    cats = [c for c, _ in CATEGORIES] if q else [cat]
    for c in cats:
        if c == "blocks":                                  # zemin blokları (Alan Doldur aracıyla yerleştirilir)
            for t, nm in BLOCK_TILES:
                add("tile:%d" % t, nm, "tile", t)
        elif c == "creatures":
            for k in sorted(SPECS):
                if k not in MOUNT_KINDS and not k.startswith("ev_"):       # Tarım ve Doğa'nın canlıları o moda özel
                    add("creature:" + k, SPECS[k].get("name", k), "creature", k)
        elif c == "mounts":
            for k in MOUNT_KINDS:
                if k in SPECS:
                    add("creature:" + k, SPECS[k].get("name", k), "creature", k)
        elif c == "npcs":
            for k, p in PROFS.items():
                add("npc:" + k, p.get("name", k) if isinstance(p, dict) else k, "npc", k)
        elif c == "nature":
            for k in NATURE_KINDS:
                if k in OBJ_SPECS:
                    add("obj:" + k, nature_name(k), "obj", k)
        elif c == "structures":
            for i, (nm, kind, spr) in enumerate(STRUCT_PREFABS):
                add("prefab:%d" % i, nm, "obj", spr)
        else:
            for i in _items_in(c):
                add("item:" + i, ITEMS[i]["name"], "item", i)
    return out


# ---------------------------------------------------------------- düzenleme araçları
TOOLS = (  # (id, ad, ikon, alan aracı mı)
    ("place", "Yerleştir", "build", False), ("delete", "Sil", "trash", False), ("fill", "Alan Doldur", "grid4", True),
    ("clear", "Alan Temizle", "eraser", True), ("raise", "Yükselt", "zoomin", True), ("lower", "Alçalt", "zoomout", True),
    ("flatten", "Düzleştir", "layout", True), ("paint", "Boya", "palette", True), ("biome", "Biyom Değiştir", "globe", True),
    ("water_add", "Su Ekle", "drop", True), ("water_del", "Su Kaldır", "sun", True), ("plant", "Bitki Yerleştir", "sprout", True),
    ("move", "Taşı", "hand", False), ("copy", "Kopyala", "copy", False),
)
TOOL_AREA = {t[0]: t[3] for t in TOOLS}
PAINT_TILES = ((GRASS, "Çimen"), (FOREST, "Orman"), (MEADOW, "Çayır"), (SAND, "Kum"), (SNOW, "Kar"), (57, "Tozlu Kar"), (58, "Kum Birikintisi"),
               (ROCKY, "Kayalık"), (DIRT_FLOOR, "Toprak"))
WEATHER_PRESETS = (("", "Açık"), ("cloudy", "Bulutlu"), ("rain", "Yağmur"), ("storm", "Fırtına"), ("fog", "Sis"),
                   ("snow", "Kar"), ("blizzard", "Tipi"), ("sandstorm", "Kum Fırtınası"), ("ashfall", "Kül Yağmuru"), ("spores", "Spor Bulutu"),
                   (None, "Doğal Akış"))
def _block_tiles():
    from . import biomes as B
    out = []
    for name, nm in (("GRASS", "Çimen"), ("FOREST", "Orman"), ("MEADOW", "Çayır"), ("DRY", "Kuru Toprak"),
                     ("SAND", "Kum"), ("DIRT_FLOOR", "Toprak"), ("ROCKY", "Kayalık"), ("MOUNTAIN", "Kaya Duvarı"),
                     ("WATER", "Su"), ("DEEP", "Derin Su"), ("SNOW", "Kar"), ("ICE", "Buz"), ("LAVA", "Lav"),
                     ("MOSS", "Yosun"), ("MUD", "Çamur"), ("MARSH", "Bataklık"), ("ASH", "Kül"), ("BASALT", "Bazalt"),
                     ("MYCEL", "Miselyum"), ("DUNE", "Kumul"), ("JUNGLE", "Tropik Zemin"), ("LEAVES", "Yaprak"),
                     ("CAVE_FLOOR", "Mağara Zemini"), ("CRYSTAL_FLOOR", "Kristal Zemin"),
                     ("ANCIENT_FLOOR", "Antik Taş")):
        if hasattr(B, name):
            out.append((getattr(B, name), nm))
            BLOCK_NAMES[getattr(B, name)] = name.lower()
    return tuple(out)


BLOCK_NAMES = {}                    # zemin kimliği -> doku/küp adı (ör. 3 -> "grass")
BLOCK_TILES = _block_tiles()        # yalnızca oyunda var olan zemin türleri (kullanıcı kararı)
TIME_PRESETS = {"morning": 0.30, "noon": 0.48, "evening": 0.70, "night": 0.92}


class CreativeMixin:
    """Game'e eklenir. Yalnızca Yaratıcı kurallarında (rules['creative']) çalışır."""

    # ------------------------------------------------------------ durum
    def _cr(self):
        st = self.__dict__.get("_creative")
        if st is None:
            st = {"undo": [], "redo": [], "tool": None, "radius": 1, "paint": GRASS, "biome": "green_forest",
                  "hardness": 100,
                  "plant": "tree", "pick": None, "clip": None}
            self.__dict__["_creative"] = st
        return st

    def creative_ok(self):
        return bool(self.rules.get("creative"))

    # ------------------------------------------------------------ yaratıcı envanter
    def creative_take(self, key, n=None):
        """Envanterden seçilen girdiyi uygular: eşya -> envantere (yığın); canlı/NPC/nesne -> yerleştirme aracı."""
        if not self.creative_ok():
            return False
        kind, _, val = key.partition(":")
        if kind == "item":
            from .inventory import stack_size
            amt = n or stack_size(val)
            left = self.inventory.add(val, amt)
            if left >= amt:
                self.msg("Envanter dolu.", 1.5)
                return False
            self.msg("%s envantere eklendi." % ITEMS[val]["name"], 1.5)
            return True
        if kind == "tile":
            self.creative_set_tool("fill", paint=int(val))
            self.msg("Blok seçildi: alanı doldurmak için dokun.", 2)
            return True
        if kind in ("creature", "npc", "obj", "prefab"):
            st = self._cr()
            st["pick"] = key
            st["tool"] = "place"
            self.msg("Yerleştirme aracı: dokunduğun yere koy.", 2)
            return True
        return False

    # ------------------------------------------------------------ geçmiş
    def _rec(self):
        return {"tiles": [], "biomes": [], "add": [], "rem": [], "ents": [], "heights": [],
                "layer": int(getattr(self, "depth", 0) or 0)}

    def _push(self, rec, label):
        n = len(rec["tiles"]) + len(rec["biomes"]) + len(rec["add"]) + len(rec["rem"]) + len(rec["ents"]) + \
            len(rec.get("heights") or [])
        if n == 0:
            return False
        rec["label"] = label
        rec["n"] = n
        st = self._cr()
        st["undo"].append(rec)
        st["redo"].clear()
        while len(st["undo"]) > HISTORY_LIMIT or sum(r["n"] for r in st["undo"]) > HISTORY_CELLS:
            st["undo"].pop(0)                          # en eski işlem düşer (sınırlı bellek)
        self.edit_history_meta = {"undo": len(st["undo"]), "last": label}
        self.world_dirty = True
        return True

    def _set_tile(self, rec, tx, ty, t):
        w = self.world
        old_over = w.tile_over.get((tx, ty))
        cur = w.tile_at(tx, ty)
        if cur == t:
            return
        rec["tiles"].append((tx, ty, old_over, t, cur))       # eski kalıcı değer + gerçek eski karo
        w.set_tile(tx, ty, t)

    def _remove_obj(self, rec, obj):
        w = self.world
        group = [obj]
        of = (obj.get("data") or {}).get("of")
        if obj["kind"].startswith("v_") and of:                 # yapı: bütün ayak izi birlikte silinir
            ax, ay = of
            for y in range(ay - 3, ay + 4):
                for x in range(ax - 3, ax + 4):
                    o = w.obj_at(x, y)
                    if o is not None and o is not obj and (o.get("data") or {}).get("of") == of:
                        group.append(o)
        for o in group:
            if o["id"] not in w.objects:
                continue
            rec["rem"].append(copy.deepcopy(o))
            w.remove_object(o)
            if o["id"].startswith("v:"):
                w.removed.add(o["id"])                         # köy yapısı silindi: yeniden yüklenince gelmez

    def _add_obj(self, rec, kind, tx, ty, data=None):
        w = self.world
        obj = w.place(kind, tx, ty)
        if data:
            obj["data"].update(data)
        rec["add"].append(obj["id"])
        return obj

    def _restore_obj(self, obj):
        w = self.world
        o = copy.deepcopy(obj)
        w.objects[o["id"]] = o
        w.layer_of(o["kind"])[(o["tx"], o["ty"])] = o["id"]
        if o["id"].startswith("g:"):
            w.removed.discard(o["id"])
            w.modified.add(o["id"])
        elif o["id"].startswith("v:"):
            w.removed.discard(o["id"])
        if o["kind"] == "lamp":
            w.lamps.add(o["id"])

    def creative_undo(self):
        st = self._cr()
        if not st["undo"]:
            self.msg("Geri alınacak işlem yok.", 1.5)
            return False
        if int(st["undo"][-1].get("layer", 0)) != int(getattr(self, "depth", 0) or 0):
            self.msg("Son işlem başka bir katmanda yapıldı; geri almak için o katmana dön.", 2.5)
            return False
        rec = st["undo"].pop()
        self._apply_rec(rec, reverse=True)
        st["redo"].append(rec)
        self.msg("Geri alındı: %s" % rec["label"], 1.5)
        return True

    def creative_redo(self):
        st = self._cr()
        if not st["redo"]:
            self.msg("Yinelenecek işlem yok.", 1.5)
            return False
        if int(st["redo"][-1].get("layer", 0)) != int(getattr(self, "depth", 0) or 0):
            self.msg("Bu işlem başka bir katmanda yapıldı; yinelemek için o katmana dön.", 2.5)
            return False
        rec = st["redo"].pop()
        self._apply_rec(rec, reverse=False)
        st["undo"].append(rec)
        self.msg("Yinelendi: %s" % rec["label"], 1.5)
        return True

    def _apply_rec(self, rec, reverse):
        w = self.world
        CX.apply_heights(self, rec, reverse)                 # v0.6.0 PDF: yükseklik seviyeleri de geri gelir
        tiles = reversed(rec["tiles"]) if reverse else rec["tiles"]
        for tx, ty, old_over, new, old_cur in tiles:
            if reverse:
                w.set_tile(tx, ty, old_cur)                   # chunk ve çizim önbelleği güncellenir
                if old_over is None:
                    w.tile_over.pop((tx, ty), None)           # kalıcı değişiklik hiç yoktu
                else:
                    w.tile_over[(tx, ty)] = old_over
            else:
                w.set_tile(tx, ty, new)
        bo = w.__dict__.setdefault("biome_over", {})
        for tx, ty, old, new in (reversed(rec["biomes"]) if reverse else rec["biomes"]):
            v = old if reverse else new
            if v is None:
                bo.pop((tx, ty), None)
            else:
                bo[(tx, ty)] = v
        if reverse:
            for oid in rec["add"]:
                o = w.objects.get(oid)
                if o:
                    w.remove_object(o)
            for o in rec["rem"]:
                self._restore_obj(o)
            for e in rec["ents"]:
                self._ent_undo(e)
        else:
            for o in rec["rem"]:
                cur = w.objects.get(o["id"])
                if cur:
                    w.remove_object(cur)
            for oid in rec["add"]:
                pass                                     # yeniden eklemek için ayrıntı kaydı tutulur:
            for o in rec.get("add_objs", []):
                self._restore_obj(o)
            for e in rec["ents"]:
                self._ent_redo(e)
        self.world_dirty = True

    # ------------------------------------------------------------ araç uygulama
    def creative_set_tool(self, tool, **kw):
        st = self._cr()
        st["tool"] = tool
        for k in ("radius", "paint", "biome", "plant", "hardness"):
            if k in kw:
                st[k] = kw[k]
        st["radius"] = max(0, min(MAX_RADIUS, int(st["radius"])))
        st["hardness"] = max(10, min(100, int(st.get("hardness", 100))))
        return st

    def creative_defaults(self):
        """Araç ayarlarını varsayılana döndürür (yarıçap 1, fırça %100, çimen, Yeşil Orman, ağaç)."""
        st = self._cr()
        st.update({"radius": 1, "hardness": 100, "paint": GRASS, "biome": "green_forest", "plant": "tree"})
        return st

    def creative_area(self, tx, ty, r):
        return [(x, y) for y in range(ty - r, ty + r + 1) for x in range(tx - r, tx + r + 1)
                if (x - tx) ** 2 + (y - ty) ** 2 <= r * r + r]

    def creative_apply(self, tx, ty, confirm=False):
        """Seçili aracı (tx, ty) karosunda uygular. Geri alınabilir bir kayıt oluşturur.
        Büyük silme işlemleri confirm=False ise 'confirm' döndürür (onay penceresi için)."""
        if not self.creative_ok():
            return False
        st = self._cr()
        tool = st["tool"]
        if not tool:
            return False
        r = st["radius"] if TOOL_AREA.get(tool) else 0
        if tool == "clear" and r >= CONFIRM_RADIUS and not confirm:
            return "confirm"
        w = self.world
        rec = self._rec()
        cells = self.creative_area(tx, ty, r)
        hard = st.get("hardness", 100)
        if r > 0 and hard < 100 and tool not in ("clear", "flatten"):   # v1.0.0 fırça sertliği: dağınık uygulama
            rng = random.Random((tx * 92821) ^ (ty * 68917) ^ len(st["undo"]))
            cells = [c for c in cells if c == (tx, ty) or rng.random() * 100 < hard]
        name = dict((t[0], t[1]) for t in TOOLS)[tool]
        if tool == "place":
            self._place_pick(rec, tx, ty)
        elif tool == "delete":
            o = w.obj_at(tx, ty) or w.floor_at(tx, ty)
            if o is not None:
                self._remove_obj(rec, o)
            else:
                self._remove_entity_at(rec, tx, ty)
        elif tool == "clear":
            for x, y in cells:
                for getter in (w.obj_at, w.floor_at):
                    o = getter(x, y)
                    if o is not None:
                        self._remove_obj(rec, o)
        elif tool in ("fill", "paint"):
            for x, y in cells:
                self._set_tile(rec, x, y, st["paint"])
        elif tool == "raise":                         # v0.6.0 PDF: gerçek yükseklik seviyesi
            CX.change_height(self, rec, cells, delta=1)
        elif tool == "lower":
            CX.change_height(self, rec, cells, delta=-1)
        elif tool == "flatten":
            lv = CX.level_at(self, tx, ty)
            if lv <= 0 or lv >= 4:
                lv = 1
            CX.change_height(self, rec, cells, target=lv)
        elif tool == "biome":
            bo = w.__dict__.setdefault("biome_over", {})
            bid = st["biome"]
            ground = BIOME_GROUND.get(bid, GRASS)
            for x, y in cells:
                rec["biomes"].append((x, y, bo.get((x, y)), bid))
                bo[(x, y)] = bid
                if w.tile_at(x, y) not in (WATER, DEEP):
                    self._set_tile(rec, x, y, ground)
        elif tool == "water_add":
            for x, y in cells:
                o = w.obj_at(x, y)
                if o is not None:
                    self._remove_obj(rec, o)
                self._set_tile(rec, x, y, WATER)
        elif tool == "water_del":
            for x, y in cells:
                if w.tile_at(x, y) in (WATER, DEEP):
                    self._set_tile(rec, x, y, SAND)
        elif tool == "plant":
            rng = random.Random(tx * 7919 + ty)
            for x, y in cells:
                if w.obj_at(x, y) is None and w.tile_at(x, y) not in (WATER, DEEP, MOUNTAIN) and (
                        r == 0 or rng.random() < 0.35):
                    self._add_obj(rec, st["plant"], x, y)
            rec["add_objs"] = [copy.deepcopy(w.objects[i]) for i in rec["add"] if i in w.objects]
        elif tool in ("move", "copy"):
            return self._move_copy(rec, tool, tx, ty, name)
        if tool == "place":
            rec["add_objs"] = [copy.deepcopy(w.objects[i]) for i in rec["add"] if i in w.objects]
        return self._push(rec, name)

    def _move_copy(self, rec, tool, tx, ty, name):
        st = self._cr()
        w = self.world
        clip = st.get("clip")
        if clip is None:                                  # 1. dokunuş: nesneyi seç
            o = w.obj_at(tx, ty)
            if o is None:
                self.msg("Önce taşınacak/kopyalanacak nesneye dokun.", 1.5)
                return False
            st["clip"] = copy.deepcopy(o)
            self.msg("%s seçildi; şimdi hedef karoya dokun." % ("Taşınacak" if tool == "move" else "Kopyalanacak"), 2)
            return "picked"
        if w.obj_at(tx, ty) is not None:                  # 2. dokunuş: hedefe bırak
            self.msg("Hedef karo dolu.", 1.5)
            return False
        if tool == "move":
            cur = w.objects.get(clip["id"])
            if cur is not None:
                self._remove_obj(rec, cur)
        self._add_obj(rec, clip["kind"], tx, ty, data=copy.deepcopy(clip.get("data") or {}))
        rec["add_objs"] = [copy.deepcopy(w.objects[i]) for i in rec["add"] if i in w.objects]
        st["clip"] = None
        return self._push(rec, name)

    def _place_pick(self, rec, tx, ty):
        st = self._cr()
        key = st.get("pick")
        w = self.world
        if not key:
            sel = self.selected_item() if hasattr(self, "selected_item") else None
            if sel and ITEMS[sel].get("cat") == "placeable" and w.can_place(sel, tx, ty):
                self._add_obj(rec, sel, tx, ty)
            return
        kind, _, val = key.partition(":")
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        if kind == "creature":
            a = self.creative_spawn_creature(val, x, y)
            if a is not None:
                rec["ents"].append({"t": "animal", "uid": a.uid, "kind": val, "x": x, "y": y})
        elif kind == "npc":
            n = self.creative_spawn_npc(val, x, y)
            if n is not None:
                rec["ents"].append({"t": "npc", "id": n.id, "d": copy.deepcopy(n.d)})
        elif kind == "obj":
            if w.obj_at(tx, ty) is None:
                self._add_obj(rec, val, tx, ty)
        elif kind == "prefab":
            self._place_prefab(rec, int(val), tx, ty)

    def _place_prefab(self, rec, idx, tx, ty):
        from .villages import FOOT
        nm, kind, spr = STRUCT_PREFABS[idx]
        w = self.world
        fw, fh = FOOT.get(kind, (1, 1))
        foot = [(x, y) for y in range(ty, ty + fh) for x in range(tx - fw // 2, tx - fw // 2 + fw)]
        if any(w.obj_at(*c) is not None and not w.obj_at(*c)["id"].startswith("g:") for c in foot) or \
                any(w.tile_at(*c) in (WATER, DEEP, MOUNTAIN) for c in foot):
            self.msg("%s için yer yok." % nm, 1.5)
            return
        for c in foot:                                    # doğal nesneler (ağaç, taş...) kayıtlı olarak kaldırılır
            o = w.obj_at(*c)
            if o is not None:
                self._remove_obj(rec, o)
        self._add_obj(rec, kind, tx, ty, data={"spr": spr, "vid": None, "creative": 1, "of": [tx, ty], "name": nm})
        for c in foot:
            if c != (tx, ty):
                self._add_obj(rec, "v_block", c[0], c[1], data={"spr": spr, "of": [tx, ty], "creative": 1})

    # ------------------------------------------------------------ canlılar ve NPC'ler
    def creative_spawn_creature(self, kind, x, y):
        from .entities import Animal, SPECS
        if kind not in SPECS:
            return None
        a = Animal(kind, x, y, self.rng)
        a.keep = True
        a.layer = getattr(self, "depth", 0)
        self.animals.animals.append(a)
        return a

    def creative_tame(self, a):
        if a is None or a.pet:
            return False
        self.make_pet(a)
        return True

    def creative_remove_creature(self, a):
        if a in self.animals.animals:
            self.animals.animals.remove(a)
            return True
        return False

    def creative_spawn_npc(self, prof, x, y):
        """NPC mevcut köy ve yapay zekâ sistemini kullanır: en yakın köye kayıtlıdır, evi yerleştirildiği yerdir."""
        from .npcs import NPC, PROFS, new_npc
        if prof not in PROFS:
            return None
        vid = self._nearest_vid(x, y)
        if vid is None:
            self.msg("NPC yerleştirmek için yakında bir köy olmalı.", 2)
            return None
        st = self.vstates[vid]
        tx, ty = int(x // TILE), int(y // TILE)
        rng = random.Random(len(self.npcs) * 977 + tx * 31 + ty)
        d = new_npc(self.seed, vid, 100 + len(st["npcs"]), prof, [tx, ty], rng)
        d["x"], d["y"] = x, y
        d["creative"] = 1
        npc = NPC(d)
        self.npcs[d["id"]] = npc
        st["npcs"].append(d["id"])
        return npc

    def _nearest_vid(self, x, y):
        from .villages import village_at, VCELL
        tx, ty = int(x // TILE), int(y // TILE)
        best = None
        cx, cy = tx // VCELL, ty // VCELL
        for r in range(0, 8):
            for vx in range(cx - r, cx + r + 1):
                for vy in range(cy - r, cy + r + 1):
                    if max(abs(vx - cx), abs(vy - cy)) != r:
                        continue
                    v = village_at(self.surface if hasattr(self, "surface") else self.world, vx, vy)
                    if v:
                        if v["vid"] not in self.vstates:
                            self._discover(v)
                        return v["vid"]
        return best

    def creative_set_profession(self, npc, prof):
        from .npcs import PROFS
        if npc is None or prof not in PROFS:
            return False
        npc.d["prof"] = prof
        return True

    def creative_remove_npc(self, npc):
        if npc is None or npc.id not in self.npcs:
            return False
        self.npcs.pop(npc.id, None)
        for st in self.vstates.values():
            if npc.id in st.get("npcs", []):
                st["npcs"].remove(npc.id)
        return True

    def creative_move_entity(self, ent, x, y):
        ent.x, ent.y = float(x), float(y)
        if hasattr(ent, "d"):
            ent.d["x"], ent.d["y"] = ent.x, ent.y
            ent.d["home"] = [int(x // TILE), int(y // TILE)]
        return True

    def _remove_entity_at(self, rec, tx, ty):
        x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
        for a in list(self.animals.animals):
            if (a.x - x) ** 2 + (a.y - y) ** 2 < (TILE * 0.9) ** 2:
                rec["ents"].append({"t": "animal_del", "kind": a.kind, "x": a.x, "y": a.y})
                self.creative_remove_creature(a)
                return
        for n in list(self.npcs.values()):
            if (n.x - x) ** 2 + (n.y - y) ** 2 < (TILE * 0.9) ** 2:
                rec["ents"].append({"t": "npc_del", "id": n.id, "d": copy.deepcopy(n.d)})
                self.creative_remove_npc(n)
                return

    def _ent_undo(self, e):
        if e["t"] == "animal":
            for a in list(self.animals.animals):
                if a.uid == e["uid"]:
                    self.animals.animals.remove(a)
        elif e["t"] == "npc":
            n = self.npcs.get(e["id"])
            if n:
                self.creative_remove_npc(n)
        elif e["t"] == "animal_del":
            a = self.creative_spawn_creature(e["kind"], e["x"], e["y"])
            e["uid"] = a.uid if a else None
        elif e["t"] == "npc_del":
            self._npc_restore(e["d"])

    def _ent_redo(self, e):
        if e["t"] == "animal":
            a = self.creative_spawn_creature(e["kind"], e["x"], e["y"])
            if a:
                e["uid"] = a.uid
        elif e["t"] == "npc":
            self._npc_restore(e["d"])
        elif e["t"] == "animal_del":
            for a in list(self.animals.animals):
                if a.uid == e.get("uid"):
                    self.animals.animals.remove(a)
        elif e["t"] == "npc_del":
            n = self.npcs.get(e["id"])
            if n:
                self.creative_remove_npc(n)

    def _npc_restore(self, d):
        from .npcs import NPC
        npc = NPC(copy.deepcopy(d))
        self.npcs[npc.id] = npc
        st = self.vstates.get(d.get("vid"))
        if st is not None and npc.id not in st["npcs"]:
            st["npcs"].append(npc.id)

    # ------------------------------------------------------------ zaman ve hava
    def creative_set_time(self, preset):
        if preset == "freeze":
            self.time_frozen = True
            self.msg("Zaman durduruldu.", 1.5)
        elif preset == "normal":
            self.time_frozen = False
            self.msg("Zaman normal akışında.", 1.5)
        elif preset in TIME_PRESETS:
            self.time = TIME_PRESETS[preset]
        return True

    def creative_set_weather(self, wid):
        """wid: None = doğal akış, "" = açık hava, ya da hava kimliği (rain, storm, fog, snow, ...)."""
        from .seasons import WEATHER, CREATIVE_WEATHER
        if wid not in (None, "") and wid not in WEATHER and wid not in CREATIVE_WEATHER:
            return False
        self.weather_override = wid
        return True

    # ------------------------------------------------------------ v1.0.0.3.4 Gerçekliği değiştir (her mod)
    def reality_allowed(self):
        """v1.0.0.3.6 (kullanıcı): Gerçekliği Değiştir yalnız Yaratıcı modda ya da dünya oluşturulurken hileler
        açıldıysa görünür. Öteki dünyalarda duraklatma menüsünde gösterilmez."""
        if self.mode == "brutal" or getattr(self, "is_client", False) or getattr(self, "ghost", False):
            return False
        opts = getattr(self, "options", None) or {}
        if "cheats_on" in opts:                         # v1.0.0.3.8 (kullanıcı): yalnız dünya oluşturmada
            return opts.get("cheats_on") in ("on", True)  # "Hileler aktif" seçildiyse; yoksa pasif
        if self.mode == "creative" or self.rules.get("creative"):
            return True                                 # eski kayıtlar: eskisi gibi
        from .modes import CHEAT_KEYS
        return any(opts.get(k) in ("on", True) for k in CHEAT_KEYS)

    def reality_set_spawn(self):
        """Dünya doğma noktası oyuncunun bulunduğu yere taşınır (yatak doğma noktası bırakılır)."""
        if getattr(self, "depth", 0) > 0:
            self.msg("Doğma noktası yalnızca yüzeyde ayarlanır.", 2)
            return False
        p = self.player
        self.custom_spawn = (round(p.x, 1), round(p.y, 1))
        self.spawn_bed = None
        self.msg("Dünya doğma noktası buraya ayarlandı.", 2.5)
        return True

    def reality_teleport(self, tx, ty):
        """İşaretli bir konuma (karo) ışınlan; yakında boş bir yer aranır."""
        from .config import TILE
        w = self.world
        p = self.player
        for r in range(0, 6):
            for dx in range(-r, r + 1):
                for dy in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    x, y = (tx + dx + 0.5) * TILE, (ty + dy + 0.5) * TILE
                    w.ensure_chunks(x, y, 1, 3, budget=9)
                    if not w.collides(x, y, p.radius):
                        p.x, p.y = x, y
                        self.ride = None
                        self.msg("Işınlandın.", 1.5)
                        return True
        self.msg("Orada duracak boş yer yok.", 2)
        return False

    def reality_set_time(self, preset):
        return self.creative_set_time(preset)

    def reality_set_weather(self, wid):
        ok = self.creative_set_weather(wid)
        if ok:
            from .seasons import WEATHER, CREATIVE_WEATHER
            nm = "Doğal akış" if wid is None else ("Açık hava" if wid == "" else
                                                   (WEATHER.get(wid) or CREATIVE_WEATHER.get(wid))["name"])
            self.msg("Hava: %s" % nm, 1.8)
        return ok

    def reality_lock_day(self, on):
        """Gündüz/gece döngüsünü kilitle: zaman o anki saatte durur."""
        return self.creative_set_time("freeze" if on else "normal")

    # ------------------------------------------------------------ uçuş
    def creative_toggle_fly(self):
        self.fly = not getattr(self, "fly", False)
        self.msg("Uçuş açık: engellerin üstünden hızlı geçersin." if self.fly else "Uçuş kapalı.", 1.8)
        return self.fly

    # ------------------------------------------------------------ kayıt
    def creative_save(self):
        return {"time_frozen": bool(getattr(self, "time_frozen", False)),
                "weather_override": getattr(self, "weather_override", None),
                "fly": bool(getattr(self, "fly", False)),
                "custom_spawn": list(self.custom_spawn) if getattr(self, "custom_spawn", None) else None,

                # v0.6.0 PDF: düzenleme geçmişi ve yükseklik seviyeleri oyundan çıkınca korunur
                "history": CX.history_dump(self._cr()), "heights": CX.heights_dump(self)}

    def creative_load(self, d):
        d = d or {}
        self.time_frozen = bool(d.get("time_frozen"))
        self.weather_override = d.get("weather_override")
        self.fly = bool(d.get("fly")) and self.rules.get("creative", False)
        cs = d.get("custom_spawn")
        self.custom_spawn = (float(cs[0]), float(cs[1])) if isinstance(cs, (list, tuple)) and len(cs) == 2 else None
        CX.history_load(self._cr(), d.get("history"))
        CX.heights_load(self, d.get("heights"))
        st = self._cr()
        if st["undo"]:
            self.edit_history_meta = {"undo": len(st["undo"]), "last": st["undo"][-1].get("label", "")}


BIOME_GROUND = {"green_forest": GRASS, "meadow": MEADOW, "dense_forest": FOREST, "desert": SAND, "snowy_forest": SNOW,
                "tundra": SNOW, "rocky_mountains": ROCKY, "savanna": GRASS, "tropical_forest": FOREST,
                "autumn_forest": GRASS, "swamp": FOREST}
PAINT_BIOMES = tuple((b, BIOMES[b]["name"]) for b in BIOME_GROUND if b in BIOMES)
from . import creative_ext as CX  # noqa: E402  (v0.6.0 PDF: yükseklik, özel biyomlar, kalıcı geçmiş)
PAINT_BIOMES = CX.paint_biomes()
