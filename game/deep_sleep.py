"""v1.1.0 Derin uyku (kullanıcı kararları, 2026-12-17).

- 1 oyun günü = 24 gerçek dakika (config.DAY_LENGTH).
- Açlık ve susuzluk dururken 2 oyun gününde biter; hareket ederken / iş yaparken daha hızlı düşer.
- Oyuncu 1 oyun günü (24 dk) hiç kıpırdamazsa derin uykuya geçer: açlık ve susuzluk düşmez.
- Hareket edince ya da bir şey yapınca uyanır; sayaç sıfırdan başlar.
- Her dünyada (oyuncu başına) 3 ücretsiz hak. Sonrası "Uyku Tulumu": Aksesuar yuvasına takılır, 7 derin uyku hakkı
  verir, bitince kaybolur ve yeniden üretilmesi gerekir.
- Saldırı gelirse uyanır ve hasarı alır (derin uyku yalnız açlık ve susuzluğu korur).
"""

from . import config as C
from .equipment import meta_of

FREE_USES = 3
BAG_ID = "sleeping_bag"
BAG_USES = 7


def bag_uses(slot):
    """Takılı/envanterdeki uyku tulumunun kalan hakkı."""
    if not slot or slot[0] != BAG_ID:
        return 0
    return int(meta_of(slot).get("ds", BAG_USES))


class DeepSleepMixin:
    def _init_deep_sleep(self, data=None):
        d = data or {}
        self.ds_free = int(d.get("free", FREE_USES))
        self.ds_on = bool(d.get("on", False))
        self.ds_idle = float(d.get("idle", 0.0))

    def deep_sleep_dump(self):
        return {"free": self.ds_free, "on": self.ds_on, "idle": round(self.ds_idle, 1)}

    # ------------------------------------------------------------ yardımcılar
    def _bag_slot(self):
        for k, it in getattr(self, "equipment", {}).items():
            if it and it[0] == BAG_ID and not k.startswith("spare"):
                return k
        return None

    def deep_sleep_left(self):
        """(ücretsiz hak, tulum hakkı)"""
        k = self._bag_slot()
        return self.ds_free, (bag_uses(self.equipment[k]) if k else 0)

    def player_active(self):
        p = self.player
        return bool(p.moving or p.action_cd > 0 or getattr(self, "blocking", False) or
                    getattr(self, "attack_anim", 0) > 0 or getattr(self, "running", False) or
                    getattr(self, "dodge_t", 0) > 0)

    def need_rate(self):
        """Açlık/susuzluk hız çarpanı: dururken 1, hareket ederken 2 (koşma ayrıca 1.6)."""
        return C.ACTIVE_NEED_MULT if self.player_active() else 1.0

    def _use_deep_sleep(self):
        if self.ds_free > 0:
            self.ds_free -= 1
            return "free"
        k = self._bag_slot()
        if k is None:
            return None
        it = self.equipment[k]
        left = bag_uses(it) - 1
        if left <= 0:
            self.equipment[k] = None
            self.msg("Uyku Tulumu yıprandı; yenisini üretmen gerekiyor.", 4)
        else:
            while len(it) < 4:
                it.append(0 if len(it) == 2 else {})
            if not isinstance(it[3], dict):
                it[3] = {}
            it[3]["ds"] = left
        return "bag"

    def wake_deep_sleep(self, why=""):
        if self.ds_on:
            self.ds_on = False
            self.msg("Derin uykudan uyandın%s." % (" (" + why + ")" if why else ""), 2.5)
        self.ds_idle = 0.0

    def deep_sleep_tick(self, dt):
        """Her karede çağrılır. True: derin uykuda (açlık ve susuzluk düşmez)."""
        p = self.player
        if getattr(self, "dead", False):
            return False
        if self.ds_on:
            if p.hurt_flash > 0:
                self.wake_deep_sleep("saldırı")
                return False
            if self.player_active():
                self.wake_deep_sleep()
                return False
            return True
        if self.player_active() or p.hurt_flash > 0:
            self.ds_idle = 0.0
            return False
        self.ds_idle += dt
        if self.ds_idle >= C.DEEP_SLEEP_IDLE:
            kind = self._use_deep_sleep()
            self.ds_idle = 0.0
            if kind is None:
                self.msg("Derin uyku hakkın kalmadı. Uyku Tulumu üretip Aksesuar yuvasına tak.", 5)
                return False
            self.ds_on = True
            free, bag = self.deep_sleep_left()
            self.msg("Derin uykuya geçtin: açlık ve susuzluk durdu. Kalan hak: %d%s." %
                     (free, " + tulum %d" % bag if bag else ""), 5)
            if hasattr(self, "journal_event"):
                self.journal_event("Derin uykuya geçildi.")
            return True
        return False


def register():
    from .items import ITEMS
    from .equipment import _reg_item, _reg_recipe, RECIPE_BY_ID
    if BAG_ID not in ITEMS:
        _reg_item(BAG_ID, {"name": "Uyku Tulumu", "cat": "accessory", "sub": "special", "slot": "special",
                           "stack": 1, "props": {}, "value": 30,
                           "desc": "Aksesuar yuvasına tak. 24 dk hareketsiz kalınca derin uykuya geçirir: açlık ve "
                                   "susuzluk durur. 7 kullanımlık; bitince yeniden üret."})
    if "j_" + BAG_ID not in RECIPE_BY_ID:
        _reg_recipe("j_" + BAG_ID, BAG_ID, {"leather": 2, "wool": 2, "fiber": 6}, "workbench", 4.0)


register()
