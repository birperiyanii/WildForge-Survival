"""v0.0.5 — Birbirine bağlı sağlık sistemi: enerji, beslenme, vücut sıcaklığı,
ıslaklık, hastalıklar ve yaralanmalar. Hiçbir durum rastgele ortaya çıkmaz; her
birinin açık bir tetikleyicisi ve tedavisi vardır (bkz. GAME_DESIGN.md)."""

import zlib

from .biomes import BIOMES, MARSH, WATER


# Durum tanımları. dur=None -> tedavi edilene kadar sürer.
from . import config as C
from . import v1038_causes as _CL  # noqa: E402  v1.0.0.3.8 Hileler: ölüm sebepleri ve durumlar

CONDITIONS = {
    "cut":            {"name": "Kesik", "kind": "injury", "dur": 150, "drain": 0.12, "regen": 0.5,
                       "desc": "Kanıyor. Bandajla sar; 2 dakika sarılmazsa enfekte olur.", "cure": ["bandage"]},
    "bruise":         {"name": "Ezilme", "kind": "injury", "dur": 120, "speed": 0.8,
                       "desc": "Yorgunken aldığın darbe. Bandaj iyileşmeyi hızlandırır.", "cure": ["bandage"]},
    "trauma":         {"name": "Hafif Travma", "kind": "injury", "dur": 90, "cd": 1.4,
                       "desc": "Kısa sürede çok hasar aldın. Dinlenmek (oturmak/uyumak) hızlandırır.", "cure": []},
    "infected_wound": {"name": "Enfekte Yara", "kind": "injury", "dur": None, "drain": 0.05, "regen": 0.0,
                       "desc": "Sarılmamış kesik enfekte oldu. Temel ilaç gerekir.", "cure": ["medicine"]},
    "cold":           {"name": "Soğuk Algınlığı", "kind": "disease", "dur": 240, "regen": 0.0, "stamina": 0.5,
                       "desc": "Uzun süre üşüdün. Sıcak kalınca geçer; bitkisel iyileştirici hızlandırır.",
                       "cure": ["herbal_remedy"]},
    "infection":      {"name": "Enfeksiyon", "kind": "disease", "dur": None, "drain": 0.12, "regen": 0.0,
                       "stamina": 0.5, "desc": "Enfekte yaradan yayıldı. Temel ilaç gerekir.", "cure": ["medicine"]},
    "stomach":        {"name": "Mide Rahatsızlığı", "kind": "disease", "dur": 180, "drain": 0.04,
                       "hunger": 1.6, "thirst": 1.6,
                       "desc": "Kaynatılmamış su ve çiğ et. Bitkisel iyileştirici ile geçer.", "cure": ["herbal_remedy"]},
    "poison":         {"name": "Zehirlenme", "kind": "disease", "dur": 45, "drain": 0.45, "stamina": 0.3,
                       "desc": "Zehirli bir şey yedin ya da zehirli bir canlı ısırdı. Panzehir hemen durdurur.", "cure": ["antidote"]},
}

# Otomatik (türetilmiş) durumlar: kaydedilmez, değerlerden hesaplanır
DERIVED = {
    "malnutrition": "Yetersiz Beslenme",
    "cold_body": "Üşüyor",
    "hypothermia": "Hipotermi",
    "hot": "Aşırı Sıcak",
    "wet": "Islak",
    "tired": "Yorgun",
}

CONTAMINATION_LIMIT = 60.0
BITE_CUTS = {"Kurt saldırısı", "Ayı saldırısı", "Yaban domuzu hücumu", "Jaguar saldırısı", "Timsah saldırısı"}


def weather_rain(seed, day, t):
    """Deterministik yağmur: her gün seed'e bağlı en fazla bir yağış dönemi. 0..1 şiddet."""
    h = zlib.crc32(("%d:rain:%d" % (seed, day)).encode()) & 0xFFFFFFFF
    if (h % 1000) / 1000.0 > 0.45:
        return 0.0
    start = 0.30 + ((h >> 10) % 500) / 1000.0           # 07:12 – 19:12
    length = 0.06 + ((h >> 20) % 70) / 1000.0           # ~1.4 – 3 saat
    if start <= t <= start + length:
        edge = min(t - start, start + length - t) / 0.015
        return max(0.2, min(1.0, edge))
    return 0.0


class Health:
    def __init__(self, game):
        self.game = game
        self.stamina = 100.0
        self.nutrition = 70.0
        self.body_temp = 37.0
        self.ambient = 20.0
        self.wet = 0.0
        self.contamination = 0.0
        self.conditions = {}       # id -> {"t": kalan/geçen, "age": sn, "treated": bool}
        self.cold_exposure = 0.0
        self.recent_damage = []    # (zaman, miktar)
        self.rain = 0.0
        self.effects = self._effects()

    # ------------------------------------------------------------ durum yönetimi
    def add(self, cid, announce=True):
        g = self.game
        if _CL.factor(g, cid) <= 0 or ((getattr(g, "rules", None) or {}).get("creative") and
                                        not g.rules.get("creative_survival")):
            return                                # v1.0.0.3.8 Hileler: bu durum kapalı; Yaratıcı: hiçbir durum yok
        if cid == "poison" and hasattr(g, "resist") and cid not in self.conditions:
            if g.rng.random() < g.resist("res_poison"):
                return                    # zehir direnci: zehirlenmeyi önleyebilir
        dmode = "on"
        if CONDITIONS[cid]["kind"] == "disease" and cid != "poison":     # v1.0.0.3.6: Özelleştir > Hastalıklar
            dmode = (getattr(g, "rules", None) or {}).get("diseases", "mild")
            if dmode == "off":
                return
        if cid in self.conditions:
            spec = CONDITIONS[cid]
            if spec["dur"]:
                self.conditions[cid]["t"] = spec["dur"] * (0.5 if dmode == "mild" else 1.0)   # süre yenilenir
            return
        dur = CONDITIONS[cid]["dur"] or 0
        self.conditions[cid] = {"t": dur * (0.5 if dmode == "mild" else 1.0), "age": 0.0, "treated": False}
        self.effects = self._effects()
        if announce:
            self.game.msg("Yeni durum: %s — %s" % (CONDITIONS[cid]["name"], CONDITIONS[cid]["desc"]), 4.5)

    def has(self, cid):
        return cid in self.conditions

    def remove(self, cid):
        self.conditions.pop(cid, None)
        self.effects = self._effects()

    def derived(self):
        out = []
        if self.nutrition < 20:
            out.append("malnutrition")
        g = getattr(self, "game", None)
        if self.body_temp < 34.6 and _CL.factor(g, "hypothermia") > 0:      # 1.0.0.4: kapalıysa hiç etkisi yok
            out.append("hypothermia")
        elif self.body_temp < 35.6 and _CL.factor(g, "cold_body") > 0:
            out.append("cold_body")
        if self.body_temp > 38.3:
            out.append("hot")
        if self.wet > 30:
            out.append("wet")
        if self.stamina < 15:
            out.append("tired")
        return out

    def _effects(self):
        e = {"drain": 0.0, "regen": 1.0, "hunger": 1.0, "thirst": 1.0, "stamina": 1.0,
             "speed": 1.0, "cd": 1.0, "max_health": 100.0}
        g0 = getattr(self, "game", None)
        for cid, st in getattr(self, "conditions", {}).items():
            spec = CONDITIONS[cid]
            f_ = _CL.factor(g0, cid)                # v1.0.0.3.8 Hileler: 5 kademe
            if f_ <= 0:
                continue
            if cid in _CL.NONLETHAL:
                for key in ("regen", "hunger", "thirst", "stamina", "speed", "cd"):
                    if key in spec:
                        e[key] *= _CL.dev(spec[key], f_)
                continue
            drain = spec.get("drain", 0.0) * f_
            if cid == "cut" and st["treated"]:
                drain = 0.0
            if spec["kind"] == "disease" and cid != "poison" and \
                    (getattr(self.game, "rules", None) or {}).get("diseases", "mild") == "mild":
                drain *= 0.5                      # v1.0.0.3.6 hafif hastalık: can kaybı yarı
            e["drain"] += drain
            e["regen"] *= spec.get("regen", 1.0)
            e["hunger"] *= spec.get("hunger", 1.0)
            e["thirst"] *= spec.get("thirst", 1.0)
            e["stamina"] *= spec.get("stamina", 1.0)
            e["speed"] *= spec.get("speed", 1.0)
            e["cd"] *= spec.get("cd", 1.0)
        d = self.derived() if hasattr(self, "nutrition") else []
        g = getattr(self, "game", None)
        base_fn = getattr(g, "base_max_health", None)
        try:
            e["max_health"] = float(base_fn()) if base_fn else 100.0   # v1.0.0.3.6: yetenek + Yaşam Kalbi
        except Exception:                                  # oyuncu henüz kurulmamışken
            e["max_health"] = 100.0
        stat = getattr(g, "stat", None)
        if stat is not None and getattr(g, "equipment", None) is not None:
            e["hunger"] *= 1.0 - min(0.8, stat("hunger_save"))      # Tokluk Kemeri
            e["thirst"] *= 1.0 - min(0.8, stat("thirst_save"))      # Çiy Kolyesi
        F = _CL.factor
        if "malnutrition" in d and F(g, "malnutrition") > 0:
            e["max_health"] *= _CL.dev(0.8, F(g, "malnutrition"))
            e["regen"] *= _CL.dev(0.5, F(g, "malnutrition"))
        if "cold_body" in d:
            e["stamina"] *= 0.6
            e["drain"] += 0.1 * F(g, "cold_body")
        if "hypothermia" in d:
            e["stamina"] *= 0.3
            e["drain"] += 0.6 * F(g, "hypothermia")
            e["speed"] *= 0.85
        if "hot" in d:
            e["thirst"] *= _CL.dev(1.5, F(g, "hot"))
        if "tired" in d:
            e["speed"] *= 0.85
            e["cd"] *= 1.5
        return e

    # ------------------------------------------------------------ olaylar
    def on_damage(self, amount, cause):
        g = self.game
        now = g.play_time
        self.recent_damage = [(t, a) for t, a in self.recent_damage if now - t < 5.0]
        self.recent_damage.append((now, amount))
        if cause in BITE_CUTS:
            self.add("cut")
            if self.stamina < 30:
                self.add("bruise")
        if sum(a for _, a in self.recent_damage) >= 15 and not self.has("trauma"):
            self.add("trauma")

    def on_eat(self, info):
        self.nutrition = min(100.0, self.nutrition + info.get("nutr", 0))
        if info.get("contam"):
            self.add_contamination(info["contam"])
        if info.get("poison"):
            self.add("poison")

    def disease_mode(self):
        """v1.0.0.3.6 Özelleştir > Hastalıklar: off / mild (hafif, varsayılan) / on."""
        return (getattr(self.game, "rules", None) or {}).get("diseases", "mild")

    def add_contamination(self, amount):
        if _CL.factor(self.game, "stomach") <= 0:           # 1.0.0.4 Normal modu: mide rahatsızlığı yok
            self.contamination = 0.0
            return
        self.contamination += amount
        lim = CONTAMINATION_LIMIT * (1.6 if self.disease_mode() == "mild" else 1.0)
        if self.contamination >= lim and not self.has("stomach"):
            self.contamination = 0.0
            self.add("stomach")
        elif amount >= 1.0:                  # v1.0.0.3.6: gaz/sıvıdaki sürekli küçük artışlar her karede yazılmaz
            self.game.msg("Mide riski arttı (%d/%d). Suyu kaynatmayı dene." %
                          (self.contamination, lim), 2.5)

    def spend_run(self, amount):
        """Koşma: enerjiyi RUN_COST kadar harcar; açlık ve susuzluk 1.0.0.4.3'teki hızında kalır."""
        self._run44 = True
        try:
            self.spend(amount)
        finally:
            self._run44 = False

    def spend(self, amount):
        from . import config as _C0
        run = getattr(self, "_run44", False)
        self.stamina = max(0.0, self.stamina - (amount if run else amount * _C0.ACT_COST))
        if run:
            amount *= 0.5
        g = self.game                                  # v1.0.0.3.6: çaba acıktırır ve susatır
        p = getattr(g, "player", None)
        rules = getattr(g, "rules", None) or {}
        if p is not None and amount > 0 and rules.get("needs", True):
            from . import config as _C
            p.hunger = max(0.0, p.hunger - amount * _C.EXERT_HUNGER * rules.get("hunger", 1.0))
            p.thirst = max(0.0, p.thirst - amount * _C.EXERT_THIRST * rules.get("thirst", 1.0))

    def treat(self, item_id):
        """Tedavi eşyası kullanır. Uygun durum yoksa False (eşya harcanmaz)."""
        from .items import ITEMS
        info = ITEMS[item_id]
        helped = False
        for cid in list(self.conditions):
            if item_id in CONDITIONS[cid]["cure"]:
                if cid == "cut":
                    self.conditions[cid]["treated"] = True
                    self.conditions[cid]["t"] = min(self.conditions[cid]["t"], 40)
                elif cid == "bruise":
                    self.conditions[cid]["t"] *= 0.5
                elif cid == "cold":
                    self.conditions[cid]["t"] = min(self.conditions[cid]["t"], 20)
                else:
                    self.remove(cid)
                helped = True
        if item_id == "medicine" and self.has("cut"):
            self.conditions["cut"]["treated"] = True
        self.effects = self._effects()
        if helped and info.get("heal"):
            p = self.game.player
            p.health = min(self.effects["max_health"], p.health + info["heal"])
        return helped

    # ------------------------------------------------------------ zaman
    @staticmethod
    def _biome_rain(g):
        """Yağış günlük ve deterministiktir; biyom onu güçlendirir, zayıflatır ya da tamamen keser."""
        r = weather_rain(g.seed, g.day, g.time)
        f = BIOMES[g.biome]["weather"].get("rain", 1.0)
        if f < 0.3:
            return 0.0
        if f >= 1.5:     # tropikal / bataklık: sık sağanaklar (saatlik, deterministik)
            hour = int(g.time * 24)
            h = zlib.crc32(("%d:shower:%d:%d" % (g.seed, g.day, hour)).encode()) & 0xFFFF
            if (h % 100) < 22 * (f - 1.0):
                r = max(r, 0.65)
        if r <= 0:
            return 0.0
        return min(1.0, r * f)

    def update(self, dt, moving, sitting, sheltered, warm, near_water):
        g = self.game
        p = g.player
        if not g.rules["needs"]:
            # Barışçıl / Yaratıcı: sıcaklık, hastalık ve beslenme baskısı yok
            self.rain = self._biome_rain(g)
            if hasattr(g, "rain_override"):       # v0.6.0: yaratıcı hava kontrolü yağmuru da yönetir
                self.rain = g.rain_override(self.rain)
            self.body_temp, self.wet, self.contamination, self.cold_exposure = 37.0, 0.0, 0.0, 0.0
            self.nutrition = 100.0
            if self.conditions:
                self.conditions.clear()
            self.effects = self._effects()
            self.stamina = min(100.0, self.stamina + C.STAM_REST * dt)
            p.max_health = 100.0
            return
        self.rain = self._biome_rain(g)
        if hasattr(g, "rain_override"):           # v0.5.0 mevsim/hava olayı
            self.rain = g.rain_override(self.rain)
        roofed = sheltered or g.world.roof_at(int(p.x // 32), int(p.y // 32)) is not None
        # Islaklık
        b = BIOMES[g.biome]
        wading = g.world.tile_at(int(p.x // 32), int(p.y // 32)) in (MARSH, WATER)
        if (self.rain > 0 and not roofed) or wading:
            self.wet = min(100.0, self.wet + (12.0 if wading else 6.0 * self.rain) * dt)
        else:
            dry = 5.0 if warm else 0.5
            if b.get("humidity", 0.5) > 0.9:
                dry *= 0.5                     # nemli havada geç kurur
            self.wet = max(0.0, self.wet - dry * dt)
        # Ortam sıcaklığı (°C)
        night = min(1.0, g.darkness() / 0.82)
        amb = b["temp"] + 4.0 - (15.0 - b["night_temp"]) * night
        if hasattr(g, "season_temp"):             # v0.5.0 mevsim ve hava olayı (yeraltında 0)
            amb += g.season_temp()
        if hasattr(g, "altitude_temp"):           # v1.0.0.3.6: yükseldikçe hava soğur
            amb += g.altitude_temp()
            if sheltered:
                amb += g.comfort_effects()["warmth"]
        amb -= 5.0 * self.rain if not roofed else 0.0
        if near_water:
            amb -= 1.0
        if sheltered:
            amb += 6.0
        if warm:
            amb += 16.0
        amb -= self.wet * 0.06
        if hasattr(g, "resist"):          # v0.3.0: zırh, takı ve iksir dirençleri
            if amb < 20.0:
                amb += (20.0 - amb) * g.resist("res_cold")
            elif amb > 24.0:
                amb -= (amb - 24.0) * g.resist("res_heat")
        self.ambient = amb
        tm = getattr(g, "rules", {}).get("temp_mult", 1.0)                    # v0.6.0 sıcaklık etkileri
        target = max(33.0, min(39.5, 37.0 + (amb - 20.0) * 0.085 * tm))
        rate = 0.02 if target < self.body_temp else 0.05
        self.body_temp += (target - self.body_temp) * min(1.0, rate * dt)
        # Soğuk algınlığı: uzun süre üşümek
        if self.body_temp < 35.8:
            self.cold_exposure += dt
            if self.cold_exposure > (180 if self.disease_mode() == "mild" else 90) and not self.has("cold"):
                self.add("cold")
                self.cold_exposure = 0.0
        else:
            self.cold_exposure = max(0.0, self.cold_exposure - dt * 0.5)
        # Beslenme yavaşça azalır
        self.nutrition = max(0.0, self.nutrition - dt * 100.0 / 1800.0)
        self.contamination = max(0.0, self.contamination - dt * 0.08)
        # Durumların ilerleyişi
        rest = 3.0 if sitting else 1.0
        for cid in [c for c in self.conditions if _CL.factor(g, c) <= 0]:
            self.remove(cid)                          # 1.0.0.4.3: ayardan kapatılan hastalık hemen kalkar
        for cid in list(self.conditions):
            st = self.conditions[cid]
            st["age"] += dt
            spec = CONDITIONS[cid]
            if cid == "cut" and not st["treated"] and BIOMES[g.biome]["effects"].get("disease"):
                st["age"] += dt               # bataklıkta açık yara çok daha hızlı enfekte olur
            if cid == "cut" and not st["treated"] and st["age"] > 120:
                self.remove("cut")
                self.add("infected_wound")
                continue
            if cid == "infected_wound" and st["age"] > (120 if self.disease_mode() == "mild" else 60):
                self.add("infection")
            if spec["dur"] is None:
                continue
            speed = rest if cid == "trauma" else 1.0
            if cid == "cold" and self.body_temp < 36.3:
                speed = 0.0          # üşümeye devam ederken geçmez
            st["t"] -= dt * speed
            if st["t"] <= 0:
                self.remove(cid)
                g.msg("%s geçti." % spec["name"], 2)
        # Enerji
        self.effects = self._effects()
        e = self.effects
        # v0.3.2 dengesi: yürürken de dolar, dururken hızlı dolar (koşu ve eylemler harcar)
        regen = (C.STAM_WALK if moving else C.STAM_REST) * (2.0 if sitting else 1.0) * e["stamina"]
        cap = 100.0 - 30.0 * min(1.0, _CL.factor(g, "malnutrition")) if "malnutrition" in self.derived() else 100.0
        if not getattr(g, "running", False):
            self.stamina = min(cap, self.stamina + regen * dt)
        # Sağlık kaybı
        if e["drain"] > 0 and getattr(p, "healing43", False) and not g.heal_block43():
            pass                                      # 1.0.0.4.3: yenilenme sürerken yara ve hastalık can azaltmaz
        elif e["drain"] > 0:
            p.health -= e["drain"] * dt
            worst = None
            for cid in self.conditions:
                if CONDITIONS[cid].get("drain") and not (cid == "cut" and self.conditions[cid]["treated"]):
                    worst = CONDITIONS[cid]["name"]
            if "hypothermia" in self.derived() or "cold_body" in self.derived():
                worst = worst or "Soğuk"
            if not any(g.play_time - t < 2.0 for t, _ in self.recent_damage):
                p.last_damage = worst or p.last_damage   # doğrudan hasar yeniyse sebep o kalır
        p.max_health = e["max_health"]
        p.health = min(p.health, p.max_health)

    def sleep_progress(self, secs):
        """Uyku: durumlar 1.5 kat hızlı ilerler (yaralar iyileşir, travma geçer)."""
        for cid in list(self.conditions):
            spec = CONDITIONS[cid]
            if spec["dur"] is not None and cid != "cold":
                self.conditions[cid]["t"] -= secs * 1.5
                if self.conditions[cid]["t"] <= 0:
                    self.remove(cid)
        self.stamina = 100.0
        self.nutrition = max(0.0, self.nutrition - secs * 100.0 / 3600.0)

    # ------------------------------------------------------------ kayıt
    def to_dict(self):
        return {"stamina": self.stamina, "nutrition": self.nutrition, "body_temp": self.body_temp,
                "wet": self.wet, "contamination": self.contamination, "cold_exposure": self.cold_exposure,
                "conditions": self.conditions}

    def load(self, d):
        self.stamina = float(d.get("stamina", 100))
        self.nutrition = float(d.get("nutrition", 70))
        self.body_temp = float(d.get("body_temp", 37))
        self.wet = float(d.get("wet", 0))
        self.contamination = float(d.get("contamination", 0))
        self.cold_exposure = float(d.get("cold_exposure", 0))
        self.conditions = {k: dict(v) for k, v in d.get("conditions", {}).items() if k in CONDITIONS}
        self.effects = self._effects()
