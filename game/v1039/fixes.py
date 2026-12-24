"""1.0.0.3.9 cihaz notu düzeltmeleri (kullanıcı 2026-12-23 17:27):

* C8 "Mor sıvı ile donmuş su arasında sıkışıp kaldım": karışık sıvılar (Mor-Sarı, Mor-Pembe … 6 karışım) yüzücü
  için engel sayılıyordu; mor sıvı başka bir renkle karışınca oyuncu içinde kalıyordu. Bütün sıvı karoları
  yüzülebilir. Ayrıca oyuncu bir nedenle engelin içinde kalırsa (karo altında değişti, buz eridi/dondu) o adımda
  dışarı yürüyebilir: şu an çarpışıyorsa hareket engellenmez."""


def install(Game):
    from .. import world as W
    from .. import liquids as L
    if getattr(Game, "_v1039_fixes", False):
        return
    Game._v1039_fixes = True
    for t in L.GROUP:
        W._LIQ.add(t)

    _pc = Game.player_collides

    def player_collides(self, px, py, r):
        if not _pc(self, px, py, r):
            return False
        p = self.player
        if (px, py) != (p.x, p.y) and _pc(self, p.x, p.y, r):
            return False                      # zaten içinde sıkışmış: dışarı yürüyebilsin
        return True
    Game.player_collides = player_collides
    install_light(Game)
    install_creative(Game)


def install_light(Game):
    """C3: Alet ve İhtiyaç'taki Işık yuvasındaki meşale / fener elde tutulmadan da ışık verir ve yanar."""
    from ..items import ITEMS
    if getattr(Game, "_v1039_kitlight", False):
        return
    Game._v1039_kitlight = True

    def _kit_light(self):
        kit = getattr(self, "kit", None)
        if kit is None:
            return None
        from ..v1038_kit import KIT_INDEX
        s = kit.slots[KIT_INDEX["light"]]
        if s and len(s) >= 3 and s[2] > 0 and ITEMS.get(s[0], {}).get("light"):
            return s
        return None
    Game._kit_light = _kit_light

    def _held_light(self):
        t = self.current_tool()
        return bool(t and t[2] and ITEMS[t[0]].get("light"))

    _pl = Game.player_light

    def player_light(self):
        r = _pl(self)
        if _held_light(self):
            return r
        s = self._kit_light()
        return max(r, ITEMS[s[0]]["light"]) if s else r
    Game.player_light = player_light

    _bl = Game._burn_light

    def _burn_light(self, dt):
        if _held_light(self):
            return _bl(self, dt)
        s = self._kit_light()
        if not (s and ITEMS[s[0]].get("burn")) or self.darkness() < 0.3 or self.rules.get("creative"):
            return
        self._kburn = getattr(self, "_kburn", 0.0) + dt
        if self._kburn < 1.0:
            return
        self._kburn -= 1.0
        s[2] -= 1
        if s[2] <= 0:
            from ..v1038_kit import KIT_INDEX
            from ..items import name as item_name
            self.kit.slots[KIT_INDEX["light"]] = None
            self.msg("%s bitti! Yenisini üretmen gerekiyor." % item_name(s[0]), 3)
            self.sound("break")
        self.kit._changed()
    Game._burn_light = _burn_light


def install_creative(Game):
    """Göl fotoğrafı (kullanıcı 18:50 "Bu da düzeltilecek"): Yaratıcı'da Doldur / Boya ile su ya da başka sıvı
    konunca o karodaki ağaç, çalı ve ot suyun içinde kalıyordu (Su Ekle aracı siliyordu, Doldur silmiyordu).
    Artık sıvı konan karodaki nesne de kaldırılır (geri al ile geri gelir)."""
    from .. import liquids as L
    if getattr(Game, "_v1039_crfill", False) or not hasattr(Game, "_set_tile"):
        return
    Game._v1039_crfill = True
    _st = Game._set_tile

    def _set_tile(self, rec, tx, ty, t):
        if t in L.GROUP:
            o = self.world.obj_at(tx, ty)
            if o is not None:
                self._remove_obj(rec, o)
        return _st(self, rec, tx, ty, t)
    Game._set_tile = _set_tile
