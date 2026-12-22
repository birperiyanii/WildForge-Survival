"""v1.1.0 savaş ilerlemesi ve uzmanlaşma: 9 dal.

Her dal kullanımla deneyim kazanır (dal seviyesi 0-15) ve seviye başına küçük kalıcı katkı verir (en çok 10 seviye
sayılır). Ek olarak her dalda 3 kademe × 2 seçenekli yetenek vardır: kademe 1/2/3 için dal seviyesi 2/5/8 gerekir,
her biri 1 yetenek puanı harcar ve bir kademede yalnızca BİR seçenek alınabilir. Puanlar v1.0.0.3.4 yetenek
ağacıyla ortaktır (seviye başına 1 puan), bu yüzden oyuncu her şeyi alamaz: seçimler karakteri biçimlendirir,
ama hiçbir dal zorunlu değildir."""

import math

BRANCHES = {
    "melee": {"name": "Yakın Dövüş", "icon": "sword", "passive": ("dmg_melee", 0.01), "desc": "Bütün yakın silahlar."},
    "heavy": {"name": "Ağır Silahlar", "icon": "hammer", "passive": ("dmg_heavy", 0.012),
              "desc": "Ağır kılıç, çift elli balta, savaş çekici, uzun mızrak."},
    "light": {"name": "Hafif Silahlar", "icon": "swords", "passive": ("dmg_light", 0.012),
              "desc": "Hançer, çift hançer, kılıç, el baltası, hafif çekiç."},
    "ranged": {"name": "Uzak Dövüş", "icon": "target", "passive": ("dmg_ranged", 0.012),
               "desc": "Yay, arbalet, fırlatma silahları."},
    "defense": {"name": "Savunma", "icon": "helmet", "passive": ("res_phys", 0.004),
                "desc": "Kaçınma, yuvarlanma, savuşturma ve zırh."},
    "shield": {"name": "Kalkan Kullanımı", "icon": "shield", "passive": ("guard", 0.02),
               "desc": "Blok, kusursuz savunma, kalkan darbesi."},
    "elemental": {"name": "Element Büyüleri", "icon": "flame", "passive": ("spell_dmg", 0.01),
                  "desc": "Saldırı büyüleri."},
    "support": {"name": "Destek Büyüleri", "icon": "heart", "passive": ("heal", 0.015),
                "desc": "İyileştirme, arınma, kalkan ve güçlendirme büyüleri."},
    "spellblade": {"name": "Büyülü Silah Kullanımı", "icon": "sparkle", "passive": ("ench_dmg", 0.02),
                   "desc": "Elementli silahlar, rünler, silah büyüleri."},
}
BRANCH_ORDER = tuple(BRANCHES)
TIER_LEVEL = (2, 5, 8)
MAX_PASSIVE = 10


def _p(name, desc, **fx):
    return {"name": name, "desc": desc, "fx": fx}


PERKS = {
    "melee": [(_p("Keskin Kenar", "+%8 yakın dövüş hasarı", dmg_melee=0.08),
               _p("Akıcı Seri", "Seri saldırı penceresi +0.3 sn, son vuruş +%15", combo_win=0.3, combo_final=0.15)),
              (_p("Kritik Göz", "+%5 yakın dövüş kritiği", crit_light=0.05, crit_heavy=0.05),
               _p("Atılgan", "+10 erişim", reach_light=10, reach_heavy=10)),
              (_p("Ölümcül Seri", "Serinin son vuruşu sersemletir", flag="ml_3a"),
               _p("Usta Savaşçı", "Özel saldırı bekleme süresi -%25", special_cd=0.25))],
    "heavy": [(_p("Ezici Güç", "+%10 ağır silah hasarı", dmg_heavy=0.1),
               _p("Sağlam Duruş", "Güçlü/şarjlı saldırı enerjisi -%25", power_cost=0.25)),
              (_p("Kırıcı", "Kalkan kırma süresi +%50", sunder_dur=0.5),
               _p("Taşıyıcı", "+8 ağırlık sınırı", weight_cap=8)),
              (_p("Deprem Gücü", "+4 zırh delme", pen=4),
               _p("Dev Darbe", "Ağır silah kritik hasarı +0.3", crit_mult_heavy=0.3))],
    "light": [(_p("Çevik El", "Hafif silahlarla %8 hızlı saldırı", atk_speed_light=0.08),
               _p("İnce Nokta", "Hafif silah kritik hasarı +0.2", crit_mult_light=0.2)),
              (_p("Yaprak Gibi", "Kaçınma enerjisi -%25", evade_cost=0.25),
               _p("Kanatan", "+%6 kritik", crit_light=0.06)),
              (_p("Fırsatçı", "Kaçındıktan sonra 2 sn kesin kritik", flag="lt_3a"),
               _p("Kasırga", "+%10 hafif silah hasarı", dmg_light=0.1))],
    "ranged": [(_p("Nişancı", "+%8 uzak dövüş hasarı", dmg_ranged=0.08),
                _p("Hızlı Çekiş", "Yay şarjı %25 hızlı", draw_speed=0.25)),
               (_p("Tutumlu Okçu", "%20 ihtimalle mühimmat harcanmaz", ammo_save=0.2),
                _p("Uzak Görüş", "+%20 menzil", range=0.2)),
               (_p("Keskin Göz", "Uzak dövüşte +%10 kritik", crit_ranged=0.1),
                _p("Delip Geçen", "Mermiler +1 hedef deler", pierce=1))],
    "defense": [(_p("Sert Deri", "+%5 fiziksel direnç", res_phys=0.05),
                 _p("Zamanlama", "Kaçınma dokunulmazlığı +0.1 sn", iframe=0.1)),
                (_p("Dayanıklı", "+%20 enerji yenilenmesi", stamina_regen=0.2),
                 _p("Sarsılmaz", "+%30 sersemleme direnci", res_stun=0.3)),
                (_p("Son Direniş", "Can %30 altındayken savunma +%25", flag="df_3a"),
                 _p("Hafif Ayak", "Kaçınma ve yuvarlanma enerjisi -%30", evade_cost=0.3))],
    "shield": [(_p("Kale", "+%20 blok kapasitesi", guard=0.2),
                _p("Refleks", "Kusursuz savunma penceresi +0.06 sn", perfect_win=0.06)),
               (_p("Ekonomik Blok", "Blok kapasite harcaması -%30", block_cost=0.3),
                _p("Kalkan Darbesi Ustası", "Kalkan darbesi +0.5 sn sersemletir", bash_stun=0.5)),
               (_p("Yansıtan Savunma", "Kusursuz blok hasarın %50'sini yansıtır", flag="sh_3a"),
                _p("Karşılık Ustası", "Karşı saldırı hasarı +%30", counter_dmg=0.3))],
    "elemental": [(_p("Büyü Gücü", "+%8 büyü hasarı", spell_dmg=0.08),
                   _p("Verimli Büyü", "Büyü manası -%8", spell_cost=0.08)),
                  (_p("Etki Ustası", "+%10 durum etkisi şansı", status_chance=0.1),
                   _p("Geniş Büyü", "+%15 büyü alanı", area=0.15)),
                  (_p("Tepki Ustası", "Element tepkileri +%25 hasar", react_dmg=0.25),
                   _p("Büyü Kritiği", "+%8 büyü kritiği", spell_crit=0.08))],
    "support": [(_p("Şifacı", "+%15 iyileştirme", heal=0.15),
                 _p("Koruyucu", "Büyü kalkanı ve zırhı +%20", barrier=0.2)),
                (_p("Uzun Etki", "Güçlendirme büyüleri +%25 uzun", buff_dur=0.25),
                 _p("Arınmış Ruh", "Arındırma 3 sn yenilenme verir", flag="sp_2b")),
                (_p("Tam Şifa", "İyileştirme bir olumsuz etkiyi siler", flag="sp_3a"),
                 _p("Mana Kaynağı", "+%30 mana yenilenmesi", mana_regen=0.3))],
    "spellblade": [(_p("Uzun Büyü", "Silah büyüleri +%30 uzun", ench_dur=0.3),
                    _p("Element Kenarı", "Silah element hasarı +%15", ench_dmg=0.15)),
                   (_p("Mana Bıçağı", "Vuruş başına +2 mana", mana_hit=2),
                    _p("Element Akışı", "Silah durum etkisi şansı +%8", ench_proc=0.08)),
                   (_p("Büyülü Ritim", "Yakın vuruşlar büyü beklemelerini 0.3 sn kısaltır", flag="sb_3a"),
                    _p("Büyülü Kılıç", "Silah büyüsü sürerken büyüler -%15 mana", flag="sb_3b"))],
}


def perk_id(branch, tier, opt):
    return "cs_%s_%d%s" % (branch, tier, "ab"[opt])


FLAG_IDS = {}
for _b, _tiers in PERKS.items():
    for _t, _pair in enumerate(_tiers, 1):
        for _o, _pk in enumerate(_pair):
            fl = _pk["fx"].get("flag")
            if fl:
                FLAG_IDS[fl] = perk_id(_b, _t, _o)


def level_of(xp):
    return min(15, int(math.sqrt(max(0.0, xp) / 10.0)))


def register():
    """Uzmanlık yeteneklerini ve okul ağacı düğümlerini v1.0.0.3.4 yetenek sözlüğüne gizli dal olarak ekler:
    böylece puanları skill_points() ile ortaktır ve kayıtta 'ranks' içinde saklanır."""
    from .. import skills as SK
    from . import spells as SP
    if any(k.startswith("cs_") for k in SK.SKILLS):
        return
    for b, tiers in PERKS.items():
        for t, pair in enumerate(tiers, 1):
            for o, pk in enumerate(pair):
                SK.SKILLS[perk_id(b, t, o)] = {"b": "spec_" + b, "name": pk["name"], "desc": pk["desc"],
                                               "hidden": True}
    for sc, tiers in SP.TREE.items():
        for t, pair in enumerate(tiers, 1):
            for o, nd in enumerate(pair):
                SK.SKILLS[SP.node_id(sc, t, o)] = {"b": "magic_" + sc, "name": nd["name"], "desc": nd["desc"],
                                                   "hidden": True}


class MasteryMixin:
    def _init_mastery(self, data=None):
        d = data or {}
        self.mastery = {b: float(d.get(b, 0.0)) for b in BRANCH_ORDER}
        self._mastery_cache = None

    def mastery_dump(self):
        return {b: round(v, 1) for b, v in self.mastery.items() if v > 0}

    def mastery_level(self, b):
        return level_of(self.mastery.get(b, 0.0))

    def mastery_xp(self, b, n):
        if b not in self.mastery:
            return
        before = self.mastery_level(b)
        self.mastery[b] += n
        if self.mastery_level(b) > before:
            self._mastery_cache = None
            self.msg("%s ustalığı %d!" % (BRANCHES[b]["name"], self.mastery_level(b)), 2.5)

    def _ranks(self):
        return self._skills()["ranks"] if hasattr(self, "_skills") else {}

    def perk_pick(self, b, tier):
        rk = self._ranks()
        for o in (0, 1):
            if rk.get(perk_id(b, tier, o)):
                return o
        return None

    def perk_status(self, b, tier, opt):
        cur = self.perk_pick(b, tier)
        if cur == opt:
            return "taken"
        if cur is not None:
            return "locked"
        if self.mastery_level(b) < TIER_LEVEL[tier - 1]:
            return "level"
        if self.skill_points() <= 0:
            return "points"
        return "ok"

    def learn_perk(self, b, tier, opt):
        if self.perk_status(b, tier, opt) != "ok":
            return False
        self._ranks()[perk_id(b, tier, opt)] = 1
        self._mastery_cache = None
        self._v110_cache = None
        self.msg("%s: %s" % (BRANCHES[b]["name"], PERKS[b][tier - 1][opt]["name"]), 2.5)
        return True

    def _mastery_totals(self):
        c = getattr(self, "_mastery_cache", None)
        if c is not None and c[0] == len(self._ranks()):
            return c[1]
        tot = {}
        for b, bd in BRANCHES.items():
            k, per = bd["passive"]
            tot[k] = tot.get(k, 0.0) + per * min(MAX_PASSIVE, self.mastery_level(b))
        rk = self._ranks()
        for b, tiers in PERKS.items():
            for t, pair in enumerate(tiers, 1):
                for o, pk in enumerate(pair):
                    if rk.get(perk_id(b, t, o)):
                        for k, v in pk["fx"].items():
                            if k != "flag":
                                tot[k] = tot.get(k, 0.0) + v
        self._mastery_cache = (len(rk), tot)
        return tot

    def mastery_stat(self, key):
        if not hasattr(self, "mastery"):
            return 0.0
        return self._mastery_totals().get(key, 0.0)

    def mastery_has(self, flag):
        pid = FLAG_IDS.get(flag)
        return bool(pid and self._ranks().get(pid))

    def mastery_dmg(self, cls, info):
        v = self.mastery_stat("dmg_melee") if not info.get("ranged") else 0.0
        if cls in ("heavy", "light", "ranged"):
            v += self.mastery_stat("dmg_" + cls)
        return v
