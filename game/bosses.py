"""v0.3.0: boss altyapısı ve ilk üç boss.

Her boss VERİDİR: görünüm, sağlık/hasar, hız, zayıflıklar, aşamalar (sağlık eşiği → saldırı listesi),
saldırı tanımları, ganimet (ilk zafer ve tekrar), karşılaşma koşulu (sunak/yuva) ve yeniden doğma.
Saldırılar önce yere kırmızı uyarı alanı çizer ("telegraph"), süre dolunca hasar verir: oyuncu
düzeni gözlemleyip doğru anda kaçar ya da saldırır.

Çok oyunculu hazırlık: BOSS_BALANCE merkezî; oyuncu sayısına göre sağlık/hasar/saldırı sıklığı
ölçeklenir ve hedef her zaman en yakın oyuncudan seçilir (bu sürümde tek oyuncu)."""

import math

from .config import TILE
from .equipment import new_meta
from .items import ITEMS

BOSS_BALANCE = {"players": 1, "hp_per_extra": 0.75, "dmg_per_extra": 0.15, "rate_per_extra": 0.12,
                "leash": 720.0, "max_fight": 900.0}

ATTACKS = {
    # tip: melee (yakın vuruş), circle (alan), cone (ön koni), rain (rastgele daireler), shot (mermi),
    #      charge (hücum), summon (yardımcı çağır)
    "punch": {"type": "melee", "reach": 46, "windup": 0.5, "dmg": 16, "cd": 1.4, "name": "Yumruk"},
    "bite": {"type": "melee", "reach": 40, "windup": 0.4, "dmg": 14, "cd": 1.2, "name": "Isırık", "cause": "bite"},
    "slam": {"type": "circle", "r": 78, "windup": 0.9, "dmg": 20, "cd": 2.2, "name": "Yer Sarsma"},
    "quake": {"type": "circle", "r": 135, "windup": 1.3, "dmg": 26, "cd": 3.4, "name": "Deprem"},
    "rock_throw": {"type": "shot", "dmg": 14, "speed": 280, "cd": 1.8, "name": "Kaya Fırlatma", "count": 1},
    "web": {"type": "shot", "dmg": 6, "speed": 300, "cd": 1.6, "name": "Ağ", "effect": "slow", "count": 1},
    "poison_spit": {"type": "shot", "dmg": 8, "speed": 320, "cd": 1.6, "name": "Zehir Tükürüğü", "effect": "poison",
                    "count": 3},
    "charge": {"type": "charge", "windup": 0.7, "dmg": 18, "cd": 3.0, "name": "Hücum", "speed": 3.2},
    "lunge": {"type": "charge", "windup": 0.35, "dmg": 14, "cd": 1.4, "name": "Atılma", "speed": 3.6},
    "summon": {"type": "summon", "kind": "cave_spider", "n": 2, "cd": 9.0, "name": "Yavru Çağırma"},
    "fire_breath": {"type": "cone", "len": 165, "w": 80, "windup": 1.0, "dmg": 22, "cd": 2.8, "name": "Ateş Soluğu"},
    "lava_rain": {"type": "rain", "r": 44, "n": 4, "windup": 1.25, "dmg": 18, "cd": 3.2, "name": "Lav Yağmuru"},
}

BOSSES = {
    "stone_golem": {
        "name": "Taş Golem", "hp": 420, "armor": 6, "radius": 26, "speed": 38, "sprite": "boss_golem",
        "weak": {"blunt": 1.6, "energy": 1.1, "slash": 0.6, "pierce": 0.7},
        "hint": "Kılıçlar taş gövdesinde seker; ağır darbeler (çekiç) onu çatlatır.",
        "phases": [(1.0, ["punch", "slam"]), (0.6, ["punch", "slam", "rock_throw"]),
                   (0.3, ["quake", "rock_throw", "charge"])],
        "shrine": "golem_altar", "where": "Antik Yeraltı'ndaki gizli odalarda bir sunak",
        "summon": {"ancient_coin": 3}, "respawn_days": 2,
        "loot_first": {"golem_core": 1, "relic": 1, "stone_brick": 8, "arcane_tome": 1, "spellbook_crystal": 1}, "recipes_first": ["w_golem_hammer"],
        "loot": {"stone_brick": 6, "gold_ore": 3, "ancient_coin": 4}, "gear_drop": ("steel_hammer", 3),
    },
    "spider_queen": {
        "name": "Kraliçe Örümcek", "hp": 300, "armor": 2, "radius": 22, "speed": 68, "sprite": "boss_spider",
        "weak": {"pierce": 1.5, "energy": 1.25, "blunt": 0.8},
        "hint": "Mızrak ve oklar onu uzakta tutar; kırmızı alanlardan uzak dur.",
        "phases": [(1.0, ["bite", "web"]), (0.6, ["bite", "web", "summon"]),
                   (0.3, ["lunge", "poison_spit", "summon"])],
        "shrine": "spider_nest", "where": "Derin Mağaralar'daki örümcek yuvaları (yuvaya vur)",
        "summon": {}, "respawn_days": 3,
        "loot_first": {"venom_gland": 1, "spider_silk": 3, "arcane_tome": 1, "spellbook_nature": 1}, "recipes_first": ["w_venom_dagger", "w_composite_bow"],
        "loot": {"spider_silk": 2, "fiber": 6}, "gear_drop": ("silver_dagger", 3),
    },
    "ember_wyrm": {
        "name": "Kor Yılanı", "hp": 520, "armor": 4, "radius": 28, "speed": 55, "sprite": "boss_wyrm",
        "weak": {"energy": 1.5, "pierce": 1.1, "slash": 0.9}, "heat_aura": True,
        "hint": "Kristal asanın enerjisi pullarını deler. Ateş soluğundan önce başını kaldırır.",
        "phases": [(1.0, ["bite", "fire_breath"]), (0.5, ["fire_breath", "lava_rain", "bite"]),
                   (0.25, ["charge", "lava_rain", "fire_breath"])],
        "shrine": "fire_shrine", "where": "Volkanik Bölge'deki ateş sunakları",
        "summon": {"crystal_shard": 2}, "respawn_days": 3,
        "loot_first": {"wyrm_scale": 3, "ruby": 2, "arcane_tome": 1, "spellbook_fire": 1}, "recipes_first": ["a_wyrm_scale_chest", "w_star_staff"],
        "loot": {"obsidian": 4, "ruby": 1, "wyrm_scale": 1}, "gear_drop": ("crystal_sword", 4),
    },
}
SHRINE_BOSS = {b["shrine"]: bid for bid, b in BOSSES.items()}


def scale(players=None):
    n = max(1, int(players or BOSS_BALANCE["players"]))
    return (1 + BOSS_BALANCE["hp_per_extra"] * (n - 1), 1 + BOSS_BALANCE["dmg_per_extra"] * (n - 1),
            1 + BOSS_BALANCE["rate_per_extra"] * (n - 1))


class Boss:
    is_boss = True
    ambient = False

    def __init__(self, bid, x, y, players=1):
        d = BOSSES[bid]
        self.bid = bid
        self.spec = {"name": d["name"], "weak": d["weak"], "armor": d["armor"], "ai": "boss"}
        self.kind = bid
        hp_m, self.dmg_m, self.rate_m = scale(players)
        self.dmg_m *= BOSSES[bid].get("mod_dmg", 1.0) if bid in BOSSES else 1.0      # v1.1.1 boss modu
        self.max_hp = d["hp"] * hp_m
        self.hp = self.max_hp
        self.x, self.y = x, y
        self.home = (x, y)
        self.radius = d["radius"]
        self.alive = True
        self.phase = 0
        self.cds = {}
        self.action = None            # {"atk", "t", ...}
        self.zones = []               # uyarı alanları
        self.hurt = 0.0
        self.face = (0, -1)
        self.vx = self.vy = 0.0
        self.anim = 0.0
        self.fight_t = 0.0
        self.global_cd = 1.2

    # -------------------------------------------------------------- hasar alma
    def take_hit(self, dmg, dtype, game):
        self.hp -= dmg
        if self.bid == "spider_queen" and dmg > 0:                 # v1.1.0 Kaçış Sıçraması
            self.__dict__["hits_in_row"] = self.__dict__.get("hits_in_row", 0) + 1
            if self.hits_in_row >= 3 and self.hp > 0:
                self.hits_in_row = 0
                p = game.player
                dx, dy = self.x - p.x, self.y - p.y
                L = math.hypot(dx, dy) or 1
                nx, ny = self.x + dx / L * 90, self.y + dy / L * 90
                if not game.world.collides(nx, ny, self.radius * 0.6):
                    self.x, self.y = nx, ny
                game.enemy_projectile(self.x, self.y, p.x, p.y, 4, "web", "Ağ", effect="slow")
                game.floater(self.x, self.y + 40, "Kaçış Sıçraması!")
        self.hurt = 0.2
        if self.hp <= 0 and self.alive:
            self.alive = False
            game.boss_defeated(self)
            return True
        return False

    def phase_attacks(self):
        d = BOSSES[self.bid]
        frac = self.hp / self.max_hp
        idx = 0
        for i, (th, _) in enumerate(d["phases"]):
            if frac <= th:
                idx = i
        return idx, d["phases"][idx][1]

    # -------------------------------------------------------------- yapay zekâ
    def update(self, dt, g):
        if not self.alive:
            return
        self.anim += dt
        self.fight_t += dt
        self.hurt = max(0.0, self.hurt - dt)
        self.global_cd = max(0.0, self.global_cd - dt)
        for k in list(self.cds):
            self.cds[k] -= dt * self.rate_m
        target = g.boss_target(self)
        idx, atks = self.phase_attacks()
        if idx != self.phase:
            self.phase = idx
            g.msg("%s öfkelendi! (%d. aşama)" % (BOSSES[self.bid]["name"], idx + 1), 3)
            if self.bid == "stone_golem":                          # v1.1.0 Taş Kabuk
                self.__dict__["shell_t"] = 5.0
                g.msg("Taş Kabuk! Ezici ve su saldırıları dışındakiler etkisiz.", 3)
            g.sound("roar")
        self._resolve_zones(dt, g)
        from .combat_ext import enemy_move_mods                  # v1.1.0 donma / sersemleme / yavaşlama
        em_ = enemy_move_mods(self)
        if em_ and em_["stop"]:
            self.vx = self.vy = 0.0
            return
        self.rate_slow = em_["slow"] if em_ else 1.0
        if self.action:
            self._run_action(dt, g, target)
            return
        if target is None:
            return
        dx, dy = target.x - self.x, target.y - self.y
        dist = math.hypot(dx, dy) or 1
        self.face = (dx / dist, dy / dist)
        if self.global_cd <= 0:
            ready = [a for a in atks if self.cds.get(a, 0) <= 0]
            ready.sort(key=lambda a: (ATTACKS[a]["type"] != "melee" or dist > ATTACKS[a].get("reach", 0) + 30,
                                      g.rng.random()))
            for a in ready:
                spec = ATTACKS[a]
                if spec["type"] == "melee" and dist > spec["reach"] + target.radius + 20:
                    continue
                self._start(a, g, target)
                return
        # yaklaş (yakın saldırısı olan bosslar) / mesafeyi koru
        want = 50 if any(ATTACKS[a]["type"] == "melee" for a in atks) else 160
        sp = BOSSES[self.bid]["speed"]
        if dist > want:
            self._move(g, dx / dist * sp, dy / dist * sp, dt)
        elif dist < want * 0.5:
            self._move(g, -dx / dist * sp * 0.6, -dy / dist * sp * 0.6, dt)

    def _move(self, g, vx, vy, dt):
        k_ = getattr(self, "rate_slow", 1.0)
        vx, vy = vx * k_, vy * k_
        self.vx, self.vy = vx, vy
        nx, ny = self.x + vx * dt, self.y + vy * dt
        if not g.world.collides(nx, self.y, self.radius * 0.6):
            self.x = nx
        if not g.world.collides(self.x, ny, self.radius * 0.6):
            self.y = ny

    def _start(self, a, g, target):
        spec = ATTACKS[a]
        self.cds[a] = spec["cd"]
        self.global_cd = 0.6
        t = spec["type"]
        dmg = spec.get("dmg", 0) * self.dmg_m
        if t == "melee":
            self.action = {"atk": a, "t": spec["windup"]}
            self.zones.append({"shape": "circle", "x": self.x + self.face[0] * spec["reach"] * 0.6,
                               "y": self.y + self.face[1] * spec["reach"] * 0.6, "r": spec["reach"] * 0.7,
                               "t": spec["windup"], "T": spec["windup"], "dmg": dmg, "name": spec["name"]})
        elif t == "circle":
            self.action = {"atk": a, "t": spec["windup"]}
            self.zones.append({"shape": "circle", "x": self.x, "y": self.y, "r": spec["r"], "t": spec["windup"],
                               "T": spec["windup"], "dmg": dmg, "name": spec["name"]})
        elif t == "cone":
            self.action = {"atk": a, "t": spec["windup"]}
            fx, fy = self.face
            cx, cy = self.x + fx * spec["len"] / 2, self.y + fy * spec["len"] / 2
            self.zones.append({"shape": "rect", "x": cx, "y": cy, "fx": fx, "fy": fy, "len": spec["len"], "w": spec["w"],
                               "t": spec["windup"], "T": spec["windup"], "dmg": dmg, "name": spec["name"],
                               "effect": "burn"})
        elif t == "rain":
            self.action = {"atk": a, "t": 0.4}
            for _ in range(spec["n"]):
                ox, oy = g.rng.uniform(-90, 90), g.rng.uniform(-90, 90)
                self.zones.append({"shape": "circle", "x": target.x + ox, "y": target.y + oy, "r": spec["r"],
                                   "t": spec["windup"], "T": spec["windup"], "dmg": dmg, "name": spec["name"]})
        elif t == "shot":
            self.action = {"atk": a, "t": 0.45}
            n = spec.get("count", 1)
            for k in range(n):
                ang = (k - (n - 1) / 2) * 0.25
                ca, sa = math.cos(ang), math.sin(ang)
                dx, dy = target.x - self.x, target.y - self.y
                rx, ry = dx * ca - dy * sa, dx * sa + dy * ca
                g.enemy_projectile(self.x, self.y + 10, self.x + rx, self.y + ry, dmg, a, BOSSES[self.bid]["name"],
                                   speed=spec["speed"], effect=spec.get("effect"))
        elif t == "charge":
            self.action = {"atk": a, "t": spec["windup"], "charge": None}
            self.zones.append({"shape": "circle", "x": self.x, "y": self.y, "r": self.radius + 10,
                               "t": spec["windup"], "T": spec["windup"], "dmg": 0, "name": spec["name"], "warn": True})
        elif t == "summon":
            self.action = {"atk": a, "t": 0.6}
            from .entities import Animal
            for k in range(spec["n"]):
                ang = g.rng.uniform(0, math.tau)
                x, y = self.x + math.cos(ang) * 50, self.y + math.sin(ang) * 50
                if not g.world.collides(x, y, 8):
                    a2 = Animal(spec["kind"], x, y, g.rng)
                    a2.angry = 20.0
                    g.animals.animals.append(a2)
            g.msg("%s yavrularını çağırdı!" % BOSSES[self.bid]["name"], 2)
        g.sound("warn")

    def _run_action(self, dt, g, target):
        act = self.action
        spec = ATTACKS[act["atk"]]
        if spec["type"] == "charge":
            if act["charge"] is None:
                act["t"] -= dt
                if act["t"] <= 0 and target is not None:
                    dx, dy = target.x - self.x, target.y - self.y
                    L = math.hypot(dx, dy) or 1
                    sp = BOSSES[self.bid]["speed"] * spec["speed"]
                    act["charge"] = [dx / L * sp, dy / L * sp, 0.65, False]
                return
            vx, vy, left, hit = act["charge"]
            self._move(g, vx, vy, dt)
            act["charge"][2] -= dt
            if not hit and target is not None and math.hypot(target.x - self.x, target.y - self.y) < \
                    self.radius + target.radius + 4:
                if target.damage(spec["dmg"] * self.dmg_m, BOSSES[self.bid]["name"]):
                    pass
                act["charge"][3] = True
            if act["charge"][2] <= 0:
                self.action = None
            return
        act["t"] -= dt
        if act["t"] <= 0:
            self.action = None

    def _resolve_zones(self, dt, g):
        keep = []
        for z in self.zones:
            z["t"] -= dt
            if z["t"] > 0:
                keep.append(z)
                continue
            if z.get("warn"):
                continue
            for p in g.boss_players():
                if self._in_zone(z, p.x, p.y, p.radius):
                    fire_ = z.get("effect") == "burn"
                    if p.damage(z["dmg"], BOSSES[self.bid]["name"], "fire" if fire_ else "blunt") and fire_ \
                            and g.rules["needs"]:
                        g.health.body_temp = min(40.5, g.health.body_temp + 0.6)
                        if p is g.player:
                            g.add_status("burn")                  # v1.1.0 yanma etkisi
            g.burst(z["x"], z["y"], (1, 0.5, 0.2), 6)
            g.sound("slam")
        self.zones = keep

    @staticmethod
    def _in_zone(z, x, y, r):
        if z["shape"] == "circle":
            return (x - z["x"]) ** 2 + (y - z["y"]) ** 2 < (z["r"] + r) ** 2
        # yönlü dikdörtgen (koni yaklaşık)
        dx, dy = x - z["x"], y - z["y"]
        along = dx * z["fx"] + dy * z["fy"]
        side = -dx * z["fy"] + dy * z["fx"]
        return abs(along) < z["len"] / 2 + r and abs(side) < z["w"] / 2 + r


class BossMixin:
    def _init_bosses(self, data=None):
        data = data or {}
        self.boss_state = {k: dict(v) for k, v in data.get("state", {}).items() if k in BOSSES}
        self.bosses = []
        f = data.get("fight")
        self._boss_fight = f if isinstance(f, dict) and f.get("bid") in BOSSES else None

    def boss_dump(self):
        d = {"state": self.boss_state}
        live = [b for b in self.bosses if b.alive and getattr(b, "shrine_at", None)]
        if live:                                  # v1.1.1: savaşın ortasında kayıt -> yüklenince sunağa dönülür
            b = live[0]
            d["fight"] = {"bid": b.bid, "tx": b.shrine_at[0], "ty": b.shrine_at[1],
                          "depth": getattr(self, "depth", 0), "refund": dict(BOSSES[b.bid].get("summon") or {})}
        return d

    def resume_boss_fight(self):
        """v1.1.1 (PDF): boss savaşı sırasında kaydedilen dünya yüklenince boss yeniden başlamaz; oyuncu sunağın
        önüne döner ve adak geri verilir, böylece savaşı baştan başlatabilir (savaş yarıda kaldı)."""
        f = getattr(self, "_boss_fight", None)
        self._boss_fight = None
        if not f or f.get("depth", 0) != getattr(self, "depth", 0):
            return False
        p = self.player
        w = self.world
        tx, ty = int(f["tx"]), int(f["ty"])
        spot = None
        for r in range(2, 6):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if max(abs(dx), abs(dy)) != r:
                        continue
                    x, y = (tx + dx + 0.5) * TILE, (ty + dy + 0.5) * TILE
                    if not w.collides(x, y, p.radius):
                        spot = (x, y)
                        break
                if spot:
                    break
            if spot:
                break
        if spot:
            p.x, p.y = spot
        if not self.rules.get("creative"):
            for i, n in (f.get("refund") or {}).items():
                if i in ITEMS:
                    left = self.inventory.add(i, int(n))
                    if left:
                        self.world.spawn_drop([i, left], p.x, p.y)
        self.msg("%s savaşı yarıda kalmıştı: sunağın önüne döndün, adağın geri verildi." % BOSSES[f["bid"]]["name"], 5)
        return True

    def boss_players(self):
        return [self.player]

    def boss_target(self, boss):
        ps = [p for p in self.boss_players() if p.health > 0]
        if not ps:
            return None
        return min(ps, key=lambda p: (p.x - boss.x) ** 2 + (p.y - boss.y) ** 2)

    def boss_available(self, bid):
        st = self.boss_state.get(bid)
        if not st or not st.get("defeated"):
            return True
        return self.day - st.get("last_day", 0) >= BOSSES[bid]["respawn_days"]

    def try_summon(self, shrine):
        """Sunak/yuva etkileşimi. Koşullar sağlanırsa boss karşılaşmasını başlatır."""
        if not self.rules.get("bosses", True):                   # v0.6.0: boss etkinliği kapalı
            self.msg("Bu dünyada boss etkinliği kapalı.", 2.5)
            return False
        bid = SHRINE_BOSS[shrine["kind"]]
        b = BOSSES[bid]
        if any(x.alive for x in self.bosses):
            self.msg("Zaten bir boss ile savaşıyorsun!", 2)
            return False
        if not self.boss_available(bid):
            left = b["respawn_days"] - (self.day - self.boss_state[bid].get("last_day", 0))
            self.msg("%s yenildi. %d gün sonra yeniden uyanabilir." % (b["name"], max(1, left)), 3)
            return False
        if b["summon"] and not self.rules["creative"] and not self.inventory.has_all(b["summon"]):
            need = ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in b["summon"].items())
            self.msg("Sunak bir adak istiyor: %s" % need, 3.5)
            return False
        if b["summon"] and not self.rules["creative"]:
            for i, n in b["summon"].items():
                self.inventory.remove(i, n)
        x, y = (shrine["tx"] + 0.5) * TILE, (shrine["ty"] + 2.5) * TILE
        boss = Boss(bid, x, y, max(BOSS_BALANCE["players"], 1 + len(getattr(self, "guests", {}))))
        boss.shrine_at = (shrine["tx"], shrine["ty"])                       # v1.1.1 kayıt/yükleme için
        bm = self.rules.get("boss_mult", 1.0)                                   # v0.6.0 boss zorluğu
        boss.max_hp *= bm
        boss.hp = boss.max_hp
        boss.dmg_m *= bm
        self.bosses.append(boss)
        st = self.boss_state.setdefault(bid, {"defeated": 0, "encounters": 0})
        st["encounters"] = st.get("encounters", 0) + 1
        self.msg("%s uyandı!  İpucu: %s" % (b["name"], b["hint"]), 6)
        self.journal_event("Boss karşılaşması: %s" % b["name"])
        self.sound("roar")
        return True

    def update_bosses(self, dt):
        if not self.bosses:
            return
        p = self.player
        for b in self.bosses:
            b.update(dt, self)
            if b.alive and (math.hypot(p.x - b.x, p.y - b.y) > BOSS_BALANCE["leash"]
                            or b.fight_t > BOSS_BALANCE["max_fight"]):
                b.alive = False                         # oyuncu kaçtı: boss sunağına geri çekilir
                self.msg("%s karanlığa çekildi." % BOSSES[b.bid]["name"], 3)
            if b.alive and BOSSES[b.bid].get("heat_aura") and self.rules["needs"] and \
                    math.hypot(p.x - b.x, p.y - b.y) < 120:
                self.health.body_temp = min(40.5, self.health.body_temp + 0.02 * dt * (1 - self.resist("res_heat")))
        self.bosses = [b for b in self.bosses if b.alive]

    def boss_defeated(self, boss):
        b = BOSSES[boss.bid]
        st = self.boss_state.setdefault(boss.bid, {"defeated": 0, "encounters": 1})
        first = not st.get("defeated")
        self.quest_event("boss", boss.bid)
        st["defeated"] = st.get("defeated", 0) + 1
        st["last_day"] = self.day
        loot = dict(b["loot_first"] if first else b["loot"])
        self.drop_items(loot, boss.x, boss.y)
        if hasattr(self, "fx"):
            self.fx("explosion", boss.x, boss.y, 2.2)
        gear, rar = b["gear_drop"]
        if gear in ITEMS:
            meta = new_meta(gear, rarity=rar if first else max(1, rar - 1), rng=self.rng)
            self.world.spawn_drop([gear, 1, meta["md"], meta], boss.x + 10, boss.y, delay=0.6)
        if first:
            for rid in b["recipes_first"]:
                self.unlocked.add(rid)
            self.msg("%s yenildi! Yeni tarifler öğrendin." % b["name"], 5)
        else:
            self.msg("%s yine yenildi!" % b["name"], 4)
        self.journal_event("Boss yenildi: %s" % b["name"])
        self.sound("victory")
        self.zones_clear = True
