"""v1.1.1 TNT (kullanıcı kararı 2026-12-17: Yeni dünya ayarlarındaki "TNT patlamaları" için TNT eşyası eklenir).

- Barut: Simya masasında 2 kömür + 1 kül -> 2 barut.  TNT: Atölyede 4 barut + 2 kum + 2 bitki lifi.
- TNT yerleştirilir (İnşa ya da elde tutup Kullan); dokununca fitil yanar, 3 sn sonra patlar.
- Patlama (yarıçap 2.5 karo): canlılara, bosslara ve oyunculara mesafeyle azalan hasar (dost ateşi kapalıysa
  çok oyunculuda diğer oyuncuya hasar vermez); doğal nesneler (ağaç, kaya, çalı, maden) kırılır ve ganimetini
  bırakır; oyuncu yapıları yıkılıp malzemesini bırakır; köy yapıları, sunaklar ve cesetler etkilenmez.
- Dünya ayarı "TNT patlamaları" kapalıysa fitil yanmaz (TNT zararsızdır, toplanabilir)."""
import math

from .config import TILE

FUSE = 3.0
RADIUS = 2.5 * TILE
DMG = 45.0
BASIC = {"tree": {"wood": 4, "fiber": 1}, "stump": {"wood": 1}, "rock": {"stone": 4}, "boulder": {"stone": 8},
         "bush": {"fiber": 2}, "tall_grass": {"fiber": 1}, "pebble": {"stone": 1}}
SAFE_KINDS = {"corpse", "shrine", "boss_altar", "dig_site", "elevator", "rail", "bedrock"}


def register():
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    from .world import OBJ_SPECS, STRUCTURES
    if "gunpowder" not in ITEMS:
        ITEMS["gunpowder"] = {"name": "Barut", "cat": "resource", "stack": 50, "price": 6, "material": True,
                              "desc": "Kömür ve külden. TNT yapımında kullanılır."}
        ITEMS["tnt"] = {"name": "TNT", "cat": "placeable", "stack": 10, "place": "tnt", "price": 30,
                        "desc": "Yerleştir, dokununca fitil yanar; 3 sn sonra patlar (2.5 karo). Dünya ayarı "
                                "\"TNT patlamaları\" kapalıysa patlamaz."}
    OBJ_SPECS.setdefault("tnt", {"hp": 3, "block": True})
    STRUCTURES.add("tnt")                                 # İnşa çubuğu / Kullan ile yerleştirilir, yıkılabilir
    for rid, out, needs, st, n in (("gunpowder", "gunpowder", {"coal": 2, "ash": 1}, "alchemy", 2),
                                   ("tnt", "tnt", {"gunpowder": 4, "sand": 2, "fiber": 2}, "workbench", 1)):
        if rid not in RECIPE_BY_ID:
            r = {"id": rid, "out": out, "n": n, "needs": needs, "station": st, "time": 3.0}
            RECIPES.append(r)
            RECIPE_BY_ID[rid] = r


register()


class TntMixin:
    def light_tnt(self, obj):
        if not self.rules.get("tnt", True):
            self.msg("Bu dünyada TNT patlamaları kapalı.", 2.5)
            return False
        d = obj["data"]
        if d.get("fuse"):
            return False
        d["fuse"] = self.play_time + FUSE
        self.sound("fire")
        self.msg("Fitil yandı! Uzaklaş.", 2)
        return True

    def update_tnt(self, dt):
        w = self.world
        now = self.play_time
        lit = [o for o in list(getattr(w, "objects", {}).values()) if o["kind"] == "tnt" and o["data"].get("fuse")]
        for o in lit:
            if now >= o["data"]["fuse"]:
                self.explode_tnt(o)

    def explode_tnt(self, obj):
        from .nature import NATURE
        from .world import STRUCTURES
        from .ores import ORES
        w = self.world
        cx, cy = (obj["tx"] + 0.5) * TILE, (obj["ty"] + 0.5) * TILE
        w.remove_object(obj)
        self.sound("rumble")
        self.fx("dust", cx, cy, 2.4)
        self.burst(cx, cy, (1.0, 0.6, 0.2), 30)
        r_t = int(math.ceil(RADIUS / TILE))
        tx0, ty0 = obj["tx"], obj["ty"]
        chain = []
        for ty in range(ty0 - r_t, ty0 + r_t + 1):
            for tx in range(tx0 - r_t, tx0 + r_t + 1):
                if math.hypot(tx - tx0, ty - ty0) * TILE > RADIUS:
                    continue
                for o in [w.obj_at(tx, ty), w.floor_at(tx, ty)]:
                    if o is None or o["kind"] in SAFE_KINDS or o["kind"].startswith("v_"):
                        continue
                    k = o["kind"]
                    ox, oy = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
                    if k == "tnt":
                        chain.append(o)                      # zincirleme patlama (kısa fitil)
                        continue
                    spec = NATURE.get(k)
                    if spec:
                        self.drop_items(self._roll(spec), ox, oy)
                        w.remove_object(o)
                    elif k in BASIC:
                        self.drop_items(BASIC[k], ox, oy)
                        if k == "tree":
                            o["data"]["was"] = k
                            w.change_kind(o, "stump")
                        else:
                            w.remove_object(o)
                    elif k.startswith("ore_") and k[4:] in ORES:
                        lo, hi = ORES[k[4:]]["drop"]
                        self.drop_items({k[4:]: self.rng.randint(lo, hi)}, ox, oy)
                        w.remove_object(o)
                    elif k in STRUCTURES:
                        try:
                            self._demolish(o)
                        except Exception:
                            w.remove_object(o)
        for o in chain:
            if not o["data"].get("fuse"):
                o["data"]["fuse"] = self.play_time + 0.35
        # hasar: canlılar, bosslar, oyuncular
        for a in list(self.animals.animals):
            d = math.hypot(a.x - cx, a.y - cy)
            if d < RADIUS + a.radius:
                dmg = DMG * (1.0 - min(1.0, d / (RADIUS + a.radius)) * 0.7)
                if self.animals.hit(a, dmg):
                    self._loot_animal(a)
        for b in getattr(self, "bosses", []):
            d = math.hypot(b.x - cx, b.y - cy)
            if b.alive and d < RADIUS + b.radius:
                b.hp -= DMG * 0.6 * (1.0 - min(1.0, d / (RADIUS + b.radius)) * 0.7)
                b.hurt = 0.3
        actors = self.all_actors() if hasattr(self, "all_actors") else [None]
        for act in actors:
            ctx = self.acting(act) if act is not None and hasattr(self, "acting") else None
            if ctx is not None:
                ctx.__enter__()
            try:
                p = self.player
                d = math.hypot(p.x - cx, p.y - cy)
                if d < RADIUS + p.radius:
                    p.damage(DMG * (1.0 - min(1.0, d / (RADIUS + p.radius)) * 0.7), "TNT patlaması", "blunt")
            finally:
                if ctx is not None:
                    ctx.__exit__(None, None, None)
