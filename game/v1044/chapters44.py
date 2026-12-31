"""1.0.0.4.4 oyun modlarının anlatımı (kullanıcı 2026-12-30: "Eklenen tüm modlar daha açık ve anlaşılır olmalı", "Oyun
içinde mod kendine bağlamalı"; "Final olması şart değil").

Bütün modlar aynı altyapıyı kullanır, içerik moda özeldir:
* CARDS: dünyaya ilk girişte açılan başlangıç kartı (amaç ve en önemli üç kural),
* CHAPTERS: sırayla açılan bölümler; her bölümün hedefleri ve kendi ödülü,
* ENDLESS: bölümler bitince birbirini izleyen yeni hedefler.
Sayım bütün oyuncularla ortaktır, ödülü herkes alır. Misafir view() verisini Host'tan alır.

Buradaki install ayrıca hiç artmayan istatistikleri besler (düşman, boss, toplama, inşa, evcilleştirme, görev, ölüm)."""

CARDS = {
    "normal": ("Hayatta kal, kendi yuvanı kur ve dünyayı istediğin hızda keşfet.", (
        ("food", "Açlığını, susuzluğunu ve enerjini dolu tut. Üçü de doluyken canın kendiliğinden yenilenir."),
        ("moon", "Geceler karanlık ve tehlikelidir. Hava kararmadan ateş yak ve kendine bir barınak yap."),
        ("bed", "Ölürsen yatağında doğarsın. Eşyaların öldüğün yerde kalır, geri dönüp alabilirsin."))),
    "apocalypse": ("Her gün güçlenen düşmanlara karşı dayanabildiğin kadar çok gün hayatta kal.", (
        ("moon", "Geceler uzundur ve düşmanlar her gün biraz daha güçlenir. Her gece için hazırlan."),
        ("chest", "Kaynak azdır. Terk edilmiş yerleşimleri ara, ganimet sandıklarında değerli eşya vardır."),
        ("skull", "Başladığın yerin çevresi güvenlidir. Uzaklaştıkça riskli ve ölümcül bölgeler başlar."))),
}
# bölüm: (ad, simge, ((sayaç, kaç, yazı), ...), ödül {eşya: adet})
CHAPTERS = {
    "normal": (
        ("İlk Gün", "sunrise", (("have:wood", 10, "10 odun topla"), ("got:axe", 1, "Basit Balta üret"), ("build:campfire", 1, "Kamp Ateşi kur")),
         {"torch": 1, "cooked_meat": 4}),
        ("Kendi Yuvan", "house", (("build:workbench", 1, "Çalışma Tezgâhı kur"), ("built", 12, "12 yapı parçası kur"), ("build:*bed", 1, "Bir yatak kur")),
         {"chest": 1, "stone_brick": 20}),
        ("Karnını Doyur", "sprout", (("planted", 5, "5 tohum ek"), ("harvested", 5, "5 ürün hasat et"), ("dishes", 3, "3 yemek pişir")),
         {"seed_corn": 4, "seed_potato": 4, "compost": 3}),
        ("Yerin Altı", "pickaxe", (("depth", 1, "Bir madene in"), ("have:copper_ingot", 3, "3 Bakır Külçe elde et"), ("got:copper_pickaxe", 1, "Bakır Kazma üret")),
         {"iron_ingot": 5, "torch": 1}),
        ("Dünyayı Gör", "compass", (("biomes", 5, "5 biyom keşfet"), ("quests", 2, "Köylüler için 2 görev bitir")),
         {"explorer_compass": 1, "coin": 40}),
        ("Güçlen", "sword", (("got:iron_sword", 1, "Demir Kılıç üret"), ("kills", 20, "20 düşman ya da av yen"), ("depth", 3, "3. maden katına in")),
         {"iron_chest": 1, "arrow": 20}),
        ("Boss Avcısı", "trophy", (("bosses", 1, "Bir boss yen"), ("biomes", 10, "10 biyom keşfet")),
         {"diamond": 3, "gold_ingot": 5}),
    ),
    "apocalypse": (
        ("İlk Gece", "moon", (("have:wood", 10, "10 odun topla"), ("build:campfire", 1, "Kamp Ateşi kur"), ("day", 2, "İlk geceyi atlat")),
         {"torch": 1, "bandage": 3}),
        ("Sığınak", "house", (("built", 16, "16 yapı parçası kur"), ("build:*bed", 1, "Bir yatak kur"), ("day", 3, "3. güne ulaş")),
         {"cooked_meat": 6, "boiled_water": 4}),
        ("Yağma", "chest", (("loot", 4, "4 ganimet sandığı aç"), ("kills", 8, "8 düşman ya da av yen")),
         {"iron_ingot": 4, "gas_mask": 1}),
        ("Silahlan", "sword", (("got:iron_sword", 1, "Demir Kılıç üret"), ("kills", 25, "25 düşman ya da av yen")),
         {"iron_helmet": 1, "arrow": 20}),
        ("Bir Hafta", "shield", (("day", 8, "7 gün dayan"), ("dishes", 5, "5 yemek pişir")),
         {"iron_chest": 1, "bandage": 5}),
        ("Karşı Saldırı", "flame", (("kills", 60, "60 düşman ya da av yen"), ("bosses", 1, "Bir boss yen")),
         {"diamond": 3, "gold_ingot": 4}),
        ("Uzun Kış", "snow", (("day", 16, "15 gün dayan"), ("loot", 15, "15 ganimet sandığı aç")),
         {"starstone": 2, "cure_potion": 3}),
    ),
}
# bölümlerden sonra: (sayaç, her seferinde kaç daha, yazı, ödül)
ENDLESS = {
    "normal": (("biomes", 3, "3 biyom daha keşfet", {"coin": 30}), ("kills", 30, "30 düşman ya da av daha yen", {"arrow": 20}),
               ("quests", 3, "3 köy görevi daha bitir", {"coin": 40}), ("harvested", 25, "25 ürün daha hasat et", {"compost": 6}),
               ("bosses", 1, "Bir boss daha yen", {"diamond": 2})),
    "apocalypse": (("day", 5, "5 gün daha dayan", {"cooked_meat": 6, "bandage": 3}), ("kills", 40, "40 düşman ya da av daha yen", {"arrow": 25}),
                   ("loot", 6, "6 ganimet sandığı daha aç", {"iron_ingot": 4}), ("bosses", 1, "Bir boss daha yen", {"diamond": 2})),
}
from . import chapters_data as _D                                                  # öbür modlar

CARDS.update(_D.CARDS)
CHAPTERS.update(_D.CHAPTERS)
ENDLESS.update(_D.ENDLESS)
STAT = ("planted", "harvested", "dishes", "built", "kills", "bosses", "quests", "tamed", "fish")
WAIT = 7.0                       # biten bölüm yazısı bu kadar saniye durur


def has(mode):
    return mode in CHAPTERS


def on(g):
    """Bu dünyada bölümler var mı: Yaratıcı kuralı açık Özelleştirilmiş Dünya'da eşya bedava olduğundan yok."""
    return has(g.mode) and not (g.mode == "custom" and g.rules.get("creative"))


def live(g):
    """Ekrandaki göstergede bölümün yerine geçen anlık iş: seferin sıradaki adımı ve yönü ya da şenlik oyununun süresi."""
    if g.mode == "sefer" and getattr(g, "sefer", None) is not None:
        return g.sefer_line() if (g.sefer_view() or {}).get("act") else None
    if g.mode == "farm" and getattr(g, "ever", None) is not None:
        from ..v1043.ever43 import goal_line
        t = goal_line(g)
        return t if t.startswith("[color") else None
    return None


def cap(g, key):
    """Sınırlı sayaçların en büyüğü (biyom, bölge, eser): bitmişse o sürekli hedef atlanır."""
    if key == "biomes":
        from ..biomes import available
        if g.mode == "easy":
            from ..v1043.easy43 import BIOMES6, CAVES
            return len(BIOMES6) + sum(len(v) for v in CAVES.values())
        return len(available())
    if key in ("sf:open", "sf:arts"):
        from ..v1042.sefer_data import ARTIFACTS
        return len(ARTIFACTS)
    return 10 ** 9


def fresh():
    return {"ch": 0, "cnt": {}, "end": None, "card": False}


def _st(g):
    s = g.__dict__.get("mode44")
    if s is None:
        s = g.mode44 = fresh()
        for k in STAT:                                    # eski dünya: bugüne kadarki emek sayılır
            v = int(g.stats.get(k, 0)) if isinstance(getattr(g, "stats", None), dict) else 0
            if v:
                s["cnt"][k] = v
    return s


def count(g, key, n=1):
    if getattr(g, "is_client", False) or not on(g):
        return
    c = _st(g)["cnt"]
    c[key] = c.get(key, 0) + n


def value(g, key):
    c = _st(g)["cnt"]
    if key.startswith("sf:"):                             # Sefer Modu'nun kendi ilerlemesi
        s = getattr(g, "sefer", None) or {}
        k = key[3:]
        if k == "rank":
            from ..v1042.sefer import rank
            return rank(s)
        v = s.get(k, 0)
        return sum(v.values()) if k in ("alfa", "boss") and isinstance(v, dict) else len(v) if isinstance(v, (dict, list)) else int(v)
    if key.startswith("ev:"):                             # Tarım ve Doğa'nın kendi ölçüleri (Çiftlik Defteri ile aynı)
        from ..v1043.ever43 import measure
        return int(measure(g, key[3:]))
    if key == "day":
        return int(g.day)
    if key == "biomes":
        return max(c.get(key, 0), int(g.stat_value("biomes")))
    if key == "depth":
        c[key] = max(c.get(key, 0), int(getattr(g, "depth", 0)))
    elif key.startswith(("have:", "got:")):
        it = key.split(":")[1]
        n = g.inventory.count(it) + sum(1 for q in getattr(g, "equipment", {}).values() if q and q[0] == it)
        c[key] = max(c.get(key, 0), n)                    # bir kez elde edilen sayılır; sonra harcanabilir
    elif key.startswith("build:*"):
        return sum(v for k, v in c.items() if k.startswith("build:") and k.endswith(key[7:]) or k in ("build:bedroll",) and key == "build:*bed")
    return c.get(key, 0)


def goals(g):
    """Sıradaki bölümün hedefleri: [[yazı, şimdi, kaç], ...]"""
    s = _st(g)
    chs = CHAPTERS[g.mode]
    if s["ch"] < len(chs):
        return [[t, min(n, value(g, k)), n] for k, n, t in chs[s["ch"]][2]]
    e = ENDLESS[g.mode]
    if s["end"] is None:
        s["end"] = {"i": 0, "base": value(g, e[0][0])}
    for _ in range(len(e)):
        k, n = e[s["end"]["i"] % len(e)][:2]
        if s["end"]["base"] + n <= cap(g, k):
            break
        i = s["end"]["i"] + 1
        s["end"] = {"i": i, "base": value(g, e[i % len(e)][0])}
    k, n, t, _r = e[s["end"]["i"] % len(e)]
    return [[t, max(0, min(n, value(g, k) - s["end"]["base"])), n]]


def view(g):
    """Ekranın bütün bilgisi. Misafirde Host'un yolladığı."""
    if getattr(g, "is_client", False):
        return g.__dict__.get("mode44v")
    if not on(g):
        return None
    s = _st(g)
    chs = CHAPTERS[g.mode]
    v = {"mode": g.mode, "ch": s["ch"], "goals": goals(g), "done": g.__dict__.get("_mode44_done") or ""}
    if s["ch"] < len(chs):
        v["name"], v["icon"] = chs[s["ch"]][0], chs[s["ch"]][1]
    else:
        v["name"], v["icon"] = "Yeni Hedef", "flag"
        v["n"] = s["end"]["i"] + 1
    return v


def reward_of(v):
    chs = CHAPTERS[v["mode"]]
    if v["ch"] < len(chs):
        return chs[v["ch"]][3]
    e = ENDLESS[v["mode"]]
    return e[(v.get("n", 1) - 1) % len(e)][3]


def line(v):
    """Göstergede yazan sıradaki hedef: (yazı, şimdi, kaç)."""
    for q in v["goals"]:
        if q[1] < q[2]:
            return q
    return v["goals"][-1]


def update(g, dt):
    """Yarım saniyede bir: bölüm bitti mi?"""
    if getattr(g, "is_client", False) or not on(g) or getattr(g, "dead", False) or getattr(g, "ghost44", False):
        return
    t = g.__dict__["_mode44_t"] = g.__dict__.get("_mode44_t", 0.0) - dt
    w = g.__dict__.get("_mode44_w", 0.0)
    if w > 0:
        g._mode44_w = w - dt
        if g._mode44_w <= 0:
            g._mode44_done = ""
        return
    if t > 0:
        return
    g._mode44_t = 0.5
    with g.acting(g.host_actor):
        qs = goals(g)
        if not all(v >= n for _t, v, n in qs):
            return
        s = _st(g)
        chs = CHAPTERS[g.mode]
        if s["ch"] < len(chs):
            nm, _i, _g, rw = chs[s["ch"]]
            text = "Bölüm %d bitti: %s" % (s["ch"] + 1, nm)
            s["ch"] += 1
        else:
            e = ENDLESS[g.mode]
            rw = e[s["end"]["i"] % len(e)][3]
            text = "Hedef tamamlandı"
            i = s["end"]["i"] + 1
            s["end"] = {"i": i, "base": value(g, e[i % len(e)][0])}
    from ..items import ITEMS
    what = ", ".join("%d %s" % (n, ITEMS[k]["name"]) for k, n in rw.items())
    g._mode44_done, g._mode44_w = text, WAIT
    for a in g.all_actors():
        with g.acting(a):
            g.give(dict(rw))
            g.msg("%s! Ödülün çantanda: %s" % (text, what), 5)
            g.journal_event("%s. Ödül: %s" % (text, what))
            g.sound("victory")


def install(Game):
    from ..net import sync43

    def _read(g):
        return view(g)

    def _write(g, v):
        g.mode44v = v
    sync43.state("mode44", _read, _write)

    # ------------------------------------------------------------ sayaçlar (hiç artmıyorlardı)
    _qe = Game.quest_event

    def quest_event(self, typ, target=None, n=1, vid=None):
        r = _qe(self, typ, target, n, vid)
        if not getattr(self, "is_client", False):
            if typ == "kill":
                self.stat_add("kills", 1)
            elif typ == "boss":
                self.stat_add("bosses", 1)
            elif typ == "tame":
                self.stat_add("tamed", 1)
            elif typ == "craft" and isinstance(target, str):
                count(self, "got:" + target, n)
        return r
    Game.quest_event = quest_event

    _sa = Game.stat_add

    def stat_add(self, key, n=1):
        r = _sa(self, key, n)
        if key in STAT:
            count(self, key, int(n))
        return r
    Game.stat_add = stat_add

    _nb = Game.note_build

    def note_build(self, kind, tx, ty):
        _nb(self, kind, tx, ty)
        if not getattr(self, "is_client", False):
            self.stat_add("built", 1)
            count(self, "build:" + kind)
    Game.note_build = note_build

    _hr = Game._hit_resource

    def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
        r = _hr(self, obj, needed, allow_hand, wrong_msg)
        if obj.get("hp", 1) <= 0 and not getattr(self, "is_client", False):
            _plain(self, "gathered")
            if needed == "pickaxe":
                _plain(self, "mined")
        return r
    Game._hit_resource = _hit_resource

    _ti = Game.turn_in

    def turn_in(self, qid):
        k = len(self.quests["active"])
        r = _ti(self, qid)
        if len(self.quests["active"]) < k:
            self.stat_add("quests", 1)
        return r
    Game.turn_in = turn_in

    _tl = Game._try_level

    def _try_level(self, vid, st):
        k = st.get("level", 1)
        r = _tl(self, vid, st)
        if st.get("level", 1) > k:
            self.stat_add("village_levels", 1)
        return r
    Game._try_level = _try_level

    _bc = Game._break_crate

    def _break_crate(self, obj, cx, cy):
        r = _bc(self, obj, cx, cy)
        if obj["hp"] <= 0:
            count(self, "loot")
        return r
    Game._break_crate = _break_crate

    _rs = Game.respawn

    def respawn(self, *a, **k):
        r = _rs(self, *a, **k)
        self.stat_add("deaths", 1)
        return r
    Game.respawn = respawn

    # ------------------------------------------------------------ akış ve kayıt
    _up = Game.update

    def _update(self, dt, *a, **k):
        r = _up(self, dt, *a, **k)
        from ..guard import safe
        safe("mod bölümleri", update, self, dt)
        return r
    Game.update = _update

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        if self.mode in CARDS:
            d["mode44"] = _st(self)
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        q = data.get("mode44")
        if isinstance(q, dict) and isinstance(q.get("cnt"), dict):
            s = fresh()
            s["ch"] = max(0, int(q.get("ch", 0)))
            s["cnt"] = {str(k): int(v) for k, v in q["cnt"].items() if isinstance(v, (int, float))}
            e = q.get("end")
            s["end"] = {"i": int(e.get("i", 0)), "base": int(e.get("base", 0))} if isinstance(e, dict) else None
            s["card"] = bool(q.get("card"))
            g.mode44 = s
        return g
    Game.from_save = classmethod(from_save)


def _plain(g, key):
    """İstatistiği artırır, yetenek deneyimi vermez (toplama deneyimi vuruş başına zaten veriliyor)."""
    st = g._cur_actor.__dict__.setdefault("stats", {}) if getattr(g, "is_guest_turn", False) else g.__dict__.setdefault("stats", {})
    st[key] = st.get(key, 0.0) + 1
