"""1.0.0.4.2 Karakter ekranı: 20 yeni kişilik (toplam 25) ve 16 başlangıç eşyası (kullanıcı 2026-12-24 03:10-03:31
onayladı). Oyuncu birer tane seçmeden "Kaydet ve Oyna" açılmaz; kişiliklerin hepsi küçük bonuslardır.

TRAITS satırı: (ad, ikon, açıklama, {etki: değer}); etkiler `Game.trait(anahtar, varsayılan)` ile okunur."""

import math

from ..config import TILE

NEW_TRAITS = (
    ("farmer", "Çiftçi", "ui_ic_sprout", "Ektiğin ekinler %10 daha hızlı büyür.", {"crop": 1.10}),
    ("miner", "Madenci", "ui_ic_pickaxe", "Cevherler %10 daha hızlı kırılır.", {"ore": 1.10}),
    ("lumber", "Oduncu", "icon_axe", "Ağaçlar %10 daha hızlı kesilir.", {"tree": 1.10}),
    ("angler", "Balıkçı", "ui_ic_fish", "Balık oltaya %25 daha çabuk vurur.", {"bite": 0.75}),
    ("hardy", "Dayanıklı", "ui_ic_drop", "Susuzluk %10 daha yavaş azalır.", {"thirst": 0.9}),
    ("rover", "Gezgin", "ui_ic_run", "Yürürken %5 daha hızlısın.", {"walk": 0.05}),
    ("sleeper", "Uykucu", "ui_ic_bed", "Uykuda ve otururken enerjin %15 daha hızlı dolar.", {"rest": 1.15}),
    ("hunter", "Avcı", "ui_ic_meat", "Avladığın hayvanlardan %10 daha fazla et ve deri çıkar.", {"hunt": 0.10}),
    ("gatherer", "Toplayıcı", "ui_ic_mushrooms", "Bitki toplarken 10 seferin birinde fazladan ürün alırsın.",
     {"forage": 0.10}),
    ("crafter", "Usta", "ui_ic_hammer", "Aletlerin ve silahların %10 daha geç aşınır.", {"wear": 0.10}),
    ("swimmer", "Yüzücü", "ui_ic_wave", "Suda %10 daha hızlı yüzersin.", {"swim": 1.10}),
    ("nightowl", "Gece Kuşu", "ui_ic_eye", "Karanlıkta daha uzağı görürsün.", {"dark": 0.82}),
    ("petfriend", "Hayvansever", "ui_ic_paw", "Hayvanlar sana %25 daha çabuk alışır.", {"tame": 1.25}),
    ("trader", "Tüccar", "ui_ic_coin", "Köylerde %5 daha ucuza alırsın.", {"price": 0.95}),
    ("builder", "İnşaatçı", "ui_ic_build", "Yapılarda %10 daha az malzeme harcarsın.", {"build": 0.10}),
    ("quiet", "Sessiz Adım", "ui_ic_dash", "Saldırgan canlılar seni %15 daha yakından fark eder.", {"sight": 0.85}),
    ("tough", "Kalın Deri", "ui_ic_shield", "Aldığın hasar %5 daha azdır.", {"armor": 0.95}),
    ("quickhand", "Hızlı Elli", "ui_ic_hand", "Üretim %10 daha hızlıdır.", {"craft": 0.90}),
    ("mason", "Taşçı", "icon_stone", "Kayalar %10 daha hızlı kırılır.", {"rock": 1.10}),
    ("gardener", "Bahçıvan", "ui_ic_leaf", "Kestiğin ağaçlar %15 daha çabuk yeniden büyür.", {"regrow": 0.85}),
)

# (kimlik, ad, kart altı, açıklama, verilen eşyalar)
START = (
    ("explorer_compass", "Kâşif Pusulası", "doğma yönü", "Doğma noktasının yönünü ve uzaklığını gösterir.",
     (("explorer_compass", 1),)),
    ("start_seeds", "Tohum Kesesi", "3 tohum", "Rastgele 3 farklı ekinin birer tohumu.", ()),
    ("start_canteen", "Matara", "bir kez dolu", "İçi su dolu matara. Bitince kamp ateşinde yeniden doldurulur.",
     (("full_canteen", 1),)),
    ("start_flint", "Çakmaktaşı", "3 ateş", "Önüne odunsuz kamp ateşi yakar. 3 kez kullanılır.",
     (("start_flint", 1),)),
    ("stone_knife", "Taş Bıçak", "çabuk aşınır", "Küçük, hızlı bir bıçak. 45 vuruşta kırılır.",
     (("stone_knife", 1),)),
    ("tent_cloth", "Çadır Bezi", "tek kurulum", "Bir kez çadır kurar. Kaldırınca geri gelmez.",
     (("tent_cloth", 1),)),
    ("simple_rod", "Basit Olta", "çabuk aşınır", "12 balıklık basit bir olta.", (("simple_rod", 1),)),
    ("dry_bread", "Kuru Erzak", "3 ekmek", "Bozulmayan 3 kuru ekmek.", (("dry_bread", 3),)),
    ("start_wraps", "Sargı Bezi", "2 adet", "Kesikleri saran 2 basit bandaj.", (("bandage", 2),)),
    ("start_ropes", "Halat", "3 adet", "Üretimde kullanılan 3 halat.", (("rope", 3),)),
    ("start_torches", "Meşale", "2 adet", "Karanlıkta çevreni aydınlatan 2 meşale.", (("torch", 2),)),
    ("stone_pick", "Taş Kazma", "çabuk aşınır", "Kaya ve cevher kırar. 35 vuruşta kırılır.", (("stone_pick", 1),)),
    ("small_pouch", "Küçük Çanta", "+3 yuva", "Kuşanınca 3 yuvalık ek bölme açar.", (("small_pouch", 1),)),
    ("map_scrap", "Harita Parçası", "çevreyi açar", "Kullanınca çevrendeki geniş bir alanı haritada açar.",
     (("map_scrap", 1),)),
    ("start_clothes", "Bez Kıyafet", "üst ve alt", "Seni biraz sıcak tutan bez üst ve bez alt.",
     (("cloth_tunic", 1), ("cloth_trousers", 1))),
    ("raft", "Sal", "suda gezme", "Açık suda gezmek için hazır bir sal.", (("raft", 1),)),
)
START_BY = {s[0]: s for s in START}
START_ICON = {"start_seeds": "icon_seed_wheat", "start_canteen": "icon_full_canteen", "start_wraps": "icon_bandage",
              "start_ropes": "icon_rope", "start_torches": "icon_torch", "start_clothes": "icon_cloth_tunic"}
# eski seçimler (1.0.0.4.1'e kadar 6 eşya) → en yakın yenisi
OLD_START = {"fishing_rod": "simple_rod", "bread": "dry_bread", "torch": "start_torches", "bandage": "start_wraps",
             "brush": ""}


def register():
    from ..items import ITEMS
    from ..equipment import _reg_item
    if "start_flint" in ITEMS:
        return
    R = _reg_item
    R("start_flint", {"name": "Çakmaktaşı", "cat": "tool", "stack": 1, "durability": 3, "hold": True, "use": "p42",
                      "value": 6, "desc": "Kullan: önündeki boş yere odunsuz kamp ateşi yakar, sönmüş ateşi yeniden yakar."})
    R("stone_knife", {"name": "Taş Bıçak", "cat": "weapon", "sub": "dagger", "hold": True, "damage": 3.2,
                      "durability": 45, "rarity": 0, "value": 6, "material": "stone", "cd": 0.35, "stack": 1,
                      "class": "melee", "weight": 1, "repair": {"stone": 1},
                      "desc": "Yontulmuş taştan küçük bıçak. Hızlı vurur, çabuk kırılır."})
    R("tent_cloth", {"name": "Çadır Bezi", "cat": "tool", "stack": 1, "hold": True, "use": "p42", "value": 8,
                     "desc": "Kullan: önüne bir kez çadır kurar. Kaldırılan çadır geri gelmez."})
    R("simple_rod", {"name": "Basit Olta", "cat": "tool", "stack": 1, "durability": 12, "hold": True, "use": "fish",
                     "value": 5, "desc": "Dal ve ipten olta. Suya yakınken Kullan: bekle ve balık tut."})
    R("dry_bread", {"name": "Kuru Ekmek", "cat": "food", "stack": 10, "food": 20, "water": -2, "nutr": 10, "value": 5,
                    "nospoil": True, "desc": "Yolluk kuru ekmek. Bozulmaz."})
    R("stone_pick", {"name": "Taş Kazma", "cat": "tool", "stack": 1, "tool": "pickaxe", "hold": True, "power": 2,
                     "damage": 2, "durability": 35, "mine_tier": 1, "repair": {"stone": 1}, "value": 6,
                     "desc": "Kaya ve cevher kırar. Basit Kazma'dan yavaştır ve çabuk kırılır."})
    R("small_pouch", {"name": "Küçük Çanta", "cat": "accessory", "slot": "bag", "stack": 1, "durability": 100,
                      "bag_slots": 3, "value": 10, "desc": "Kuşanıldığında 3 yuvalık özel eşya bölmesi açar."})
    R("map_scrap", {"name": "Harita Parçası", "cat": "tool", "stack": 5, "hold": True, "use": "p42", "value": 10,
                    "desc": "Kullan: çevrendeki geniş bir alanı haritada açar, parça biter."})
    for k, nm, sub, slot, df in (("cloth_tunic", "Bez Üst", "chest", "chest", 0.8),
                                 ("cloth_trousers", "Bez Alt", "pants", "legs", 0.6)):
        R(k, {"name": nm, "cat": "armor", "sub": sub, "slot": slot, "defense": df, "durability": 60,
              "material": "cloth", "props": {"res_cold": 0.05}, "repair": {"cloth": 1}, "value": 8, "stack": 1,
              "aclass": "light", "weight": 0, "set_key": "cloth", "desc": "Sade bezden dikilmiş giysi. Hafif soğuktan korur."})


def tables():
    """character.py tablolarını genişletir (Karakter ekranı, ağ ve kayıt aynı tabloyu okur)."""
    from .. import character as C
    for tid, nm, ic, desc, fx in NEW_TRAITS:
        C.TRAITS[tid] = (nm, ic, desc, fx)
    C.TRAIT_ORDER = tuple(C.TRAIT_ORDER[:5]) + tuple(t[0] for t in NEW_TRAITS)
    C.START_ITEMS = tuple((s[0], 1) for s in START)
    from ..transport import DEFAULT_LOOK
    for d in (C.NEW_LOOK_DEFAULTS, DEFAULT_LOOK):             # seçilmemiş: "" (1 kişilik seçmeden başlanamaz)
        d["trait"] = d["start_item"] = ""


def fix_look(look):
    """Eski kayıttaki seçimleri yeni listeye taşır."""
    from ..character import TRAITS
    s = look.get("start_item") or ""
    s = OLD_START.get(s, s)
    look["start_item"] = s if s in START_BY else ""
    if look.get("trait") not in TRAITS:
        look["trait"] = ""
    return look


def chosen(look):
    from ..character import TRAITS
    return bool(look) and look.get("trait") in TRAITS and OLD_START.get(look.get("start_item"),
                                                                        look.get("start_item")) in START_BY


# ---------------------------------------------------------------- kullanım
def use_item(self, it):
    """Çakmaktaşı, Çadır Bezi, Harita Parçası."""
    from ..items import ITEMS
    w, p, i = self.world, self.player, self.hotbar_index
    tx, ty = self.front_tile()
    if it == "map_scrap":
        if getattr(self, "depth", 0):
            self.msg("Harita Parçası yeryüzünü gösterir; yukarıda kullan.", 2.2)
            return
        cx, cy = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4
        n0 = len(w.explored)
        w.explored.update((cx + a, cy + b) for a in range(-6, 7) for b in range(-6, 7) if a * a + b * b <= 38)
        if len(w.explored) == n0:
            self.msg("Çevren haritanda zaten açık.", 2)
            return
        self.inventory.remove_from_slot(i, 1)
        self.sound("open")
        self.msg("Çevren haritaya işlendi.", 2.5)
        return
    o = w.obj_at(tx, ty)
    if it == "start_flint":
        if o is None or o["kind"] != "campfire":
            if not w.can_place("campfire", tx, ty) or w.tile_blocked(tx, ty):
                self.msg("Ateş için önün boş ve kuru olmalı.", 2)
                return
            o = w.place("campfire", tx, ty)
        elif o["state"] == "lit":
            self.msg("Bu ateş zaten yanıyor.", 1.8)
            return
        o["state"] = "lit"
        o["data"]["fuel"] = max(o["data"].get("fuel", 0), 90.0)
        w.lit_campfires.add(o["id"])
        w.mark_changed(o)
        self._wear(i)
        self.sound("fire")
        self.fx("fire", (tx + 0.5) * TILE, ty * TILE + 10, 0.9)
    elif it == "tent_cloth":
        if not w.can_place("tent", tx, ty) or w.tile_blocked(tx, ty) or o is not None:
            self.msg("Çadır için önün boş olmalı.", 2)
            return
        o = w.place("tent", tx, ty)
        o["data"]["once"] = 1
        w.mark_changed(o)
        self.inventory.remove_from_slot(i, 1)
        self.sound("place")
        self.msg("%s kuruldu." % ITEMS["tent"]["name"], 1.8)


def give(self):
    """Seçili başlangıç eşyası, dünya başına bir kez."""
    if getattr(self, "start_item_given", False):
        return False
    fix_look(self.look)
    s = START_BY.get(self.look.get("start_item"))
    if s is None:
        return False
    self.start_item_given = True
    items = list(s[4])
    if s[0] == "start_seeds":
        from ..items import ITEMS
        pool = sorted(k for k, v in ITEMS.items() if v.get("seed") and k not in ("seed_glowcap", "seed_ember_pepper"))
        items = [(k, 1) for k in self.rng.sample(pool, 3)]
    p = self.player
    for k, n in items:
        meta = {"storage": [None] * 3} if k == "small_pouch" else None
        for _ in range(n if meta or n == 1 else 1):
            if self.inventory.add(k, 1 if meta else n, **({"meta": meta} if meta else {})):
                self.world.spawn_drop([k, n], p.x, p.y)
    self.msg("Başlangıç eşyası: %s" % s[1], 2.5)
    return True


# ---------------------------------------------------------------- oyuna bağlama
def install(Game):
    from ..entities import AnimalManager as AM
    from ..health import Health
    tables()
    Game.give_start_item = give

    def wrap(name, make):
        setattr(Game, name, make(getattr(Game, name)))

    def _use(orig):
        def use_selected(self, *a, **k):
            it = self.selected_item()
            from ..items import ITEMS
            if it and ITEMS[it].get("use") == "p42" and self.player.action_cd <= 0 and not self.dead:
                self.player.action_cd = 0.4
                return use_item(self, it)
            return orig(self, *a, **k)
        return use_selected
    wrap("use_selected", _use)

    def _dem(orig):
        def _demolish(self, obj):
            if obj["kind"] == "tent" and obj["data"].get("once"):         # Çadır Bezi: tek kurulum
                if obj["id"] == self.spawn_bed:
                    self.spawn_bed = None
                self.world.remove_object(obj)
                self.sound("crumble")
                self.msg("Çadır Bezi yırtıldı; tek kurulumluktu.", 2)
                return True
            return orig(self, obj)
        return _demolish
    wrap("_demolish", _dem)

    def _hit(orig):
        def _hit_resource(self, obj, needed, allow_hand, wrong_msg):
            hp = obj["hp"]
            r = orig(self, obj, needed, allow_hand, wrong_msg)
            d = hp - obj["hp"]
            if r and d > 0:
                k = obj["kind"]
                key = "tree" if needed == "axe" else (
                    "ore" if "ore" in k or "crystal" in k or "vein" in k else "rock")
                m = self.trait(key)
                if m > 1.0:
                    obj["hp"] = round(obj["hp"] - d * (m - 1.0), 3)
            return r
        return _hit_resource
    wrap("_hit_resource", _hit)

    def _nat(orig):
        def _interact_nature(self, obj, spec, cx, cy):
            n = len(self.world.regrow)
            r = orig(self, obj, spec, cx, cy)
            m = self.trait("regrow")
            if m < 1.0 and spec["type"] == "tree":
                for e in self.world.regrow[n:]:
                    e[0] = self.play_time + (e[0] - self.play_time) * m
            return r
        return _interact_nature
    wrap("_interact_nature", _nat)

    def _rl(orig):
        def _roll(self, spec):
            out = orig(self, spec)
            q = self.trait("forage", 0)
            if q and out and spec.get("type") in ("pick", "bush") and self.rng.random() < q:
                k = next(iter(out))
                out[k] += 1
            return out
        return _roll
    wrap("_roll", _rl)

    def _loot(orig):
        def _loot_animal(self, a):
            q = self.trait("hunt", 0)
            if not q:
                return orig(self, a)
            di = self.drop_items

            def more(items, x, y):
                items = dict(items)
                for k in items:
                    if ("meat" in k or "leather" in k or "hide" in k or "fur" in k) and items[k] > 0:
                        f = items[k] * q
                        items[k] += int(f) + (1 if self.rng.random() < f - int(f) else 0)
                return di(items, x, y)
            self.drop_items = more
            try:
                return orig(self, a)
            finally:
                del self.drop_items
        return _loot_animal
    wrap("_loot_animal", _loot)

    def _wear(orig):
        def _use_dur(self, *a, **k):
            if self.rng.random() < self.trait("wear", 0):
                return None
            return orig(self, *a, **k)
        return _use_dur
    wrap("_wear", _wear)

    wrap("move_bonus", lambda o: lambda self: o(self) + self.trait("walk", 0))
    wrap("thirst_factor", lambda o: lambda self: o(self) * self.trait("thirst"))
    wrap("view_darkness", lambda o: lambda self: o(self) * self.trait("dark"))
    wrap("craft_time", lambda o: lambda self, r: o(self, r) * self.trait("craft"))
    wrap("mitigate_damage", lambda o: lambda self, amount, cause: o(self, amount, cause) * self.trait("armor"))

    def _ls(orig):
        def liquid_speed(self):
            v = orig(self)
            return v * self.trait("swim") if v != 1.0 or self.liquid_here() else v
        return liquid_speed
    wrap("liquid_speed", _ls)

    def _fish(orig):
        def start_fishing(self):
            r = orig(self)
            if r and self.fishing:
                self.fishing["t"] *= self.trait("bite")
            return r
        return start_fishing
    wrap("start_fishing", _fish)

    def _plant(orig):
        def plant(self, obj, seed_item):
            r = orig(self, obj, seed_item)
            m = self.trait("crop")
            if r and m > 1.0 and obj["data"].get("crop"):
                gn = obj["data"].setdefault("gn", {})
                gn["grow"] = round(gn.get("grow", 1.0) * m, 3)
            return r
        return plant
    wrap("plant", _plant)

    def _feed(orig):
        def feed_animal(self, a, slot_idx):
            t0 = getattr(a, "tame", 0) or 0
            r = orig(self, a, slot_idx)
            d = (getattr(a, "tame", 0) or 0) - t0
            if r and d > 0:
                a.tame += d * (self.trait("tame") - 1.0)
            return r
        return feed_animal
    wrap("feed_animal", _feed)

    def _bc(orig):
        def build_confirm(self):
            q = self.trait("build", 0)
            cost = dict(self.build_cost(self.build["piece"]) or {}) if q and self.build else {}
            r = orig(self)
            if r and cost and self.rng.random() < q:             # onda birinde malzeme cebinde kalır = %10 az
                for k, n in cost.items():
                    self.inventory.add(k, n)
                self.floater(self.player.x, self.player.y + 26, "Malzeme cebinde kaldı")
            return r
        return build_confirm
    wrap("build_confirm", _bc)

    for nm in ("_ai_predator", "_ai_defensive"):
        f = getattr(AM, nm, None)
        if f is None:
            continue

        def mk(orig):
            def ai(self, a, dt):
                g = self.game
                m = g.trait("sight") if hasattr(g, "trait") else 1.0
                if m >= 1.0:
                    return orig(self, a, dt)
                d = g.rules["detect"]
                g.rules["detect"] = d * m
                try:
                    return orig(self, a, dt)
                finally:
                    g.rules["detect"] = d
            return ai
        setattr(AM, nm, mk(f))

    _hu = Health.update

    def update(self, dt, moving, sitting, *a, **k):
        s0 = self.stamina
        r = _hu(self, dt, moving, sitting, *a, **k)
        g = self.game
        if sitting and self.stamina > s0 and hasattr(g, "trait"):
            self.stamina = min(100.0, self.stamina + (self.stamina - s0) * (g.trait("rest") - 1.0))
        return r
    Health.update = update

    _fs = Game.from_save.__func__

    def from_save(cls, data):
        g = _fs(cls, data)
        fix_look(g.look)
        return g
    Game.from_save = classmethod(from_save)
