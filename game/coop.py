"""v1.0.0 İki oyunculu yardımlaşma: eşya verme, arkadaşını iyileştirme / ayağa kaldırma, ortak harita işaretleri.

Bütün işlemler Host'ta (dünya sahibinde) çalışır; misafir bunları doğrulanan bir RPC ile ister. İşlemi yapan
oyuncu her zaman o anki aktördür (acting), hedef diğer oyuncudur. Mesafe sınırı (4 karo) ve aynı katman şartı
sunucu tarafında denetlenir; eşya önce verenden düşülür, sığmayan kısım ona geri döner (çoğaltma olmaz)."""
from .config import TILE
from .items import ITEMS

COOP_RANGE = 4 * TILE
HEAL_ITEMS = (("health_potion", 45), ("medicine", 35), ("bandage", 25), ("herbal_remedy", 20), ("healing_herb", 12))
MARK_MAX = 40


class CoopMixin:
    def coop_partner(self):
        """Aynı katmandaki en yakın öteki oyuncu (aktör) ya da None."""
        me = self.player
        best, bd = None, None
        for a in self.all_actors():
            if a is self._cur_actor or not self._same_layer(a):
                continue
            p = self.actor_player(a)
            d = (p.x - me.x) ** 2 + (p.y - me.y) ** 2
            if bd is None or d < bd:
                best, bd = a, d
        return best

    def _partner_near(self, partner):
        me = self.player
        p = self.actor_player(partner)
        if p is None:
            return None
        # katman: misafirler bu sürümde dünya sahibiyle aynı katmanda bulunur (depth ortak alan)
        if (p.x - me.x) ** 2 + (p.y - me.y) ** 2 > COOP_RANGE * COOP_RANGE:
            return None
        return p

    def coop_action(self, action, slot=-1):
        partner = self.coop_partner()
        if partner is None:
            self.msg("Yakında başka oyuncu yok.", 2)
            return False
        if action == "give":
            return self._coop_give(partner, slot)
        if action == "heal":
            return self._coop_heal(partner)
        return False

    def _coop_give(self, partner, slot):
        inv = self.inventory
        s = inv.slots[slot] if 0 <= slot < len(inv.slots) else None
        if not s:
            self.msg("Vermek için hızlı erişimde bir eşya seç.", 2)
            return False
        if self._partner_near(partner) is None:
            self.msg("Eşya vermek için arkadaşına yaklaş (4 karo).", 2)
            return False
        iid, n = s[0], s[1]
        dur = s[2] if len(s) > 2 else None
        meta = dict(s[3]) if len(s) > 3 and isinstance(s[3], dict) else None      # 1.0.0.4.3: büyüsü, boyası, kalitesi de gider
        inv.remove_from_slot(slot, n)                    # önce verenden düşülür
        left = self.run_as(partner, lambda: self.inventory.add(iid, n, dur, meta))    # alıcının çantası (geç bağlama)
        if left:
            inv.add(iid, left, dur, meta)                      # sığmayan geri döner
        given = n - (left or 0)
        if given <= 0:
            self.msg("Arkadaşının çantası dolu.", 2)
            return False
        me = self._cur_actor.name if self._cur_actor is not self.host_actor else "Host"
        self.msg("%d %s verdin." % (given, ITEMS[iid]["name"]), 2)
        self.run_as(partner, self.msg, "%s sana %d %s verdi." % (me, given, ITEMS[iid]["name"]), 3)
        return True

    def _coop_heal(self, partner):
        p = self.actor_player(partner)
        dead = bool(self.actor_state(partner, "dead"))
        if p is None or self._partner_near(partner) is None:
            self.msg("İyileştirmek için arkadaşına yaklaş (4 karo).", 2)
            return False
        if dead and partner is self.host_actor:
            self.msg("Dünya sahibi kendi yeniden doğma noktasında kalkar.", 2)
            return False
        if not dead and p.health >= p.max_health - 0.5:
            self.msg("Arkadaşının canı zaten dolu.", 2)
            return False
        for iid, amount in HEAL_ITEMS:
            if self.inventory.count(iid) > 0:
                self.inventory.remove(iid, 1)
                break
        else:
            self.msg("İyileştirmek için sargı, ilaç ya da şifa iksiri gerekli.", 2.5)
            return False
        if dead:                                          # yere düşen arkadaşı olduğu yerde ayağa kaldır
            partner.state["dead"] = False
            partner.state["death_cause"] = ""
            p.health = 35.0
            p.invuln = 3.0
            self.run_as(partner, self.msg, "Arkadaşın seni ayağa kaldırdı!", 3)
            self.msg("Arkadaşını ayağa kaldırdın.", 2)
        else:
            p.health = min(p.max_health, p.health + amount)
            self.run_as(partner, self.msg, "Arkadaşın seni iyileştirdi (+%d)." % amount, 2.5)
            self.msg("Arkadaşını iyileştirdin (+%d)." % amount, 2)
        self.sound("heal") if hasattr(self, "sound") else None
        return True

    # ------------------------------------------------------------ ortak harita işaretleri
    def share_marker(self, tx, ty, layer, label, by, color_index=0):
        label = str(label)[:24] or "İşaret"
        if not (-10 ** 7 < tx < 10 ** 7 and -10 ** 7 < ty < 10 ** 7 and 0 <= layer <= 5):
            return False
        shared = [m for m in self.map_markers if m.get("shared")]
        if len(shared) >= MARK_MAX:
            self.map_markers.remove(shared[0])          # en eskisi düşer
        for m in self.map_markers:
            if m["layer"] == layer and m["kind"] == "custom" and abs(m["tx"] - tx) <= 1 and abs(m["ty"] - ty) <= 1:
                return False
        palette = ((1.0, 1.0, 1.0, 1), (1.0, 0.3, 0.25, 1), (0.3, 0.75, 1.0, 1),
                   (0.35, 0.95, 0.45, 1), (1.0, 0.75, 0.2, 1), (0.85, 0.45, 1.0, 1))
        color = palette[max(0, min(len(palette) - 1, int(color_index)))]
        self.map_markers.append({"layer": int(layer), "kind": "custom", "tx": int(tx), "ty": int(ty),
                                 "label": "%s (%s)" % (label, by), "shared": True, "color": list(color)})
        return True

    def shared_markers_rows(self):
        return [[m["layer"], m["tx"], m["ty"], m["label"], m.get("color", [1, 1, 1, 1])]
                for m in self.map_markers if m.get("shared")][-MARK_MAX:]
