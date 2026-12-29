"""v1.0.0 Orman yangını ve yangın sonrası toparlanma (bölgesel, hafif simülasyon).

- Fırtınada kuru/sıcak iklimde ya da kuraklık/sıcak hava dalgasında, oyuncunun 12–28 karo çevresindeki bir ağaca
  yıldırım düşebilir (saniyede bir küçük olasılık). Önce uyarı mesajı çıkar.
- Yanan ağaç 12 sn yanar, komşu ağaçlara (2 karo) sıçrayabilir; bir yangın en fazla 14 ağacı etkiler.
- Yağmur yangını söndürür. Yanan ağacın yanında duran oyuncu hafif yanık alır (yalnızca ihtiyaçların açık
  olduğu modlarda); dolu su kasesi ile Kullan yangını söndürür.
- Yanan ağaç kurumuş ağaca dönüşür ve dibinde kül kalır; 3–5 gün sonra ağaç kendiliğinden yeniden yeşerir
  (yangın sonrası toparlanma). Bu bir ceza değil, geçici bir değişimdir."""
import math

from .config import TILE
from .nature import TREE_KINDS

BURN_TIME = 12.0
SPREAD_R = 2
MAX_PER_FIRE = 14
DRY_CLIMATES = ("hot",)
FIRE_WEATHER = ("drought", "heatwave")


class WildfireMixin:
    def _fire_state(self):
        st = self.world.__dict__.get("fires")
        if st is None:
            st = self.world.__dict__["fires"] = {"burn": {}, "recover": {}, "n": 0}
        return st

    def update_wildfire(self, dt):
        """Saniyede bir çağrılır (yüzeyde)."""
        if getattr(self, "depth", 0) != 0 or getattr(self, "is_client", False):
            return
        st = self._fire_state()
        w = self.world
        rain = getattr(self.health, "rain", 0) > 0.2
        # --- yanan ağaçlar
        for oid in list(st["burn"]):
            o = w.objects.get(oid)
            if o is None:
                st["burn"].pop(oid, None)
                continue
            st["burn"][oid] -= 1.0 * (3.0 if rain else 1.0)
            if hasattr(self, "pollute"):
                self.pollute("fire", o["tx"], o["ty"])
            x, y = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.8) * TILE
            if hasattr(self, "fx"):
                self.fx("fire", x, y, 1.1)
            p = self.player
            if self.rules.get("needs") and (p.x - x) ** 2 + (p.y - y) ** 2 < (TILE * 1.2) ** 2:
                p.damage(3 * self.rules.get("hazard_mult", 1.0), "Orman yangını")
            if not rain and st["n"] < MAX_PER_FIRE and self.rng.random() < 0.18:
                self._fire_spread(o)
            if st["burn"][oid] <= 0:
                del st["burn"][oid]
                self._fire_burnout(o)
        if rain and st["burn"] and not st.get("rain_msg"):
            st["rain_msg"] = True
            self.msg("Yağmur yangını söndürüyor.", 2.5)
        if not st["burn"]:
            st["n"] = 0
            st.pop("rain_msg", None)
        # --- yeni yangın
        if not st["burn"] and not rain and self._fire_risk() and self.rng.random() < 0.004:
            self._fire_lightning()
        # --- toparlanma
        day = self.day
        for oid, info in list(st["recover"].items()):
            if day >= info["day"]:
                o = w.objects.get(oid)
                if o is not None and o["kind"] == "dead_tree":
                    w.change_kind(o, info["kind"])
                    w.__dict__.setdefault("dirty_objs", set()).add(oid)
                del st["recover"][oid]

    def _fire_risk(self):
        from .seasons import climate_of
        wid = self.weather_id() if hasattr(self, "weather_id") else None
        if wid in FIRE_WEATHER:
            return True
        return wid == "storm" and climate_of(self.biome) in DRY_CLIMATES + ("temperate",) and self.season == "summer"

    def _fire_lightning(self):
        w = self.world
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for _ in range(14):
            a = self.rng.uniform(0, math.tau)
            r = self.rng.uniform(12, 28)
            tx, ty = int(ptx + math.cos(a) * r), int(pty + math.sin(a) * r)
            o = w.obj_at(tx, ty)
            if o is not None and o["kind"] in TREE_KINDS:
                self.ignite(o, lightning=True)
                return True
        return False

    def ignite(self, o, lightning=False):
        st = self._fire_state()
        if o["id"] in st["burn"] or o["kind"] not in TREE_KINDS:
            return False
        st["burn"][o["id"]] = BURN_TIME
        st["n"] += 1
        if lightning:
            self.msg("Yıldırım bir ağaca düştü: orman yangını! Uzak dur ya da su ile söndür.", 4)
            self.journal_event("Orman yangını başladı") if hasattr(self, "journal_event") else None
            self.sound("thunder") if hasattr(self, "sound") else None
        return True

    def _fire_spread(self, o):
        if not self.rules.get("fire_spread", True):     # v1.0.0.3.4 dünya kuralı
            return
        w = self.world
        cand = []
        for y in range(o["ty"] - SPREAD_R, o["ty"] + SPREAD_R + 1):
            for x in range(o["tx"] - SPREAD_R, o["tx"] + SPREAD_R + 1):
                n = w.obj_at(x, y)
                if n is not None and n is not o and n["kind"] in TREE_KINDS:
                    cand.append(n)
        if cand:
            self.ignite(self.rng.choice(cand))

    def _fire_burnout(self, o):
        w = self.world
        st = self._fire_state()
        kind = o["kind"]
        w.change_kind(o, "dead_tree")
        if o["id"].startswith("g:"):
            w.modified.add(o["id"])
        w.__dict__.setdefault("dirty_objs", set()).add(o["id"])
        st["recover"][o["id"]] = {"kind": kind, "day": self.day + 3 + int(self.rng.random() * 3)}
        for dx, dy in ((1, 0), (0, 1), (-1, 0), (0, -1)):
            if w.obj_at(o["tx"] + dx, o["ty"] + dy) is None and not w.tile_blocked(o["tx"] + dx, o["ty"] + dy):
                w.place("ash_pile", o["tx"] + dx, o["ty"] + dy)
                break

    def extinguish_at(self, tx, ty, r=1):
        """Dolu su kasesiyle: çevredeki yanan ağaçları söndürür."""
        st = self._fire_state()
        out = 0
        for oid in list(st["burn"]):
            o = self.world.objects.get(oid)
            if o is not None and abs(o["tx"] - tx) <= r and abs(o["ty"] - ty) <= r:
                del st["burn"][oid]
                out += 1
        if out:
            self.msg("Yangını söndürdün (%d ağaç)." % out, 2)
        return out

    def burning_ids(self):
        return set(self._fire_state()["burn"])

    def fires_dump(self):
        st = self._fire_state()
        return {"burn": dict(st["burn"]), "recover": dict(st["recover"])}

    def fires_load(self, d):
        if isinstance(d, dict):
            st = self._fire_state()
            st["burn"] = {k: float(v) for k, v in d.get("burn", {}).items()}
            st["recover"] = {k: v for k, v in d.get("recover", {}).items() if isinstance(v, dict)}


# ---------------------------------------------------------------------- v1.0.0.3.4 TNT
TNT_FUSE = 3.0
TNT_R = 2                     # karo yarıçapı


class TntMixin:
    def ignite_tnt(self, obj):
        if obj["state"] == "lit":
            return False
        obj["state"] = "lit"
        obj["data"]["fuse"] = TNT_FUSE
        self.world.mark_changed(obj)
        self.world.__dict__.setdefault("tnt_lit", set()).add(obj["id"])
        self.msg("Fitil yandı! Uzaklaş.", 2.5)
        if hasattr(self, "sound"):
            self.sound("fire")
        return True

    def update_tnt(self, dt):
        w = self.world
        ids = w.__dict__.get("tnt_lit")
        if not ids:
            return
        for oid in list(ids):
            o = w.objects.get(oid)
            if o is None or o["kind"] != "tnt":
                ids.discard(oid)
                continue
            o["data"]["fuse"] = o["data"].get("fuse", TNT_FUSE) - dt
            if o["data"]["fuse"] <= 0:
                ids.discard(oid)
                self.explode_tnt(o)

    def explode_tnt(self, o):
        w = self.world
        cx, cy = (o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE
        w.remove_object(o)
        self.burst(cx, cy, (1.0, 0.55, 0.15), 14)
        self.burst(cx, cy, (0.35, 0.33, 0.3), 10)
        if hasattr(self, "sound"):
            self.sound("crumble")
        rad = TNT_R * TILE + 10
        for a in list(self.animals.animals):
            if a.alive and math.hypot(a.x - cx, a.y - cy) < rad:
                self.animals.hit(a, 35)
        p = self.player
        if math.hypot(p.x - cx, p.y - cy) < rad:
            p.damage(30, "TNT patlaması")
        if hasattr(self, "pollute"):
            self.pollute("tnt", o["tx"], o["ty"])
        if not self.rules.get("tnt", True):          # dünya kuralı kapalı: çevre kırılmaz
            return
        from .world import STRUCTURES
        from .v1043.mech43 import blastproof          # 1.0.0.4.3: Kasa, Patlamaz Kapı ve obsidyen yapılar kırılmaz
        for ty in range(o["ty"] - TNT_R, o["ty"] + TNT_R + 1):
            for tx in range(o["tx"] - TNT_R, o["tx"] + TNT_R + 1):
                if (tx - o["tx"]) ** 2 + (ty - o["ty"]) ** 2 > TNT_R * TNT_R + 1:
                    continue
                for getter in (w.obj_at, w.roof_at, w.floor_at):
                    n = getter(tx, ty)
                    if n is None or n["kind"].startswith("v_") or blastproof(n):
                        continue
                    if n["kind"] == "tnt":
                        self.ignite_tnt(n)
                        n["data"]["fuse"] = 0.4      # zincirleme patlama
                        continue
                    if n["kind"] in STRUCTURES or n["kind"] in ("rock", "boulder", "stump", "tree") or \
                            n["kind"].startswith("ore_") or self.rng.random() < 0.8:
                        w.remove_object(n)
