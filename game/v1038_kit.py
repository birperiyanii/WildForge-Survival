"""v1.0.0.3.8 envanter ve ekipman yeniden düzeni (kullanıcı isteği ve onaylı taslaklar, 2026-12-23).

"Alet ve İhtiyaç" kutuları (1.0.0.4.3: 6x4). Aletler hızlı erişimde tutmadan, gerektiğinde kendiliğinden kullanılır (ağaca
balta, kayaya kazma, canlıya kılıç/mızrak/teber); yemek, su ve bandaj ihtiyaç olunca; sikke ve cephane her yerde sayılır.
Bağlantı Aleti kutudayken kabloları göstermez. Araçlar kutusundan Kullan ile kurulur.
Ekipman (zırh, takı ...) ayrı 5x5 pencereye taşındı (18 eski yuva + 7 yedek yuva).
Saf Python: Kivy gerektirmez."""

from .items import ITEMS
from .inventory import Inventory
from .nature import NATURE

# 1.0.0.4.3 (kullanıcı 2026-12-29 22:36-22:40): 6 sütun x 4 satır, bu sırayla
KIT = (
    ("sword", "Kılıç"), ("pickaxe", "Kazma"), ("axe", "Balta"), ("shovel", "Kürek"), ("sickle", "Orak"), ("halberd", "Teber"),
    ("rod", "Olta"), ("bow", "Yay"), ("spear", "Mızrak"), ("hammer", "Çekiç"), ("staff", "Asa"), ("food", "Yemek"),
    ("food2", "Yemek"), ("water", "Su"), ("water2", "Su"), ("coin", "Sikke"), ("light", "Işık"), ("bandage", "Bandaj"),
    ("ammo", "Cephane"), ("link", "Bağlantı Aleti"), ("harvester", "Ağaç Biçer"), ("drill", "Matkaplı Kazıcı"), ("raft", "Sal"),
    ("balloon", "Uçan Balon"),
)
OLD_KEYS = ("axe", "pickaxe", "shovel", "rod", "sword", "bow", "spear", "sickle", "hammer", "food", "water", "bandage1",
            "bandage2", "coin", "staff", "ammo1", "ammo2", "light")          # 1.0.0.4.2 ve öncesinin kayıt sırası
OLD_TO = {"bandage1": "bandage", "bandage2": "bandage", "ammo1": "ammo", "ammo2": "ammo"}
VEHICLES = {"veh_harvester": "harvester", "veh_drill": "drill", "veh_balloon": "balloon"}
USE_KEYS = ("harvester", "drill", "raft", "balloon")         # kutusundan Kullan ile kurulur / indirilir
KIT_KEYS = tuple(k for k, _ in KIT)
KIT_NAMES = dict(KIT)
KIT_INDEX = {k: i for i, k in enumerate(KIT_KEYS)}
AUTO_EAT_BELOW = 45.0            # açlık / susuzluk bunun altına inince kit yuvasındaki yemek / su kullanılır

MELEE_SUBS = ("sword", "heavy_sword", "dagger", "dual_daggers")
SPEAR_SUBS = ("spear", "long_spear", "thrown")
BOW_SUBS = ("bow", "crossbow")
HAMMER_SUBS = ("hammer", "light_hammer")


def kind_of(it):
    """Bir eşyanın hangi Alet ve İhtiyaç yuvasına uyduğu (temel ad) ya da None."""
    d = ITEMS.get(it)
    if not d:
        return None
    if it in VEHICLES:
        return VEHICLES[it]
    if it == "raft" or it.startswith("raft__"):
        return "raft"
    if it == "link_tool":
        return "link"
    if d.get("sub") == "halberd":
        return "halberd"
    cat, sub, tool, use = d.get("cat"), d.get("sub"), d.get("tool"), d.get("use")
    if tool == "light":
        return "light"                                   # v1.0.0.3.9 meşale / fener
    if tool == "axe":
        return "axe"
    if tool == "pickaxe":
        return "pickaxe"
    if use == "dig" or d.get("base") == "shovel":
        return "shovel"
    if use == "fish":
        return "rod"
    if d.get("base") == "sickle":
        return "sickle"
    if cat == "weapon" and sub in MELEE_SUBS:
        return "sword"
    if cat == "weapon" and sub in BOW_SUBS:
        return "bow"
    if cat == "weapon" and sub in SPEAR_SUBS:
        return "spear"
    if sub in HAMMER_SUBS or it.endswith("hammer"):
        return "hammer"
    if sub == "spell_staff":
        return "staff"
    if cat == "ammo" or sub == "ammo":
        return "ammo"
    if it == "coin":
        return "coin"
    if d.get("treat") or cat == "medical":
        return "bandage"
    if cat == "drink" or (d.get("water", 0) and not d.get("food", 0)):
        return "water"
    if cat == "food":
        return "food"
    return None


def accepts(key, it):
    k = kind_of(it)
    if k is None:
        return False
    return key.rstrip("0123456789") == k


class KitMixin:
    def _kit_init(self, data=None):
        self.kit = Inventory(len(KIT_KEYS))
        self._kit_spill = []
        if isinstance(data, dict):                         # 1.0.0.4.3 kaydı
            rows = list(data.get("s") or [])[:len(KIT_KEYS)]
            self.kit.load_list(rows + [None] * (len(KIT_KEYS) - len(rows)))
        elif data:
            self._kit_old(data)
        self._kit_link()
        self._kit_t = 0.0

    def _kit_old(self, data):
        """1.0.0.4.2 ve öncesi: 18 kutunun eşyası yeni yerine; kalkan kutulardakiler çantaya (yer yoksa ayağının dibine)."""
        tmp = Inventory(len(OLD_KEYS))
        rows = list(data)[:len(OLD_KEYS)]
        tmp.load_list(rows + [None] * (len(OLD_KEYS) - len(rows)))
        spill = []
        for k, s in zip(OLD_KEYS, tmp.slots):
            if not s:
                continue
            k = OLD_TO.get(k, k)
            i = KIT_INDEX[k]
            t = self.kit.slots[i]
            if accepts(k, s[0]) and t is None:
                self.kit.slots[i] = s
            elif t and t[0] == s[0] and len(t) < 3 and len(s) < 3 and t[1] + s[1] <= ITEMS[s[0]].get("stack", 1):
                t[1] += s[1]
            else:
                spill.append(s)
        self._kit_spill = spill

    def _kit_link(self):
        inv = getattr(self, "inventory", None)
        if inv is not None and getattr(inv, "kit", None) is not self.kit:
            inv.kit = self.kit
        spill = getattr(self, "_kit_spill", None)
        if inv is not None and spill:
            self._kit_spill = []
            for s in spill:
                left = inv.add(s[0], s[1], s[2] if len(s) > 2 else None, s[3] if len(s) > 3 else None)
                if left:
                    self._kit_spill.append([s[0], left] + list(s[2:]))
            w = getattr(self, "world", None)
            if self._kit_spill and w is not None and self.player is not None and hasattr(self, "kit43_ready"):
                for s in self._kit_spill:
                    w.spawn_drop(list(s), self.player.x, self.player.y, delay=2.0)
                self._kit_spill = []
                self.msg("Çantan dolu: eski kutundaki eşya yanına bırakıldı.", 4)

    def kit_get(self, key):
        return self.kit.slots[KIT_INDEX[key]]

    def kit_put(self, inv_idx, key):
        """Çantadaki yuvayı Alet ve İhtiyaç yuvasına koyar (uymayan eşya konmaz). Doluysa yer değiştirir."""
        s = self.inventory.slots[inv_idx]
        if not s:
            return False
        if not accepts(key, s[0]):
            self.msg("%s, %s yuvasına konmaz." % (ITEMS[s[0]]["name"], KIT_NAMES[key]), 2)
            return False
        i = KIT_INDEX[key]
        cur = self.kit.slots[i]
        if cur and cur[0] == s[0] and len(s) <= 2 and len(cur) <= 2:
            from .items import stack_size
            room = stack_size(s[0]) - cur[1]
            n = min(room, s[1])
            if n <= 0:
                self.msg("%s yuvası dolu." % KIT_NAMES[key], 1.5)
                return False
            cur[1] += n
            self.inventory.remove_from_slot(inv_idx, n)
        else:
            self.kit.slots[i] = list(s)
            self.inventory.slots[inv_idx] = list(cur) if cur else None
            self.inventory._changed()
        self.kit._changed()
        self.sound("place") if hasattr(self, "sound") else None
        return True

    def kit_take(self, key, inv_idx=None):
        """Yuvadaki eşya çantaya döner (belirli yuvaya ya da ilk uygun yere)."""
        i = KIT_INDEX[key]
        s = self.kit.slots[i]
        if not s:
            return False
        if inv_idx is not None:
            cur = self.inventory.slots[inv_idx]
            if cur and not accepts(key, cur[0]):
                self.msg("Çantadaki bu yuva dolu.", 1.5)
                return False
            self.inventory.slots[inv_idx] = list(s)
            self.kit.slots[i] = list(cur) if cur else None
        else:
            left = self.inventory.add_slot(list(s)) if len(s) > 2 else self.inventory.add(s[0], s[1])
            if left:
                if len(s) > 2:
                    self.msg("Envanter dolu.", 1.5)
                    return False
                s[1] = left
                self.msg("Envanter dolu.", 1.5)
                self.kit._changed()
                return False
            self.kit.slots[i] = None
        self.kit._changed()
        self.inventory._changed()
        return True

    def kit_swap(self, a, b):
        ia, ib = KIT_INDEX[a], KIT_INDEX[b]
        sa, sb = self.kit.slots[ia], self.kit.slots[ib]
        if (sa and not accepts(b, sa[0])) or (sb and not accepts(a, sb[0])):
            return False
        self.kit.slots[ia], self.kit.slots[ib] = sb, sa
        self.kit._changed()
        return True

    def kit_slot_for(self, it):
        """Eşyanın konabileceği ilk yuva (boş olan önce)."""
        keys = [k for k in KIT_KEYS if accepts(k, it)]
        for k in keys:
            if not self.kit.slots[KIT_INDEX[k]]:
                return k
        return keys[0] if keys else None

    # ---------------------------------------------------------- kendiliğinden alet seçimi
    def _kit_need(self):
        """Eylem düğmesine basılınca hangi alet/silah gerekir: 'axe', 'pickaxe', 'shovel', 'sickle', 'melee'."""
        o = self.find_target_object() if self.player is not None else None
        if o is not None:
            k = o["kind"]
            spec = NATURE.get(k) or {}
            t = spec.get("type")
            if t == "tree" or k in ("tree", "dead_tree", "small_pine", "pine_snow"):
                return "axe"
            if t in ("rock", "ore", "living") or k in ("rock", "boulder", "meteor_rock", "coal_rock", "silver_rock") or \
                    k.startswith("ore_"):
                return "pickaxe"
            if k.startswith("dig_site"):
                return "shovel"
            if t in ("grass", "crop") or k in ("tall_grass", "reeds"):
                return "sickle"
            return None
        try:
            st_reach = 30
            if self.melee_target(st_reach) is not None:
                return "melee"
        except Exception:
            return None
        return None

    def _kit_pick(self, need):
        """Gerekene uyan, kullanılabilir (dayanıklılığı biten değil) yuva."""
        keys = {"axe": ("axe",), "pickaxe": ("pickaxe",), "shovel": ("shovel",), "sickle": ("sickle",),
                "melee": ("sword", "spear", "halberd")}.get(need, ())
        for k in keys:
            s = self.kit.slots[KIT_INDEX[k]]
            if s and (len(s) < 3 or s[2] > 0):
                return k
        return None

    def _held_suits(self, need):
        it = self.selected_item()
        if not it:
            return False
        if need == "melee":
            return ITEMS[it].get("cat") == "weapon"
        return kind_of(it) == need

    def _with_kit_item(self, key, fn, *a):
        """Yuvadaki eşya bu eylem boyunca elde (hızlı erişimin seçili yuvasında) gibi kullanılır."""
        i = KIT_INDEX[key]
        hb = self.hotbar_index
        inv = self.inventory
        held = inv.slots[hb]
        inv.slots[hb] = self.kit.slots[i]
        self.kit.slots[i] = None
        try:
            return fn(*a)
        finally:
            used = inv.slots[hb]
            inv.slots[hb] = held
            self.kit.slots[i] = used
            inv._changed()
            self.kit._changed()

    # ---------------------------------------------------------- kendiliğinden yeme / içme / sarma
    def _kit_tick(self, dt):
        self._kit_t = getattr(self, "_kit_t", 0.0) + dt
        if self._kit_t < 1.0:
            return
        self._kit_t = 0.0
        if self.dead or not self.rules.get("needs", True) or getattr(self, "is_client", False):
            return
        p = self.player
        for low, keys, nm in ((p.hunger < AUTO_EAT_BELOW, ("food", "food2"), "Yemek"),
                              (p.thirst < AUTO_EAT_BELOW, ("water", "water2"), "Su")):
            k = next((q for q in keys if self.kit.slots[KIT_INDEX[q]]), None) if low else None
            if k is not None:
                self._with_kit_item(k, self.eat, self.hotbar_index)
                if not any(self.kit.slots[KIT_INDEX[q]] for q in keys):       # 1.0.0.4.3: bittiği söylenir
                    self.msg("%s kutun boşaldı. Alet ve İhtiyaç'a yenisini koy." % nm, 4)
        conds = getattr(self.health, "conditions", {})
        if "cut" in conds and not conds["cut"].get("treated"):
            for k in ("bandage",):
                s = self.kit.slots[KIT_INDEX[k]]
                if s and s[0] == "bandage":
                    self._with_kit_item(k, self.eat, self.hotbar_index)
                    break

    def kit_use(self, key):
        """Araç kutusu: içindeki araç bugünkü kuralla kurulur ya da suya indirilir; deposu ve yakıtı eşyasında durur."""
        if key not in USE_KEYS or not self.kit.slots[KIT_INDEX[key]] or self.dead:
            return False
        self._with_kit_item(key, self.use_selected)
        return True

    def kit_dump(self):
        return {"s": self.kit.to_list()}


def install(Game):
    for name, val in KitMixin.__dict__.items():
        if not name.startswith("__"):
            setattr(Game, name, val)
    orig_init, orig_update = Game.__init__, Game.update
    orig_interact = Game.interact
    orig_dump, orig_i37 = Game.v1037_dump, Game._init_v1037

    def __init__(self, *a, **kw):
        orig_init(self, *a, **kw)
        if not hasattr(self, "kit"):
            self._kit_init(None)

    def _init_v1037(self, data=None):
        orig_i37(self, data)
        self._kit_init((data or {}).get("kit38"))

    def v1037_dump(self):
        d = orig_dump(self)
        d["kit38"] = self.kit_dump() if hasattr(self, "kit") else None
        return d

    def update(self, dt, mx=0.0, my=0.0, run=False):
        if hasattr(self, "kit"):
            from .guard import safe
            safe("alet yuvaları", self._kit_link)
        orig_update(self, dt, mx, my, run)
        self.kit43_ready = True
        if hasattr(self, "kit") and not self.dead:
            self._kit_tick(min(dt, 0.1))

    def interact(self):
        if hasattr(self, "kit") and not self.dead and getattr(self, "veh", None) is None and \
                getattr(self, "boat", None) is None and not getattr(self, "is_client", False):
            try:
                need = self._kit_need()
            except Exception:
                need = None
            if need and not self._held_suits(need):
                key = self._kit_pick(need)
                if key is not None:
                    return self._with_kit_item(key, orig_interact, self)
        return orig_interact(self)

    Game.__init__ = __init__
    Game._init_v1037 = _init_v1037
    Game.v1037_dump = v1037_dump
    Game.update = update
    Game.interact = interact
