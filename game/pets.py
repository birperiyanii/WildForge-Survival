"""v0.4.0 evcilleştirme ve evcil hayvanlar (Game'e PetMixin olarak eklenir).

Evcilleştirme sınıfları ve yöntemleri game/ecosystem.py ECO verisindedir:
  full  — kalıcı bağ, komutlar, yardımcı yetenekler (besleme, yavruyken yetiştirme, eyer, ritüel, onarım)
  trust — güven kazanılır (oyuncudan kaçmaz/saldırmaz, sevilebilir, küçük etkileşimler) ama sahiplenilemez
  None  — doğal davranışını sürdürür

Evcil hayvan ölmez: canı biterse "bayılır" (PET_KO_TIME sn), sonra az canla toparlanır ve biraz sadakat kaybeder.
Kalıcı ölüm kuralı henüz kararlaştırılmadı (config.PET_PERMADEATH = False, uygulanmıyor)."""

import math

from .config import TILE, DAY_LENGTH
from .items import ITEMS
from .ecosystem import eco, CMD_NAMES
from .entities import HOSTILE_AI, SPECS

MAX_PETS = 10
PET_KO_TIME = 90.0
FOLLOW_MIN, FOLLOW_MAX = 46.0, 78.0
PET_NAMES = {"wolf": ["Karabaş", "Boz", "Duman", "Kurtcan"], "fox": ["Kızıl", "Alev", "Tarçın"],
             "horse": ["Rüzgâr", "Yıldız", "Doru", "Şimşek"], "camel": ["Kervan", "Sabır", "Kum"],
             "rabbit": ["Pamuk", "Zıpzıp", "Kar"], "boar": ["Domi", "Toprak"], "mountain_goat": ["Keçiş", "Kaya"],
             "parrot": ["Lale", "Cıvıl"], "crow": ["Kuzgun", "Gece"], "eagle": ["Tuğrul", "Göktürk"],
             "hedgehog": ["Dikencik", "Fındık"], "chicken": ["Gıdgıd", "Benekli", "Tüylü"],
             "cow": ["Sarıkız", "Benekli", "Papatya"], "sheep": ["Pamuk", "Kuzucuk", "Yumak"], "clockwork_beetle": ["Çark", "Tıkır"]}
PET_FOODS = {"herb": ["berry", "winter_berry", "acorn", "fiber", "flower", "banana", "tropical_fruit",
                      "cactus_flesh", "mushroom", "pet_treat"],
             "carn": ["raw_meat", "cooked_meat", "raw_fish", "cooked_fish", "pet_treat"],
             "omni": ["raw_meat", "cooked_meat", "raw_fish", "cooked_fish", "berry", "acorn", "mushroom", "pet_treat"],
             "scav": ["raw_meat", "berry", "pet_treat", "raw_fish"],
             "insect": ["berry", "mushroom", "pet_treat"], "fungi": ["mushroom", "glow_mushroom"], "none": []}


def _d2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2


def pet_foods(kind):
    e = eco(kind)
    return set(e["foods"]) | set(PET_FOODS.get(e["diet"], []))


class PetMixin:
    def _init_pets(self, data=None):
        self.pet_store = []               # başka katmandaki / evine giden evcil hayvanlar
        self.mount = None
        self.last_attacker = None
        from .entities import AnimalManager
        for d in data or []:
            if not isinstance(d, dict) or d.get("kind") not in SPECS or not isinstance(d.get("pet"), dict):
                continue
            a = AnimalManager.animal_from(d, self.rng)
            a.pet = dict(d["pet"])
            a.pet.setdefault("pack", [])
            a.pet["pack"] = [list(s) if s else None for s in a.pet["pack"]]
            a.state = "idle"
            if a.layer == getattr(self, "depth", 0):
                self.animals.animals.append(a)
            else:
                self.pet_store.append(a)

    def all_pets(self):
        return [a for a in self.animals.animals if a.pet] + self.pet_store

    def pets_dump(self):
        return [a.to_dict() for a in self.all_pets()]

    # -------------------------------------------------------------- hedef seçimi
    def tame_target(self, r=44):
        """Önündeki, etkileşime uygun canlı (evcil, evcilleştirilebilir, güvenilir; uçan kartal dahil)."""
        fx, fy = self.front_point(20)
        p = self.player
        best, bd = None, r * r
        for a in self.animals.animals:
            if not a.alive:
                continue
            e = eco(a.kind)
            if not (a.pet or e["tame"] or a.trust):
                continue
            d = min(_d2(a.x, a.y, fx, fy), _d2(a.x, a.y, p.x, p.y))
            if a.ambient:
                d *= 0.6                 # havadaki kuşa ulaşmak biraz daha kolay
            if d < bd:
                best, bd = a, d
        return best

    # -------------------------------------------------------------- besleme / evcilleştirme
    def feed_animal(self, a, slot_idx):
        """Seçili eşyayı canlıya ver. True: eylem gerçekleşti (yemek yenmez)."""
        s = self.inventory.slots[slot_idx]
        if not s:
            return False
        item = s[0]
        e = eco(a.kind)
        if a.pet:
            return self._feed_pet(a, slot_idx, item)
        # onarım (mekanik canlı)
        if "repair" in e["by"] and item in e.get("repair", {}):
            return self._repair_step(a, slot_idx, item)
        # özel eşya (eyer) / ritüel (bağ tılsımı)
        if e.get("item") == item:
            if "ritual" in e["by"]:
                return self._ritual(a, slot_idx)
            if not a.trust:
                self.msg("%s sana henüz güvenmiyor. Önce elinden beslenmeli." % a.spec["name"], 3)
                return True
            if len(self.all_pets()) >= MAX_PETS:
                self.msg("En fazla %d evcil hayvanın olabilir." % MAX_PETS, 2.5)
                return True
            self.inventory.remove_from_slot(slot_idx, 1)
            self.make_pet(a)
            self.msg("%s eyerlendi ve artık senin! Binmek için onunla etkileşime geç." % a.pet["name"], 4)
            return True
        if item not in e["foods"] and item != "pet_treat":
            return False
        if not e["tame"]:
            return False
        if a.state == "broken":
            return False
        if "raise" in e["by"] and "feed" not in e["by"] and "trust" not in e["by"] and a.age != "baby":
            self.msg("Yetişkin %s evcilleşmez; ancak yavruyken yetiştirilebilir." % a.spec["name"].lower(), 3)
            return True
        if a.angry > 0 or a.state in ("chase",) or a.foe is not None:
            self.msg("%s şu an çok saldırgan." % a.spec["name"], 2)
            return True
        if a.trust and e["tame"] == "trust":
            self.inventory.remove_from_slot(slot_idx, 1)
            a.hunger = min(100.0, a.hunger + 30)
            self.floater(a.x, a.y + 26, "Mutlu")
            self._trust_gift(a)
            return True
        if a.trust and e.get("item"):
            self.msg("%s sana güveniyor. Evcilleştirmek için %s kullan." % (a.spec["name"], ITEMS[e["item"]]["name"]), 3)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        gain = 2.0 if (a.age == "baby" and "raise" in e["by"]) else 1.0
        if item == "pet_treat":
            gain += 0.5
        from .genetics import behavior as _bh
        gain *= max(1.0, _bh(a, "calm"))                            # v1.0.0.3.8: sakin genli canlı daha çabuk alışır (ürkek olan yavaşlamaz)
        a.tame += gain * self.rules.get("tame_mult", 1.0)          # v1.0.0 evcilleştirme hızı ayarı
        a.keep = True
        a.flee_timer = 0.0
        a.goal = None
        a.state = "eat"
        a.timer = 2.0
        a.vx = a.vy = 0.0
        a.hunger = min(100.0, a.hunger + 35)
        self.quest_event("feed")
        self.floater(a.x, a.y + 26, "Güven %d/%d" % (min(a.tame, e["need"]), e["need"]))
        self.sound("pet")
        if a.tame >= e["need"]:
            if e["tame"] == "trust" or e.get("item"):
                a.trust = True
                self.msg("%s sana güveniyor." % a.spec["name"] + (
                    " %s ile evcilleştirebilirsin." % ITEMS[e["item"]]["name"] if e.get("item") else
                    " Artık senden kaçmaz ve saldırmaz."), 4)
                self._journal_mark("trust", a.kind, "Güven kazandın: %s" % a.spec["name"])
                self.quest_event("tame")
            else:
                if len(self.all_pets()) >= MAX_PETS:
                    self.msg("En fazla %d evcil hayvanın olabilir." % MAX_PETS, 2.5)
                    return True
                self.make_pet(a)
                self.msg("%s evcilleşti! Adı: %s" % (a.spec["name"], a.pet["name"]), 4)
        else:
            self.msg("%s elinden yedi. Biraz daha güven kazanmalı." % a.spec["name"], 2)
        return True

    def _trust_gift(self, a):
        """Güvenilir canlılarla küçük etkileşimler."""
        if a.kind == "monkey" and a.pet is None and getattr(a, "gift_day", -1) != self.day:
            a.gift_day = self.day
            self.give({"banana" if self.rng.random() < 0.5 else "tropical_fruit": 1})
            self.msg("Maymun sana bir meyve getirdi!", 2.5)
        else:
            self.health.stamina = min(100.0, self.health.stamina + 10)
            self.msg("%s ile vakit geçirmek iyi geldi (+enerji)." % a.spec["name"], 2)

    def _ritual(self, a, slot_idx):
        if not self.is_night() and not (0.2 < self.time < 0.3 or 0.7 < self.time < 0.8):
            self.msg("Bağ ritüeli yalnızca şafakta, alacakaranlıkta ya da gece yapılabilir.", 3)
            return True
        if len(self.all_pets()) >= MAX_PETS:
            self.msg("En fazla %d evcil hayvanın olabilir." % MAX_PETS, 2.5)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        self.make_pet(a)
        self.msg("Bağ Tılsımı parladı: %s artık seninle! (%s)" % (a.spec["name"], a.pet["name"]), 4)
        return True

    def _repair_step(self, a, slot_idx, item):
        e = eco(a.kind)
        need = e["repair"]
        rp = a.__dict__.setdefault("repair", {})
        if rp.get(item, 0) >= need[item]:
            self.msg("Bu parça yeterli; diğer parçaları tak.", 2)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        rp[item] = rp.get(item, 0) + 1
        a.keep = True
        left = ", ".join("%d %s" % (need[k] - rp.get(k, 0), ITEMS[k]["name"]) for k in need if rp.get(k, 0) < need[k])
        self.sound("anvil")
        if left:
            self.msg("Onarım sürüyor. Kalan: %s" % left, 3)
            return True
        a.state = "idle"
        if len(self.all_pets()) >= MAX_PETS:
            self.msg("Onarıldı ama en fazla %d evcil hayvanın olabilir." % MAX_PETS, 3)
            return True
        self.make_pet(a)
        self.msg("Kurmalı böcek tıkırdayarak çalıştı ve sana bağlandı! (%s)" % a.pet["name"], 4)
        return True

    def make_pet(self, a, name=None):
        names = PET_NAMES.get(a.kind, ["Dost"])
        used = {p.pet["name"] for p in self.all_pets()}
        nm = name or next((n for n in names if n not in used), names[0] + " %d" % (len(used) + 1))
        e = eco(a.kind)
        owner = "Host"
        if getattr(self, "is_guest_turn", False):        # v0.5.1: misafir de besleyip evcilleştirebilir
            owner = getattr(self._cur_actor, "name", "Host")
        a.pet = {"name": nm, "owner": owner, "loyalty": 45.0 if a.age == "baby" else 35.0, "cmd": "follow",
                 "spot": None, "home": None, "pack": [None] * e["pack"], "ko": 0.0, "pat_day": -1, "pat_t": -99.0,
                 "since": self.day, "fed": 0}
        a.trust = True
        a.keep = True
        a.angry = a.flee_timer = 0.0
        a.foe = None
        a.goal = None
        a.layer = getattr(self, "depth", 0)
        a.state = "idle"
        a.mother = None if a.age == "adult" else a.mother
        self._journal_mark("pets", a.kind, "Evcilleştirdin: %s" % a.spec["name"])
        self.quest_event("tame")
        self.sound("pet")
        return a

    def release_pet(self, a):
        """v1.0.0.3.8 (kullanıcı): evcil hayvanı sahiplikten çıkar. Çantasındaki ve aksesuarlarındaki eşyalar sana
        geri döner (sığmayan yere bırakılır); hayvan yabani hayatına döner, sana saldırmaz."""
        if a is None or not a.pet:
            return False
        if self.mount == a.uid:
            self.dismount()
        p = self.player
        back = {}
        for sl in a.pet.get("pack") or []:
            if sl:
                back[sl[0]] = back.get(sl[0], 0) + sl[1]
        for it in (a.pet.get("gear") or {}).values():
            if it:
                iid = it[0] if isinstance(it, (list, tuple)) else it
                back[iid] = back.get(iid, 0) + 1
        rest = {}
        for iid, n in back.items():
            left = self.inventory.add(iid, n)
            if left:
                rest[iid] = left
        if rest:
            self.drop_items(rest, p.x, p.y)
        name = a.pet["name"]
        if a in self.pet_store:
            self.pet_store.remove(a)
            a.x, a.y = p.x + 24, p.y
            self.animals.animals.append(a)
        a.pet = None
        a.trust = True                      # eski dostun sana saldırmaz ve senden kaçmaz
        a.keep = False
        a.goal = None
        a.state = "idle"
        self.msg("%s artık özgür. Eşyaları sana geri verildi." % name, 3)
        self.sound("pet")
        return True

    def _feed_pet(self, a, slot_idx, item):
        e = eco(a.kind)
        if item not in pet_foods(a.kind) and item not in (e["breed"] or []):
            return False
        info = ITEMS[item]
        breed = item in (e["breed"] or [])
        if a.hunger >= 95 and not (breed and a.age == "adult"):
            self.msg("%s tok." % a.pet["name"], 1.5)
            return True
        self.inventory.remove_from_slot(slot_idx, 1)
        a.hunger = min(100.0, a.hunger + max(20, info.get("food", 10) * 2.5))
        a.thirst = min(100.0, a.thirst + info.get("water", 0) * 2)
        a.pet["loyalty"] = min(100.0, a.pet["loyalty"] + (3 if a.hunger < 60 else 1))
        a.pet["fed"] = a.pet.get("fed", 0) + 1
        if breed and a.age == "adult" and a.breed_cd <= 0:
            a.love = 40.0
            self.floater(a.x, a.y + 26, "Eş arıyor")
            self.msg("%s eş arıyor (yakında aynı türden tok bir evcil hayvan varsa yavru olabilir)." % a.pet["name"], 3)
        else:
            self.floater(a.x, a.y + 26, "Afiyet!")
        self.quest_event("feed")
        self.sound("eat")
        return True

    # -------------------------------------------------------------- etkileşimler (panelden)
    def pet_pat(self, a):
        """Sev: saatte bir sadakat artırır."""
        if self.play_time - a.pet.get("pat_t", -99) < DAY_LENGTH / 24.0:
            self.msg("%s mutlu görünüyor." % a.pet["name"], 1.5)
            return False
        a.pet["pat_t"] = self.play_time
        a.pet["loyalty"] = min(100.0, a.pet["loyalty"] + 4)
        self.floater(a.x, a.y + 26, "Mutlu")
        self.sound("pet")
        return True

    def pet_feed_best(self, a):
        foods = pet_foods(a.kind)
        for i, s in enumerate(self.inventory.slots):
            if s and s[0] in foods:
                return self._feed_pet(a, i, s[0])
        self.msg("Çantanda %s için uygun yiyecek yok." % a.pet["name"], 2.5)
        return False

    def pet_heal(self, a):
        for it in ("bandage", "herbal_remedy", "medicine", "health_potion"):
            if self.inventory.count(it):
                self.inventory.remove(it, 1)
                a.hp = min(self.pet_max_hp(a), a.hp + self.pet_max_hp(a) * 0.45)
                if a.pet.get("ko"):
                    a.pet["ko"] = 0.0
                    a.state = "idle"
                self.msg("%s tedavi edildi." % a.pet["name"], 2)
                return True
        self.msg("Tedavi için sargı ya da ilaç gerekiyor.", 2.5)
        return False

    def pet_max_hp(self, a):
        return float(a.spec["hp"]) * (0.4 if a.age == "baby" else 1.0)

    def pet_rename(self, a, name):
        name = "".join(ch for ch in str(name) if ch.isprintable()).strip()[:16]
        if name:
            a.pet["name"] = name
        return a.pet["name"]

    def pet_set_home(self, a):
        p = self.player
        a.pet["home"] = [p.x, p.y, getattr(self, "depth", 0)]
        self.msg("%s için ev noktası belirlendi." % a.pet["name"], 2)

    def pet_obeys(self, a):
        lo = a.pet["loyalty"]
        if lo >= 25 or self.rng.random() < 0.6:
            return True
        self.msg("%s seni dinlemedi (sadakat düşük: besle ve sev)." % a.pet["name"], 2.5)
        return False

    def pet_command(self, a, cmd):
        e = eco(a.kind)
        if cmd not in e["cmds"]:
            return False
        if a.pet.get("ko"):
            self.msg("%s yaralı; önce iyileşmeli." % a.pet["name"], 2)
            return False
        if not self.pet_obeys(a):
            return False
        p = self.player
        if cmd in ("stay", "guard"):
            a.pet["spot"] = [a.x, a.y]
        elif cmd == "goto":
            mk = [m for m in self.map_markers if m.get("layer", 0) == getattr(self, "depth", 0) and not m.get("quest")]
            if mk:
                m = mk[-1]
                a.pet["spot"] = [(m["tx"] + 0.5) * TILE, (m["ty"] + 0.5) * TILE]
                self.msg("%s işaretlediğin noktaya ('%s') gidiyor." % (a.pet["name"], m.get("label", "işaret")), 2.5)
            else:
                fx, fy = p.facing
                a.pet["spot"] = [p.x + fx * 6 * TILE, p.y + fy * 6 * TILE]
                self.msg("%s önündeki noktaya gidiyor (haritaya işaret koyarak hedef seçebilirsin)." % a.pet["name"],
                         3)
        elif cmd == "home" and not a.pet.get("home"):
            self.msg("%s için ev yok: hayvan yatağı koy ya da 'Ev burası' de." % a.pet["name"], 3)
            return False
        if a.uid == self.mount and cmd not in ("follow",):
            self.dismount()
        a.pet["cmd"] = cmd
        a.foe = None
        self.floater(a.x, a.y + 26, CMD_NAMES[cmd])
        return True

    # -------------------------------------------------------------- yardımcı yetenekler
    def pet_ability(self, a, ab):
        e = eco(a.kind)
        if ab not in e["helpers"] and ab != "pack":
            return False
        if a.pet.get("ko"):
            self.msg("%s yaralı." % a.pet["name"], 2)
            return False
        if ab == "mount":
            return self.mount_pet(a)
        if a.hunger < 10:
            self.msg("%s çok aç; önce beslemelisin." % a.pet["name"], 2.5)
            return False
        if ab in ("find", "find_ore", "track"):
            return self._pet_find(a, ab)
        if ab == "scout":
            return self._pet_scout(a)
        if ab == "fly":
            return self._pet_fly(a)
        return False

    def _pet_find(self, a, ab):
        w = self.world
        p = self.player
        if a.pet.get("cd_find", -99) > self.play_time:
            self.msg("%s dinleniyor; birazdan yine arayabilir." % a.pet["name"], 2)
            return False
        tx, ty = int(p.x // TILE), int(p.y // TILE)
        best = None
        if ab == "track":                       # iz sürme: en yakın av hayvanı
            cands = [o for o in self.animals.animals if o.alive and not o.pet and not o.ambient and o is not a]
            if cands:
                o = min(cands, key=lambda o: _d2(o.x, o.y, p.x, p.y))
                best = (int(o.x // TILE), int(o.y // TILE), "İz: " + o.spec["name"])
        else:
            want = ("ore_",) if ab == "find_ore" else ("fruit_bush", "winter_bush", "bush", "mushroom", "glow_mushroom",
                                                      "coconut", "banana_tree", "supply_crate", "artifact_pile")
            bd = 10 ** 9
            for oid, o in w.objects.items():
                k = o["kind"]
                ok = k.startswith("ore_") if ab == "find_ore" else (k in want and (o["state"] in ("", "berries")))
                if not ok:
                    continue
                d = (o["tx"] - tx) ** 2 + (o["ty"] - ty) ** 2
                if 9 < d < bd:
                    bd = d
                    best = (o["tx"], o["ty"], "Bulundu: " + (k[4:] if k.startswith("ore_") else k))
            if best and ab == "find_ore":
                best = (best[0], best[1], "Cevher: " + ITEMS.get(best[2][13:], {"name": "cevher"})["name"])
        a.pet["cd_find"] = self.play_time + 30.0
        if best is None:
            self.msg("%s bir şey bulamadı." % a.pet["name"], 2)
            return False
        self.map_markers[:] = [m for m in self.map_markers if not m.get("pet_find")]
        self.map_markers.append({"tx": best[0], "ty": best[1], "layer": getattr(self, "depth", 0), "label": best[2],
                                 "kind": "custom", "pet_find": True})
        dx, dy = best[0] - tx, best[1] - ty
        dirn = ("doğuda" if dx > 0 else "batıda") if abs(dx) > abs(dy) else ("kuzeyde" if dy > 0 else "güneyde")
        self.msg("%s bir şey buldu: %s, %d karo %s (haritada işaretli)." % (a.pet["name"], best[2],
                                                                            int(math.hypot(dx, dy)), dirn), 4)
        a.hunger = max(0.0, a.hunger - 4)
        self.sound("pet")
        return True

    def _pet_scout(self, a):
        if a.pet.get("cd_scout", -99) > self.play_time:
            self.msg("%s dinleniyor." % a.pet["name"], 2)
            return False
        a.pet["cd_scout"] = self.play_time + 120.0
        p = self.player
        cx, cy = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4
        n = 0
        for dy in range(-5, 6):
            for dx in range(-5, 6):
                if dx * dx + dy * dy <= 25 and (cx + dx, cy + dy) not in self.world.explored:
                    self.world.explored.add((cx + dx, cy + dy))
                    n += 1
        self.msg("%s gökyüzünden çevreyi gözetledi: haritada %d yeni bölge." % (a.pet["name"], n), 3.5)
        return True

    def _pet_fly(self, a):
        if getattr(self, "depth", 0) != 0:
            self.msg("Yeraltında uçamaz.", 2)
            return False
        if a.pet.get("fly_day") == self.day:
            self.msg("%s bugün seni zaten taşıdı." % a.pet["name"], 2)
            return False
        if a.energy < 60:
            self.msg("%s yorgun." % a.pet["name"], 2)
            return False
        bx, by = self.respawn_point()
        p = self.player
        if math.hypot(bx - p.x, by - p.y) > 160 * TILE:
            self.msg("Evin çok uzak (en fazla 160 karo).", 2.5)
            return False
        a.pet["fly_day"] = self.day
        a.energy -= 60
        self.dismount()
        p.x, p.y = bx, by
        a.x, a.y = bx + 20, by
        self.msg("%s seni evine taşıdı." % a.pet["name"], 3)
        return True

    # -------------------------------------------------------------- binek
    def mount_pet(self, a):
        e = eco(a.kind)
        if "mount" not in e["helpers"]:
            return False
        if a.age != "adult":
            self.msg("Yavruya binilmez.", 2)
            return False
        if self.ride:
            return False
        if a.energy < 15:
            self.msg("%s çok yorgun; dinlenmeli." % a.pet["name"], 2.5)
            return False
        if _d2(a.x, a.y, self.player.x, self.player.y) > 120 * 120:
            self.msg("%s'e binmek için yanına git." % a.pet["name"], 2)
            return False
        self.mount = a.uid
        a.pet["cmd"] = "follow"
        self.player.x, self.player.y = a.x, a.y
        self.msg("%s'e bindin. İnmek için Vur/Topla'ya boşta bas." % a.pet["name"], 3)
        self.sound("pet")
        return True

    def dismount(self):
        if self.mount is None:
            return
        a = self.mounted_pet()
        self.mount = None
        if a is not None:
            p = self.player
            for dx, dy in ((-24, 0), (24, 0), (0, -24), (0, 24)):
                if not self.world.collides(p.x + dx, p.y + dy, p.radius):
                    p.x += dx
                    p.y += dy
                    break
            self.msg("%s'den indin." % a.pet["name"], 1.5)

    def mounted_pet(self):
        if self.mount is None:
            return None
        for a in self.animals.animals:
            if a.uid == self.mount and a.pet:
                return a
        self.mount = None
        return None

    def mount_speed(self):
        a = self.mounted_pet()
        if a is None:
            return 1.0
        m = eco(a.kind)["mount"]
        k = m["speed"] * a.speed_k * self.gear_mount_k(a)
        if a.hunger < 10 or a.energy < 15:
            k = 1.0 + (k - 1.0) * 0.4
        return k

    def mount_swims(self):
        a = self.mounted_pet()
        return bool(a and eco(a.kind)["mount"].get("swim"))

    def mount_tick(self, dt, moving, running):
        a = self.mounted_pet()
        if a is None:
            return
        cost = (1.6 if running else 0.45) if moving else -1.5
        a.energy = max(0.0, min(100.0, a.energy - cost * dt * (100.0 / eco(a.kind)["mount"]["stamina"])))
        p = self.player
        a.x, a.y = p.x, p.y
        a.face_left = p.dir == "left" or (p.dir != "right" and a.face_left)
        if moving:
            a.anim += dt * (6 + (6 if running else 0))
            a.vx, a.vy = (1.0 if p.dir == "right" else (-1.0 if p.dir == "left" else 0.5)) * 60, 0.0
        else:
            a.vx = a.vy = 0.0
        if a.energy <= 2:
            self.msg("%s yoruldu; indin." % a.pet["name"], 2.5)
            self.dismount()

    # -------------------------------------------------------------- taşıma (çanta)
    def pet_pack_give(self, a, inv_idx):
        s = self.inventory.slots[inv_idx]
        pack = a.pet["pack"]
        if not s or not pack:
            return False
        for i, ps in enumerate(pack):
            if ps and ps[0] == s[0] and len(ps) == 2 and len(s) == 2:
                room = ITEMS[s[0]].get("stack", 1) - ps[1]
                if room > 0:
                    k = min(room, s[1])
                    ps[1] += k
                    self.inventory.remove_from_slot(inv_idx, k)
                    return True
        for i, ps in enumerate(pack):
            if ps is None:
                pack[i] = list(s)
                self.inventory.slots[inv_idx] = None
                self.inventory._changed()
                return True
        self.msg("%s daha fazla taşıyamaz." % a.pet["name"], 2)
        return False

    def pet_pack_take(self, a, pidx):
        pack = a.pet["pack"]
        if pidx >= len(pack) or not pack[pidx]:
            return False
        s = pack[pidx]
        if len(s) > 2:
            if self.inventory.add_slot(list(s)):
                return False
            pack[pidx] = None
            return True
        left = self.inventory.add(s[0], s[1])
        if left:
            s[1] = left
            self.msg("Çantada yer yok.", 2)
            return False
        pack[pidx] = None
        return True

    # -------------------------------------------------------------- hasar
    def pet_hurt(self, a, dmg, src=None):
        if a.pet.get("ko"):
            return
        a.hp -= dmg
        a.hurt = 0.25
        if src is not None and getattr(src, "uid", None) is not None and not getattr(src, "pet", None):
            a.foe = src.uid
        if a.hp <= 0:
            a.hp = 1.0
            a.pet["ko"] = PET_KO_TIME
            a.state = "ko"
            a.vx = a.vy = 0.0
            a.foe = None
            if self.mount == a.uid:
                self.dismount()
            self.msg("%s ağır yaralandı ve bayıldı! Dinlenince toparlanacak (sargıyla hemen iyileşir)."
                     % a.pet["name"], 4)

    # -------------------------------------------------------------- evcil hayvan yapay zekâsı
    def pet_step(self, a, dt):
        am = self.animals
        pt = a.pet
        a.hurt = max(0.0, a.hurt - dt)
        a.attack_cd = max(0.0, a.attack_cd - dt)
        a.love = max(0.0, a.love - dt)
        a.breed_cd = max(0.0, a.breed_cd - dt)
        self._pet_needs(a, dt)
        self.pet_gear_tick(a, dt)                      # v1.0.0 aksesuarlar (kayış)
        if pt.get("ko"):
            pt["ko"] = max(0.0, pt["ko"] - dt)
            a.vx = a.vy = 0.0
            a.state = "ko"
            if pt["ko"] <= 0:
                a.hp = self.pet_max_hp(a) * 0.25
                pt["loyalty"] = max(self.gear_loyalty_floor(a), pt["loyalty"] - 3)
                a.state = "idle"
                self.msg("%s kendine geldi." % pt["name"], 2.5)
            return
        if a.uid == self.mount:
            return
        p = self.player
        own = pt.get("owner", "Host")                    # v0.5.1: misafirin evcil hayvanı misafiri izler
        if own != "Host":
            ga = getattr(self, "guests", {}).get(own)
            if ga is not None and ga.connected:
                p = self.actor_player(ga)
        cmd = pt.get("cmd", "follow")
        d2p = _d2(a.x, a.y, p.x, p.y)
        slow = 0.6 if a.hunger < 5 else 1.0
        sp = a.spec["speed"] * a.speed_k * slow
        run = a.spec.get("run", sp * 2) * a.speed_k * slow
        target = None
        # kavga hedefi
        foe = self._pet_foe(a, cmd)
        if foe is not None:
            self._pet_fight(a, foe, run, dt)
            self._pet_move(a, dt)
            return
        if cmd in ("follow", "come", "attack", "defend"):
            if d2p > 700 * 700 and not a.ambient:
                ang = self.rng.uniform(0, math.tau)
                for k in range(6):
                    x, y = p.x + math.cos(ang + k) * 60, p.y + math.sin(ang + k) * 60
                    if not self.world.collides(x, y, a.radius):
                        a.x, a.y = x, y
                        break
                return
            if d2p > FOLLOW_MAX ** 2 or (cmd == "come" and d2p > 40 * 40):
                target = (p.x, p.y, run if d2p > 220 * 220 or cmd == "come" else sp * 1.3)
            elif cmd == "come":
                pt["cmd"] = "follow"
        elif cmd == "away":
            if d2p < 150 * 150:
                target = (a.x + (a.x - p.x), a.y + (a.y - p.y), sp)
        elif cmd in ("stay", "guard", "goto"):
            spot = pt.get("spot")
            if spot and _d2(a.x, a.y, spot[0], spot[1]) > 20 * 20:
                target = (spot[0], spot[1], sp)
            elif cmd == "goto":
                pt["cmd"] = "stay"
        elif cmd == "home":
            h = pt.get("home")
            if h:
                if h[2] != getattr(self, "depth", 0) or _d2(a.x, a.y, h[0], h[1]) > 1500 * 1500:
                    if d2p > 500 * 500 or h[2] != getattr(self, "depth", 0):
                        self._send_home(a)
                        return
                    target = (h[0], h[1], run)
                elif _d2(a.x, a.y, h[0], h[1]) > 24 * 24:
                    target = (h[0], h[1], sp)
                else:
                    pt["cmd"] = "stay"
                    pt["spot"] = [h[0], h[1]]
        if target is None:
            # ihtiyaç: yemlik/suluk/yatak yakınsa kullan
            if self._pet_use_infra(a):
                pass
            elif cmd in ("stay", "guard"):
                a.vx = a.vy = 0.0
                a.state = "sit" if a.energy < 90 else "idle"
            else:
                a.timer -= dt
                if a.timer <= 0:
                    a.timer = self.rng.uniform(1.0, 2.5)
                    if self.rng.random() < 0.5:
                        a.vx = a.vy = 0.0
                        a.state = "idle"
                    else:
                        ang = self.rng.uniform(0, math.tau)
                        a.vx, a.vy = math.cos(ang) * sp * 0.5, math.sin(ang) * sp * 0.5
                        a.state = "walk"
                if cmd in ("follow", "come") and d2p > FOLLOW_MIN ** 2 and a.state == "walk":
                    dx, dy = p.x - a.x, p.y - a.y
                    d = math.sqrt(d2p) or 1
                    a.vx, a.vy = dx / d * sp * 0.4, dy / d * sp * 0.4
        else:
            tx, ty, s_ = target
            if not a.ambient:                  # v0.5.1: engel varsa A* ile dolaşarak gider
                from .pathfind import waypoint
                tx, ty = waypoint(self.world, a, tx, ty, self.play_time)
            am._set_vel(a, tx - a.x, ty - a.y, s_)
            a.state = "walk"
        self._pet_breed(a)
        ox, oy = a.x, a.y
        self._pet_move(a, dt)
        if target is not None and not a.ambient:     # engele takılan evcil hayvan: yana kay ya da yetiş
            moved = abs(a.x - ox) + abs(a.y - oy)
            a._stk = (getattr(a, "_stk", 0.0) + dt) if moved < target[2] * dt * 0.3 else 0.0
            if a._stk > 0.6:
                side = (-a.vy, a.vx) if (int(self.play_time) % 2) else (a.vy, -a.vx)
                nx, ny = a.x + side[0] * dt * 1.5, a.y + side[1] * dt * 1.5
                if not self.world.collides(nx, ny, a.radius):
                    a.x, a.y = nx, ny
            if a._stk > 2.5 and cmd in ("follow", "come", "attack", "defend"):
                for k in range(8):
                    ang = k * math.pi / 4
                    x, y = p.x - math.cos(ang) * 50, p.y - math.sin(ang) * 50
                    if not self.world.collides(x, y, a.radius):
                        a.x, a.y = x, y
                        break
                a._stk = 0.0

    def _pet_move(self, a, dt):
        if a.ambient:                       # kartal: engelsiz uçar
            a.x += a.vx * dt
            a.y += a.vy * dt
            a.bob += dt * 6
            if abs(a.vx) > 1:
                a.face_left = a.vx < 0
            a.anim += dt * 8
            return
        self.animals._move(a, dt)

    def _pet_needs(self, a, dt):
        e = eco(a.kind)
        if e["diet"] != "none":
            a.hunger = max(0.0, a.hunger - dt * 100.0 / (DAY_LENGTH * 1.5))
            a.thirst = max(0.0, a.thirst - dt * 100.0 / (DAY_LENGTH * 1.2))
        resting = a.state in ("idle", "sit", "sleep") or a.pet.get("cmd") in ("stay", "home")
        a.energy = max(0.0, min(100.0, a.energy + dt * (1.2 if resting else -0.12)))
        if a.age == "baby":
            a.grow -= dt * (1.5 if a.hunger > 50 else 1.0)
            if a.grow <= 0:
                a.age = "adult"
                a.hp = self.pet_max_hp(a)
                self.msg("%s büyüdü ve yetişkin oldu!" % a.pet["name"], 3)
        a._pt = getattr(a, "_pt", 0.0) + dt
        if a._pt >= 10.0:                  # sadakat ve iyileşme (seyrek)
            a._pt = 0.0
            pt = a.pet
            if a.hunger <= 0 or a.thirst <= 0:
                pt["loyalty"] = max(self.gear_loyalty_floor(a),
                                    pt["loyalty"] - (0.25 if self.gear_loyalty_floor(a) else 0.5))
            elif a.hunger > 50 and a.thirst > 40:
                pt["loyalty"] = min(100.0, pt["loyalty"] + 0.05)
                if not pt.get("ko"):
                    a.hp = min(self.pet_max_hp(a), a.hp + self.pet_max_hp(a) * 0.04)
            if a.thirst < 50 and self.world.water_near(a.x, a.y, TILE * 3):
                a.thirst = 100.0               # yakındaki sudan içer

    def _pet_use_infra(self, a):
        """Ağıl altyapısı: yakındaki yemlik (yiyecek), suluk (su) ve hayvan yatağı (dinlenme)."""
        a._infra_t = getattr(a, "_infra_t", 0.0) - 1
        if a._infra_t > 0:
            return False
        a._infra_t = 30
        w = self.world
        tx, ty = int(a.x // TILE), int(a.y // TILE)
        used = False
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                o = w.obj_at(tx + dx, ty + dy)
                if o is None:
                    continue
                k = o["kind"]
                if k == "feeder" and a.hunger < 60 and o["data"].get("food", 0) > 0:
                    o["data"]["food"] -= 1
                    a.hunger = min(100.0, a.hunger + 45)
                    used = True
                elif k == "water_trough" and a.thirst < 60 and o["data"].get("water", 0) > 0:
                    o["data"]["water"] -= 1
                    a.thirst = 100.0
                    used = True
                elif k == "pet_bed" and abs(dx) <= 2 and abs(dy) <= 2:
                    a.energy = min(100.0, a.energy + 15)
                    if not a.pet.get("home"):
                        a.pet["home"] = [(o["tx"] + 0.5) * TILE, (o["ty"] + 0.5) * TILE, getattr(self, "depth", 0)]
        return used

    def _pet_foe(self, a, cmd):
        e = eco(a.kind)
        if not (set(e["helpers"]) & {"defend", "hunt"}) or a.age != "adult" or a.pet["loyalty"] < 15:
            return None
        if a.hunger < 5:
            return None
        p = self.player
        am = self.animals
        if a.foe is not None:
            t = self.entity_by_uid(a.foe)
            if t is not None and self.entity_alive(t) and not getattr(t, "pet", None) \
                    and _d2(t.x, t.y, a.x, a.y) < 360 * 360:
                return t
            a.foe = None
        cands = []
        if cmd == "attack":
            for o in am.animals:
                if o.alive and not o.pet and not o.trust and not o.ambient and o is not a \
                        and _d2(o.x, o.y, p.x, p.y) < 260 * 260:
                    hostile = o.spec["ai"] in HOSTILE_AI
                    if hostile or "hunt" in e["helpers"]:
                        cands.append(o)
        elif cmd == "guard":
            sx, sy = a.pet.get("spot") or (a.x, a.y)
            cands = [o for o in am.animals if o.alive and not o.pet and not o.trust and o.spec["ai"] in HOSTILE_AI
                     and _d2(o.x, o.y, sx, sy) < 170 * 170]
        elif cmd in ("defend", "follow"):
            if self.last_attacker is not None:
                t = self.entity_by_uid(self.last_attacker)
                if t is not None and t.alive and not t.pet and _d2(t.x, t.y, p.x, p.y) < 300 * 300 \
                        and (cmd == "defend" or "defend" in e["helpers"]):
                    return t
        if not cands:
            return None
        t = min(cands, key=lambda o: _d2(o.x, o.y, a.x, a.y))
        a.foe = t.uid
        return t

    def _pet_fight(self, a, t, run, dt):
        e = eco(a.kind)
        reach = a.radius + t.radius + 6
        d2 = _d2(a.x, a.y, t.x, t.y)
        a.state = "chase"
        if d2 > reach * reach:
            self.animals._set_vel(a, t.x - a.x, t.y - a.y, run)
            return
        a.vx *= 0.2
        a.vy *= 0.2
        if a.attack_cd > 0:
            return
        a.attack_cd = 1.1
        dmg = e.get("dmg", 3) * (0.7 + 0.5 * a.pet["loyalty"] / 100.0)
        t.hp -= dmg
        t.hurt = 0.25
        t.sleep = False
        if t.spec["ai"] in HOSTILE_AI:
            t.foe = a.uid
            t.angry = max(t.angry, 5.0)
        else:
            t.flee_timer = 2.0
        self.burst(t.x, t.y, (0.75, 0.1, 0.1), 3)
        if t.hp <= 0 and t.alive:
            t.alive = False
            a.foe = None
            if self.last_attacker == t.uid:
                self.last_attacker = None
            self.animals.note_kill(t, by_player=True)
            drops = dict(t.spec.get("drops", {}))
            if t.age == "baby":
                drops = {k: 1 for k in drops}
            if drops:
                self.drop_items(drops, t.x, t.y)   # avcılık desteği: av yere düşer, oyuncu toplar
            self.quest_event("kill", t.kind)
            self.floater(a.x, a.y + 26, "%s: %s avlandı" % (a.pet["name"], t.spec["name"]))

    def _pet_breed(self, a):
        if a.love <= 0 or a.age != "adult" or a.breed_cd > 0:
            return
        for o in self.animals.animals:
            if o is not a and o.pet and o.kind == a.kind and o.love > 0 and o.age == "adult" \
                    and _d2(a.x, a.y, o.x, o.y) < 110 * 110:
                if len(self.all_pets()) >= MAX_PETS:
                    self.msg("Yavru için yer yok (en fazla %d evcil hayvan)." % MAX_PETS, 3)
                    a.love = o.love = 0.0
                    return
                b = self.animals.birth(a, o, tamed_owner=True)
                self.make_pet(b)
                b.pet["loyalty"] = 60.0
                b.pet["home"] = a.pet.get("home")
                a.love = o.love = 0.0
                self.msg("%s ve %s'in yavrusu oldu: %s!" % (a.pet["name"], o.pet["name"], b.pet["name"]), 4)
                self.journal_event("Evcil hayvanların yavruladı: %s" % a.spec["name"])
                return

    def _send_home(self, a):
        h = a.pet["home"]
        self.animals.animals.remove(a)
        a.x, a.y = h[0], h[1]
        a.layer = h[2]
        a.vx = a.vy = 0.0
        a.pet["cmd"] = "stay"
        a.pet["spot"] = [h[0], h[1]]
        if a.layer == getattr(self, "depth", 0):
            self.animals.animals.append(a)
        else:
            self.pet_store.append(a)

    def store_pets_tick(self, dt):
        """Başka katmandaki evcil hayvanların ihtiyaçları (seyrek, AI yok)."""
        for a in self.pet_store:
            self._pet_needs(a, dt)
            if a.hunger < 60 or a.thirst < 60:
                a._infra_t = 0
                h = a.pet.get("home")
                if h:
                    w = self.layers.get(h[2]) if hasattr(self, "layers") else None
                    if w is not None:
                        cur = self.world
                        self.world = w
                        try:
                            self._pet_use_infra(a)
                        finally:
                            self.world = cur

    # -------------------------------------------------------------- katman geçişi
    def pets_on_layer_change(self, old_animals, new_d):
        """Takip eden evcil hayvanlar oyuncuyla katman değiştirir; diğerleri bulundukları katmanda kalır."""
        p = self.player
        keep = []
        for a in old_animals:
            if not a.pet:
                continue
            follows = a.pet.get("cmd") in ("follow", "come", "attack", "defend") and not a.pet.get("ko") \
                or a.uid == self.mount
            if follows:
                a.layer = new_d
                a.x, a.y = p.x + self.rng.uniform(-20, 20), p.y + self.rng.uniform(-20, 20)
                keep.append(a)
            else:
                self.pet_store.append(a)
        back = [a for a in self.pet_store if a.layer == new_d]
        self.pet_store = [a for a in self.pet_store if a.layer != new_d]
        return keep + back

    def pet_status(self, a):
        """Panel için okunur durum."""
        pt = a.pet
        if pt.get("ko"):
            return "Bayıldı (%d sn)" % pt["ko"]
        if a.uid == self.mount:
            return "Biniliyor"
        st = {"follow": "Seni takip ediyor", "stay": "Bekliyor", "come": "Geliyor", "away": "Uzakta duruyor",
              "guard": "Koruyor", "attack": "Saldırıyor", "defend": "Seni savunuyor", "home": "Eve dönüyor",
              "goto": "Noktaya gidiyor"}.get(pt.get("cmd"), "")
        if a.layer != getattr(self, "depth", 0):
            st += " (başka katmanda)"
        if a.hunger < 15:
            st += " · çok aç"
        elif a.energy < 15:
            st += " · yorgun"
        if a.age == "baby":
            st += " · yavru (%d dk sonra büyür)" % max(1, a.grow // 60)
        return st
