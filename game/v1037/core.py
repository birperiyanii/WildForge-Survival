"""v1.0.0.3.7 ortak bağlantılar: durum başlatma, kayıt, güncelleme ve etkileşim kancaları."""

from ..items import ITEMS


class CoreMixin:
    def _init_v1037(self, data=None):
        data = data or {}
        self.eco_seen = list(data.get("eco_seen") or [])
        self._settle_init(data.get("settlements"))
        if hasattr(self, "_trade_init"):
            self._trade_init(data.get("trade"))
        if hasattr(self, "_guild_init"):
            self._guild_init(data.get("guilds"))

    def v1037_dump(self):
        d = {"settlements": self._settle_dump(), "eco_seen": list(getattr(self, "eco_seen", []))}
        if hasattr(self, "_trade_dump"):
            d["trade"] = self._trade_dump()
        if hasattr(self, "_guild_dump"):
            d["guilds"] = self._guild_dump()
        return d

    def update_v1037(self, dt):
        self.update_settlements(dt)
        if hasattr(self, "_eco_v1037_tick"):
            self._eco_t = getattr(self, "_eco_t", 0.0) + dt
            if self._eco_t > 2.0:
                self._eco_t = 0.0
                self._eco_v1037_tick()
        if hasattr(self, "update_trade"):
            self.update_trade(dt)
        if hasattr(self, "update_guilds"):
            self.update_guilds(dt)

    # ------------------------------------------------------------------ etkileşim kancaları
    def _interact_object(self, obj):
        k = obj["kind"]
        if k in ("s_bld", "s_block", "s_center"):
            d = obj.get("data") or {}
            sid = d.get("sid")
            if sid in self.setl["list"]:
                bid = d.get("bid")
                self.ui_request = ("settlement", {"sid": sid, "bid": bid})
                self.interact_held = False
                self.player.action_cd = 0.4
            return
        return self._interact_object_v1034(obj)

    def use_selected(self):
        it = self.selected_item()
        if it and ITEMS.get(it, {}).get("use") == "settle" and not self.fishing:
            self.ui_request = ("found_settlement", None)
            return
        return self._use_selected_v1034()
