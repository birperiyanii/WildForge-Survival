"""1.0.0.4 ışınlanma ağı (kullanıcı: "Oyuncu farklı bölgelerde özel istasyonlar kurarak birbirine bağlı hızlı seyahat
noktaları oluşturabilir. Her istasyonun belirli bir enerji veya kaynak ihtiyacı olabilir.").

* Işınlanma İstasyonu kurulduğu anda ağa katılır; yüzeyde ve maden katlarında çalışır. Dokununca penceresi açılır:
  öteki istasyonlar, uzaklık ve enerji bedeli, enerji doldurma, ad verme.
* Enerji istasyonda durur (en çok 100). Yolculuğun bedelini kalkılan istasyon öder: 8 + her 30 karo için 1 + her kat
  için 10, en çok 60. Yaratıcı'da bedava.
* Yanındaki evcil dostlar da gelir. Yıkılınca ağdan çıkar. Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS

KIND = "tp_station"
EMAX = 100
FUEL = {"crystal_shard": 20, "amethyst": 15, "coal": 4, "meteor_fragment": 50, "starstone": 100}
COOLDOWN = 3.0
NAMES = ("Ev", "Orman", "Dağ", "Göl", "Maden", "Köy", "Liman", "Vadi", "Kule", "Bahçe")


def cost(a, b):
    """(katman, tx, ty) ikilisi arasındaki enerji bedeli."""
    d = math.hypot(a[1] - b[1], a[2] - b[2])
    return min(60, int(8 + d / 30.0 + 10 * abs(a[0] - b[0])))


def register():
    from .. import world as W
    from ..recipes import RECIPES, RECIPE_BY_ID
    if KIND in ITEMS:
        return
    ITEMS[KIND] = {"name": "Işınlanma İstasyonu", "cat": "placeable", "stack": 4, "place": KIND,
                   "desc": "En az iki tane kur, enerji doldur ve aralarında ışınlan. Maden katlarında da çalışır."}
    W.OBJ_SPECS[KIND] = {"hp": 24, "block": True}
    W.STRUCTURES.add(KIND)
    W.V050_STRUCTS.add(KIND)
    W.GLOW_KINDS.add(KIND)
    r = {"id": KIND, "out": KIND, "n": 1, "needs": {"stone": 12, "crystal_shard": 4, "amethyst": 2, "gold_ingot": 1},
         "station": "workbench", "time": 8.0}
    RECIPES.append(r)
    RECIPE_BY_ID[KIND] = r


def install(Game):
    register()

    def tp_layer(self, d):
        return self.surface if d == 0 else self.get_layer(d)

    def tp_index(self):
        """Ağdaki istasyonlar: [katman, nesne]. Kayıttaki bütün katlar taranır (yalnız oyuncunun koydukları)."""
        out = []
        layers = sorted({0} | set(self.layers) | {int(k) for k in getattr(self, "_layer_saves", {})})
        for d in layers:
            w = tp_layer(self, d)
            for o in w.objects.values():
                if o["kind"] == KIND:
                    out.append((d, o))
        return out
    Game.tp_index = tp_index

    def tp_setup(self, obj):
        dd = obj.setdefault("data", {})
        if "tp" not in dd:
            used = {o["data"].get("tp") for _d, o in self.tp_index() if o is not obj}
            nm = next((n for n in NAMES if n not in used), None)
            dd["tp"] = nm or "İstasyon %d" % (len(used) + 1)
            dd["e"] = 0
        return dd
    Game.tp_setup = tp_setup

    def tp_free(self):
        return bool(self.rules.get("creative"))
    Game.tp_free = tp_free

    def tp_rows(self, obj):
        """Pencerenin satırları: [anahtar, ad, katman, uzaklık (karo), yön açısı, bedel]."""
        if self.is_client:
            return list(self.__dict__.get("tp40_rows", ()))
        here = (self.depth, obj["tx"], obj["ty"])
        out = []
        for d, o in self.tp_index():
            if d == self.depth and o["id"] == obj["id"]:
                continue
            tp_setup(self, o)
            c = cost(here, (d, o["tx"], o["ty"]))
            out.append(["%d:%d:%d" % (d, o["tx"], o["ty"]), o["data"]["tp"], d,
                        int(math.hypot(o["tx"] - obj["tx"], o["ty"] - obj["ty"])),
                        int(math.degrees(math.atan2(o["ty"] - obj["ty"], o["tx"] - obj["tx"])) % 360),
                        0 if self.tp_free() else c])
        out.sort(key=lambda r: (r[2] != self.depth, r[2], r[3]))
        return out
    Game.tp_rows = tp_rows

    def _near(self, obj):
        p = self.player
        return math.hypot((obj["tx"] + 0.5) * TILE - p.x, (obj["ty"] + 0.5) * TILE - p.y) <= 3.5 * TILE

    def tp_fill(self, obj, item, n=1):
        """İstasyona yakıt koyar; taşan enerji boşa gitmesin diye dolu istasyon almaz."""
        if item not in FUEL or obj is None or obj["kind"] != KIND or not _near(self, obj):
            return 0
        dd = tp_setup(self, obj)
        used = 0
        while used < n and dd["e"] < EMAX and self.inventory.count(item) > 0:
            self.inventory.remove(item, 1)
            dd["e"] = min(EMAX, dd["e"] + FUEL[item])
            used += 1
        if used:
            self.sound("sfx_event_start")
        elif dd["e"] >= EMAX:
            self.msg("İstasyonun enerjisi dolu.", 1.6)
        else:
            self.msg("%s yok." % ITEMS[item]["name"], 1.6)
        return used
    Game.tp_fill = tp_fill

    def tp_rename(self, obj, name):
        name = "".join(ch for ch in str(name) if ch.isprintable() and ch not in "[]&").strip()[:16]
        if not name or obj is None or obj["kind"] != KIND or not _near(self, obj):
            return False
        tp_setup(self, obj)["tp"] = name
        for m in self.map_markers:
            if m["kind"] == "teleport" and m["layer"] == self.depth and (m["tx"], m["ty"]) == (obj["tx"], obj["ty"]):
                m["label"] = name
        return True
    Game.tp_rename = tp_rename

    def tp_go(self, obj, key):
        """Seçilen istasyona ışınlanır."""
        if obj is None or obj["kind"] != KIND or not _near(self, obj) or self.dead:
            return False
        if self.boat is not None or getattr(self, "veh", None) is not None:
            self.msg("Önce araçtan in.", 2.0)
            return False
        try:
            d, tx, ty = (int(v) for v in str(key).split(":"))
        except ValueError:
            return False
        if not 0 <= d <= 5:
            return False
        dst = tp_layer(self, d)
        o = dst.obj_at(tx, ty)
        if o is None or o["kind"] != KIND:
            self.msg("O istasyon artık yok.", 2.0)
            return False
        dd = tp_setup(self, obj)
        c = 0 if self.tp_free() else cost((self.depth, obj["tx"], obj["ty"]), (d, tx, ty))
        if dd["e"] < c:
            self.msg("İstasyonun enerjisi yetmiyor: %d gerekli, %d var." % (c, dd["e"]), 2.5)
            self.sound("ui_cozy_error")
            return False
        dst.ensure_chunks((tx + 0.5) * TILE, (ty + 0.5) * TILE, 1, 3, budget=99)
        rad = self.player.radius
        spot = None
        for r in (1, 2, 3):
            ring = [(tx + i, ty + j) for j in range(-r, r + 1) for i in range(-r, r + 1) if max(abs(i), abs(j)) == r]
            ring.sort(key=lambda q: (q[1] >= ty, abs(q[0] - tx) + abs(q[1] - ty)))        # önce istasyonun önü
            spot = next((q for q in ring if not dst.collides((q[0] + 0.5) * TILE, (q[1] + 0.5) * TILE, rad)), None)
            if spot:
                break
        if spot is None:
            self.msg("Varış istasyonunun çevresi kapalı.", 2.5)
            return False
        p = self.player
        ox, oy = p.x, p.y
        dd["e"] -= c
        x, y = (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE
        pets = [a for a in self.animals.animals if a.pet and a.alive and math.hypot(a.x - ox, a.y - oy) < 8 * TILE] \
            if d == self.depth else []
        self.fx("magic", ox, oy, 1.8)
        self._enter_layer(d, x, y)
        for i, a in enumerate(pets):
            a.x, a.y = x + (i % 3 - 1) * 14, y - 10
        p.invuln = max(p.invuln, 1.2)
        self.fx("magic", x, y, 1.8)
        self.sound("teleport40")
        self.msg("%s istasyonuna ışınlandın." % o["data"].get("tp", "Yeni"), 2.0)
        self.tp_flash40 = 0.35
        return True
    Game.tp_go = tp_go

    _spec = Game._interact_v050

    def _interact_v050(self, obj):
        if obj["kind"] == KIND and not self._demolish_tool():
            self.tp_setup(obj)
            self.player.action_cd = 0.4
            self.ui_request = ("teleport", obj["id"])
            return True
        return _spec(self, obj)
    Game._interact_v050 = _interact_v050

    _scan = Game._scan_markers

    def _scan_markers(self):
        """İstasyonlar haritada adıyla görünür; yıkılan istasyonun işareti kalkar."""
        _scan(self)
        w = self.world
        for m in list(self.map_markers):
            if m["kind"] == "teleport" and m["layer"] == self.depth:
                o = w.obj_at(m["tx"], m["ty"])
                if o is None or o["kind"] != KIND:
                    self.map_markers.remove(m)
        for o in w.objects.values():
            if o["kind"] == KIND:
                nm = tp_setup(self, o)["tp"]
                self.add_marker(nm, "teleport", o["tx"], o["ty"])
    Game._scan_markers = _scan_markers
