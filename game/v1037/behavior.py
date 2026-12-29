"""v1.0.0.3.7 hata düzeltmeleri (oyun davranışı): balık tutma, uykuda gün döngüsü, Yaratıcı modda hayatta kalma.

5. Olta atılır atılmaz "Erken çektin" deniyordu: oltayı atan dokunuş hâlâ basılıyken bir sonraki karede çekme
   sayılıyordu. Artık olta, eylem düğmesi bırakılınca "kurulur"; kurulmadan gelen dokunuşlar yok sayılır.
   Vurma penceresi biraz uzadı ve beklerken kıpırdamalar (sahte vuruş) görülür.
6. Uyurken gün döngüsü: yatakta uyuyunca zaman ileri sarılır; gökyüzü gece → sabah değişimini gösterir, ekinler,
   üretim, kamp ateşleri, yenilenme ve mevsim/olaylar aynı hızda ilerler. Hareket edince erken uyanılır.
   Çok oyunculuda (misafir varken) eski anlık atlama kullanılır.
8. Yaratıcı mod: "Hayatta kalma göstergeleri" ayarı açıkken can, açlık, susuzluk, enerji, mana etkileri ve
   ölüm çalışır (Özelleştir ve Dünyayı Düzenle'den açılıp kapatılır)."""

import math

from .. import config as C

BITE_WINDOW_V1037 = 1.9          # sn (eski 1.4)
SLEEP_REAL_SECONDS = 9.0         # bir gecelik uyku ekranda ~9 sn sürer
SLEEP_STEP = 2.0                 # oyun saniyesi: alt sistemler bu dilimlerle ilerletilir


class BehaviorMixin:
    # ------------------------------------------------------------------ 5. balık tutma
    def _fish_v1037_tick(self, dt):
        f = self.fishing
        if not f:
            return
        if not f.get("armed") and not self.interact_held:
            f["armed"] = True                       # oltayı atan dokunuş bırakıldı: artık çekmeye hazır
        if f.get("state") == "wait":
            nib = f.setdefault("nib", self.rng.uniform(1.2, 2.5))
            f["nib"] = nib - dt
            if f["nib"] <= 0 and f["t"] > 1.0:
                f["nib"] = self.rng.uniform(1.5, 3.0)
                self.msg("Şamandıra kıpırdadı... henüz değil.", 1.0)
                self.sound("splash") if self.rng.random() < 0.3 else None
        elif f.get("state") == "bite" and not f.get("_w"):
            f["_w"] = True
            f["t"] = max(f["t"], BITE_WINDOW_V1037)

    def reel(self):
        f = self.fishing
        if f and not f.get("armed"):
            return True                             # aynı dokunuş: yok say
        return self._reel_v1034()

    # ------------------------------------------------------------------ 6. uykuda gün döngüsü
    def sleep(self, bed):
        if self.guests or getattr(self, "is_client", False) or getattr(self, "time_frozen", False):
            return self._sleep_v1034(bed)
        p = self.player
        for a in self.animals.animals:
            if a.kind == "wolf" and math.hypot(a.x - p.x, a.y - p.y) < 350:
                self.msg("Yakında tehlike varken uyuyamazsın!", 2.5)
                return False
        self.update_status()
        target = 0.27
        cold = not self.shelter["sheltered"] and bed.get("kind") not in ("tent",) and \
            (self.time > 0.6 or self.time < 0.13)
        if cold:
            target = 0.13
        total = ((target - self.time) % 1.0) * C.DAY_LENGTH
        if total < 30:
            return self._sleep_v1034(bed)
        self.sleeping = {"target": target, "cold": cold, "left": total, "total": total, "bed": bed.get("id"),
                         "hour": -1, "rest": 0.0}
        p.x, p.y = (bed["tx"] + 0.5) * C.TILE, (bed["ty"] + 0.5) * C.TILE
        self.msg("Uyuyorsun... (hareket edersen uyanırsın)", 3)
        self.sound("open")
        return True

    def _sleep_tick(self, dt, mx, my):
        s = self.sleeping
        if mx or my:
            self._wake(early=True)
            return
        speed = s["total"] / SLEEP_REAL_SECONDS
        adv = min(s["left"], dt * speed)
        s["left"] -= adv
        s["rest"] += adv
        p = self.player
        done = 0.0
        while done < adv:
            step = min(SLEEP_STEP, adv - done)
            done += step
            self.play_time += step
            self.time += step / C.DAY_LENGTH
            if self.time >= 1.0:
                self.time -= 1.0
                self.day += 1
                self.journal_event("Uyurken gün %d başladı" % self.day) if self.day in (2, 5, 10, 30, 100) else None
            self.update_farming(step)
            self.update_crafting(step)
            self.world.update_campfires(step)
            self.health.sleep_progress(step / 3.0)
            p.hunger = max(10.0, p.hunger - C.HUNGER_DECAY * step * 0.4)
            p.thirst = max(10.0, p.thirst - C.THIRST_DECAY * step * 0.4)
        self.world.update_regrowth(self.play_time, self._tile_occupied)
        self.update_seasons()
        hour = int(self.time * 24)
        if hour != s["hour"]:
            s["hour"] = hour
            self.msg("Zzz... saat %02d:00" % hour, 1.2)
        if s["left"] <= 0.01:
            self._wake(early=False)

    def _wake(self, early):
        s = self.sleeping
        self.sleeping = None
        p = self.player
        frac = s["rest"] / max(1.0, s["total"])
        heal = (10 if s["cold"] else 30 * self.comfort_effects()["rest"]) * frac
        p.health = min(p.max_health, p.health + heal)
        if early:
            self.msg("Erken uyandın.", 2.5)
            return
        self.time = s["target"]
        if s["cold"]:
            self.health.body_temp = min(self.health.body_temp, 35.4)
            self.health.cold_exposure += 45
            self.msg("Soğuktan uyandın! Çatılı, kapalı bir barınakta daha iyi uyursun.", 4)
        else:
            self.msg("Uyudun. %s sabahı." % self.date_text(), 3)
        self.sound("open")

    # ------------------------------------------------------------------ 8. Yaratıcı: hayatta kalma
    def creative_survival(self):
        return bool(self.rules.get("creative") and self.rules.get("creative_survival"))
