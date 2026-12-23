"""v0.5.0 basit su ulaşımı (sal, ahşap tekne) ve karakter görünümü (Game'e TransportMixin).

Sal ve tekne suya bakarken Kullan ile kıyıdaki su karosuna yerleştirilir (dünya nesnesi, kayda yazılır). Vur/Topla ile
binilir; su üzerinde joystick ile yön verilir. Kıyıya bakıp Vur/Topla'ya basınca karaya inilir; araç olduğu yerde kalır.
Sal yalnızca sığ suda gider ve yavaştır; tekne derin suda da gider. Dayanıklılık kullanıldıkça azalır, odunla onarılır.
Gelişmiş gemi, motor ve yakıt yoktur (kapsam dışı)."""


from .config import TILE
from .biomes import WATER, DEEP, MARSH

BOATS = {"raft": {"name": "Sal", "speed": 1.05, "deep": False, "hp": 120},
         "boat": {"name": "Ahşap Tekne", "speed": 1.6, "deep": True, "hp": 260}}
WATERS = (WATER, DEEP, MARSH)
BOAT_STORE = {"boat": 9}                 # v1.0.0.3.8 (kullanıcı): teknenin 3x3 deposu (binince Çanta ile açılır)

# ---------------------------------------------------------------- karakter görünümü
HAIR_STYLES = ("short", "messy", "long", "braid", "tied", "spiky", "bald")     # v1.0.0.1: + Dağınık, Örgülü
HAIR_NAMES = {"short": "Kısa", "messy": "Dağınık", "long": "Uzun", "braid": "Örgülü", "tied": "Topuz",
              "spiky": "Dikenli", "bald": "Kazınmış"}
SHIRT_STYLES = ("tunic", "vest", "jacket", "noble")
SHIRT_NAMES = {"tunic": "Tunik", "vest": "Yelek", "jacket": "Kâşif Ceketi", "noble": "Soylu Giysi"}
HATS = ("none", "cap", "hood", "hat_straw", "hat_explorer", "hat_fisher", "hat_chef", "hat_sailor")
HAT_NAMES = {"none": "Yok", "cap": "Kasket", "hood": "Kapüşon", "hat_straw": "Hasır Şapka",
             "hat_explorer": "Kâşif Şapkası", "hat_fisher": "Balıkçı Şapkası", "hat_chef": "Aşçı Şapkası",
             "hat_sailor": "Denizci Şapkası"}
ACCS = ("none", "acc_scarf", "acc_monocle", "acc_cape")
ACC_NAMES = {"none": "Yok", "acc_scarf": "Atkı", "acc_monocle": "Monokl", "acc_cape": "Pelerin"}
SKIN_TONES = ((251, 211, 176), (232, 180, 142), (196, 138, 104), (143, 90, 67), (94, 60, 42))
HAIR_COLORS = ((58, 36, 22), (20, 18, 16), (150, 96, 46), (226, 196, 120), (190, 72, 40), (200, 200, 205),
               (70, 110, 200))
EYE_COLORS = ((28, 28, 40), (60, 110, 170), (70, 140, 70), (120, 80, 40), (120, 128, 140))   # v1.0.0.1: + gri
CLOTH_COLORS = ((46, 122, 110), (60, 102, 168), (168, 60, 52), (90, 140, 60), (200, 160, 60), (110, 70, 150),
                (60, 60, 70), (220, 220, 210))
# kilitli görünümler (başarım ya da üretilen eşya ile açılır); "free": baştan açık
FREE_COSMETICS = {"none", "cap", "hood", "short", "messy", "long", "braid", "tied", "spiky", "bald", "tunic",
                  "vest"}
UNLOCK_BY_ITEM = {"straw_hat": "hat_straw", "explorer_jacket": "jacket", "wool_scarf": "acc_scarf"}
DEFAULT_LOOK = {"hair": "short", "hair_c": 0, "skin": 2, "eyes": 0, "shirt": "tunic", "shirt_c": 0, "pants_c": 6,
                "hat": "none", "hat_c": 4, "acc": "none", "acc_c": 2, "armor": True}
from .character import NEW_LOOK_DEFAULTS as _NLD                    # v1.0.0.1 Karakter ekranı
DEFAULT_LOOK.update(_NLD)


def tint(rgb):
    return (rgb[0] / 255.0, rgb[1] / 255.0, rgb[2] / 255.0, 1.0)


class TransportMixin:
    def _init_transport(self, data=None):
        data = data or {}
        self.boat = None
        look = dict(DEFAULT_LOOK)
        look.update({k: v for k, v in (data.get("look") or {}).items() if k in DEFAULT_LOOK})
        self.look = look
        self.start_item_given = bool(data.get("start_given", False))     # v1.0.0.1: dünya başına bir kez

    # -------------------------------------------------------------- tekne
    def place_boat(self, slot_idx):
        kind = self.inventory.slots[slot_idx][0]
        w = self.world
        tx, ty = self.front_tile()
        t = w.tile_at(tx, ty)
        if t not in WATERS or (t == DEEP and not BOATS[kind]["deep"]):
            self.msg("%s için önündeki %s suya bak." % (BOATS[kind]["name"], "sığ" if not BOATS[kind]["deep"] else ""),
                     2.5)
            return False
        if w.obj_at(tx, ty) is not None:
            self.msg("Orada başka bir nesne var.", 1.5)
            return False
        o = w.place(kind, tx, ty)
        o["hp"] = BOATS[kind]["hp"]
        self.inventory.remove_from_slot(slot_idx, 1)
        self.msg("%s suya indirildi. Binmek için Vur/Topla." % BOATS[kind]["name"], 3)
        self.sound("sfx_boat_launch")                    # v0.5.0 PDF: tekne sesleri
        return True

    def board(self, obj):
        if self.mount is not None:
            self.dismount()
        self.boat = obj["id"]
        p = self.player
        p.x, p.y = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        self.msg("Bindin (%s). Kıyıya bakıp Vur/Topla ile in." % BOATS[obj["kind"]]["name"], 3)
        self.sound("sfx_boat_creak")

    def boat_obj(self):
        if self.boat is None:
            return None
        o = self.world.objects.get(self.boat)
        if o is None:
            self.boat = None
        return o

    def boat_collides(self, px, py, r):
        o = self.boat_obj()
        deep = BOATS[o["kind"]]["deep"] if o else False
        w = self.world
        for ty in range(int((py - r) // TILE), int((py + r - 0.001) // TILE) + 1):
            for tx in range(int((px - r) // TILE), int((px + r - 0.001) // TILE) + 1):
                t = w.tile_at(tx, ty)
                if t not in WATERS or (t == DEEP and not deep):
                    return True
                ob = w.obj_at(tx, ty)
                if ob is not None and ob["id"] != self.boat and w.obj_blocks(ob):
                    return True
        return False

    def boat_speed(self):
        """v1.0.0.3.8: Sal açık suda rahat, bataklıkta zorlanır (Kano bunun tersi). Tekne her suda iyi gider."""
        o = self.boat_obj()
        if o is None:
            return 1.0
        sp = BOATS[o["kind"]]["speed"]
        if o["kind"] == "raft":
            p = self.player
            t = self.world.tile_at(int(p.x // TILE), int(p.y // TILE))
            return 1.35 if t == WATER else 0.45
        return sp

    def boat_moved(self, dt):
        """Tekne nesnesi oyuncunun bulunduğu karoya taşınır; kullanım dayanıklılığı azaltır."""
        o = self.boat_obj()
        if o is None:
            return
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        self._paddle_t = getattr(self, "_paddle_t", 0.0) - dt
        if (o["tx"], o["ty"]) != (tx, ty) and self.world.obj_at(tx, ty) is None:
            self.world.move_object(o, tx, ty)
            if self._paddle_t <= 0:                        # v1.0.0.3.5: kürek sesi en çok 1.8 sn'de bir, üst üste binmez
                self._paddle_t = 1.8
                self.sound("sfx_boat_paddle")
        wear = 0.25 if o["kind"] == "raft" else 0.12
        if o["kind"] == "raft" and self.world.tile_at(tx, ty) == DEEP:
            wear *= 4
        o["hp"] = max(0.0, o["hp"] - wear * dt)
        if o["hp"] <= 0:
            self.msg("%s parçalandı! Yüzerek kıyıya çıktın." % BOATS[o["kind"]]["name"], 3.5)
            self.world.remove_object(o)
            self.boat = None
            self._swim_ashore()
            self.boat_items_drop(o)

    def _swim_ashore(self):
        p = self.player
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        for r in range(1, 12):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) == r and not self.world.tile_blocked(tx + dx, ty + dy):
                        p.x, p.y = (tx + dx + 0.5) * TILE, (ty + dy + 0.5) * TILE
                        self.health.wet = 100.0
                        return

    def disembark(self):
        o = self.boat_obj()
        if o is None:
            self.boat = None
            return True
        p = self.player
        fx, fy = p.facing
        for k in (1, 2):
            nx, ny = p.x + fx * TILE * k, p.y + fy * TILE * k
            if not self.world.collides(nx, ny, p.radius):
                self.boat = None
                p.x, p.y = nx, ny
                self.msg("Karaya indin.", 1.5)
                self.sound("sfx_boat_dock")
                return True
        self.msg("İnmek için kıyıya dön.", 1.5)
        return False

    # ---------------------------------------------------------- v1.0.0.3.8 tekne deposu (3x3)
    def boat_store_obj(self):
        o = self.boat_obj()
        if o is None or o["kind"] not in BOAT_STORE:
            return None
        d = o.setdefault("data", {})
        n = BOAT_STORE[o["kind"]]
        d["items"] = (list(d.get("items") or []) + [None] * n)[:n]
        return o

    def boat_items_drop(self, o, x=None, y=None):
        """Tekne toplanınca ya da parçalanınca deposundakiler yere bırakılır (kaybolmaz)."""
        items = [s for s in ((o.get("data") or {}).get("items") or []) if s]
        if not items:
            return
        p = self.player
        rest = {}
        for sl in items:
            left = self.inventory.add_slot(list(sl)) if len(sl) > 2 else self.inventory.add(sl[0], sl[1])
            if left:
                rest[sl[0]] = rest.get(sl[0], 0) + (sl[1] if len(sl) > 2 else left)
        if rest:
            self.drop_items(rest, p.x if x is None else x, p.y if y is None else y)
        o["data"]["items"] = []

    def repair_boat(self, obj, slot_idx):
        mx = BOATS[obj["kind"]]["hp"]
        if obj["hp"] >= mx:
            self.msg("%s sağlam." % BOATS[obj["kind"]]["name"], 1.5)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        obj["hp"] = min(mx, obj["hp"] + mx * 0.25)
        self.msg("%s onarıldı (%%%d)." % (BOATS[obj["kind"]]["name"], obj["hp"] / mx * 100), 2)
        return True

    # -------------------------------------------------------------- görünüm
    def cosmetic_unlocked(self, key):
        if key in FREE_COSMETICS:
            return True
        return key in self.cosmetics

    def set_look(self, key, value):
        if key not in DEFAULT_LOOK:
            return False
        if key in ("hair", "shirt", "hat", "acc") and not self.cosmetic_unlocked(value):
            self.msg("Bu görünüm henüz açılmadı.", 2)
            return False
        self.look[key] = value
        return True
