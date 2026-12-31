"""1.0.0.4.4 dokunma düzeni (kullanıcı 30 Aralık 2026: "Yeni eklenenen çoğu şeyin etkileşimleri eksik veya mantıksız").

* Tek eylem düğmesi ne olacağını yazar: Aç, Kapat, Bas, Çevir, Dinlen, Ara, Doldur, Sök... (label)
* Elde kürek, çapa, dürbün gibi alet varken önündeki sandık, istasyon, yığın kullanılabilir; alet yalnız işi varsa öne geçer.
* Demir ve üstü baltayla meyve ağacı kesilir, çekiçle kovan ve korkuluk sökülür, fidan geri alınır.
* Kampın tahta ve bez parçaları baltayla da sökülür; bugün kullanılan çadır elde aletle sökülür.
* Yürüyen Bant'a dokununca yönü değişir; bant ve boru elde aletle sökülür. Devre parçaları durumunu yazar."""

from ..config import TILE
from ..items import ITEMS, tool_base

HELD = {"dig", "farm", "compass", "telescope", "grapple", "watch", "map43", "settle", "fish", "gas_flask", "gas_filter"}
PIECE = {"brazier": ("Yak", "flame"), "lever": ("Çek", "hand"), "mirror_d": ("Çevir", "rotate"), "pushstone": ("İt", "hand"),
         "tdoor": ("Bak", "eye"), "tdoor_lock": ("Aç", "key"), "goldchest": ("Aç", "chest"), "tchest": ("Aç", "chest"), "sunkchest": ("Aç", "chest"),
         "clam": ("Aç", "chest"), "sfkasa": ("Aç", "chest"), "sfcache": ("Aç", "chest"), "glyphstone": ("Oku", "book"), "sfbook": ("Oku", "book"),
         "wall_fake": ("Kır", "hammer"), "sfrelic": ("Al", "hand"), "sfdig": ("Kaz", "hammer"), "brazier_on": ("Bak", "eye"), "spikes": ("Bak", "eye"),
         "plate": ("Bak", "eye"), "receiver": ("Bak", "eye"), "vent": ("Bak", "eye"), "sfpike": ("Bak", "eye")}
PLAIN = {"chair": ("Otur", "chair"), "ladder": ("Tırman", "hand"), "pit_rope": ("Tırman", "hand"), "elevator": ("Kat seç", "hand"), "lamp": ("Bak", "eye"),
         "mech_door": ("Ayar", "gear"), "bear_trap": ("Bak", "eye"), "pressure_plate": ("Ayar", "gear"), "pet_bed": ("Bak", "eye"), "feeder": ("Doldur", "hand"),
         "water_trough": ("Doldur", "drop"), "moss_filter": ("Bak", "eye"), "reed_filter": ("Bak", "eye"), "charcoal_filter": ("Bak", "eye"),
         "aquarium": ("Bak", "eye"), "display_case": ("Bak", "eye"), "display_shelf": ("Bak", "eye"), "pedestal": ("Bak", "eye"), "rail_stop": ("Bak", "eye"),
         "tnt": ("Yak", "flame")}
SLEEP = ("bedroll", "tent")
STONE_CAMP = {"k_rock", "k_cryst", "k_igloo", "k_dome", "k_stew"}
SITE = {"kazan43": ("Ye", "food"), "kamp43": ("Aç", "chest"), "erzak43": ("Ara", "bag"), "ara": ("Ara", "bag"), "su": ("İç", "drop"), "dinlen": ("Dinlen", "bed"), "kutsa": ("Dokun", "hand"),
        "harita": ("İncele", "eye"), "yemek": ("Topla", "hand")}
WATER_NEED = {"water_tap", "sprinkler43", "v_well", "well", "water_trough", "dye_vat"}


def block_item(it):
    """Yapı bloğu malzemesi (Cam Blok, Bakır Plaka, Mermer...): eldeyken inşa çubuğunda blok olarak konur."""
    from ..v1037.materials import MATS
    return bool(it) and it != "stone" and it in MATS


def usable_front(g, o):
    """Önündeki nesnenin dokununca bir işi var mı (yalnız duvar, çit gibi duran parça değil)."""
    from ..world import STORAGE, STRUCTURES
    from ..recipes import STATIONS
    from ..v1043.mech_data import DEV
    k = o["kind"]
    return k in STORAGE or k in STATIONS or k in DEV or k in ("wood_door", "mech_door", "garden_gate", "bed", "campfire", "beehive", "crane", "chair", "lamp", "chair", "lamp",
                                                              "elevator", "minecart", "cargo_wagon") or k.startswith(("s42_", "ev_", "v_")) and k in STRUCTURES


def tool_wants(g, it, o):
    """Eldeki aletin önündeki nesneyle ya da yerle işi var mı."""
    from ..nature import NATURE
    b = tool_base(it)
    k = o["kind"] if o is not None else None
    t = (NATURE.get(k) or {}).get("type")
    if b in ("shovel", "brush"):
        if o is not None:
            return k == "dig_site" or (b == "shovel" and k == "treasure_x43")
        from ..v1040.feedback import dig_target
        q = dig_target(g)
        return q is not None and q[2] == "dig"
    if b == "sickle":
        return o is None or t in ("grass", "crop") or k in ("tall_grass", "reeds")
    if o is None:
        return True
    if b == "watering_can":
        return False if k in WATER_NEED else not usable_front(g, o)
    return not usable_front(g, o)


# ====================================================================== düğme yazısı
def label(g):
    """(yazı, simge) ya da None: önündeki nesneye dokununca ne olacağı."""
    if g.__dict__.get("corpses44"):
        from .corpse44 import near, threat
        if near(g, True) is not None and not threat(g):
            return ("Aç", "bag")
    o = g.find_target_object()
    if o is None:
        return ("Yerleştir", "cube") if block_item(g.selected_item()) and g.context_action() == "use" else None
    from ..nature import NATURE
    from ..recipes import STATIONS
    from ..world import STORAGE
    k, d = o["kind"], o.get("data") or {}
    tool = g._demolish_tool()
    ham = tool is not None and ITEMS[tool].get("sub") == "hammer"
    ctx = g.context_action()
    if ctx == "use" and block_item(g.selected_item()):
        return ("Yerleştir", "cube")
    if ctx in ("use", "attack"):
        return None
    if k.startswith("s42_"):
        from ..v1042 import sites as S
        from ..v1043 import ruins43 as R
        q = S.parent(g.world, o)
        if q is None:
            return None
        p = q["kind"][4:]
        if p in PIECE:
            return PIECE[p]
        if p in R.HAND and not q["data"].get("pl"):
            return ("Kır", "hammer") if p in ("pot", "pots", "crate") else ("Topla", "hand")
        e = S.DOES.get(p)
        used = q["data"].get("used")
        free = e is not None and not (used == g.day if e in S.DAILY else used)
        if free and not ham:
            return SITE.get(e)
        if R.breakable(g, q) or tool is not None and (e in S.DAILY or p == "k_chest"):
            return ("Sök", "hammer") if tool or any(g._kit_pick(n) for n in R.tool_for(g, q)) else ("Bak", "eye")
        return ("Bak", "eye") if e is not None else None
    from ..world import STORAGE as _ST
    from ..v1043 import ruins43 as R
    if k in _structs() and k not in ("lever43", "button43") and (ham or tool is not None and k not in _ST and k not in STATIONS and (
            not usable_front(g, o) or k in _dev()) or tool is None and k in R.PASSIVE and any(g._kit_pick(n) for n in R.tool_for(g, o))):
        return ("Sök", "hammer")
    if ham and k in ("lever43", "button43"):
        return ("Sök", "hammer")
    if k in R.NATIVE:
        return ("Kes", "axe") if R.NATIVE[k][0] == "axe" else ("Kaz", "pickaxe") if tool or g._kit_pick("pickaxe") else ("İncele", "eye")
    if k == "treasure_x43":
        return ("Kaz", "hammer")
    if k in PLAIN:
        return PLAIN[k]
    if k in ("wood_door", "garden_gate"):
        return ("Kapat" if o.get("state") == "open" else "Aç", "door2")
    if k in _dev():
        return dev_label(g, o)
    if k in STORAGE:
        return ("Aç", "chest")
    if k == "beehive":
        return ("Bal al", "hand")
    if k == "scarecrow":
        return ("Bak", "eye")
    if k == "campfire":
        return ("Pişir", "flame")
    if k in STATIONS:
        return ("Üret", "hammer")
    if k == "bed":
        return ("Uyu", "bed")
    if k == "crane":
        return ("Kullan", "hand")
    if k.startswith("sap_"):
        return ("Sök", "hammer") if tool_base(g.selected_item()) == "shovel" or tool else ("Bak", "eye")
    t = (NATURE.get(k) or {}).get("type")
    if k.endswith("_tree43"):
        if tool is not None and ITEMS[tool].get("tool") == "axe" or o.get("state") == "bare" and g._kit_pick("axe"):
            return ("Kes", "axe")
        return ("Topla", "hand") if o.get("state") != "bare" else ("Bak", "eye")
    if k in R.PASSIVE:
        return ("Bak", "eye")
    if ctx == "gather":
        if t in ("tree", "log", "cactus") or k in ("tree", "stump"):
            return ("Kes", "axe")
        if t in ("rock", "ore", "living") or k in ("rock", "boulder"):
            return ("Kaz", "pickaxe")
        if t in ("pick", "bush") or k in ("bush", "pebble", "mushroom", "tall_grass"):
            return ("Topla", "hand")
    return None


def _dev():
    from ..v1043.mech_data import DEV
    return DEV


def _structs():
    from ..world import STRUCTURES
    return STRUCTURES


def dev_label(g, o):
    k, d = o["kind"], o["data"]
    it = g.selected_item()
    if k == "lever43":
        return ("Çek", "hand")
    if k == "button43":
        return ("Bas", "hand")
    if k == "arrow_launcher" and it and tool_base(it) == "arrow":
        return ("Doldur", "hand")
    if k == "sprinkler43" and it in ("bowl_water", "boiled_water", "watering_can"):
        return ("Doldur", "drop")
    from .dev44 import PANEL
    if k in PANEL:                                       # küçük devre penceresi
        return ("Ayar", "gear")
    if k == "water_tap":
        return ("Doldur", "drop") if it in ("wooden_bowl", "watering_can") else ("İç", "drop")
    if k in ("icebox43", "safe43"):
        return ("Aç", "chest")
    if k == "water_filter43":
        return ("Üret", "hammer")
    from ..v1043.mech43 import DIRS
    return ("Çevir", "rotate") if k in DIRS else ("Bak", "eye")


# ====================================================================== devre parçasının durumu
def status(g, o):
    """Devre parçasının tek satırlık durumu ("" = söylenecek yok)."""
    from ..v1043 import mech43 as M
    k, d = o["kind"], o["data"]
    c = M.index(g)
    out = len([1 for i in d.get("ln") or () if i in g.world.objects])
    inn = len(c["inp"].get(o["id"], ()))
    bits = []
    if k in M.INPUTS or k in M.GATES:
        if k != "wall_mirror":
            bits.append("güç veriyor" if d.get("on") else "güç vermiyor")
            if k in M.GATES and inn:
                bits.append("%d giriş" % inn)
            bits.append("%d parçaya bağlı" % out if out else "bağlı değil")
    elif k in M.OUTS:
        if d.get("wired"):
            bits.append("güç var" if d.get("sig") else "güç bekliyor")
        elif k == "electric_fence":
            bits.append("güç bağlı değil")
        elif k in ("arrow_launcher", "ember_mine", "poison_trap", "mover_arm", "harvester43", "conveyor43"):
            bits.append("kendiliğinden çalışıyor")
    if k == "arrow_launcher":
        bits.append("%d ok" % d.get("ammo", 0))
    if k == "water_pump":
        wet = g.world.water_near((o["tx"] + .5) * TILE, (o["ty"] + .5) * TILE, 60)
        bits = ["su çekiyor" if wet and M.powered(o) else "yanında su yok" if not wet else "güç bekliyor"]
    if k in ("water_pipe", "water_tap", "sprinkler43"):
        bits.append("su geliyor" if M.supplied(g, o) else "su gelmiyor" if k != "sprinkler43" else "%d sulamalık su" % d.get("w", 0))
    if k == "harvester43" and not any(M.containers(g, o["tx"] + a, o["ty"] + b) for a, b in M.DIRV.values()):
        bits.append("yanında sandık yok, ürün yere düşer")
    if k in ("timer43", "delay43"):
        bits.append("%d saniye" % M.TIMES[d.get("s", 1) % len(M.TIMES)])
    if k in ("ruby_stove", "cooler43"):
        bits = ["oda kapalı, çalışıyor" if _room(g, o) else "oda kapalı değil, çalışmıyor"]
    return ", ".join(bits)


def _room(g, o):
    from ..v1043 import mech43 as M
    try:
        c = g.__dict__.setdefault("_room44", {})
        q = c.get(o["id"])
        if q is None or not 0 <= g.play_time - q[0] < 2.0:
            q = c[o["id"]] = (g.play_time, bool(g.world.enclosed(o["tx"], o["ty"])[0]) if hasattr(M, "room_air") else True)
        return q[1]
    except Exception:
        return True


def hint(g, o):
    """Hedef satırı: "Kol · güç veriyor, 2 parçaya bağlı"."""
    s = status(g, o)
    nm = ITEMS.get(o["kind"], {}).get("name", "")
    good = not any(q in s for q in ("değil", "yok", "bekliyor", "vermiyor", "gelmiyor"))
    return nm + ("  ·  [color=%s]%s[/color]" % ("a8f0a0" if good else "ffd27a", s) if s else "")


# ====================================================================== kurulum
def install(Game):
    from ..v1042 import sites as S
    from ..v1043 import mech43 as M, ruins43 as R
    R.AXE.update(k for k in S.NAMES if k.startswith("k_") and k not in STONE_CAMP)
    _ca = Game.context_action

    def context_action(self):
        c = _ca(self)
        if c == "attack" and not self.dead and self.player is not None and block_item(self.selected_item()) and self.build is None and \
                self.find_target_object() is None and not self.world.water_near(self.player.x, self.player.y, 40):
            fx, fy = self.front_point(20)
            if self.animals.nearest_to_point(fx, fy, 40) is None:
                return "use"
        if c != "use" or self.dead or self.player is None:
            return c
        it = self.selected_item()
        info = ITEMS.get(it or "", {})
        u = info.get("use")
        o = self.find_target_object()
        if u in HELD:
            f = self.front_farmland()
            if f is not None and tool_base(it) != "shovel":
                return c
            if tool_wants(self, it, o):
                return c
        elif not (info.get("cat") == "placeable" and o is not None and usable_front(self, o)):
            return c
        if o is None:
            return "attack"
        return "interact" if o["kind"] in _structs() or o["kind"].startswith("s42_") else "gather"
    Game.context_action = context_action

    _us = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        if block_item(it) and not getattr(self, "ghost", False) and not getattr(self, "is_guest_turn", False) and self.build is None:
            self.ui_request = ("mat44", it)
            return None
        return _us(self)
    Game.use_selected = use_selected

    _io = Game._interact_object

    def _interact_object(self, obj):
        k = obj["kind"]
        it = self.selected_item()
        tool = self._demolish_tool()
        if k in SLEEP and tool is not None and ITEMS[tool].get("sub") == "hammer":
            self._demolish(obj)
            self.player.action_cd = 0.4
            return None
        if k.startswith("sap_") and (tool is not None or tool_base(it) == "shovel"):
            w = self.world
            w.remove_object(obj)
            w.regrow = [e for e in w.regrow if e[1] != obj["id"]]
            self.give({k: 1}, (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE)
            self.sound("gather")
            self.player.action_cd = 0.4
            return None
        if k == "conveyor43" and tool is None:
            obj["data"]["d"] = M.NEXT[obj["data"].get("d", "right")]
            self.world.mark_changed(obj)
            self.sound("click")
            self.player.action_cd = 0.3
            return None
        return _io(self, obj)
    Game._interact_object = _interact_object

    _ft = Game.find_target_object

    def find_target_object(self):
        """Bant elle çevrilir, bant ve boru elde aletle sökülür: önünde başka nesne yoksa zemindeki parça da hedeftir."""
        o = _ft(self)
        if o is not None or self.player is None:
            return o
        f = self.world.floor_at(*self.front_tile())
        if f is not None and (f["kind"] == "conveyor43" and self.selected_item() in (None, "link_tool") or
                              f["kind"] in ("conveyor43", "water_pipe") and self._demolish_tool() is not None):
            return f
        t = self._demolish_tool()
        if f is not None and t is not None and ITEMS[t].get("sub") == "hammer" and f["kind"] in _structs() and f["kind"] != "farmland":
            return f                                              # çekiç yolu, rayı, halıyı, döşemeyi de söker
        return None
    Game.find_target_object = find_target_object

    _need = Game._kit_need

    def _kit_need(self):
        o = self.find_target_object() if self.player is not None else None
        if o is not None:
            if o["kind"].endswith("_tree43"):
                # meyve varken dokunuş yalnız meyveyi toplar; meyvesizken takılı balta keser (toplarken basılı tutulan
                # düğme bırakılmadan kesmeye geçmez)
                if o.get("state") != "bare":
                    self._pick44 = o["id"]
                    return None
                if self.__dict__.get("_pick44") == o["id"] and 0 <= self.play_time - self.__dict__.get("_int44", -9.0) < 0.6:
                    return None
                self._pick44 = None
                return "axe"
            if o["kind"] == "treasure_x43":
                return "shovel"
        return _need(self)
    Game._kit_need = _kit_need

    _int = Game.interact

    def interact(self):
        r = _int(self)
        self._int44 = self.play_time
        return r
    Game.interact = interact

    _wa = Game.try_weapon_attack

    def try_weapon_attack(self, *a, **kw):
        """Elde silah varken önünde düşman yoksa, dokunuş önündeki ağaca, kayaya, duvara gider (boşa sallanmaz)."""
        it, _s = self.weapon()
        if it and not ITEMS[it].get("ranged") and ITEMS[it].get("sub") not in ("staff", "tome", "totem") and not a and not kw and \
                self.find_target_object() is not None and self.melee_target(self.attack_stats()["reach"]) is None:
            return False
        return _wa(self, *a, **kw)
    Game.try_weapon_attack = try_weapon_attack

    _tp = Game._tool_power

    def _tool_power(self, needed):
        """Çekiç, eski taş yapılarda kazmanın işini görür."""
        r = _tp(self, needed)
        if needed == "pickaxe" and r[1] is None and self.__dict__.get("_ham44"):
            t = self._demolish_tool()
            if t is not None and ITEMS[t].get("sub") == "hammer":
                return 3, self.hotbar_index
        return r
    Game._tool_power = _tool_power

    _touch = Game.site_touch

    def site_touch(self, obj):
        p, d = obj["kind"][4:], obj["data"]
        if p == "k_chest" and d.get("used") and self._demolish_tool():          # boşalan kamp sandığı sökülünce Sandık verir
            w = self.world
            w.remove_object(obj)
            w.spawn_drop(["chest", 1], (obj["tx"] + .5) * TILE, (obj["ty"] + .5) * TILE, delay=0.35)
            self.sound("crumble")
            self.player.action_cd = 0.4
            return True
        if S.DOES.get(p) in S.DAILY and d.get("used") == self.day and self._demolish_tool() and R.blockable(p) and not d.get("t"):
            return R.strike(self, obj, p)
        self._ham44 = True
        try:
            return _touch(self, obj)
        finally:
            self._ham44 = False
    Game.site_touch = site_touch

    _tap = M.tap

    def tap(g, o):
        n = len(g.messages)
        last = g.messages[-1][0] if g.messages else None
        r = _tap(g, o)
        if r and g.messages and (len(g.messages) != n or g.messages[-1][0] != last) and g.messages[-1][0].startswith(M.label(o) + ": ") \
                and o["kind"] not in ("timer43", "delay43"):
            s = status(g, o)
            if s:
                g.messages[-1][0] += " Şu an: %s." % s
                g.messages[-1][1] = 4.0
        return r
    M.tap = tap
