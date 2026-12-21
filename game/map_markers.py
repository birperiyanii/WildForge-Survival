"""v1.0.0.3.5 (v1.0.0 Final PDF §14 Harita ve keşif): boss alanları ve kamp noktaları haritada.

* Boss alanları: boss sunakları (golem_altar, spider_nest, fire_shrine) ve özel mağaraların boss odaları görüldüğünde
  haritaya "boss" işareti olarak eklenir; boss yenilince işaret "yenildi" olarak kalır.
* Kamp noktaları: oyuncunun kurduğu kamplar zaten "Kamp" işareti bırakır (archaeology.deploy_camp); burada ek olarak
  dünyada seed'e bağlı terk edilmiş kâşif kampları vardır. Yaklaşınca haritaya düşer, bir kez yağmalanabilir.
Bütün üretim deterministiktir; keşif durumu kayda yazılır."""

import math

from .world import hash2, derive_seed

# işaret türleri: harita arayüzü renk ve simge için kullanır
STYLES = {
    "boss": {"name": "Boss Alanı", "color": (1.0, 0.25, 0.25, 1), "icon": "skull"},
    "boss_done": {"name": "Yenilmiş Boss", "color": (0.6, 0.6, 0.6, 1), "icon": "skull"},
    "camp": {"name": "Kamp", "color": (1.0, 0.7, 0.25, 1), "icon": "tent"},
    "wild_camp": {"name": "Terk Edilmiş Kamp", "color": (0.85, 0.65, 0.4, 1), "icon": "tent"},
}
CAMP_CELL = 192            # her 192×192 karoluk hücrede en fazla bir terk edilmiş kamp
CAMP_P = 0.35
CAMP_SAFE = 40             # başlangıç noktasına bu kadar karo yakın kamp yok
DISCOVER_R = 12            # karo
CAMP_LOOT = (("rope", 2, 4), ("torch", 2, 5), ("bandage", 1, 3), ("cooked_meat", 1, 3), ("old_map", 1, 1),
             ("arrow", 4, 10), ("coin", 5, 20), ("wooden_bowl", 1, 1), ("camp_kit", 1, 1))
CAMP_NAMES = ("Kâşif Kampı", "Avcı Kampı", "Maden Arayıcı Kampı", "Yolcu Konaklama Yeri", "Eski Gözcü Kampı")


def wild_camp_in_cell(seed, cx, cy, spawn=(0, 0)):
    """Hücredeki terk edilmiş kamp (tx, ty, ad) ya da None."""
    s = derive_seed(seed, "wildcamp")
    if hash2(s, cx, cy) >= CAMP_P:
        return None
    ox = int(hash2(s + 1, cx, cy) * (CAMP_CELL - 24)) + 12
    oy = int(hash2(s + 2, cx, cy) * (CAMP_CELL - 24)) + 12
    tx, ty = cx * CAMP_CELL + ox, cy * CAMP_CELL + oy
    if math.hypot(tx - spawn[0], ty - spawn[1]) < CAMP_SAFE:
        return None
    name = CAMP_NAMES[int(hash2(s + 3, cx, cy) * len(CAMP_NAMES)) % len(CAMP_NAMES)]
    return tx, ty, name


def wild_camps_near(seed, tx, ty, r, spawn=(0, 0)):
    out = []
    for cy in range((ty - r) // CAMP_CELL, (ty + r) // CAMP_CELL + 1):
        for cx in range((tx - r) // CAMP_CELL, (tx + r) // CAMP_CELL + 1):
            c = wild_camp_in_cell(seed, cx, cy, spawn)
            if c and abs(c[0] - tx) <= r and abs(c[1] - ty) <= r:
                out.append(c)
    return out


def camp_loot(seed, tx, ty, rolls=3):
    s = derive_seed(seed, "camploot")
    got = {}
    for i in range(rolls):
        it, lo, hi = CAMP_LOOT[int(hash2(s + i, tx, ty) * len(CAMP_LOOT)) % len(CAMP_LOOT)]
        n = lo + int(hash2(s + 50 + i, tx, ty) * (hi - lo + 1))
        got[it] = got.get(it, 0) + min(hi, n)
    return got


def walkable_spot(world, tx, ty, r=4):
    """Kampın engelsiz bir karoda görünmesi için en yakın yürünebilir karo."""
    if not world.tile_blocked(tx, ty):
        return tx, ty
    for d in range(1, r + 1):
        for dy in range(-d, d + 1):
            for dx in range(-d, d + 1):
                if max(abs(dx), abs(dy)) == d and not world.tile_blocked(tx + dx, ty + dy):
                    return tx + dx, ty + dy
    return None


class MapMarkerMixin:
    """Game'e: boss alanları ve terk edilmiş kamplar. _init_mapmarks / scan_map_points / mapmarks_dump."""

    def _init_mapmarks(self, data=None):
        d = dict(data or {})
        self.camps_seen = {tuple(k) for k in d.get("seen", []) if isinstance(k, (list, tuple)) and len(k) == 2}
        self.camps_looted = {tuple(k) for k in d.get("looted", []) if isinstance(k, (list, tuple)) and len(k) == 2}
        self._mm_t = 0.0

    def mapmarks_dump(self):
        return {"seen": [list(k) for k in sorted(self.camps_seen)], "looted": [list(k) for k in sorted(self.camps_looted)]}

    def scan_map_points(self):
        """1 sn döngüsünde: yakındaki boss sunaklarını ve terk edilmiş kampları işaretler."""
        from .config import TILE
        from .bosses import SHRINE_BOSS, BOSSES
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        depth = getattr(self, "depth", 0)
        w = self.world
        for y in range(pty - 9, pty + 10):
            for x in range(ptx - 12, ptx + 13):
                o = w.obj_at(x, y)
                if o and o["kind"] in SHRINE_BOSS:
                    bid = SHRINE_BOSS[o["kind"]]
                    done = bool(getattr(self, "boss_beaten", lambda b: False)(bid))
                    kind = "boss_done" if done else "boss"
                    label = BOSSES[bid].get("name", STYLES[kind]["name"])
                    if self._mark_once(kind, x, y, depth, label + (" (yenildi)" if done else "")) and not done:
                        self.msg("Boss alanı haritaya işlendi: %s" % label, 3)
                        self.stat_add("boss_areas", 1)
        if depth != 0:
            return
        spawn = tuple(int(v // TILE) for v in getattr(self.world, "spawn_px", (0, 0)))
        for tx, ty, name in wild_camps_near(self.seed, ptx, pty, DISCOVER_R, spawn):
            key = (tx, ty)
            if key in self.camps_seen:
                continue
            self.camps_seen.add(key)
            self._mark_once("wild_camp", tx, ty, 0, name)
            self.msg("%s bulundu: haritaya işlendi. Yanına gidince eski erzakı alırsın." % name, 3)
            if hasattr(self, "_journal_mark"):
                self._journal_mark("structures", "wild_camp", "Terk edilmiş kamp bulundu: %s" % name)
        self.try_loot_wild_camp(quiet=True)

    def _mark_once(self, kind, tx, ty, layer, label):
        for m in self.map_markers:
            if m["layer"] == layer and abs(m["tx"] - tx) <= 2 and abs(m["ty"] - ty) <= 2 and \
                    m["kind"] in ("boss", "boss_done", "wild_camp"):
                if m["kind"] != kind and kind == "boss_done":
                    m["kind"], m["label"] = kind, label
                return False
        st = STYLES[kind]
        self.map_markers.append({"layer": int(layer), "kind": kind, "tx": int(tx), "ty": int(ty), "label": label,
                                 "color": list(st["color"])})
        return True

    def try_loot_wild_camp(self, quiet=False):
        """Oyuncu terk edilmiş kampın 2 karo yakınındaysa bir kez ganimet verir. Döner: verildi mi."""
        from .config import TILE
        if getattr(self, "depth", 0) != 0:
            return False
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        spawn = tuple(int(v // TILE) for v in getattr(self.world, "spawn_px", (0, 0)))
        for tx, ty, name in wild_camps_near(self.seed, ptx, pty, 2, spawn):
            key = (tx, ty)
            if key in self.camps_looted:
                if not quiet:
                    self.msg("%s boş: daha önce toplanmış." % name, 2)
                return False
            self.camps_looted.add(key)
            loot = camp_loot(self.seed, tx, ty)
            from .items import ITEMS
            loot = {k: v for k, v in loot.items() if k in ITEMS}
            self.give(loot)
            self.msg("%s: eski erzak bulundu." % name, 3)
            self.stat_add("wild_camps", 1)
            for m in self.map_markers:
                if m["kind"] == "wild_camp" and (m["tx"], m["ty"]) == key:
                    m["label"] = name + " (toplandı)"
            return True
        return False
