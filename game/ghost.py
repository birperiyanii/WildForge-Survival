"""v1.1.1 Hayalet ve seyirci (kullanıcı kararları 2026-12-17).

- Acımasız modda ölünce oyuncu isterse HAYALET olur: dünyada sıfır etkileşimle dolaşır, engellerin içinden geçer,
  canlılar onu görmez. Dünya kayıtlı değildir (Acımasız'da ölünce silinir); hayaletten çıkınca ana menüye dönülür.
- Hileler > Seyirci modu açık dünyada, Duraklat menüsünden seyirciye geçilir: aynı davranış (engellerden geçer,
  dokunamaz, kimse görmez, açlık/susuzluk durur). Çıkınca oyuncu seyirciye geçtiği yere döner (seyirciyle
  duvarların ardına geçip orada kalma hilesi olmasın).
Çok oyunculuda her oyuncunun kendi Player nesnesi olduğu için hayalet/seyirci oyuncu başınadır."""
import math

from . import config as C

GHOST_SPEED = 150.0
GHOST_RUN = 330.0
BLOCK_MSG = "Hayalet / seyirciyken hiçbir şeye dokunamazsın."


class GhostMixin:
    def is_ghost(self):
        return bool(getattr(self.player, "ghost", False))

    def ghost_blocked(self):
        """Etkileşim işlevlerinin başında çağrılır: hayalet/seyirciyse uyarır ve True döner."""
        if getattr(self.player, "ghost", False):
            if getattr(self, "_ghost_warn_t", -9) < self.play_time - 2.0:
                self._ghost_warn_t = self.play_time
                self.msg(BLOCK_MSG, 1.8)
            return True
        return False

    def enter_ghost(self):
        """Acımasız ölümden sonra: hayalet olarak izle."""
        if not self.dead:
            return False
        p = self.player
        p.ghost = True
        p.health = 0.0
        self.ghost_mode = "ghost"
        self.interact_held = False
        self.msg("Hayaletsin: dünyayı izleyebilirsin. Hiçbir şeye dokunamaz, kimseye görünmezsin.", 5)
        return True

    def toggle_spectator(self):
        """Hileler > Seyirci modu. Döndürür: yeni durum (True = seyirci)."""
        p = self.player
        if getattr(self, "ghost_mode", None) == "ghost":
            return True
        if not getattr(p, "ghost", False):
            if not self.rules.get("spectator") or self.dead:
                self.msg("Seyirci modu bu dünyada kapalı (Dünya ayarları > Hileler).", 3)
                return False
            self._spec_return = (p.x, p.y, getattr(self, "depth", 0))
            p.ghost = True
            self.ghost_mode = "spectator"
            self.ride = None
            self.interact_held = False
            self.blocking = False
            self.msg("Seyirci modu: engellerin içinden geçersin, hiçbir şeye dokunmazsın.", 4)
            return True
        p.ghost = False
        self.ghost_mode = None
        ret = getattr(self, "_spec_return", None)
        if ret and ret[2] == getattr(self, "depth", 0):
            p.x, p.y = ret[0], ret[1]
        p.invuln = max(p.invuln, 2.0)
        self.msg("Seyirci modundan çıktın.", 2.5)
        return False

    def ghost_update(self, dt, mx=0.0, my=0.0, run=False):
        """Hayalet/seyirci karesi: zaman ve dünya akar, oyuncu çarpışmasız uçar; hayatta kalma, etkileşim,
        savaş ve toplama işlemez."""
        dt = min(dt, 0.1)
        self.play_time += dt
        if not getattr(self, "time_frozen", False):
            self.time += dt / C.DAY_LENGTH * self.rules.get("time_speed", 1.0)
        if self.time >= 1.0:
            self.time -= 1.0
            self.day += 1
        p = self.player
        m = math.hypot(mx, my)
        p.moving = m > 0.05
        if p.moving:
            sp = (GHOST_RUN if run else GHOST_SPEED) * min(1.0, m)
            p.x += mx / max(m, 1.0) * sp * dt
            p.y += my / max(m, 1.0) * sp * dt
            p.facing = (mx / m, my / m)
            if abs(mx) > abs(my):
                p.dir = "right" if mx > 0 else "left"
            else:
                p.dir = "up" if my > 0 else "down"
            p.anim += dt * 6
        p.action_cd = 0.0
        if self.ghost_mode == "spectator":
            p.invuln = max(p.invuln, 1.0)
        self._chunk_t = getattr(self, "_chunk_t", 0.0) - dt
        budget = 0
        if self._chunk_t <= 0:
            self._chunk_t = 0.1
            budget = 1
        self.world.ensure_chunks(p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=budget)
        self.animals.update(dt)
        try:
            self.update_villages(dt)
        except Exception:
            pass
        self.world.update_campfires(dt)
        self.world.update_drops(dt)
        if self.ghost_mode == "spectator":
            self.update_crafting(dt)
        self._regrow_t = getattr(self, "_regrow_t", 1.0) - dt
        if self._regrow_t <= 0:
            self._regrow_t = 1.0
            self.world.update_regrowth(self.play_time, self._tile_occupied)
            self.update_seasons()
            self.update_wildfire(1.0)
