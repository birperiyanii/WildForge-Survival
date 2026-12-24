"""v1.1.0 durum etkileri (oyuncu, düşman ve bosslar için ortak).

Her etkinin süresi, gücü, yenilenme/birikme kuralı, temizlenme yolu ve direnç etkileşimi veridir.
Birikme kuralları:
  refresh  — yeniden uygulanınca süre tazelenir, güç en yüksek değer olur (birikmez)
  stack:N  — en fazla N kat; her kat gücü ekler, süre tazelenir
  cc       — kontrol etkisi (donma, sersemleme, köklenme): bittikten sonra kısa bağışıklık (DR) başlar,
             art arda kilitlemeyi önler
Direnç: ilgili direnç hem uygulanma şansını hem süreyi azaltır. Karşıt etkiler birbirini siler
(ıslaklık/donma yanmayı söndürür; yanma donmayı ve köklenmeyi bitirir; kutsanma lanetle çakışmaz)."""

STATUS = {
    "burn": {"name": "Yanma", "kind": "dot", "dtype": "fire", "dur": 4.0, "power": 3.0, "stack": "refresh",
             "res": "res_fire", "cleanse": ("water", "cleanser", "purify"), "icon": "flame", "neg": True,
             "color": "ff7a2a", "desc": "Saniyede ateş hasarı."},
    "freeze": {"name": "Donma", "kind": "cc", "dur": 1.6, "power": 1.0, "stack": "cc", "dr": 4.0, "res": "res_ice",
               "cleanse": ("fire", "cleanser", "purify"), "icon": "thermo", "neg": True, "color": "8fdcff",
               "desc": "Hareket ve saldırı yok. Ezici darbe buzu parçalar."},
    "slow": {"name": "Yavaşlama", "kind": "debuff", "dur": 3.0, "power": 0.4, "stack": "refresh", "res": "res_ice",
             "cleanse": ("cleanser", "purify"), "icon": "clock", "neg": True, "color": "9fb4d8",
             "desc": "Hareket hızı düşer."},
    "poison": {"name": "Zehir Etkisi", "kind": "dot", "dtype": "nature", "dur": 8.0, "power": 1.6, "stack": "stack:3",
               "res": "res_nature", "cleanse": ("antidote", "cleanser", "purify"), "icon": "herb", "neg": True,
               "color": "7ad84a", "desc": "Birikebilen zehir hasarı (en çok 3 kat)."},
    "stun": {"name": "Sersemleme", "kind": "cc", "dur": 1.0, "power": 1.0, "stack": "cc", "dr": 5.0, "res": "res_stun",
             "cleanse": ("cleanser",), "icon": "warn", "neg": True, "color": "ffe066",
             "desc": "Kısa süre hiçbir şey yapılamaz."},
    "shock": {"name": "Elektrik Çarpması", "kind": "debuff", "dtype": "lightning", "dur": 2.5, "power": 1.0,
              "stack": "refresh", "res": "res_lightning", "cleanse": ("cleanser", "purify"), "icon": "bolt",
              "neg": True, "color": "fff36a", "desc": "Küçük hasar, saldırılar gecikir, yıldırıma %20 açık."},
    "root": {"name": "Köklenme", "kind": "cc", "dur": 2.5, "power": 1.0, "stack": "cc", "dr": 4.0, "move_only": True,
             "res": "res_nature", "cleanse": ("fire", "cleanser", "purify"), "icon": "sprout", "neg": True,
             "color": "6fbf4a", "desc": "Yürünemez, saldırı serbest. Ateş kökleri yakar."},
    "blind": {"name": "Körlük", "kind": "debuff", "dur": 3.0, "power": 0.45, "stack": "refresh", "res": "res_light",
              "cleanse": ("cleanser", "purify"), "icon": "eye", "neg": True, "color": "d8d0b0",
              "desc": "Saldırıların bir kısmı ıskalar."},
    "weaken": {"name": "Zayıflama", "kind": "debuff", "dur": 6.0, "power": 0.25, "stack": "refresh", "res": "res_dark",
               "cleanse": ("cleanser", "purify"), "icon": "skull", "neg": True, "color": "a07ad0",
               "desc": "Verilen hasar azalır."},
    "bleed": {"name": "Kanama", "kind": "dot", "dtype": "physical", "dur": 5.0, "power": 2.0, "stack": "stack:3",
              "res": "res_phys", "cleanse": ("bandage", "heal", "cleanser"), "icon": "drop", "neg": True,
              "color": "d03030", "desc": "Birikebilen fiziksel hasar (en çok 3 kat)."},
    "curse": {"name": "Lanetlenme", "kind": "debuff", "dur": 8.0, "power": 0.15, "stack": "refresh", "res": "res_dark",
              "cleanse": ("purify", "bless"), "icon": "skull", "neg": True, "color": "7a3aa0",
              "desc": "Alınan hasar artar, iyileşme yarıya iner."},
    "bless": {"name": "Kutsanma", "kind": "buff", "dur": 10.0, "power": 0.12, "stack": "refresh", "res": None,
              "cleanse": ("curse",), "icon": "sun", "neg": False, "color": "fff2b0",
              "desc": "Alınan hasar azalır, yavaş can yenilenir."},
    "regen": {"name": "İyileşme", "kind": "hot", "dur": 5.0, "power": 4.0, "stack": "refresh", "res": None,
              "cleanse": (), "icon": "heart", "neg": False, "color": "ff8aa0", "desc": "Saniyede can yenilenir."},
    "drain": {"name": "Enerji Emilimi", "kind": "dot", "dtype": "dark", "dur": 4.0, "power": 2.0, "stack": "refresh",
              "res": "res_dark", "cleanse": ("purify", "cleanser"), "icon": "wave", "neg": True, "color": "8050b0",
              "desc": "Can, mana ve enerji emilir."},
    "wet": {"name": "Islaklık", "kind": "debuff", "dur": 6.0, "power": 1.0, "stack": "refresh", "res": "res_water",
            "cleanse": ("fire",), "icon": "drop", "neg": True, "color": "4a90e0",
            "desc": "Yıldırım iletir, buz dondurur, yanmayı söndürür."},
    # 1.0.0.4
    "acid": {"name": "Asit", "kind": "dot", "dtype": "toxin", "dur": 5.0, "power": 1.2, "stack": "stack:3",
             "res": "res_toxin", "cleanse": ("water", "cleanser", "purify"), "icon": "drop", "neg": True,
             "color": "b8e02a", "desc": "Zırhı eritir: savunma işe yaramaz, küçük hasar verir (en çok 3 kat)."},
    "sleep": {"name": "Uyku", "kind": "cc", "dur": 2.5, "power": 1.0, "stack": "cc", "dr": 6.0, "res": "res_stun",
              "cleanse": ("cleanser", "purify"), "icon": "clock", "neg": True, "color": "b9a8f0",
              "desc": "Hareketsiz uyur; hasar alınca uyanır."},
    "soulweak": {"name": "Ruhsal Zayıflama", "kind": "debuff", "dur": 6.0, "power": 0.18, "stack": "refresh",
                 "res": "res_spirit", "cleanse": ("purify", "bless"), "icon": "skull", "neg": True,
                 "color": "8fe3ea", "desc": "Verilen hasar ve bütün element dirençleri düşer."},
}
NEGATIVE = tuple(k for k, v in STATUS.items() if v["neg"])
MAX_ACTIVE = 8                  # bir varlıkta aynı anda en fazla 8 etki (performans + okunabilirlik)
CC_TARGET_RES = {"boss": 0.6}   # bosslarda kontrol etkileri %60 kısa


class StatusSet:
    """Bir varlığın durum etkileri. Saf veri: {"s": {id: [kalan, güç, kat]}, "imm": {id: kalan}}."""
    __slots__ = ("s", "imm")

    def __init__(self, data=None):
        self.s = {}
        self.imm = {}
        if data:
            self.load(data)

    # -------------------------------------------------------------- kayıt / ağ
    def dump(self):
        return {"s": {k: [round(v[0], 2), round(v[1], 3), v[2]] for k, v in self.s.items()},
                "imm": {k: round(v, 2) for k, v in self.imm.items()}}

    def load(self, data):
        self.s = {}
        for k, v in (data.get("s") or {}).items():
            if k in STATUS and isinstance(v, (list, tuple)) and len(v) == 3:
                self.s[k] = [float(v[0]), float(v[1]), int(v[2])]
        self.imm = {k: float(v) for k, v in (data.get("imm") or {}).items() if k in STATUS}

    def compact(self):
        """Ağ için kısa biçim: [[id, kalan, kat], ...]."""
        return [[k, round(v[0], 1), v[2]] for k, v in self.s.items()]

    def __bool__(self):
        return bool(self.s or self.imm)

    # -------------------------------------------------------------- uygulama
    def has(self, sid):
        return sid in self.s

    def apply(self, sid, power=None, dur=None, resist=0.0, cc_mult=1.0):
        """Etki uygular. resist: 0..0.75 (şans ve süre azaltır — şans kontrolü çağırana aittir).
        Dönüş: True uygulandı / yenilendi, False engellendi (bağışıklık, karşıt etki, tavan)."""
        d = STATUS.get(sid)
        if d is None:
            return False
        if sid in self.imm:
            return False
        resist = max(0.0, min(0.75, resist or 0.0))
        dur = float(d["dur"] if dur is None else dur) * (1.0 - resist)
        power = float(d["power"] if power is None else power)
        if d["kind"] == "cc":
            dur *= cc_mult
        if dur <= 0.05:
            return False
        # karşıt etkiler
        if sid in ("wet", "freeze") and "burn" in self.s:
            del self.s["burn"]
            if sid == "wet":
                return True                       # ıslaklık yanmayı söndürür, kendisi kalmaz
        if sid == "burn":
            for o in ("freeze", "wet", "root"):
                if o in self.s:
                    del self.s[o]
                    if o == "wet":
                        return False              # ıslak hedef tutuşmaz
        if sid == "curse" and "bless" in self.s:
            del self.s["bless"]
            return False
        if sid == "bless":
            self.s.pop("curse", None)
        cur = self.s.get(sid)
        rule = d["stack"]
        if cur is None:
            if len(self.s) >= MAX_ACTIVE:
                return False
            self.s[sid] = [dur, power, 1]
            return True
        if rule.startswith("stack:"):
            mx = int(rule.split(":")[1])
            if cur[2] < mx:
                cur[2] += 1
                cur[1] += power
            cur[0] = max(cur[0], dur)
        elif rule == "cc":
            return False                          # süren kontrol uzatılamaz
        else:
            cur[0] = max(cur[0], dur)
            cur[1] = max(cur[1], power)
        return True

    def remove(self, sid):
        return self.s.pop(sid, None) is not None

    def cleanse(self, method):
        """method: 'cleanser', 'purify', 'antidote', 'water', 'fire', 'bandage', 'heal' ... Silinenleri döndürür."""
        gone = [k for k in self.s if method in STATUS[k]["cleanse"]]
        for k in gone:
            del self.s[k]
        return gone

    def cleanse_all_negative(self, immune=0.0):
        gone = [k for k in self.s if STATUS[k]["neg"]]
        for k in gone:
            del self.s[k]
            if immune > 0:
                self.imm[k] = max(self.imm.get(k, 0.0), immune)
        return gone

    def extend(self, sid, t):
        if sid in self.s:
            self.s[sid][0] += t

    # -------------------------------------------------------------- zaman
    def tick(self, dt):
        """Süreleri düşürür. Dönüş: (hasar {tür: miktar}, iyileşme, emilim)."""
        dmg = {}
        heal = 0.0
        drain = 0.0
        for k in list(self.s):
            v = self.s[k]
            d = STATUS[k]
            step = min(dt, v[0])
            if d["kind"] == "dot":
                dmg[d["dtype"]] = dmg.get(d["dtype"], 0.0) + v[1] * step
                if k == "drain":
                    drain += v[1] * step
            elif k == "shock":
                dmg["lightning"] = dmg.get("lightning", 0.0) + 0.5 * step
            elif d["kind"] == "hot":
                heal += v[1] * step
            elif k == "bless":
                heal += 1.0 * step
            v[0] -= dt
            if v[0] <= 0:
                del self.s[k]
                if d["kind"] == "cc" and d.get("dr"):
                    self.imm[k] = d["dr"]
        for k in list(self.imm):
            self.imm[k] -= dt
            if self.imm[k] <= 0:
                del self.imm[k]
        return dmg, heal, drain

    # -------------------------------------------------------------- etkiler
    def can_act(self):
        return not ("freeze" in self.s or "stun" in self.s or "sleep" in self.s)

    def can_move(self):
        return self.can_act() and "root" not in self.s

    def speed_mult(self):
        if not self.can_move():
            return 0.0
        m = 1.0
        if "slow" in self.s:
            m *= 1.0 - self.s["slow"][1]
        if "wet" in self.s:
            m *= 0.9
        return max(0.2, m)

    def dmg_dealt_mult(self):
        m = 1.0
        if "weaken" in self.s:
            m *= 1.0 - self.s["weaken"][1]
        if "soulweak" in self.s:
            m *= 1.0 - self.s["soulweak"][1]
        return m

    def dmg_taken_bonus(self):
        """Direnci düşüren toplam (lanet, elektrik)."""
        b = 0.0
        if "curse" in self.s:
            b += self.s["curse"][1]
        if "bless" in self.s:
            b -= self.s["bless"][1]
        if "soulweak" in self.s:
            b += 0.10
        return b

    def miss_chance(self):
        return self.s["blind"][1] if "blind" in self.s else 0.0

    def heal_mult(self):
        return 0.5 if "curse" in self.s else 1.0

    def attack_delay(self):
        return 0.45 if "shock" in self.s else 0.0

    def icons(self):
        """Arayüz için [(id, ad, ikon, renk, kalan, kat)] — en uzun süre önce."""
        out = [(k, STATUS[k]["name"], STATUS[k]["icon"], STATUS[k]["color"], v[0], v[2]) for k, v in self.s.items()]
        out.sort(key=lambda r: -r[4])
        return out


def of(ent):
    """Varlığın (hayvan / boss) durum kümesi; yoksa oluşturur."""
    st = getattr(ent, "st110", None)
    if st is None:
        st = StatusSet()
        try:
            ent.st110 = st
        except AttributeError:
            pass
    return st
