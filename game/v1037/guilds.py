"""v1.0.0.3.7 — PDF v1.2.5 "Loncalar ve Uzmanlıklar": meslek dalları, uzmanlık ağaçları, meslek deneyimi ve
ustalık rütbeleri, loncalar ve lonca merkezleri, üyelik ve lonca rütbeleri, lonca görevleri, loncalar arası
ilişkiler, eğitim, mesleki avantajlar, meslekler arası sinerjiler, NPC lonca üyeleri, gizli loncalar, ödüller.

Bu sistem mevcut yetenek (game/skills.py), savaş, üretim, ticaret ve yerleşim sistemlerinin yerine geçmez; onların
üstünde birleştirici bir ilerleme katmanıdır. Deneyim oyunda yapılan gerçek işlerden gelir (istatistik kancaları),
aynı işin tekrarında azalır (günlük doygunluk). v1.1.0 savaş/büyü uzmanlıkları (v1.0.0.3.5) birleşince savaş ve
büyü meslekleri onların ağaçlarına bağlanacaktır; o zamana kadar kendi düğümleriyle çalışır."""

import math

from ..items import ITEMS

RANKS = ("Acemi", "Çırak", "Kalfa", "Uzman", "Usta", "Üstat")
RANK_XP = (0, 60, 180, 420, 900, 1800)
GUILD_RANKS = ("Aday", "Üye", "Kıdemli Üye", "Uzman", "Usta", "Lonca Temsilcisi", "Lonca Lideri")
GUILD_RANK_PTS = (0, 20, 60, 130, 240, 400, 650)

# meslek grupları (PDF §3) -> {kimlik: ad}
GROUPS = {
    "combat": ("Savaş Meslekleri", {"warrior": "Savaşçı", "guardian": "Muhafız", "weaponmaster": "Silah Ustası",
                                    "archer": "Okçu", "tracker": "İz Sürücü", "hunter_p": "Avcı",
                                    "monster_hunter": "Canavar Avcısı", "defender": "Savunma Uzmanı"}),
    "craft": ("Zanaatkârlık Meslekleri", {"blacksmith_p": "Demirci", "carpenter_p": "Marangoz",
                                          "armorer": "Zırh Ustası", "weaponsmith": "Silah Ustası (Zanaat)",
                                          "leatherworker": "Derici", "tailor_p": "Terzi", "jeweler_p": "Mücevher Ustası",
                                          "mason_p": "Taş Ustası", "mechanic": "Mekanik Zanaatkâr",
                                          "crystalsmith": "Kristal İşleyicisi"}),
    "nature": ("Doğa ve Yaşam Meslekleri", {"farmer_p": "Çiftçi", "gardener": "Bahçıvan", "breeder": "Hayvan Yetiştiricisi",
                                            "fisher_p": "Balıkçı", "huntsman": "Avcı (Doğa)", "botanist": "Bitki Uzmanı",
                                            "naturalist": "Doğa Araştırmacısı", "cook_p": "Aşçı",
                                            "herbalist": "Şifalı Bitki Toplayıcısı"}),
    "explore": ("Keşif ve Araştırma Meslekleri", {"explorer": "Kaşif", "archaeologist_p": "Arkeolog",
                                                  "cartographer": "Haritacı", "miner_p": "Madenci",
                                                  "spelunker": "Mağara Araştırmacısı", "historian": "Tarihçi",
                                                  "collector": "Koleksiyoncu", "researcher": "Araştırmacı",
                                                  "epigraphist": "Kadim Yazıt Uzmanı"}),
    "trade": ("Ticaret ve Yerleşim Meslekleri", {"merchant_p": "Tüccar", "caravaneer": "Kervan Yöneticisi",
                                                 "logistician": "Lojistik Uzmanı", "steward": "Yerleşim Yöneticisi",
                                                 "warden": "Depo Sorumlusu", "marketeer": "Pazar İşletmecisi",
                                                 "diplomat": "Diplomat", "quartermaster": "Kaynak Yöneticisi"}),
    "magic": ("Büyü ve Gizem Meslekleri", {"mage": "Büyücü", "witch": "Cadı", "alchemist_p": "Simyacı",
                                           "ritualist": "Ritüel Uzmanı", "runesmith": "Rün Ustası",
                                           "crystal_mage": "Kristal Büyücüsü", "elementalist": "Element Uzmanı",
                                           "spirit_seeker": "Ruh Araştırmacısı", "beast_mage": "Büyülü Yaratık Uzmanı"}),
}
PROF_GROUP = {p: g for g, (_n, ps) in GROUPS.items() for p in ps}
PROF_NAME = {p: n for g, (_gn, ps) in GROUPS.items() for p, n in ps.items()}

# eylem (istatistik/olay) -> [(meslek, deneyim)]
XP_MAP = {
    "kills": [("warrior", 4), ("hunter_p", 2), ("monster_hunter", 1)], "boss": [("monster_hunter", 40),
                                                                                  ("warrior", 20)],
    "blocked": [("guardian", 3), ("defender", 3)], "shots": [("archer", 2)], "tracks": [("tracker", 3)],
    "crafted": [("blacksmith_p", 1), ("carpenter_p", 1)], "smelt": [("blacksmith_p", 3)],
    "craft_weapon": [("weaponsmith", 6), ("weaponmaster", 2)], "craft_armor": [("armorer", 6)],
    "craft_leather": [("leatherworker", 5)], "craft_cloth": [("tailor_p", 5)], "craft_jewel": [("jeweler_p", 7)],
    "craft_stone": [("mason_p", 3)], "craft_mech": [("mechanic", 6)], "craft_crystal": [("crystalsmith", 8)],
    "chop": [("carpenter_p", 1)], "mined": [("miner_p", 2)], "gathered": [("botanist", 1), ("herbalist", 1)],
    "planted": [("farmer_p", 2), ("gardener", 1)], "harvested": [("farmer_p", 3), ("gardener", 2)],
    "watered": [("gardener", 1)], "animal_products": [("breeder", 3)], "tamed": [("breeder", 10)],
    "fish": [("fisher_p", 4)], "dishes": [("cook_p", 4)], "distance": [("explorer", 0.02)],
    "artifacts": [("archaeologist_p", 8), ("historian", 4), ("collector", 3)], "digs": [("archaeologist_p", 3)],
    "camps": [("explorer", 4)], "map_marker": [("cartographer", 5)], "cave": [("spelunker", 5)],
    "journal": [("researcher", 3), ("naturalist", 2)], "inscription": [("epigraphist", 10), ("historian", 4)],
    "museum": [("collector", 6)],
    "sell": [("merchant_p", 1)], "trade_route": [("caravaneer", 15), ("logistician", 8)],
    "caravan": [("caravaneer", 6), ("logistician", 3)], "settlement": [("steward", 10), ("diplomat", 3)],
    "deposit": [("warden", 2), ("quartermaster", 2)], "market_buy": [("marketeer", 1)],
    "spell": [("mage", 3), ("elementalist", 2)], "potion": [("alchemist_p", 5), ("witch", 2)],
    "ritual": [("ritualist", 8), ("witch", 4)], "rune": [("runesmith", 8)], "crystal_spell": [("crystal_mage", 4)],
    "spirit": [("spirit_seeker", 6)], "magic_beast": [("beast_mage", 8)],
    # v1.0.0.3.5 savaş/büyü ustalık dallarından (game/v110/mastery.py) gelen deneyim
    "m_melee": [("warrior", 0.6), ("weaponmaster", 0.4)], "m_heavy": [("warrior", 0.6), ("weaponmaster", 0.6)],
    "m_light": [("warrior", 0.4), ("weaponmaster", 0.6)], "m_ranged": [("archer", 0.8), ("hunter_p", 0.3)],
    "m_defense": [("guardian", 0.8), ("defender", 0.6)], "m_shield": [("guardian", 1.0), ("defender", 0.4)],
    "m_elemental": [("elementalist", 1.0), ("mage", 0.6)], "m_support": [("mage", 0.8)],
    "m_spellblade": [("runesmith", 0.6), ("mage", 0.4)],
}
DAILY_SOFT = 60.0             # bir meslekte günde bu kadar deneyimden sonra kazanç azalır
REPEAT_DECAY = 0.985          # aynı eylem art arda yapıldıkça çarpan

# uzmanlık ağaçları (PDF §4): meslek grubu başına 6 düğüm; her düğüm bir rütbede açılır ve bir etki verir
TREES = {
    "craft": [("metal", "Metal İşleme", 1, "Eritme süresi %15 kısa", ("smelt_time", 0.85)),
              ("alloy", "Alaşım Üretimi", 2, "Alaşımda %20 fazladan ürün şansı", ("alloy_bonus", 0.2)),
              ("weapon", "Silah Geliştirme", 2, "Silah geliştirme maliyeti %15 az", ("upg_cost", 0.85)),
              ("armor", "Zırh Geliştirme", 3, "Zırh dayanıklılığı %15 fazla", ("armor_dur", 1.15)),
              ("durable", "Dayanıklılık Artırma", 3, "Üretilen aletler %20 dayanıklı", ("tool_dur", 1.2)),
              ("rare", "Nadir Malzeme İşleme", 4, "Kristal ve yıldız alaşımı tarifleri", ("rare_recipes", 1))],
    "magic": [("brew", "İksir Hazırlama", 1, "İksir süresi %20 uzun", ("potion_time", 1.2)),
              ("antidote", "Zehir ve Panzehir", 2, "Zehir hasarı %25 az", ("poison_res", 0.75)),
              ("heal", "Şifa Karışımları", 2, "Şifa eşyaları %20 fazla iyileştirir", ("heal_mult", 1.2)),
              ("control", "Büyü Kontrolü", 3, "Mana harcaması %15 az", ("mana_cost", 0.85)),
              ("efficiency", "Mana Verimliliği", 3, "Mana yenilenmesi %25 hızlı", ("mana_regen", 1.25)),
              ("ancient", "Kadim Büyü Araştırması", 5, "Gizli büyü kitapları bulunabilir", ("ancient_magic", 1))],
    "explore": [("mapping", "Harita Çıkarma", 1, "Haritada %25 daha geniş alan açılır", ("reveal", 1.25)),
                ("hidden", "Gizli Alan Bulma", 2, "Gizli odalar haritada işaretlenir", ("hidden", 1)),
                ("danger", "Tehlike Tespiti", 2, "Tehlikeli bölge uyarısı erken gelir", ("danger_warn", 1)),
                ("ruins", "Kadim Yapı Keşfi", 3, "Kazılardan %20 fazla eser", ("dig_bonus", 0.2)),
                ("rare_res", "Nadir Kaynak Bulma", 3, "Nadir cevher şansı %15 fazla", ("rare_ore", 1.15)),
                ("survive", "Uzak Bölgelerde Hayatta Kalma", 4, "Uzak biyomlarda açlık %15 yavaş",
                 ("far_hunger", 0.85))],
    "trade": [("haggle", "Pazarlık", 1, "Alışta %4 indirim", ("buy_disc", 0.04)),
              ("appraise", "Ürün Değerlendirme", 2, "Satışta %6 fazla kazanç", ("sell_bonus", 0.06)),
              ("caravan", "Kervan Yönetimi", 2, "Kervan güvenliği %10 fazla", ("caravan_safe", 0.1)),
              ("routes", "Ticaret Rotası Optimizasyonu", 3, "Rotalar %15 hızlı", ("route_speed", 1.15)),
              ("rare_trade", "Nadir Ürün Ticareti", 4, "Nadir eşya tüccarlarıyla özel anlaşma", ("rare_deals", 1)),
              ("regional", "Bölgesel Pazar Uzmanlığı", 5, "Bölge ürünlerinde %10 indirim", ("regional_disc", 0.1))],
    "nature": [("yield", "Ürün Verimi", 1, "Hasatta %15 fazla ürün", ("harvest", 1.15)),
               ("quality", "Ürün Kalitesi", 2, "Yemekler %15 daha doyurucu", ("food_mult", 1.15)),
               ("rare_fish", "Nadir Balık", 2, "Nadir balık şansı %20 fazla", ("rare_fish", 1.2)),
               ("tracks", "İz Takibi", 3, "Yaratık izleri haritada görünür", ("tracks", 1)),
               ("herbs", "Bitki Bilgisi", 3, "Toplamada %20 fazladan bitki", ("herb_bonus", 0.2)),
               ("breed", "Hayvan Yetiştirme", 4, "Evcil hayvanlar %25 hızlı büyür", ("breed_speed", 1.25))],
    "combat": [("blade", "Kılıç Ustalığı", 1, "Yakın dövüş hasarı %8 fazla", ("melee", 1.08)),
               ("block", "Savunma Duruşu", 2, "Kalkanla %10 daha fazla engelleme", ("block", 1.1)),
               ("bow", "Keskin Nişan", 2, "Uzak saldırı hasarı %10 fazla", ("ranged", 1.1)),
               ("hunt", "Canavar Bilgisi", 3, "Bosslara %10 fazla hasar", ("boss_dmg", 1.1)),
               ("track", "İz Sürme", 3, "Avlar daha geç fark eder", ("stealth", 0.85)),
               ("guard", "Koruyucu", 4, "Yerleşim savunmasına +15", ("settle_def", 15))],
}
# meslekler arası sinerjiler (PDF §14)
SYNERGIES = [
    (("miner_p", "blacksmith_p"), "Özel Alaşımlar", "Eritmede %20 fazladan külçe şansı", ("alloy_bonus", 0.2)),
    (("farmer_p", "alchemist_p"), "Nadir Bitkisel İksirler", "Bitkisel iksir tarifleri ucuzlar",
     ("herbal_potions", 1)),
    (("archaeologist_p", "mage"), "Kadim Büyü Araştırmaları", "Kazılarda büyü parşömeni çıkabilir",
     ("ancient_scrolls", 1)),
    (("merchant_p", "explorer"), "Yeni Pazar Keşifleri", "Yeni keşfedilen köylerde %10 indirim",
     ("new_market", 0.1)),
    (("hunter_p", "leatherworker"), "Gelişmiş Deri Ekipman", "Deri işlemede %25 fazladan deri", ("leather", 1.25)),
    (("fisher_p", "cook_p"), "Özel Balık Tarifleri", "Balık yemekleri %25 daha doyurucu", ("fish_food", 1.25)),
    (("witch", "botanist"), "Gelişmiş Ritüel Malzemeleri", "Toplamada ritüel otu bulunabilir", ("ritual_herb", 1)),
    (("crystalsmith", "mage"), "Kristal Odaklı Büyülü Eşyalar", "Kristal eşyalar %15 güçlü", ("crystal_power",
                                                                                         1.15)),
]
# loncalar (PDF §6) ve gizli loncalar (§16)
GUILDS = {
    "warriors": ("Savaşçılar Loncası", "combat", "kills", "Savaş görevleri ve boss avları."),
    "adventurers": ("Maceracılar Loncası", "explore", "camps", "Uzak bölgelere seferler."),
    "smiths": ("Demirciler Loncası", "craft", "smelt", "Metal işleme ve alaşım ustalığı."),
    "traders": ("Tüccarlar Loncası", "trade", "sell", "Ticaret ve teslimat başarısı."),
    "explorers": ("Kaşifler Loncası", "explore", "distance", "Harita ve keşif."),
    "archaeologists": ("Arkeologlar Birliği", "explore", "artifacts", "Kazı ve eser araştırması."),
    "alchemists": ("Simyacılar Loncası", "magic", "potion", "Üretim ve araştırma."),
    "academy": ("Büyücüler Akademisi", "magic", "spell", "Büyü kontrolü ve element bilgisi."),
    "coven": ("Cadılar Meclisi", "magic", "ritual", "Ritüeller ve bitki bilgisi."),
    "hunters": ("Avcılar Loncası", "combat", "kills", "İz sürme ve av."),
    "fishers": ("Balıkçılar Birliği", "nature", "fish", "Balıkçılık ve su yaşamı."),
    "artisans": ("Zanaatkârlar Birliği", "craft", "crafted", "Her türlü zanaat."),
    "naturalists": ("Doğa Araştırmacıları Birliği", "nature", "gathered", "Ekoloji ve bitki bilgisi."),
}
SECRET = {
    "cartographers": ("Kadim Haritacılar", "explore", "Kadim harita parçalarını birleştirenler.", "map_marker", 8),
    "crystal_keepers": ("Kristal Muhafızları", "magic", "Kristal mağaralarının bekçileri.", "craft_crystal", 3),
    "lost_alchemists": ("Kayıp Simyacılar", "magic", "Unutulmuş formülleri arayanlar.", "potion", 25),
    "night_seekers": ("Gece Araştırmacıları", "explore", "Geceleri ortaya çıkan sırların peşinde.", "cave", 6),
    "spirit_guides": ("Ruh Rehberleri", "magic", "Ruhlarla konuşanlar.", "spirit", 3),
    "archive_keepers": ("Yasak Arşiv Koruyucuları", "explore", "Yasak yazıtları saklayanlar.", "inscription", 3),
    "stargazers": ("Yıldız Gözlemcileri", "explore", "Yıldız taşının izini sürenler.", "starstone", 1),
    "forgotten_crafters": ("Unutulmuş Zanaatkârlar", "craft", "Kadim tekniklerin son ustaları.", "artifacts", 10),
}
# lonca ilişkileri (PDF §11): (a, b) -> ilişki (iş birliği / rekabet)
RELATIONS = {("smiths", "traders"): "İş birliği", ("alchemists", "naturalists"): "Ortak araştırma",
             ("explorers", "archaeologists"): "Bilgi alışverişi", ("traders", "adventurers"): "Ticari ortaklık",
             ("academy", "coven"): "Rekabet", ("warriors", "hunters"): "Uzmanlık paylaşımı",
             ("smiths", "artisans"): "Tarihsel anlaşmazlık"}
# lonca görev türleri (PDF §10)
QUEST_TYPES = {
    "gather": ("Kaynak toplama", ["wood", "stone", "fiber", "flower", "mushroom", "clay"]),
    "craft": ("Ürün üretme", ["rope", "bandage", "torch", "iron_ingot", "leather", "cloth"]),
    "order": ("Sipariş hazırlama", ["cooked_meat", "bread", "health_potion", "arrow"]),
    "hunt": ("Düşman avlama", ["kills"]), "boss": ("Boss yenme", ["boss"]),
    "explore": ("Bölge keşfetme", ["distance"]), "relic": ("Kadim eser bulma", ["artifacts"]),
    "escort": ("Kervan koruma", ["caravan"]), "deliver": ("Ticaret teslimatı", ["sell"]),
    "research": ("Büyü araştırması", ["spell"]), "ritual": ("Ritüel hazırlama", ["potion"]),
    "creature": ("Özel yaratık araştırması", ["journal"]), "help": ("Yerleşime yardım etme", ["settlement"]),
}
GUILD_QUESTS = {"warriors": ["hunt", "boss", "escort"], "adventurers": ["explore", "relic", "hunt"],
                "smiths": ["craft", "order", "gather"], "traders": ["deliver", "escort", "order"],
                "explorers": ["explore", "creature", "gather"], "archaeologists": ["relic", "explore", "research"],
                "alchemists": ["ritual", "gather", "order"], "academy": ["research", "creature", "relic"],
                "coven": ["ritual", "gather", "creature"], "hunters": ["hunt", "creature", "gather"],
                "fishers": ["order", "gather", "help"], "artisans": ["craft", "order", "help"],
                "naturalists": ["gather", "creature", "explore"]}
# ödüller (PDF §17): lonca rütbesine göre
REWARDS = {1: ("badge", "Lonca Rozeti"), 2: ("title", "Kıdemli unvanı"), 3: ("recipe", "Özel tarif"),
           4: ("tool", "Mesleğe özgü alet"), 5: ("cosmetic", "Lonca kıyafeti"), 6: ("title", "Lider unvanı")}
GUILD_REWARD_ITEMS = {"warriors": "steel_ingot", "adventurers": "camp_kit", "smiths": "steel_ingot",
                      "traders": "saddle", "explorers": "camp_kit", "archaeologists": "relic",
                      "alchemists": "health_potion", "academy": "crystal_shard", "coven": "herbal_remedy",
                      "hunters": "arrow", "fishers": "fine_rod", "artisans": "gear", "naturalists": "seed_pouch"}


def rank_of(xp):
    r = 0
    for i, t in enumerate(RANK_XP):
        if xp >= t:
            r = i
    return r


def guild_rank_of(pts):
    r = 0
    for i, t in enumerate(GUILD_RANK_PTS):
        if pts >= t:
            r = i
    return r


class GuildMixin:
    def _guild_init(self, data):
        data = data or {}
        self.prof = {"xp": {k: float(v) for k, v in (data.get("xp") or {}).items() if k in PROF_NAME},
                     "day": {}, "dayn": int(data.get("dayn", -1)), "nodes": list(data.get("nodes") or []),
                     "active": list(data.get("active") or [])[:3],
                     "guilds": {k: v for k, v in (data.get("guilds") or {}).items() if k in GUILDS or k in SECRET},
                     "found": list(data.get("found") or []), "quests": list(data.get("quests") or []),
                     "rewards": list(data.get("rewards") or []), "titles": list(data.get("titles") or []),
                     "rel": {k: float(v) for k, v in (data.get("rel") or {}).items()},
                     "trained": list(data.get("trained") or []), "last": {}, "rep_n": {},
                     "counts": dict(data.get("counts") or {}), "toggle": dict(data.get("toggle") or {})}
        self._g_t = 0.0

    def _guild_dump(self):
        p = self.prof
        return {k: p[k] for k in ("xp", "dayn", "nodes", "active", "guilds", "found", "quests", "rewards", "titles",
                                  "rel", "trained", "counts", "toggle")}

    # ---------------------------------------------------------------------- deneyim
    def guild_xp_event(self, key, n=1):
        """Bir eylem/istatistik meslek deneyimi verir; tekrarlanan eylemde ve günlük doygunlukta azalır."""
        if not hasattr(self, "prof"):
            return
        p = self.prof
        if p["dayn"] != self.day:
            p["dayn"] = self.day
            p["day"] = {}
            p["rep_n"] = {}
        p["counts"][key] = p["counts"].get(key, 0) + n
        rep = p["rep_n"].get(key, 0)
        p["rep_n"][key] = rep + n
        decay = REPEAT_DECAY ** min(200, rep)
        for prof, xp in XP_MAP.get(key, ()):
            gained_today = p["day"].get(prof, 0.0)
            soft = 1.0 if gained_today < DAILY_SOFT else max(0.15, DAILY_SOFT / gained_today)
            k = 1.0 + (0.25 if prof in p["active"] else 0.0)
            amt = xp * n * decay * soft * k
            if amt <= 0:
                continue
            before = rank_of(p["xp"].get(prof, 0.0))
            p["xp"][prof] = p["xp"].get(prof, 0.0) + amt
            p["day"][prof] = gained_today + amt
            after = rank_of(p["xp"][prof])
            if after > before:
                self.msg("%s mesleğinde yeni rütbe: %s" % (PROF_NAME[prof], RANKS[after]), 3.5)
                self.journal_event("%s: %s" % (PROF_NAME[prof], RANKS[after]))
                self.sound("victory")
        for gid, g in p["guilds"].items():
            spec = GUILDS.get(gid)
            if spec and spec[2] == key:
                g["pts"] = g.get("pts", 0) + 0.5 * n * decay
                self._guild_rank_check(gid)
        for sid, (name, grp, desc, trig, need) in SECRET.items():
            if sid not in p["found"] and p["counts"].get(trig, 0) >= need:
                p["found"].append(sid)
                self.msg("Gizli bir topluluk seni fark etti: %s" % name, 4)
                self.journal_event("Gizli lonca keşfedildi: %s" % name)
        self._guild_quest_progress(key, n)

    def prof_xp(self, prof):
        return self.prof["xp"].get(prof, 0.0)

    def prof_rank(self, prof):
        return rank_of(self.prof_xp(prof))

    def group_rank(self, grp):
        ps = GROUPS[grp][1]
        return max([self.prof_rank(p) for p in ps] + [0])

    def prof_set_active(self, prof):
        """Odak meslekler (en çok 3): bu mesleklerde %25 fazla deneyim. Oyuncu tek mesleğe kilitlenmez."""
        a = self.prof["active"]
        if prof in a:
            a.remove(prof)
            return True
        if len(a) >= 3:
            return False
        a.append(prof)
        return True

    # ---------------------------------------------------------------------- uzmanlık ağacı
    def tree_nodes(self, grp):
        out = []
        r = self.group_rank(grp)
        for nid, name, need, desc, eff in TREES[grp]:
            key = "%s.%s" % (grp, nid)
            out.append({"key": key, "name": name, "rank": need, "desc": desc, "eff": eff,
                        "open": key in self.prof["nodes"], "can": r >= need and key not in self.prof["nodes"]})
        return out

    def tree_unlock(self, key):
        grp, nid = key.split(".", 1)
        for n in self.tree_nodes(grp):
            if n["key"] == key:
                if not n["can"] and not self.rules.get("creative"):
                    return False, "%s rütbesi gerekli." % RANKS[n["rank"]]
                if key not in self.prof["nodes"]:
                    self.prof["nodes"].append(key)
                self.msg("Uzmanlık açıldı: %s" % n["name"], 3)
                return True, n["name"]
        return False, ""

    def tree_toggle(self, key):
        """Yaratıcı modda uzmanlıklar açılıp kapatılabilir (test için)."""
        if not self.rules.get("creative"):
            return False
        if key in self.prof["nodes"]:
            self.prof["nodes"].remove(key)
        else:
            self.prof["nodes"].append(key)
        return True

    def spec_eff(self, name, default=1.0):
        """Açık uzmanlık ve sinerjilerin etkisi (çarpan ya da toplam)."""
        val = None
        for key in self.prof["nodes"]:
            grp, nid = key.split(".", 1)
            for n_ in TREES.get(grp, ()):
                if n_[0] == nid and n_[4][0] == name:
                    v = n_[4][1]
                    val = v if val is None else (val * v if isinstance(v, float) and v > 1 else val + v)
        for s in self.active_synergies():
            if s[3][0] == name:
                v = s[3][1]
                val = v if val is None else (val * v if v > 1 else val + v)
        return default if val is None else val

    def active_synergies(self):
        return [s for s in SYNERGIES if all(self.prof_rank(p) >= 2 for p in s[0])]

    # ---------------------------------------------------------------------- loncalar
    def guilds_known(self):
        """Dünyada bulunan loncalar: seed ve keşfedilen yerleşimlere göre (her dünyada hepsi olmaz)."""
        out = []
        import zlib
        nodes = sorted(self.setl["list"].values(), key=lambda r: r["id"]) if hasattr(self, "setl") else []
        for gid in GUILDS:
            h = zlib.crc32(("%d:%s" % (self.seed, gid)).encode()) & 0xFFFF
            present = h % 100 < 70 or gid in self.prof["guilds"]
            if not present:
                continue
            hq = None
            for rec in nodes:
                if (zlib.crc32(("%s:%s" % (rec["id"], gid)).encode()) & 0xFF) % 3 == 0 or rec["tier"] >= 4:
                    hq = rec
                    break
            if hq is None and nodes:
                hq = nodes[h % len(nodes)]
            out.append((gid, hq))
        for sid in self.prof["found"]:
            out.append((sid, None))
        return out

    def guild_join_check(self, gid):
        """Katılım koşulları: [(açıklama, sağlandı mı)]."""
        if gid in SECRET:
            return [("Gizli topluluk seni buldu", gid in self.prof["found"])]
        name, grp, key, _d = GUILDS[gid]
        hq = dict(self.guilds_known()).get(gid)
        out = [("%s alanında Çırak rütbesi" % GROUPS[grp][0], self.group_rank(grp) >= 1),
               ("Lonca merkezini bul (%s)" % (hq["name"] if hq else "henüz yok"), hq is not None),
               ("Ön görev: 10 kez %s" % _KEY_NAMES.get(key, key), self.prof["counts"].get(key, 0) >= 10)]
        if gid in ("academy", "coven", "archaeologists"):
            out.append(("Lonca sınavı: Kalfa rütbesi", self.group_rank(grp) >= 2))
        return out

    def guild_join(self, gid):
        if gid in self.prof["guilds"]:
            return False, "Zaten üyesin."
        chk = self.guild_join_check(gid)
        if not all(ok for _t, ok in chk) and not self.rules.get("creative"):
            return False, "Koşullar sağlanmadı."
        rival = [b for (a, b), rel in RELATIONS.items() if rel == "Rekabet" and a == gid] + \
                [a for (a, b), rel in RELATIONS.items() if rel == "Rekabet" and b == gid]
        self.prof["guilds"][gid] = {"pts": 0.0, "rank": 0, "day": self.day, "rewards": []}
        for r in rival:
            self.prof["rel"][r] = self.prof["rel"].get(r, 0.0) - 10      # rekabet: biraz soğuma, kilit yok
        nm = (GUILDS.get(gid) or SECRET.get(gid))[0]
        self.msg("%s üyesi oldun!" % nm, 3)
        self.journal_event("Loncaya katıldın: %s" % nm)
        return True, nm

    def guild_leave(self, gid):
        return self.prof["guilds"].pop(gid, None) is not None

    def _guild_rank_check(self, gid):
        g = self.prof["guilds"].get(gid)
        if not g:
            return
        r = guild_rank_of(g.get("pts", 0))
        if r > g.get("rank", 0):
            g["rank"] = r
            nm = (GUILDS.get(gid) or SECRET.get(gid))[0]
            self.msg("%s: yeni rütbe %s" % (nm, GUILD_RANKS[r]), 3.5)
            rw = REWARDS.get(r)
            if rw and rw[1] not in g["rewards"]:
                g["rewards"].append(rw[1])          # aynı ödül iki kez verilmez
                if rw[0] == "title":
                    self.prof["titles"].append("%s %s" % (nm, GUILD_RANKS[r]))
                elif rw[0] in ("tool", "recipe", "badge", "cosmetic"):
                    it = GUILD_REWARD_ITEMS.get(gid)
                    if it in ITEMS and self.inventory.can_add_all({it: 1}):
                        self.give({it: 1})

    # ---------------------------------------------------------------------- lonca görevleri
    def guild_quest_offers(self, gid):
        import random
        g = self.prof["guilds"].get(gid)
        if g is None:
            return []
        rng = random.Random(hash((self.seed, gid, self.day)) & 0xFFFFFFFF)
        out = []
        for i, qt in enumerate(GUILD_QUESTS.get(gid, ["gather", "craft"])):
            if qt == "boss" and g["rank"] < 2:
                continue                              # bazı görevler yalnız belirli rütbelerde
            title, targets = QUEST_TYPES[qt]
            tgt = rng.choice(targets)
            n = rng.randint(3, 8) * (1 + g["rank"] // 2) if tgt in ITEMS else rng.randint(2, 5)
            if tgt == "distance":
                n = 300 * (1 + g["rank"])
            if tgt == "boss":
                n = 1
            out.append({"gid": gid, "type": qt, "title": title, "target": tgt, "n": n, "prog": 0,
                        "pts": 8 + 4 * g["rank"], "coins": 10 + 6 * g["rank"], "key": "%s:%d:%d" % (gid, self.day, i),
                        "stage": 1, "stages": 2 if g["rank"] >= 3 else 1})
        return out

    def guild_quest_accept(self, q):
        if any(x["key"] == q["key"] for x in self.prof["quests"]):
            return False
        if len([x for x in self.prof["quests"] if not x.get("done")]) >= 4:
            return False
        q = dict(q)
        if q["target"] in ITEMS:
            q["prog"] = 0
        self.prof["quests"].append(q)
        return True

    def _guild_quest_progress(self, key, n):
        for q in self.prof["quests"]:
            if not q.get("done") and q["target"] == key:
                q["prog"] = min(q["n"], q["prog"] + n)

    def guild_quest_state(self, q):
        if q["target"] in ITEMS:
            have = self.inventory.count(q["target"])
            return "%s %d/%d" % (ITEMS[q["target"]]["name"], have, q["n"]), have >= q["n"]
        return "%s %d/%d" % (_KEY_NAMES.get(q["target"], q["target"]), int(q["prog"]), q["n"]), q["prog"] >= q["n"]

    def guild_quest_turn_in(self, idx):
        if idx >= len(self.prof["quests"]):
            return False, ""
        q = self.prof["quests"][idx]
        txt, ok = self.guild_quest_state(q)
        if q.get("done") or not ok:
            return False, txt
        if q["target"] in ITEMS:
            self.inventory.remove(q["target"], q["n"])
        if q["stage"] < q["stages"]:
            q["stage"] += 1
            q["prog"] = 0
            q["n"] = int(q["n"] * 1.5)
            return True, "Aşama %d/%d" % (q["stage"], q["stages"])
        q["done"] = True
        g = self.prof["guilds"].get(q["gid"])
        if g is not None:
            g["pts"] = g.get("pts", 0) + q["pts"]
            self._guild_rank_check(q["gid"])
        self.give({"coin": q["coins"]}) if "coin" in ITEMS else None
        for (a, b), _rel in RELATIONS.items():          # iş birliği yapan loncalarla ilişki ısınır
            if q["gid"] in (a, b):
                other = b if a == q["gid"] else a
                self.prof["rel"][other] = self.prof["rel"].get(other, 0.0) + 2
        grp = (GUILDS.get(q["gid"]) or SECRET.get(q["gid"]))[1]
        for p_ in list(GROUPS[grp][1])[:1]:
            self.prof["xp"][p_] = self.prof["xp"].get(p_, 0.0) + 15
        self.sound("victory")
        return True, "Görev tamamlandı: +%d lonca puanı, +%d Sikke" % (q["pts"], q["coins"])

    # ---------------------------------------------------------------------- eğitim
    TRAIN = {
        "book_smith": ("Demircilik Kitabı", "craft", "blacksmith_p", {"coin": 30}, 80),
        "mentor_alchemy": ("Usta Simyacı Dersi", "magic", "alchemist_p", {"coin": 40, "mushroom": 3}, 100),
        "scroll_map": ("Haritacılık Parşömeni", "explore", "cartographer", {"coin": 25, "fiber": 4}, 70),
        "academy_mage": ("Akademi Dersi", "magic", "mage", {"coin": 50}, 120),
        "guild_trade": ("Lonca Eğitmeni: Pazarlık", "trade", "merchant_p", {"coin": 30}, 90),
        "hunter_mentor": ("Avcı Ustası", "combat", "tracker", {"coin": 25, "raw_meat": 3}, 80),
        "inscription": ("Kadim Yazıt Çalışması", "explore", "epigraphist", {"ancient_coin": 2}, 120),
        "garden_class": ("Bahçıvanlık Kursu", "nature", "gardener", {"coin": 20, "seed_pouch": 1}, 70),
    }

    def train(self, tid):
        t = self.TRAIN.get(tid)
        if not t:
            return False, ""
        name, grp, prof, cost, xp = t
        cost = {k: v for k, v in cost.items() if k in ITEMS}
        lib = any("library" in {b.get("type") for b in r["buildings"].values()} or
                  any(b["type"] == "library" for b in r["buildings"].values()) for r in self.setl["list"].values())
        if lib:
            cost = {k: max(1, int(v * 0.8)) for k, v in cost.items()}        # kütüphane eğitimi ucuzlatır
        if not self.rules.get("creative"):
            if not self.inventory.has_all(cost):
                return False, "Eğitim için gerekenler eksik."
            for k, v in cost.items():
                self.inventory.remove(k, v)
        times = self.prof["trained"].count(tid)
        gain = xp * (0.6 ** times)
        self.prof["xp"][prof] = self.prof["xp"].get(prof, 0.0) + gain
        self.prof["trained"].append(tid)
        self.msg("%s tamamlandı: %s +%d deneyim" % (name, PROF_NAME[prof], gain), 3)
        return True, name

    # ---------------------------------------------------------------------- NPC lonca üyeleri
    def guild_npcs(self, gid):
        """Bu loncaya bağlı NPC'ler (yerleşimlerdeki ilgili meslekler; hafif simülasyon)."""
        want = {"smiths": ("smith", "miner"), "traders": ("merchant",), "alchemists": ("alchemist", "healer"),
                "hunters": ("hunter",), "fishers": ("fisher",), "artisans": ("crafter", "carpenter", "tailor",
                                                                             "tanner", "mason", "jeweler"),
                "warriors": ("guard",), "archaeologists": ("archaeologist",), "academy": ("librarian",),
                "explorers": ("hunter", "miner"), "naturalists": ("farmer", "healer"), "coven": ("healer",),
                "adventurers": ("guard", "hunter")}.get(gid, ())
        out = []
        for n in self.npcs.values():
            if n.prof in want:
                out.append(n)
        return out[:8]

    def update_guilds(self, dt):
        self._g_t = getattr(self, "_g_t", 0.0) - dt
        if self._g_t > 0:
            return
        self._g_t = 5.0
        st = getattr(self, "stats", {}) or {}
        last = self.prof["last"]
        for key in ("kills", "crafted", "fish", "dishes", "harvested", "planted", "watered", "artifacts", "digs",
                    "camps", "animal_products", "distance", "boat_distance"):
            v = float(st.get(key, 0.0))
            prev = last.get(key)
            last[key] = v
            if prev is not None and v > prev:
                self.guild_xp_event(key if key != "boat_distance" else "distance", v - prev)


_KEY_NAMES = {"kills": "canlı yenmek", "crafted": "üretim", "smelt": "eritme", "sell": "satış", "camps": "kamp",
              "distance": "keşif mesafesi", "artifacts": "eser bulmak", "potion": "iksir yapmak",
              "spell": "büyü yapmak", "ritual": "ritüel", "fish": "balık tutmak", "gathered": "toplama",
              "caravan": "kervan teslimatı", "settlement": "yerleşim talebi", "boss": "boss yenmek",
              "journal": "günlük kaydı", "map_marker": "harita işareti", "cave": "mağara keşfi"}
