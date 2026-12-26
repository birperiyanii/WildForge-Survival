"""1.0.0.4.1 köy ve ticaret pencereleri herkes için (kullanıcı: bilgisayar ve online sunucuda açılmayan pencereler
"Evet, düzelt").

* Misafir de köylüyle konuşma, ticaret ve köy pencerelerini açar; konuşan köylü yerinde bekler (sync41 taşır).
* Köyler yalnız dünya sahibinin değil, yüzeydeki her oyuncunun çevresinde canlıdır. Dünya sahibi madendeyken ya da
  sahipsiz sunucuda da köylüler görünür, stoklar yenilenir. Saf Python."""


def install(Game):
    _scan = Game._scan_villages

    def _scan_villages(self):
        others = [a for a in self.all_actors() if a is not self._cur_actor and self.actor_depth40(a) == 0]
        if not others:
            return _scan(self)
        before = list(self.active_npcs)
        _scan(self)
        out = list(self.active_npcs)
        for a in others:
            with self.acting(a):
                self.active_npcs = before                 # uzak geçen süre her taramada yeniden sayılmasın
                _scan(self)
                out += [n for n in self.active_npcs if n not in out]
        self.active_npcs = out
        return None
    Game._scan_villages = _scan_villages

    _step = Game._npc_step

    def _npc_step(self, n, lay, st, dt):
        if self.__dict__.get("_talk41", {}).get(n.id, -1.0) > self.play_time and st.get("alert", 0) <= 0 and \
                n.state not in ("ko", "sleep") and not n.inside:
            n.vx = n.vy = 0.0
            n.moving = False
            return None
        return _step(self, n, lay, st, dt)
    Game._npc_step = _npc_step
