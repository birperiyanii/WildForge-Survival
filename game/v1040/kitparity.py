"""1.0.0.4 ekipmandaki alet elde tutulan gibi çalışır (kullanıcı 2026-12-24 23:01: "Ekipmanda kazma varken hala bazı
şeyler kırılmıyor").

Nedeni: aletin seçimi yalnız öndeki NESNEYE bakıyordu; mağara duvarı, antik ve çatlak duvar, moloz, yüzeydeki dağ,
uçurum, zirve kayaları ve kazılmış yerin taş katmanı nesne olmadığı için kazma hiç seçilmiyordu. Balta da kütük,
devrilmiş ağaç, kaktüs ve maden desteğinde seçilmiyor, elle kırılıyordu.
* Kazma: yukarıdakilerin hepsi. Taş katmanda yalnız oyuncunun kazdığı yer (doğal çukur kazara derinleşmesin).
* Balta: kütük, devrilmiş ağaç, kaktüs, destek; elde kürekle kazarken önüne çıkan ağaç kökü.
* Elde zayıf, ekipmanda güçlü kazma varsa güçlüsü kullanılır.
* Kürek: düz zemini her boş basışta kazmasın diye yine elde tutulur. Oyuncunun yaptığı yapılar da alet eldeyken
  yıkılır (yemliği, vitrini kullanmak isterken kırılmasınlar)."""

from ..items import ITEMS, tool_base

AXE_TYPES = ("tree", "log", "cactus")
PICK_TYPES = ("rock", "ore", "crystal")
HOLD = 0.7                          # sn: kırılan duvarın yerinde kazı ancak düğme bu kadar bırakılınca başlar


def tier(slot):
    return ITEMS.get(slot[0], {}).get("mine_tier", 1) if slot and (len(slot) < 3 or slot[2] > 0) else 0


def install(Game):
    from ..nature import NATURE
    from ..v1038_kit import KIT_INDEX
    from ..biomes import CAVE_WALLS
    from ..underground_play import SURFACE_ROCK
    _need, _suits = Game._kit_need, Game._held_suits

    def tile_need(self):
        """Önünde nesne yokken kazma isteyen karo: duvar, moloz, kaya bloğu, kazılmış taş katman."""
        tx, ty = self.front_tile()
        t = self.world.tile_at(tx, ty)
        if (self.depth and t in CAVE_WALLS) or (not self.depth and t in SURFACE_ROCK):
            return "pickaxe"
        ter = self.terrain()
        if ter is None or ter.disabled or self.busy39():
            return None
        if ter.h(tx, ty) <= -2 and ter.h(tx, ty) < ter.natural(tx, ty) and self._front_free(tx, ty):
            return "pickaxe"
        if tool_base(self.selected_item()) == "shovel" and ter.h(tx, ty) >= 0 and self._front_free(tx, ty) and \
                "%d,%d" % (tx, ty) not in self._g39()["roots"] and self._tree_near(tx, ty) is not None:
            return "axe"
        return None
    Game.kit_tile_need = tile_need

    def _kit_need(self):
        o = self.find_target_object() if self.player is not None else None
        if o is not None:
            k = o["kind"]
            t = (NATURE.get(k) or {}).get("type")
            if t in AXE_TYPES or k == "stump":
                return "axe"
            if t in PICK_TYPES:
                return "pickaxe"
            return _need(self)
        n = _need(self)
        return n if n is not None else (tile_need(self) if self.player is not None else None)
    Game._kit_need = _kit_need

    def _held_suits(self, need):
        if need == "pickaxe":
            kit = self.kit.slots[KIT_INDEX["pickaxe"]]
            sel = self.inventory.slots[self.hotbar_index]
            held = ITEMS.get(sel[0], {}).get("tool") == "pickaxe" if sel else False
            return held and tier(sel) >= tier(kit)
        return _suits(self, need)
    Game._held_suits = _held_suits

    _int = Game.interact

    def interact(self):
        """Kazılmış taş katman ve ağaç kökü arazi işidir: ekipmandaki aletle arazi eylemi denenir."""
        if not self.dead and self.player.action_cd <= 0 and self.build is None and not getattr(self, "fishing", None) \
                and hasattr(self, "kit") and not self.busy39() and not getattr(self, "is_client", False) and \
                self.find_target_object() is None and _need(self) is None:
            n = tile_need(self)
            key = self._kit_pick(n) if n and not self._held_suits(n) else None
            if key is not None and self._with_kit_item(key, self.terrain_action):
                return None
        return _int(self)
    Game.interact = interact

    # Düğme basılı tutulurken duvar ya da kaya kırılınca aynı basış altındaki doğal çukuru kazıp oyuncuyu alt kata
    # düşürmesin: o karoda kazı, düğme kısa süre bırakılınca başlar.
    _int2, _dg = Game.interact, Game._dig

    def interact2(self):
        if self.player is not None and self.player.action_cd <= 0:
            o = self.find_target_object()
            c = (o["tx"], o["ty"]) if o is not None else self.front_tile()
            t = self.world.tile_at(*c)
            if o is not None or t in CAVE_WALLS or t in SURFACE_ROCK:
                self._broke40 = (c, self.play_time)
        return _int2(self)
    Game.interact = interact2

    def dig(self, tx, ty, tool):
        b = self.__dict__.get("_broke40")
        if tool == "pickaxe" and b is not None and b[0] == (tx, ty) and \
                0 <= self.play_time - b[1] < HOLD and self._front_free(tx, ty):
            self._broke40 = (b[0], self.play_time)
            self.player.action_cd = max(self.player.action_cd, 0.2)
            return True
        return _dg(self, tx, ty, tool)
    Game._dig = dig

    _tier = Game.pickaxe_tier

    def best_pickaxe_tier(self):
        """Elde ya da ekipmanda kullanılabilecek en güçlü kazma (ekrandaki uyarı için)."""
        kit = getattr(self, "kit", None)
        return max(_tier(self), tier(kit.slots[KIT_INDEX["pickaxe"]]) if kit is not None else 0)
    Game.best_pickaxe_tier = best_pickaxe_tier

    _dem = Game._try_demolish

    def _try_demolish(self, obj):
        if obj["kind"] == "pit_rope" and self._demolish_tool():             # 1.0.0.3.9: burada oyun hata veriyordu
            self.world.remove_object(obj)
            self._give_or_drop({"rope": 1}, self.player.x, self.player.y)
            self.sound("pickup")
            return True
        return _dem(self, obj)
    Game._try_demolish = _try_demolish
