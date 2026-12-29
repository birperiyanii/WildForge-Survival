"""1.0.0.4 çok oyunculuda uyku (kullanıcı 2026-12-25: "Bu oyun ayarlarından değişsin ama klasik olarak herkes uyumalı").

Tek kişiyken her şey eskisi gibi. Dünyada birden çok oyuncu varken yatan kişi yatakta bekler; yeterince kişi yatınca
sabah olur. Ayar (Oyun Kuralları > Çok oyunculuda uyku): "all" herkes yatınca, "half" en az yarısı yatınca. Ölü oyuncu
sayılmaz. Hareket eden, hasar alan ya da başka yere giden kalkar."""

import math

from .. import config as C

OPTS = (("all", "Herkes uyuyunca"), ("half", "Yarısı uyuyunca"))


def install(Game):
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + ("bedwait",)
    Game.bedwait = None                        # yatakta bekliyor: {"bed", "kind", "x", "y", "hp"}

    _new = Game._v110_new_guest

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            self.bedwait = None
        _new(self, actor, saved)
    Game._v110_new_guest = _v110_new_guest

    def sleep_players(self):
        """Geceyi geçirmek için sayılan oyuncular."""
        return [a for a in self.all_actors() if not self.actor_state(a, "dead")]
    Game.sleep_players = sleep_players

    def sleep_count(self):
        """(yatan, gereken)"""
        ps = self.sleep_players()
        n = len(ps)
        on = sum(1 for a in ps if self.actor_state(a, "bedwait"))
        return on, (n + 1) // 2 if self.rules.get("mp_sleep") == "half" else n
    Game.sleep_count = sleep_count

    def _all_msg(self, text, ttl=4, skip=None):
        for a in self.all_actors():
            if a is not skip:
                self.run_as(a, self.msg, text, ttl)

    def _name(self, a):
        return a.name or "Dünya sahibi"

    _sleep = Game.sleep

    def sleep(self, bed):
        if self.bedwait:                      # yeniden dokundu: kalkar
            self.bedwait = None
            self.msg("Kalktın.", 1.5)
            return False
        if len(self.sleep_players()) < 2:
            return _sleep(self, bed)
        p = self.player
        if self.sleep_danger():
            return False
        self.bedwait = {"bed": bed["id"], "kind": bed.get("kind"), "x": p.x, "y": p.y, "hp": p.health}
        on, need = self.sleep_count()
        if on >= need:
            group_sleep(self)
            return True
        me = self._cur_actor
        self.msg("Yattın (%d/%d). %s sabah olur. Hareket edersen kalkarsın." % (
            on, need, "Yarınız yatınca" if self.rules.get("mp_sleep") == "half" else "Herkes yatınca"), 5)
        _all_msg(self, "%s yattı (%d/%d)." % (_name(self, me), on, need), 4, skip=me)
        self.sound("open")
        return True
    Game.sleep = sleep

    def group_sleep(self):
        """Yeterince kişi yattı: dünya sabaha geçer, yatanlar dinlenir."""
        rows = []
        for a in self.all_actors():
            s = self.actor_state(a, "bedwait")
            if s:
                with self.acting(a):
                    self.update_status()
                    rows.append((a, self.sleep_cold(s["kind"])))
        secs = self.sleep_advance(all(c for _, c in rows))
        self.surface.update_campfires(secs)
        for a, cold in rows:
            with self.acting(a):
                self.bedwait = None
                self.sleep_rest(secs, cold)
        who = [a for a, _ in rows]
        for a in self.all_actors():
            if a not in who:
                self.run_as(a, self.msg, "Uyuyanlar geceyi geçirdi. %s sabahı." % self.date_text(), 4)

    def sleep_tick(self):
        """Yalnız dünyayı işleten cihazda, her adımda."""
        any_ = False
        for a in self.all_actors():
            s = self.actor_state(a, "bedwait")
            if not s:
                continue
            p = self.actor_player(a)
            up = None
            if self.actor_state(a, "dead"):
                up = ""
            elif not self.is_night():
                up = "Sabah oldu."
            elif math.hypot(p.x - s["x"], p.y - s["y"]) > 6:
                up = "Kalktın."
            elif p.health < s["hp"] - 3:
                up = "Uyandın: yakında tehlike var!"
            s["hp"] = max(p.health, s["hp"] - 0.5) if up is None else s["hp"]
            if up is None:
                any_ = True
                continue
            with self.acting(a):
                self.bedwait = None
                if up:
                    self.msg(up, 2)
        if any_:
            on, need = self.sleep_count()
            if on >= need:                     # biri ayrıldı ya da ayar değişti
                group_sleep(self)
    Game.sleep_tick = sleep_tick

    _update = Game.update

    def update(self, dt, *a, **k):
        r = _update(self, dt, *a, **k)
        if self.guests and not self.is_client:
            self.sleep_tick()
        return r
    Game.update = update
