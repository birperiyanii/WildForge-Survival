"""v0.5.0 başarımlar, istatistikler ve keşif ödülleri (Game'e ProgressMixin).

İstatistikler kalıcıdır (kayda yazılır) ve oyunun ilgili yerlerinden stat_add ile artırılır. Başarımlar 2 sn'de bir
denetlenir; açılınca mesaj, ses, günlük kaydı ve (varsa) ödül verilir. Ödüller: eşya, tarif, kozmetik (karakter
görünümü), harita bilgisi (çevre keşfi)."""

STAT_NAMES = {
    "best_life": ("En uzun yaşam (ölmeden)", "gün"), "distance": ("Kat edilen mesafe", "m"), "play_time": ("Oyun süresi", "dk"), "biomes": ("Keşfedilen biyom", ""),
    "gathered": ("Toplanan kaynak", ""), "crafted": ("Üretilen eşya", ""), "harvested": ("Hasat edilen ürün", ""),
    "planted": ("Ekilen tohum", ""), "fish": ("Yakalanan balık", ""), "artifacts": ("Bulunan eser", ""),
    "kills": ("Yenilen düşman/av", ""), "bosses": ("Yenilen boss", ""), "quests": ("Tamamlanan görev", ""),
    "village_levels": ("Köy gelişimi (seviye)", ""), "tamed": ("Evcilleştirilen canlı", ""),
    "animal_products": ("Çiftlik ürünü", ""), "dishes": ("Pişirilen yemek", ""), "digs": ("Tamamlanan kazı", ""),
    "camps": ("Kurulan kamp", ""), "events_joined": ("Katılınan etkinlik", ""), "boat_distance": ("Teknede mesafe", "m"),
    "built": ("İnşa edilen yapı", ""), "deaths": ("Ölüm", ""), "seasons": ("Geçen mevsim", ""),
    "displayed": ("Müzede sergilenen", ""), "tilled": ("Sürülen tarla", ""), "watered": ("Sulanan ürün", ""),
}
# başarımlar: kimlik -> (kategori, ad, açıklama, istatistik, eşik, ödül)
ACH = [
    ("explore_1", "Keşif", "İlk Adımlar", "3 biyom keşfet", "biomes", 3, {"items": {"berry": 5}}),
    ("explore_2", "Keşif", "Gezgin", "6 biyom keşfet", "biomes", 6, {"cosmetic": "hat_explorer", "reveal": 4}),
    ("explore_3", "Keşif", "Dünya Kâşifi", "10 biyom keşfet", "biomes", 10, {"items": {"fine_rod": 1}}),
    ("walk_1", "Keşif", "Uzun Yol", "2 km yürü", "distance", 2000, {}),
    ("walk_2", "Keşif", "Yorulmak Bilmez", "10 km yürü", "distance", 10000, {"cosmetic": "acc_scarf"}),
    ("farm_1", "Tarım", "Toprak Ana", "İlk tohumu ek", "planted", 1, {"items": {"seed_carrot": 3}}),
    ("farm_2", "Tarım", "Çiftçi", "50 ürün hasat et", "harvested", 50, {"cosmetic": "hat_straw"}),
    ("farm_3", "Tarım", "Bereket", "250 ürün hasat et", "harvested", 250, {"items": {"compost": 10}}),
    ("ranch_1", "Tarım", "Çiftlik Hayatı", "10 çiftlik ürünü topla", "animal_products", 10, {}),
    ("fish_1", "Balıkçılık", "İlk Av", "İlk balığı yakala", "fish", 1, {"items": {"worm_bait": 5}}),
    ("fish_2", "Balıkçılık", "Usta Balıkçı", "30 balık yakala", "fish", 30, {"items": {"fine_rod": 1}}),
    ("fish_c", "Balıkçılık", "Balık Ansiklopedisi", "10 farklı balık türü yakala", "_fish_species", 10,
     {"cosmetic": "hat_fisher"}),
    ("hunt_1", "Avcılık", "Avcı", "25 düşman ya da av yen", "kills", 25, {}),
    ("hunt_2", "Avcılık", "Usta Avcı", "100 düşman ya da av yen", "kills", 100, {"items": {"arrow": 30}}),
    ("col_1", "Koleksiyon", "Koleksiyoncu", "Koleksiyonda 40 kayıt", "_collection", 40, {}),
    ("col_2", "Koleksiyon", "Küratör", "Müzede 10 farklı eşya sergile", "displayed", 10, {"cosmetic": "acc_monocle"}),
    ("arch_1", "Arkeoloji", "İlk Eser", "Bir tarihî eser bul", "_artifact_species", 1, {"items": {"brush": 1}}),
    ("arch_2", "Arkeoloji", "Arkeolog", "10 farklı eser bul", "_artifact_species", 10, {"cosmetic": "hat_explorer",
                                                                                        "items": {"ancient_coin": 5}}),
    ("craft_1", "Üretim", "Usta Eller", "50 eşya üret", "crafted", 50, {}),
    ("cook_1", "Üretim", "Aşçı", "10 yemek pişir", "dishes", 10, {"items": {"spice_mix": 3}}),
    ("cook_2", "Üretim", "Bölgesel Lezzetler", "5 farklı bölgesel yemeği tat", "_regional", 5,
     {"cosmetic": "hat_chef"}),
    ("build_1", "İnşa", "Ev Sahibi", "30 yapı inşa et", "built", 30, {}),
    ("comfort_1", "İnşa", "Rahat Yuva", "Ev konforunu 8/10'a çıkar", "_comfort", 8, {"items": {"rug": 2}}),
    ("pet_1", "Canlılar", "Can Dostu", "Bir canlıyı evcilleştir", "tamed", 1, {"items": {"pet_treat": 5}}),
    ("pet_2", "Canlılar", "Sürü Sahibi", "5 canlıyı evcilleştir", "tamed", 5, {}),
    ("village_1", "Köy", "Köyün Dostu", "Bir köyü 2. seviyeye çıkar", "village_levels", 1, {}),
    ("village_2", "Köy", "Kalkınma", "Köylere toplam 6 seviye kazandır", "village_levels", 6, {"cosmetic": "noble"}),
    ("quest_1", "Köy", "Yardımsever", "10 görev tamamla", "quests", 10, {"items": {"coin": 50}}),
    ("fight_1", "Savaş", "Savaşçı", "Bir boss yen", "bosses", 1, {}),
    ("fight_2", "Savaş", "Efsane", "Üç farklı boss yen", "_boss_species", 3, {"cosmetic": "acc_cape"}),
    ("survive_1", "Hayatta kalma", "Bir Mevsim", "Bir mevsim geçir", "seasons", 1, {}),
    ("survive_2", "Hayatta kalma", "Bir Yıl", "Dört mevsim geçir", "seasons", 4, {"items": {"health_potion": 2}}),
    ("event_1", "Keşif", "Şenlik Ruhu", "3 dünya etkinliğine katıl", "events_joined", 3, {}),
    ("dig_1", "Arkeoloji", "Kazıcı", "5 kazı alanını tamamla", "digs", 5, {}),
    ("camp_1", "Keşif", "Kampçı", "3 kamp kur", "camps", 3, {}),
    ("boat_1", "Keşif", "Denizci", "Tekneyle 1 km yol al", "boat_distance", 1000, {"cosmetic": "hat_sailor"}),
]
ACH_BY_ID = {a[0]: a for a in ACH}
# keşif günlüğü kategorileri için kilometre taşları (koleksiyon ödülleri)
MILESTONES = {"fish": ((5, {"worm_bait": 5}), (12, {"fine_rod": 1})),
              "plants": ((5, {"compost": 4}), (12, {"seed_grape": 3, "seed_cotton": 3})),
              "artifacts": ((3, {"ancient_coin": 3}), (8, {"brush": 1, "coin": 40})),
              "creatures": ((15, {"pet_treat": 5}), (30, {"saddle": 1})),
              "minerals": ((5, {"torch": 10}), (10, {"miner_lantern": 1}))}


class ProgressMixin:
    def _init_progress(self, data=None):
        data = data or {}
        self.stats = {k: float(v) for k, v in (data.get("stats") or {}).items() if isinstance(v, (int, float))}
        self.achievements = dict(data.get("ach") or {})
        self.cosmetics = set(data.get("cosmetics") or [])
        self.milestones = set(data.get("milestones") or [])
        self._ach_t = 0.0
        self._last_pos = None

    def progress_dump(self):
        return {"stats": {k: round(v, 1) for k, v in self.stats.items()}, "ach": self.achievements,
                "cosmetics": sorted(self.cosmetics), "milestones": sorted(self.milestones)}

    def stat_add(self, key, n=1):
        if getattr(self, "is_guest_turn", False):           # v1.0.0: misafirin kişisel istatistiği ayrı tutulur
            st = self._cur_actor.__dict__.setdefault("stats", {})
            st[key] = st.get(key, 0.0) + n
            return
        st = self.__dict__.setdefault("stats", {})
        st[key] = st.get(key, 0.0) + n

    def stat_set(self, key, v):
        self.__dict__.setdefault("stats", {})[key] = float(v)

    def stat_value(self, key):
        j = self.journal
        if key == "_fish_species":
            return len(j.get("fish", {}))
        if key == "_artifact_species":
            return len(j.get("artifacts", {}))
        if key == "_collection":
            return sum(len(j.get(k, {})) for k in ("creatures", "fish", "plants", "artifacts", "minerals", "items"))
        if key == "_regional":
            return len(j.get("dishes", {}))
        if key == "_comfort":
            return getattr(self, "_comfort_best", 0)
        if key == "_boss_species":
            return sum(1 for v in self.boss_state.values() if v.get("defeated"))
        if key == "biomes":
            return len(j.get("biomes", {}))
        return self.stats.get(key, 0.0)

    def update_progress(self, dt):
        p = self.player
        if self._last_pos is not None:
            d = ((p.x - self._last_pos[0]) ** 2 + (p.y - self._last_pos[1]) ** 2) ** 0.5
            if d < 200:                                   # ışınlanma/katman geçişi sayılmaz
                self.stat_add("distance", d / 32.0)
                if getattr(self, "boat", None):
                    self.stat_add("boat_distance", d / 32.0)
        self._last_pos = (p.x, p.y)
        self._ach_t += dt
        if self._ach_t < 2.0:
            return
        self._ach_t = 0.0
        self.stat_set("play_time", self.play_time / 60.0)
        for aid, cat, name, desc, key, need, reward in ACH:
            if aid in self.achievements:
                continue
            if self.stat_value(key) >= need:
                self.achievements[aid] = self.day
                self.msg("Başarım açıldı: %s!" % name, 4)
                self.journal_event("Başarım: %s" % name)
                self.sound("achievement")
                self._give_reward(reward)
        for cat, steps in MILESTONES.items():
            have = len(self.journal.get(cat, {}))
            for need, items in steps:
                key = "%s:%d" % (cat, need)
                if have >= need and key not in self.milestones:
                    self.milestones.add(key)
                    self.msg("Keşif ödülü (%d %s): ödül çantana eklendi" % (need, {"fish": "balık", "plants": "bitki",
                                                                                   "artifacts": "eser",
                                                                                   "creatures": "canlı",
                                                                                   "minerals": "mineral"}[cat]), 3.5)
                    self.give(dict(items))

    def guest_progress(self, a):
        """v1.1.1 kişisel ilerleme: misafirin kendi istatistiklerinden kendi başarımları (acting içinde çağrılır).
        Günlüğe (dünyanın keşif kayıtlarına) bağlı başarımlar dünyanın ortak başarımı olarak kalır; ödül eşyaları
        misafirin çantasına gider, kozmetikler misafirin kendi görünüm listesine."""
        a.ach_t = getattr(a, "ach_t", 0.0) + 1.0
        if a.ach_t < 2.0:
            return
        a.ach_t = 0.0
        st = getattr(a, "stats", {})
        mine = a.__dict__.setdefault("achievements", {})
        cos = a.__dict__.setdefault("cosmetics", set())
        for aid, cat, name, desc, key, need, reward in ACH:
            if aid in mine or key.startswith("_") or key == "biomes":
                continue
            if st.get(key, 0.0) >= need:
                mine[aid] = self.day
                self.msg("Başarım açıldı: %s!" % name, 4)
                self.sound("achievement")
                if reward.get("items"):
                    self.give(dict(reward["items"]))
                if reward.get("cosmetic"):
                    cos.add(reward["cosmetic"])

    def _give_reward(self, r):
        if r.get("items"):
            self.give(dict(r["items"]))
        if r.get("cosmetic"):
            self.cosmetics.add(r["cosmetic"])
            self.msg("Yeni görünüm açıldı (Duraklat > Karakter).", 3)
        if r.get("reveal"):
            p = self.player
            cx, cy = int(p.x // 32) >> 4, int(p.y // 32) >> 4
            n = r["reveal"]
            for dy in range(-n, n + 1):
                for dx in range(-n, n + 1):
                    getattr(self, "surface", self.world).explored.add((cx + dx, cy + dy))
            self.msg("Harita bilgisi: çevren haritaya işlendi.", 3)
