"""1.0.0.4.3 Büyü basma: Büyü Masası'nda Efsun Taşı ve büyü seviyesiyle eşyaya kalıcı büyü basılır.

Kullanıcı kararları (EFSUN-BUYULERI.md, 2026-12-27/28): 66 büyü + 2 lanet; ayrı büyü XP çubuğu (oyuncu seviyesi düşmez); bedel
I = 1 taş + 5 seviye, II = 2 + 10, III = 4 + 20, IV = 6 + 30, V = 8 + 40; ölünce büyü XP'sinin yarısı gider; çakışan
büyüler aynı eşyada olamaz; zırhlardaki aynı koruma büyüsü toplanır, en çok %30; lanetler yalnız sandıktan çıkan eşyada.
Eşyada saklanışı: meta["ench"] = {büyü: seviye}. Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS, tool_base

COST = {1: (1, 5), 2: (2, 10), 3: (4, 20), 4: (6, 30), 5: (8, 40)}
STONE = "refined_crystal"
STATION = "arcane_desk"
ROMAN = ("", "I", "II", "III", "IV", "V")
CAP = 0.30

ARM = ("head", "chest", "hands", "legs", "feet")
GEAR = ARM + ("shield", "sword", "waraxe", "dagger", "spear", "hammer", "bow", "crossbow", "staff", "pick", "axe", "dig", "rod",
              "halberd", "other")
KIND_NAMES = {"head": "Miğfer", "chest": "Göğüslük", "hands": "Eldiven", "legs": "Pantolon", "feet": "Bot", "shield": "Kalkan",
              "sword": "Kılıç", "waraxe": "Savaş baltası", "dagger": "Hançer", "spear": "Mızrak", "hammer": "Çekiç", "bow": "Yay",
              "crossbow": "Arbalet", "staff": "Asa", "pick": "Kazma", "axe": "Balta", "dig": "Kürek ve çapa", "rod": "Olta",
              "halberd": "Teber", "other": "Diğer"}
# büyü: ad, en yüksek seviye, nereye, tek cümle açıklama, en üst seviyedeki değer
E = {
    "iron_will": ("Demir İrade", 5, GEAR, "Eşya daha az yıpranır.", .30),
    "self_mend": ("Öz Onarım", 1, GEAR, "Kullandıkça eşya yavaş yavaş onarılır.", .15),
    "rock_shell": ("Kaya Kabuğu", 5, ARM, "Vuruşlardan daha az hasar alırsın.", .30),
    "arrow_break": ("Ok Kıran", 3, ARM, "Uzaktan gelen vuruşlar daha az yaralar.", .30),
    "quake_ward": ("Sarsıntı Kalkanı", 3, ARM, "Patlamalar daha az yaralar.", .30),
    "fish_breath": ("Balık Nefesi", 3, ("head",), "Su altında nefesin daha uzun yeter.", .30),
    "deep_master": ("Derin Usta", 1, ("head",), "Suyun içindeyken daha hızlı çalışırsın.", .30),
    "clear_mind": ("Berrak Zihin", 3, ("head",), "Büyülerin daha çabuk hazır olur.", .30),
    "hedgehog": ("Kirpi Sırtı", 3, ("chest",), "Sana vuran da hasar alır.", .30),
    "rooted": ("Kök Salma", 1, ("chest",), "Darbeler seni savurmaz.", 1.0),
    "last_stand": ("Son Direniş", 3, ("chest",), "Canın azalınca daha az hasar alırsın.", .30),
    "quick_hand": ("Çevik El", 3, ("hands",), "Bitkileri ve eşyaları daha hızlı toplarsın.", .30),
    "master_hand": ("Usta El", 3, ("hands",), "Eşyaları daha hızlı üretirsin.", .30),
    "thrifty_hand": ("Tutumlu El", 3, ("hands",), "Üretince bazen bir malzeme geri gelir.", .30),
    "secret_pocket": ("Gizli Cep", 3, ("legs",), "Pantolonda ek yuva açar.", 6),
    "spry_legs": ("Dinç Bacak", 3, ("legs",), "Koşmak seni daha az yorar.", .30),
    "healing_stitch": ("Şifalı Dikiş", 3, ("legs",), "Yaraların daha hızlı iyileşir.", .30),
    "cat_foot": ("Kedi Ayağı", 3, ("feet",), "Düşünce daha az canın yanar.", .30),
    "dolphin_fin": ("Yunus Yüzgeci", 3, ("feet",), "Daha hızlı yüzersin.", .30),
    "reed_step": ("Sazlık Adımı", 1, ("feet",), "Bataklıkta ve karda yavaşlamazsın.", 1.0),
    "ice_trail": ("Buz İzi", 1, ("feet",), "Bastığın su donar, üstünde yürürsün.", 1.0),
    "desert_wind": ("Çöl Yeli", 1, ("feet",), "Kumda yavaşlamaz, hızlı yürürsün.", .20),
    "mirror_face": ("Ayna Yüzey", 3, ("shield",), "Engellediğin atış bazen geri döner.", .30),
    "bell_blow": ("Çan Darbesi", 3, ("shield",), "Engellediğin düşman bazen sersemler.", .30),
    "comrade_guard": ("Yoldaş Siperi", 3, ("shield",), "Yanındaki dostun da daha az hasar alır.", .30),
    "keen_edge": ("Bileyli Ağız", 5, ("sword", "waraxe", "halberd"), "Silah daha çok hasar verir.", .30),
    "looter": ("Yağmacı", 3, ("sword", "dagger"), "Yendiğin düşmandan bazen fazladan eşya düşer.", .30),
    "half_moon": ("Yarım Ay", 3, ("sword",), "Vuruşun yandaki düşmana da değer.", .30),
    "ram_head": ("Koç Başı", 3, ("hammer", "sword"), "Vurduğun düşman geri savrulur.", 30),
    "grave_ward": ("Mezar Bekçisi", 5, ("sword", "waraxe"), "Hortlak ve ruhlara daha çok hasar verir.", .30),
    "bug_crush": ("Böcek Ezen", 5, ("sword", "waraxe"), "Örümcek ve akrepleri yavaşlatır, çok yaralar.", .30),
    "armor_split": ("Zırh Yaran", 3, ("waraxe",), "Düşmanın zırhı daha az işe yarar.", 6),
    "last_verdict": ("Son Hüküm", 3, ("waraxe",), "Canı azalan düşmana daha çok hasar verir.", .30),
    "shadow_cut": ("Gölge Kesiği", 3, ("dagger",), "Arkadan vurunca daha çok hasar verir.", .30),
    "feather_blade": ("Tüy Bıçak", 3, ("dagger",), "Vurmak seni daha az yorar.", .30),
    "shark_tooth": ("Köpekbalığı Dişi", 5, ("spear",), "Su canlılarına daha çok hasar verir.", .30),
    "skewer": ("Şiş", 1, ("spear",), "Arkadaki düşmana da saplanır.", .50),
    "long_arm": ("Uzun Kol", 3, ("spear",), "Mızrak daha uzağa erişir.", .30),
    "loyal_spear": ("Vefalı Mızrak", 3, ("javelin",), "Fırlattığın mızrak dönerken de vurur.", .30),
    "storm_call": ("Fırtına Çağrısı", 1, ("spear",), "Yağmurda vurduğun düşmana yıldırım düşer.", 12),
    "anvil_blow": ("Örs Darbesi", 3, ("hammer",), "Zırhlı düşmanlara daha iyi işler.", 6),
    "lead_foot": ("Kurşun Ayak", 3, ("hammer",), "Vurduğun düşman bazen yavaşlar.", .30),
    "tight_string": ("Gergin Kiriş", 5, ("bow", "crossbow"), "Oklar daha çok hasar verir.", .30),
    "punch_hole": ("Delik Deşik", 1, ("bow", "crossbow"), "Ok bir düşmanı delip arkadakine de değer.", 1),
    "quick_load": ("Çabuk Kurgu", 3, ("bow", "crossbow"), "Daha çabuk yeniden atarsın.", .30),
    "stingy_quiver": ("Cimri Sadak", 3, ("bow", "crossbow"), "Attığın ok bazen eksilmez.", .30),
    "wind_arrow": ("Rüzgâr Oku", 2, ("bow",), "Ok, değdiği düşmanı geri iter.", 30),
    "triple_load": ("Üçlü Kurgu", 1, ("crossbow",), "Üç ok birden atar, yandakiler zayıftır.", .40),
    "drip_mana": ("Damla Mana", 3, ("staff",), "Asa daha az mana harcar.", .30),
    "swift_tongue": ("Hızlı Dil", 3, ("staff",), "Asayla büyüler daha çabuk çıkar.", .30),
    "wide_ring": ("Geniş Halka", 3, ("staff",), "Asanın büyüleri daha geniş alana yayılır.", .30),
    "mole_claw": ("Köstebek Pençesi", 5, ("pick", "dig"), "Daha hızlı kazarsın.", .30),
    "rich_vein": ("Zengin Damar", 3, ("pick",), "Cevherden bazen fazladan parça çıkar.", .30),
    "fine_work": ("İnce İşçilik", 1, ("pick",), "Kristal, buz ve camı kırmadan bütün alırsın.", 1),
    "lumber_arm": ("Oduncu Kolu", 5, ("axe",), "Ağaçları daha hızlı kesersin.", .30),
    "lush_forest": ("Gür Orman", 3, ("axe",), "Ağaçtan bazen fazladan odun çıkar.", .30),
    "sapling_care": ("Fidancı", 1, ("axe",), "Kestiğin ağaç bazen fidan bırakır.", .30),
    "fertile_soil": ("Bereketli Toprak", 3, ("dig",), "Hasatta bazen fazladan ürün çıkar.", .30),
    "treasure_nose": ("Gömü Kokusu", 3, ("dig",), "Kazarken toprakta daha sık eşya bulursun.", .30),
    "sea_luck": ("Deniz Kısmeti", 3, ("rod",), "Nadir balık ve eşya daha sık gelir.", .30),
    "sweet_bait": ("Tatlı Yem", 3, ("rod",), "Balık daha çabuk vurur.", .30),
    "double_catch": ("Çifte Av", 3, ("rod",), "Bazen iki balık birden çıkar.", .30),
    "crane_neck": ("Turna Boynu", 3, ("halberd",), "Teber daha uzağa erişir.", .30),
    "threshing_wind": ("Harman Yeli", 3, ("halberd",), "Geniş savurma yandakileri daha çok yaralar.", .30),
    "giant_fell": ("Dev Deviren", 5, ("halberd",), "İri canlılara ve bosslara daha çok hasar verir.", .30),
    "whirlwind": ("Kasırga Dönüşü", 1, ("halberd",), "Şarjlı vuruşta kendi çevresinde döner, 10 saniyede bir.", 10),
}
CURSES = {
    "sticky_curse": ("Yapışkan Lanet", "Giydiğin parça kırılana dek çıkmaz."),
    "ash_curse": ("Kül Laneti", "Ölünce bu eşya yok olur."),
}
CLASH = [("iron_will", "self_mend"), ("rock_shell", "arrow_break"), ("rock_shell", "quake_ward"), ("arrow_break", "quake_ward"),
         ("keen_edge", "looter"), ("keen_edge", "last_verdict"), ("shadow_cut", "looter"), ("ram_head", "lead_foot"),
         ("mirror_face", "bell_blow"), ("tight_string", "stingy_quiver"), ("drip_mana", "swift_tongue"),
         ("rich_vein", "fine_work"), ("sea_luck", "double_catch"), ("grave_ward", "keen_edge"), ("bug_crush", "keen_edge"),
         ("grave_ward", "bug_crush"), ("triple_load", "punch_hole"), ("ice_trail", "dolphin_fin"), ("keen_edge", "giant_fell"),
         ("threshing_wind", "whirlwind")]
CLASHES = {}
for _a, _b in CLASH:
    CLASHES.setdefault(_a, set()).add(_b)
    CLASHES.setdefault(_b, set()).add(_a)
ONLY = {("ram_head", "sword"): 2}                     # kılıca basılan Koç Başı en çok II
SUBS = {"sword": "sword", "heavy_sword": "sword", "guard_blade": "sword", "katana": "sword", "scythe": "sword", "whip": "sword",
        "war_axe": "waraxe", "two_hand_axe": "waraxe", "hand_axe": "waraxe", "dagger": "dagger", "dual_daggers": "dagger",
        "claws": "dagger", "spear": "spear", "long_spear": "spear", "javelin": "spear", "hammer": "hammer",
        "light_hammer": "hammer", "flail": "hammer", "chain": "hammer", "club": "hammer", "bow": "bow", "crossbow": "crossbow",
        "staff": "staff", "orb": "staff", "tome": "staff", "totem": "staff", "halberd": "halberd"}
SLOTS = {"head": "head", "chest": "chest", "hands": "hands", "legs": "legs", "feet": "feet", "offhand": "shield"}
RODS = ("fishing_rod", "fine_rod", "simple_rod")
BUGS = ("spider", "scorpion", "crawler", "beetle", "ant", "centipede", "mite", "wasp")
SEA = ("fish", "shark", "crab", "eel", "turtle", "frog", "leech", "squid", "octopus", "crocodile", "piranha", "toad", "newt")
UNDEAD = ("undead", "dark", "spirit")


def kind_of(iid):
    """Eşyanın büyü türü ya da None (büyü basılamaz)."""
    d = ITEMS.get(iid)
    if not d or not d.get("durability"):
        return None
    if iid in RODS:
        return "rod"
    b = tool_base(iid)
    if b in ("shovel", "hoe", "sickle"):
        return "dig"
    if d.get("cat") == "armor":
        return SLOTS.get(d.get("slot"))
    if d.get("cat") == "weapon":
        return SUBS.get(d.get("sub"), "other")
    t = d.get("tool")
    if t in ("axe", "pickaxe"):
        return "axe" if t == "axe" else "pick"
    return "other" if d.get("cat") == "tool" else None


def max_level(eid, iid):
    return min(E[eid][1], ONLY.get((eid, kind_of(iid)), 9))


def fits(eid, iid):
    k = kind_of(iid)
    if k is None:
        return False
    where = E[eid][2]
    return k in where or ("javelin" in where and ITEMS[iid].get("sub") in ("javelin", "spear", "long_spear"))


def ench_of(slot):
    if slot and len(slot) > 3 and isinstance(slot[3], dict):
        return slot[3].get("ench") or {}
    return {}


def value(eid, lvl, n=None):
    """Seviyenin etkisi: en üst seviyede tablo değerine doğrusal ulaşır."""
    _nm, top, _w, _d, v = E[eid]
    return v * min(lvl, top) / float(top)


def lvl_need(level):
    """Büyü seviyesi atlamak için gereken büyü XP'si."""
    return 8 + 3 * int(level)


def options(slot):
    """Bu eşyaya basılabilecek büyüler: [(büyü, sonraki seviye, durum, engel)]; durum ok | max | clash."""
    iid = slot[0]
    have = ench_of(slot)
    out = []
    for eid in E:
        if not fits(eid, iid):
            continue
        cur = have.get(eid, 0)
        bad = next((x for x in CLASHES.get(eid, ()) if x in have), None)
        if bad:
            out.append((eid, cur + 1, "clash", bad))
        elif cur >= max_level(eid, iid):
            out.append((eid, cur, "max", None))
        else:
            out.append((eid, cur + 1, "ok", None))
    return out


def install(Game):
    from .. import actors
    from ..v110 import fight as FT, status as S, enemies as EN
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in ("mxp",) if k not in actors.PER_PLAYER)

    # ================================================================ büyü XP'si
    def magic_xp(self):
        q = self.__dict__.get("mxp")
        if q is None:
            q = self.__dict__["mxp"] = {"lv": 0, "xp": 0.0}
        return q
    Game.magic_xp = magic_xp

    def add_magic_xp(self, n):
        if n <= 0 or getattr(self, "dead", False):
            return
        q = self.magic_xp()
        q["xp"] += n
        up = False
        while q["xp"] >= lvl_need(q["lv"]):
            q["xp"] -= lvl_need(q["lv"])
            q["lv"] += 1
            up = True
        if up:
            self.sound("pickup")
            self.floater(self.player.x, self.player.y + 50, "Büyü seviyesi %d" % q["lv"])
    Game.add_magic_xp = add_magic_xp

    def ench_where(self, where):
        """where: ("eq", yuva) | ("inv", i) | ("kit", i) → (kap, anahtar)"""
        k, i = where
        box = self.equipment if k == "eq" else self.inventory.slots if k == "inv" else self.kit.slots
        return box, i

    def ench_items(self):
        """Büyü basılabilecek eşyalar: [(yer, yuva içeriği)]"""
        out = [(("eq", k), s) for k, s in self.equipment.items() if s and kind_of(s[0])]
        out += [(("inv", i), s) for i, s in enumerate(self.inventory.slots) if s and kind_of(s[0])]
        out += [(("kit", i), s) for i, s in enumerate(self.kit.slots) if s and kind_of(s[0])]
        return out
    Game.ench_items = ench_items

    def enchant(self, where, eid):
        """Seçilen eşyaya büyüyü basar ya da bir seviye yükseltir."""
        box, i = ench_where(self, where)
        s = box[i]
        if not s or eid not in E or not fits(eid, s[0]):
            return False
        cr = self.rules.get("creative")
        if not cr and not self.near_station(STATION):
            self.msg("Büyü Masası yakınında olmalısın.", 2)
            return False
        opt = next(o for o in options(s) if o[0] == eid)
        if opt[2] == "clash":
            self.msg("%s, %s ile aynı eşyada olmaz." % (E[eid][0], E[opt[3]][0]), 2.5)
            return False
        if opt[2] == "max":
            self.msg("%s bu eşyada en yüksek seviyede." % E[eid][0], 2)
            return False
        lv = opt[1]
        stones, need = COST[lv]
        q = self.magic_xp()
        if not cr:
            if q["lv"] < need:
                self.msg("%d büyü seviyesi gerekli, sende %d var." % (need, q["lv"]), 2.5)
                return False
            if self.inventory.count(STONE) < stones:
                self.msg("%d Efsun Taşı gerekli." % stones, 2.2)
                return False
            self.inventory.remove(STONE, stones)
            q["lv"] -= need
            q["xp"] = min(q["xp"], lvl_need(q["lv"]) - 0.01)
            s = box[i]
        while len(s) < 3:
            s.append(ITEMS[s[0]].get("durability") or 0)
        if len(s) < 4 or not isinstance(s[3], dict):
            from ..equipment import new_meta
            m = new_meta(s[0], rarity=ITEMS[s[0]].get("rarity", 0)) if ITEMS[s[0]].get("cat") in ("weapon", "armor") else \
                {"r": 0, "lvl": 0, "tr": {}}
            del s[3:]
            s.append(m)
        s[3].setdefault("ench", {})[eid] = lv
        if eid == "secret_pocket":
            st = s[3].get("storage") or []
            s[3]["storage"] = st + [None] * (int(value(eid, lv)) - len(st))
        self.inventory._changed()
        self._v110_dirty()
        self.sound("zap")
        if hasattr(self, "fx"):
            self.fx("magic", self.player.x, self.player.y, 1.4)
        self.msg("%s: %s %s basıldı." % (ITEMS[s[0]]["name"], E[eid][0], ROMAN[lv] if E[eid][1] > 1 else ""), 2.5)
        self.journal_event("%s eşyasına %s basıldı" % (ITEMS[s[0]]["name"], E[eid][0]))
        return True
    Game.enchant = enchant

    # ================================================================ toplamlar
    def ench_sum(self, eid):
        """Kuşanılı zırh ve kalkandaki büyünün toplam etkisi, en çok %30 (sayı değerliler sınırsız)."""
        c = self.__dict__.get("_ench43")
        if c is None:
            c = {}
            for k in ARM + ("offhand",):
                s = self.equipment.get(k)
                if not s or (ITEMS.get(s[0], {}).get("durability") and len(s) > 2 and s[2] <= 0):
                    continue
                for e, lv in ench_of(s).items():
                    if e in E:
                        c[e] = c.get(e, 0) + value(e, lv)
            for e in c:
                if E[e][4] <= 0.5:
                    c[e] = min(CAP, c[e])
            self.__dict__["_ench43"] = c
        return c.get(eid, 0)
    Game.ench_sum = ench_sum

    _dirty = Game._v110_dirty

    def _v110_dirty(self):
        self.__dict__["_ench43"] = None
        _dirty(self)
    Game._v110_dirty = _v110_dirty

    def held(self, eid):
        i = self.hotbar_index
        s = self.inventory.slots[i] if 0 <= i < self.inventory.size else None
        lv = ench_of(s).get(eid) if s else None
        return value(eid, lv) if lv and (len(s) < 3 or s[2] > 0) else 0
    Game.ench_held = held

    _stat = Game.stat

    def stat(self, key):
        v = _stat(self, key)
        if key == "res_fall":
            v += self.ench_sum("cat_foot")
        elif key == "swim":
            v += self.ench_sum("dolphin_fin")
        elif key == "steady":
            v += self.ench_sum("rooted")
        elif key == "mana_eff":
            v += held(self, "drip_mana")
        elif key == "stam_eff" and getattr(self, "running", False):
            v += self.ench_sum("spry_legs")
        return v
    Game.stat = stat

    # ================================================================ yıpranma
    def _keep(self, s):
        """True: bu kullanımda yıpranmaz. Öz Onarım ayrıca 1 puan geri verir."""
        e = ench_of(s)
        if not e:
            return False
        if e.get("iron_will") and self.rng.random() < value("iron_will", e["iron_will"]):
            return True
        if e.get("self_mend") and self.rng.random() < value("self_mend", 1):
            s[2] = min((s[3].get("md") or ITEMS[s[0]].get("durability") or s[2]), s[2] + 2)
        return False
    _dur, _wr, _we = Game.use_dur42, Game._wear, Game._wear_equipped

    def use_dur42(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        if s and _keep(self, s):
            return False
        return _dur(self, idx)

    def _wear(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        if s and _keep(self, s):
            return None
        return _wr(self, idx)

    def _wear_equipped(self, slot, *a, **k):
        s = self.equipment.get(slot)
        if s and _keep(self, s):
            return None
        return _we(self, slot, *a, **k)
    Game.use_dur42, Game._wear, Game._wear_equipped = use_dur42, _wear, _wear_equipped

    # ================================================================ gelen hasar
    _mit = Game.mitigate_damage

    def mitigate_damage(self, amount, cause):
        inc = getattr(self, "_incoming", None) or FT.CAUSE_INFO.get(cause) or {}
        ranged = bool(inc.get("ranged"))
        sh = self.equipment.get("offhand")
        blocked = self.blocking and sh
        attacker = self._find_attacker() if (blocked or self.ench_sum("hedgehog")) else None
        r = _mit(self, amount, cause)
        if blocked and r < amount and attacker is not None:
            v = self.ench_sum("mirror_face")
            if v and ranged and self.rng.random() < v:
                self.deal_raw(attacker, amount, "physical")
                self.floater(self.player.x, self.player.y + 46, "Ayna Yüzey")
            v = self.ench_sum("bell_blow")
            if v and self.rng.random() < v:
                self.enemy_status(attacker, "stun", 1.0, 1.0, 1.0)
        if r <= 0 or cause in FT.STATUS_CAUSES:
            return r
        if "atlama" in cause:
            return r * (1 - self.ench_sum("quake_ward"))
        if cause in ("Lav yanığı", "Mağara çökmesi", "Kaktüs dikeni", "Çiğ et", "Açlık", "Susuzluk", "Boğulma"):
            return r
        k = self.ench_sum("rock_shell") + (self.ench_sum("arrow_break") if ranged else 0)
        if self.player.health < self.player.max_health * 0.35:
            k += self.ench_sum("last_stand")
        k = min(CAP, k)
        me = getattr(self, "_cur_actor", None)
        p = self.player
        best = 0.0
        for a in self.actors_here():
            if a is me:
                continue
            with self.acting(a):
                q = self.player
                if q is not p and (q.x - p.x) ** 2 + (q.y - p.y) ** 2 < (4 * TILE) ** 2:
                    best = max(best, self.ench_sum("comrade_guard"))
        r *= (1 - k) * (1 - best)
        v = self.ench_sum("hedgehog")
        if v and attacker is not None and not ranged and r > 0.5:
            self.deal_raw(attacker, r * v, "physical")
        return r
    Game.mitigate_damage = mitigate_damage

    # ================================================================ silahlar
    _prof = Game.weapon_profile

    def weapon_profile(self, it, s):
        st = _prof(self, it, s)
        e = ench_of(s)
        if not e:
            return st

        def v(k):
            return value(k, e[k]) if k in e else 0
        st["damage"] *= 1 + v("keen_edge") + v("tight_string")
        st["pen"] += v("armor_split") + v("anvil_blow")
        st["reach"] = st.get("reach", 0) + 40 * v("long_arm") + 40 * v("crane_neck")
        st["cd"] = max(0.12, st["cd"] * (1 - v("quick_load") - v("swift_tongue")))
        if v("lead_foot"):
            st["procs"].append(("slow", v("lead_foot"), 0.4, 2.0))
        if v("feather_blade"):
            st["weight"] *= 1 - v("feather_blade")
        st["ench"] = dict(e)
        return st
    Game.weapon_profile = weapon_profile

    def rainy(self):
        return not getattr(self, "depth", 0) and getattr(self.health, "rain", 0) > 0.05
    _hit = Game.hit_target

    def hit_target(self, tgt, st, fx=None):
        e = st.get("ench")
        if not e or not getattr(tgt, "alive", False) or st.get("spell"):
            return _hit(self, tgt, st, fx)
        EN.ensure(tgt)
        kd = str(getattr(tgt, "kind", ""))
        tags = getattr(tgt, "tags110", ())
        boss = getattr(tgt, "is_boss", False)
        m = 0.0
        if "grave_ward" in e and any(t in tags for t in UNDEAD):
            m += value("grave_ward", e["grave_ward"])
        if "bug_crush" in e and any(b in kd for b in BUGS):
            m += value("bug_crush", e["bug_crush"])
            self.enemy_status(tgt, "slow", 1.0, 0.35, 1.5)
        if "shark_tooth" in e and (any(b in kd for b in SEA) or S.of(tgt).has("wet")):
            m += value("shark_tooth", e["shark_tooth"])
        if "giant_fell" in e and (boss or getattr(tgt, "radius", 10) >= 16):
            m += value("giant_fell", e["giant_fell"])
        if "last_verdict" in e:
            mx = getattr(tgt, "max_hp", None) or (tgt.spec.get("hp", tgt.hp) if hasattr(tgt, "spec") else tgt.hp)
            if tgt.hp < mx * 0.35:
                m += value("last_verdict", e["last_verdict"])
        if "shadow_cut" in e and self.cond24(("behind", 2.0), tgt, st) > 1:
            m += value("shadow_cut", e["shadow_cut"])
        if m:
            st = dict(st, damage=st["damage"] * (1 + m))
        r = _hit(self, tgt, st, fx)
        if "ram_head" in e and tgt.alive:
            self._knockback(tgt, value("ram_head", e["ram_head"]))
        if "storm_call" in e and tgt.alive and rainy(self) and self.rng.random() < 0.3:
            self.fx("magic", tgt.x, tgt.y, 1.6)
            self.deal_raw(tgt, E["storm_call"][4], "lightning")
        if r and "looter" in e and not boss and self.rng.random() < value("looter", e["looter"]):
            sp = getattr(tgt, "spec", {}) or {}
            d = sp.get("drops") or sp.get("loot") or {}
            names = [k for k in d if k in ITEMS] if isinstance(d, dict) else [q[0] for q in d if q and q[0] in ITEMS]
            if names:
                self.drop_items({self.rng.choice(names): 1}, tgt.x, tgt.y)
        return r
    Game.hit_target = hit_target
    if not hasattr(Game, "cond24"):
        def cond24(self, when, tgt, st):
            return 1.0
        Game.cond24 = cond24

    _try = Game.try_weapon_attack

    def try_weapon_attack(self, mult=1.0, mode="normal"):
        it, s = self.weapon()
        e = ench_of(s) if it else {}
        info = ITEMS.get(it, {}) if it else {}
        if not e or info.get("ranged") or not self.st110.can_act():
            return _try(self, mult, mode)
        st = weapon_profile(self, it, s)
        main = self.melee_target(st["reach"])
        r = _try(self, mult, mode)
        p = self.player
        if "whirlwind" in e and mode == "charged":
            a = self.atk110
            if a["special_cd"].get("whirl43", 0) <= 0:
                a["special_cd"]["whirl43"] = E["whirlwind"][4]
                for q in self._hostiles(p.x, p.y, st["reach"] + 48):
                    self.hit_target(q, dict(st, damage=st["damage"] * 1.2))
                self.floater(p.x, p.y + 48, "Kasırga Dönüşü")
                self.fx("wind", p.x, p.y, 1.4)
        if main is None or mode != "normal":
            return r
        side = value("half_moon", e["half_moon"]) if "half_moon" in e else 0
        side += value("threshing_wind", e["threshing_wind"]) if "threshing_wind" in e else 0
        if side:
            for q in self._arc_targets(st["reach"] + 6, 0.0):
                if q is not main and q.alive:
                    self.hit_target(q, dict(st, damage=st["damage"] * side * mult))
                    break
        if "skewer" in e:
            fx, fy = p.facing
            for q in self._hostiles(p.x, p.y, st["reach"] + 60):
                dx, dy = q.x - p.x, q.y - p.y
                if q is not main and q.alive and dx * fx + dy * fy > 0 and abs(dx * fy - dy * fx) < 14 + q.radius:
                    self.hit_target(q, dict(st, damage=st["damage"] * E["skewer"][4] * mult))
                    break
        return r
    Game.try_weapon_attack = try_weapon_attack

    _fire = Game.fire_v110

    def fire_v110(self, it, s, st, mult=1.0, mode="normal", spread=0, pierce=0, burst=0, ret=False):
        e = ench_of(s)
        if not e:
            return _fire(self, it, s, st, mult, mode, spread, pierce, burst, ret)
        info = ITEMS[it]
        if "punch_hole" in e:
            pierce += 1
        if "loyal_spear" in e and info.get("sub") == "javelin":
            ret = True
        ammo = self.ammo_for(info)[0]
        n0, have = len(self.projectiles), self.inventory.count(ammo) if ammo else 0
        triple = "triple_load" in e and not spread and not burst
        r = _fire(self, it, s, st, mult, mode, spread, pierce, burst, ret)
        new = self.projectiles[n0:]
        if ammo and "stingy_quiver" in e and have > self.inventory.count(ammo) and \
                self.rng.random() < value("stingy_quiver", e["stingy_quiver"]):
            self.inventory.add(ammo, have - self.inventory.count(ammo))
        if "wind_arrow" in e:
            for pr in new:
                pr["knock"] = pr.get("knock", 0) + value("wind_arrow", e["wind_arrow"])
        if triple and new:
            for ang in (-0.16, 0.16):
                q = self._proj()
                q.update(new[0])
                ca, sa = math.cos(ang), math.sin(ang)
                q["vx"], q["vy"] = new[0]["vx"] * ca - new[0]["vy"] * sa, new[0]["vx"] * sa + new[0]["vy"] * ca
                q["hit"] = []
                q["st"] = dict(new[0]["st"], damage=new[0]["st"]["damage"] * E["triple_load"][4])
                q["drop"] = None
                self.projectiles.append(q)
        if ret and "loyal_spear" in e:
            for pr in new:
                pr["loyal"] = value("loyal_spear", e["loyal_spear"])
        return r
    Game.fire_v110 = fire_v110

    # ================================================================ büyü ve asa
    _ss = Game.spell_stats

    def spell_stats(self, sid):
        out = _ss(self, sid)
        k = 1 - min(0.5, self.ench_sum("clear_mind") + held(self, "swift_tongue"))
        out["cd"] *= k
        w = held(self, "wide_ring")
        if w:
            out["r"] = out["r"] * (1 + w)
            out["range"] = out["range"] * (1 + w * 0.5)
        return out
    Game.spell_stats = spell_stats
    _cs = Game.cast_spell

    def cast_spell(self, slot=None, sid=None):
        r = _cs(self, slot, sid)
        if r:
            self.add_magic_xp(0.6)
        return r
    Game.cast_spell = cast_spell

    # ================================================================ toplama, kazma, kesme
    _hr = Game._hit_resource

    def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
        r = _hr(self, obj, needed, allow_hand, wrong_msg)
        if r and self.rng.random() < (held(self, "mole_claw") if needed == "pickaxe" else held(self, "lumber_arm")) * 1.3:
            obj["hp"] -= max(1, self._tool_power(needed)[0])
        return r
    Game._hit_resource = _hit_resource
    _roll = Game._roll

    def _roll43(self, spec):
        out = _roll(self, spec)
        t = spec.get("type")
        rnd = self.rng.random
        if t in ("tree", "log") and out:
            v = held(self, "lush_forest")
            if v and rnd() < v:
                k0 = next(iter(out))
                out[k0] += 1 + self.rng.randrange(2)
        elif t == "ore" and out:
            v = held(self, "rich_vein")
            if v and rnd() < v:
                k0 = next(iter(out))
                out[k0] += 1
        if t in ("rock", "ore") and held(self, "fine_work"):
            for i, (p, n) in spec.get("bonus", {}).items():
                out[i] = max(out.get(i, 0), n)
            for i in out:
                if i in ("crystal_shard", "ice", "glass", "prism"):
                    out[i] *= 2
        return out
    Game._roll = _roll43
    _int = Game.interact

    def interact(self):
        r = _int(self)
        p = self.player
        if p.action_cd > 0:
            k = 0.0
            if not self.current_tool():
                k += self.ench_sum("quick_hand")
            if self.ench_sum("deep_master") and self.liquid_here():
                k += self.ench_sum("deep_master")
            if k:
                p.action_cd *= 1 - min(0.5, k)
        return r
    Game.interact = interact

    _ct = Game.craft_time

    def craft_time(self, r):
        return _ct(self, r) * (1 - self.ench_sum("master_hand"))
    Game.craft_time = craft_time
    _crafted = Game.v1035_crafted

    def v1035_crafted(self, r):
        x = _crafted(self, r)
        v = self.ench_sum("thrifty_hand")
        if v and not self.rules["creative"] and self.rng.random() < v:
            k = self.rng.choice(list(r["needs"]))
            if not k.startswith("any_"):
                self.give({k: 1})
                self.floater(self.player.x, self.player.y + 40, "Tutumlu El")
        return x
    Game.v1035_crafted = v1035_crafted

    # ================================================================ yürüyüş, nefes, iyileşme
    _mv = Game.move_bonus

    def move_bonus(self):
        m = _mv(self)
        if self.mount is None and self.boat is None:
            from ..biomes import TILE_INFO, MARSH, MUD, SNOW, SAND
            p = self.player
            t = self.world.tile_at(int(p.x // TILE), int(p.y // TILE))
            k = TILE_INFO.get(t, TILE_INFO[3])[3]
            if t in (MARSH, MUD, SNOW) and k < 1 and self.ench_sum("reed_step"):
                m = (1 + m) / k - 1
            elif t == SAND and self.ench_sum("desert_wind"):
                m = (1 + m) / min(1.0, k) * (1 + E["desert_wind"][4]) - 1
        return m
    Game.move_bonus = move_bonus
    _bd = Game.breath_drain

    def breath_drain(self, li):
        return _bd(self, li) * (1 - self.ench_sum("fish_breath"))
    Game.breath_drain = breath_drain

    _us = Game._update_survival

    def _update_survival(self, dt):
        v = self.ench_sum("healing_stitch")
        if v:
            for c in self.health.conditions.values():
                if isinstance(c.get("t"), (int, float)):
                    c["t"] -= dt * v
        if self.ench_sum("ice_trail") and not self.dead and self.boat is None and self.mount is None:
            freeze(self)
        return _us(self, dt)
    Game._update_survival = _update_survival

    def freeze(self):
        from ..v1042.uniq import lay
        from ..biomes import WATER, DEEP, MARSH, ICE
        p = self.player
        tx, ty = int(p.x // TILE), int((p.y - p.radius * 0.4) // TILE)
        fx, fy = p.facing
        cells = [c for c in ((tx, ty), (tx + int(fx), ty + int(fy))) if self.world.tile_at(*c) in (WATER, DEEP, MARSH)]
        if cells and p.moving:
            lay(self, cells, ICE, 4.0)

    # ================================================================ çiftçilik, olta
    _hv = Game.harvest

    def harvest(self, f, tool=None):
        v = held(self, "fertile_soil")
        crop = dict((f or {}).get("data") or {}).get("crop") if isinstance(f, dict) else None
        r = _hv(self, f, tool) if tool is not None else _hv(self, f)
        if r and v and crop and self.rng.random() < v:
            from ..farming import CROPS
            out = CROPS.get(crop, {}).get("item") or crop
            if out in ITEMS:
                self.give({out: 1})
        return r
    Game.harvest = harvest

    def rod(self):
        s = next((q for q in self.inventory.slots if q and q[0] in RODS), None)
        return ench_of(s) if s else {}
    _sf, _rl = Game.start_fishing, Game.reel

    def start_fishing(self):
        r = _sf(self)
        e = rod(self)
        if r and self.fishing and "sweet_bait" in e:
            self.fishing["t"] *= 1 - value("sweet_bait", e["sweet_bait"])
        return r

    def reel(self):
        from .. import fishing as FI
        e = rod(self)
        f = self.fishing
        if not f or f["state"] != "bite" or not e:
            return _rl(self)
        n0 = (self.stats.get("fish", 0) if isinstance(getattr(self, "stats", None), dict) else 0)
        luck = value("sea_luck", e["sea_luck"]) if "sea_luck" in e else 0
        old = FI.RARITY_W
        if luck:
            FI.RARITY_W = (old[0],) + tuple(w * (1 + luck * 2) for w in old[1:])
        try:
            r = _rl(self)
        finally:
            FI.RARITY_W = old
        got = (self.stats.get("fish", 0) if isinstance(getattr(self, "stats", None), dict) else 0) > n0
        if got:
            p = self.player
            if luck and self.rng.random() < luck * 0.5:
                self.give({self.rng.choice(("pearl", "seashell", "coin", "ancient_coin", "rope")): 1}, p.x, p.y)
                self.floater(p.x, p.y + 44, "Deniz Kısmeti")
            if "double_catch" in e and self.rng.random() < value("double_catch", e["double_catch"]):
                fid = next((s[0] for s in reversed(self.inventory.slots) if s and s[0].startswith("fish_")), None)
                if fid:
                    self.give({fid: 1}, p.x, p.y)
                    self.floater(p.x, p.y + 44, "Çifte Av")
        return r
    Game.start_fishing, Game.reel = start_fishing, reel

    # ================================================================ XP kaynakları
    _loot = Game._loot_animal

    def _loot_animal(self, a):
        r = _loot(self, a)
        if getattr(a, "part43", False):                          # bölünen balçığın parçası: deneyimi zinciri başlatan verir
            return r
        hp = (getattr(a, "spec", None) or {}).get("hp", 10)
        self.add_magic_xp(min(12.0, 1.0 + float(hp) / 14.0))
        return r
    Game._loot_animal = _loot_animal
    _bossd = Game.boss_defeated

    def boss_defeated(self, boss):
        r = _bossd(self, boss)
        self.add_magic_xp(160)
        return r
    Game.boss_defeated = boss_defeated
    _ore = Game._interact_ore
    GEM = {"coal": 0.6, "copper_ore": 0.6, "iron_ore": 0.9, "silver_ore": 1.2, "gold_ore": 1.5}

    def _interact_ore(self, obj, cx, cy):
        from ..ores import KIND_ORE
        k = str(obj["kind"])
        r = _ore(self, obj, cx, cy)
        if obj.get("hp", 1) <= 0:
            self.add_magic_xp(GEM.get(KIND_ORE.get(k), 4.0) * (3 if "big" in k or (obj.get("data") or {}).get("big") else 1))
        return r
    Game._interact_ore = _interact_ore

    # ================================================================ lanetler
    def curse_of(s, c):
        return bool(ench_of(s).get(c))
    _uneq, _eq = Game.unequip, Game.equip

    def unequip(self, slot):
        s = self.equipment.get(slot)
        if s and curse_of(s, "sticky_curse") and (len(s) < 3 or s[2] > 0) and not self.rules.get("creative"):
            self.msg("Yapışkan Lanet: bu parça kırılana dek çıkmaz.", 2.5)
            return False
        return _uneq(self, slot)

    def equip(self, inv_idx, target=None):
        s = self.inventory.slots[inv_idx] if 0 <= inv_idx < self.inventory.size else None
        t = target or (ITEMS.get(s[0], {}).get("slot") if s else None)
        w = self.equipment.get(t) if t else None
        if w and curse_of(w, "sticky_curse") and (len(w) < 3 or w[2] > 0) and not self.rules.get("creative"):
            self.msg("Yapışkan Lanet: bu parça kırılana dek çıkmaz.", 2.5)
            return False
        return _eq(self, inv_idx, target)
    Game.unequip, Game.equip = unequip, equip
    _dd = Game._drop_on_death

    def _drop_on_death(self):
        n = 0
        for box in (self.inventory.slots, self.kit.slots):
            for i, s in enumerate(box):
                if s and curse_of(s, "ash_curse"):
                    box[i] = None
                    n += 1
        for k, s in list(self.equipment.items()):
            if s and curse_of(s, "ash_curse"):
                self.equipment[k] = None
                n += 1
        r = _dd(self)
        if n:
            self.corpse_note = (getattr(self, "corpse_note", "") or "") + " Kül Laneti %d eşyanı yaktı." % n
        return r
    Game._drop_on_death = _drop_on_death
    _die = Game._die

    def _die43(self):
        q = self.magic_xp()
        tot = q["xp"] + sum(lvl_need(i) for i in range(q["lv"]))
        q["lv"], q["xp"] = 0, 0.0
        left = tot * 0.5
        while left >= lvl_need(q["lv"]):
            left -= lvl_need(q["lv"])
            q["lv"] += 1
        q["xp"] = left
        return _die(self)
    Game._die = _die43

    # ================================================================ kayıt
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        d["mxp"] = dict(self.magic_xp())
        return d

    def _load(q):
        try:
            return {"lv": max(0, int(q["lv"])), "xp": max(0.0, float(q["xp"]))}
        except (TypeError, KeyError, ValueError):
            return {"lv": 0, "xp": 0.0}

    def from_save(cls, data):
        g = _fs(cls, data)
        g.mxp = _load(data.get("mxp"))
        return g
    Game._to_save, Game.from_save = _to_save, classmethod(from_save)
    _new, _dump = Game._v110_new_guest, Game.guest_dump

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            self.mxp = _load((saved or {}).get("mxp"))
        _new(self, actor, saved)

    def guest_dump(self, actor):
        d = _dump(self, actor)
        with self.acting(actor):
            d["mxp"] = dict(self.magic_xp())
        return d
    Game._v110_new_guest, Game.guest_dump = _v110_new_guest, guest_dump


def _net():
    from ..net import sync43 as N

    @N.command("ench")
    def ench(g, k, i, eid):
        if k == "eq" and i in g.equipment or k == "inv" and 0 <= int(i) < g.inventory.size or \
                k == "kit" and 0 <= int(i) < len(g.kit.slots):
            return g.enchant((k, i if k == "eq" else int(i)), eid)
        return False

    def read(g):
        q = g.magic_xp()
        return [q["lv"], round(q["xp"], 1)]

    def write(g, v):
        if v:
            g.mxp = {"lv": int(v[0]), "xp": float(v[1])}
    N.state("mxp", read, write)


_net()


def loot_enchant(iid, rng, p=0.35, curse=0.10):
    """Sandıktan çıkan eşyaya basılı gelen büyü ve lanet: meta ya da None."""
    if kind_of(iid) is None:
        return None
    e = {}
    if rng.random() < p:
        opts = [k for k in E if fits(k, iid)]
        k = rng.choice(opts)
        e[k] = 1 + int(rng.random() < 0.35 and max_level(k, iid) > 1)
    if e and rng.random() < curse * 2.5:
        c = "sticky_curse" if ITEMS[iid].get("cat") == "armor" and rng.random() < 0.6 else "ash_curse"
        e[c] = 1
    if not e:
        return None
    from ..equipment import new_meta
    m = new_meta(iid, rng=rng) if ITEMS[iid].get("cat") in ("weapon", "armor") else {"r": 0, "lvl": 0, "tr": {}}
    m["ench"] = e
    if "secret_pocket" in e:
        m["storage"] = [None] * int(value("secret_pocket", e["secret_pocket"]))
    return m


def chest_gear(items, depth, rng, p=0.35):
    """Yeraltı ve tapınak sandığına, derinliğe uygun madenden büyülü (ara sıra lanetli) bir eşya koyar."""
    if None not in items or rng.random() > p:
        return
    from .metals import ORDER, PIECES
    i = min(len(ORDER) - 1, max(0, int(depth) - 1 + rng.randrange(2)))
    iid = "%s_%s" % (ORDER[i], rng.choice(list(PIECES)))
    m = loot_enchant(iid, rng, 1.0)
    if m:
        dur = m.get("md") or ITEMS[iid]["durability"]
        items[items.index(None)] = [iid, 1, int(dur * rng.uniform(0.5, 1.0)), m]
