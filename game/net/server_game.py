"""1.0.0.4 sahipsiz dünya (kullanıcı: "Online bir sunucu o sunucuda dünya kalır herkes istediği zaman girer dünya
sahibi yoktur"). Sunucu programı ekran açmadan bu oyunu işletir.

Oyun motoru bir Host oyuncusu bekler; burada o oyuncu görünmez bir "gözcü"dür: çevresinde canlıların ve olayların
işlediği nokta olarak yeryüzündeki bir oyuncunun yanında durur, hiçbir şeyden etkilenmez, eşya toplamaz, canlılar onu
görmez. Dünyada kimse yokken zaman durur; ilk gelen kaldığı yerden sürdürür."""

from ..config import TILE
from ..game_state import Game


class ServerGame(Game):
    is_server = True

    # ------------------------------------------------------------ gözcü oyuncu sayılmaz
    def all_actors(self):
        return [a for a in self.guests.values() if a.connected]

    def nearest_actor(self, x, y):
        a = super().nearest_actor(x, y)
        return a if a is not self.host_actor or not self.guests else next(iter(self.guests.values()))

    @property
    def _watching(self):
        return self._cur_actor is self.host_actor

    def _update_survival(self, dt):
        if not self._watching:
            super()._update_survival(dt)

    def _pickup_drops(self, dt):
        if not self._watching:
            super()._pickup_drops(dt)

    def _process_damage(self):
        if not self._watching:
            super()._process_damage()

    def _die(self):
        if not self._watching:
            super()._die()

    def interact(self):
        if not self._watching:
            return super().interact()
        return None

    def msg(self, text, ttl=2.5):
        if not self._watching:
            return super().msg(text, ttl)
        from .sync40 import is_world_msg
        if is_world_msg(text):
            for a in self.all_actors():
                self.run_as(a, Game.msg, self, text, ttl)
        return None

    # ------------------------------------------------------------ zaman adımı
    def update(self, dt, mx=0.0, my=0.0, run=False):
        if not self.guests:
            return
        p = self.player
        reg = self.layer_runtimes
        top = next((a for a in self.all_actors() if reg.for_actor(a).depth == 0), None)
        if top is not None and self.depth == 0:
            q = self.actor_player(top)
            p.x, p.y = q.x, q.y
        p.health, p.hunger, p.thirst, p.invuln = p.max_health, 100.0, 100.0, 5.0
        self.dead = False
        self.health.conditions.clear()
        super().update(dt, 0.0, 0.0, False)
        self.messages.clear()
        self.sounds.clear()

    # ------------------------------------------------------------ doğma
    def server_spawn(self):
        x, y = self.respawn_point()
        if self.surface.collides(x, y, self.player.radius):
            x, y = self._free_spot(self.surface, int(x // TILE), int(y // TILE))
        return x, y

    def guest_respawn(self, a):
        """Sunucuda herkes kendi yatağında, yoksa dünyanın başlangıcında doğar."""
        with self.acting(a):
            x, y = self.server_spawn()
            if self.depth:
                self._enter_layer(0, x, y)
            p = self.player
            p.x, p.y = x, y
            p.health, p.invuln, p.last_damage = 70.0, 5.0, ""
            p.hunger, p.thirst = max(p.hunger, 60.0), max(p.thirst, 60.0)
            self.health.conditions.clear()
            self.health.body_temp, self.health.stamina = 37.0, 100.0
            self.dead = False
            self.msg("Yeniden doğdun.", 3)
