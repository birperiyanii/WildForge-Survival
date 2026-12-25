"""v1.1.0 düşman ve boss savaş entegrasyonu.

Düşman profili (PROFILES): res (dirençler; eksi = zayıflık), tags (ör. 'dark': ışık ek hasarı), block / dodge
(şans), counter (blok/kaçınmadan sonra karşı saldırı), cast (büyü saldırısı), melee (yakın saldırının elementi ve
durum etkisi), immune (etkilenmediği durumlar), cc_res (kontrol etkilerine direnç).
Yeni türler büyü yapan, blok yapan ve kaçan düşmanlardır; biyomlarına ağırlıkla eklenir.
Bosslar: her aşamada kendine özgü mekanik (kabuk, koza, kor zırhı, element döngüsü); aşama geçişinde kısa
dokunulmazlık ve durum etkilerinin silinmesi. Yeni boss: Element Muhafızı (yapılabilen Element Sunağı ile çağrılır)."""

import math

from ..items import ITEMS
from . import status as S
from . import elements as E

ENEMY_SPELLS = {
    "fire_bolt": {"name": "Ateş Mermisi", "elem": "fire", "dmg": 9, "speed": 260, "cd": 2.8, "range": 260,
                  "status": ("burn", 0.5, 2.5, 3.0)},
    "frost_bolt": {"name": "Buz Mermisi", "elem": "ice", "dmg": 8, "speed": 280, "cd": 2.6, "range": 260,
                   "status": ("slow", 0.7, 0.4, 2.5)},
    "spark": {"name": "Kıvılcım", "elem": "lightning", "dmg": 7, "speed": 380, "cd": 2.0, "range": 240,
              "status": ("shock", 0.5, 1.0, 2.0)},
    "shadow_bolt": {"name": "Gölge Mermisi", "elem": "dark", "dmg": 9, "speed": 260, "cd": 3.0, "range": 250,
                    "status": ("weaken", 0.5, 0.2, 4.0)},
    "water_jet": {"name": "Su Fışkırtma", "elem": "water", "dmg": 7, "speed": 300, "cd": 2.6, "range": 230,
                  "status": ("wet", 1.0, 1.0, 6.0)},
    "crystal_shot": {"name": "Kristal Parçası", "elem": "crystal", "dmg": 10, "speed": 330, "cd": 3.2, "range": 280,
                     "status": ("bleed", 0.3, 1.5, 3.0)},
    "thorn_shot": {"name": "Diken Fırlatma", "elem": "nature", "dmg": 7, "speed": 300, "cd": 2.8, "range": 230,
                   "status": ("poison", 0.5, 1.2, 5.0)},
}
PROFILES = {
    "wolf": {"res": {}, "dodge": 0.1, "melee": (None, ("bleed", 0.15, 1.5, 3.0))},
    "boar": {"res": {"physical": 0.1}, "block": 0.15},
    "snake": {"res": {"nature": 0.4}, "dodge": 0.2},
    "scorpion": {"res": {"nature": 0.4, "fire": 0.2}, "block": 0.2, "melee": ("nature", None)},
    "bear": {"res": {"ice": 0.25}, "block": 0.1, "cc_res": 0.3, "melee": (None, ("bleed", 0.2, 2.0, 3.0))},
    "crocodile": {"res": {"water": 0.5, "physical": 0.1}, "block": 0.15, "melee": (None, ("bleed", 0.25, 2.0, 4.0))},
    "jaguar": {"res": {}, "dodge": 0.25, "counter": True},
    "ember_lizard": {"res": {"fire": 0.75, "ice": -0.4, "water": -0.3}, "immune": ("burn",),
                     "melee": ("fire", ("burn", 0.3, 2.0, 3.0)), "tags": ("fire",)},
    "cave_spider": {"res": {"nature": 0.5, "fire": -0.3}, "dodge": 0.15, "immune": ("poison",)},
    "cave_lurker": {"res": {"dark": 0.5, "light": -0.4}, "tags": ("dark",), "block": 0.2, "cc_res": 0.3},
    "crystal_crawler": {"res": {"crystal": 0.6, "lightning": -0.2}, "block": 0.35},
    "ice_beetle": {"res": {"ice": 0.75, "fire": -0.5}, "immune": ("freeze",), "block": 0.3,
                   "melee": ("ice", ("slow", 0.4, 0.4, 2.0)), "tags": ("ice",)},
    "lava_crab": {"res": {"fire": 0.75, "water": -0.5, "ice": -0.3}, "immune": ("burn",), "block": 0.45,
                  "counter": True, "melee": ("fire", ("burn", 0.25, 2.0, 3.0))},
    "clockwork_beetle": {"res": {"physical": 0.2, "lightning": -0.5, "water": -0.3}, "immune": ("poison", "bleed"),
                         "block": 0.3},
    # ---- v1.1.0 yeni düşmanlar
    "ember_imp": {"res": {"fire": 0.75, "ice": -0.4, "water": -0.3}, "immune": ("burn",), "dodge": 0.25,
                  "cast": "fire_bolt", "kite": True, "tags": ("fire",), "melee": ("fire", ("burn", 0.3, 2.0, 3.0))},
    "frost_wisp": {"res": {"ice": 0.75, "fire": -0.5, "physical": 0.2}, "immune": ("freeze", "slow", "bleed"),
                   "dodge": 0.3, "cast": "frost_bolt", "kite": True, "tags": ("ice", "spirit")},
    "storm_lizard": {"res": {"lightning": 0.7, "nature": -0.3}, "dodge": 0.3, "counter": True, "cast": "spark",
                     "kite": False, "melee": ("lightning", ("shock", 0.3, 1.0, 2.0))},
    "thorn_crawler": {"res": {"nature": 0.6, "fire": -0.5, "physical": 0.1}, "block": 0.45, "counter": True,
                      "cast": "thorn_shot", "melee": ("nature", ("bleed", 0.3, 2.0, 4.0)), "immune": ("poison",)},
    "shade_stalker": {"res": {"dark": 0.7, "light": -0.6}, "tags": ("dark",), "dodge": 0.35, "counter": True,
                      "melee": ("dark", ("weaken", 0.35, 0.2, 4.0)), "immune": ("blind",)},
    "crystal_sentinel": {"res": {"crystal": 0.7, "physical": 0.2, "lightning": -0.3}, "block": 0.5, "cc_res": 0.4,
                         "cast": "crystal_shot", "immune": ("bleed", "poison")},
    "marsh_wraith": {"res": {"water": 0.6, "lightning": -0.5, "light": -0.4, "physical": 0.25}, "tags": ("dark",),
                     "dodge": 0.2, "cast": "water_jet", "kite": True, "immune": ("poison", "bleed", "wet"),
                     "melee": ("dark", ("drain", 0.4, 2.0, 3.0))},
}
NEW_SPECS = {
    "ember_imp": {"name": "Kor İfriti", "ai": "predator", "hp": 20, "speed": 50, "run": 120, "radius": 9,
                  "aggro_r": 180, "night_aggro_r": 210, "damage": 6, "attack": "Kor ifriti pençesi",
                  "drops": {"coal": 1, "ash": 1}, "bonus": {"ruby": 1}, "weak": {"blunt": 1.1}, "night": 1.3,
                  "base": "ember_lizard"},
    "frost_wisp": {"name": "Ayaz Ruhu", "ai": "predator", "hp": 16, "speed": 46, "run": 115, "radius": 8,
                   "aggro_r": 170, "night_aggro_r": 220, "damage": 5, "attack": "Ayaz ruhu dokunuşu",
                   "drops": {"crystal_shard": 1}, "bonus": {"sapphire": 1}, "night": 2.2, "day": 0.4,
                   "base": "blind_salamander"},
    "storm_lizard": {"name": "Fırtına Kertenkelesi", "ai": "predator", "hp": 18, "speed": 58, "run": 150,
                     "radius": 8, "aggro_r": 150, "night_aggro_r": 170, "damage": 6,
                     "attack": "Fırtına kertenkelesi ısırığı", "drops": {"raw_meat": 1}, "bonus": {"gold_ore": 1},
                     "base": "lizard"},
    "thorn_crawler": {"name": "Diken Sürüngeni", "ai": "defensive", "hp": 30, "speed": 34, "run": 115, "radius": 10,
                      "guard_r": 80, "damage": 8, "attack": "Diken sürüngeni darbesi", "armor": 3,
                      "drops": {"fiber": 3, "moss": 1}, "bonus": {"emerald": 1}, "style": "heavy",
                      "base": "crystal_crawler"},
    "shade_stalker": {"name": "Gölge Avcısı", "ai": "predator", "hp": 26, "speed": 58, "run": 160, "radius": 11,
                      "aggro_r": 150, "night_aggro_r": 260, "damage": 10, "attack": "Gölge avcısı pençesi",
                      "drops": {"hide": 1}, "bonus": {"obsidian": 1}, "night": 3.0, "day": 0.1, "style": "charge",
                      "base": "jaguar"},
    "crystal_sentinel": {"name": "Kristal Nöbetçi", "ai": "defensive", "hp": 44, "speed": 30, "run": 100,
                         "radius": 13, "guard_r": 90, "damage": 12, "attack": "Kristal nöbetçi darbesi", "armor": 5,
                         "drops": {"crystal_shard": 3}, "bonus": {"refined_crystal": 1}, "style": "area",
                         "weak": {"blunt": 1.4, "slash": 0.7}, "base": "cave_lurker"},
    "marsh_wraith": {"name": "Bataklık Hayaleti", "ai": "predator", "hp": 22, "speed": 40, "run": 110, "radius": 10,
                     "aggro_r": 160, "night_aggro_r": 230, "damage": 7, "attack": "Bataklık hayaleti dokunuşu",
                     "drops": {"moss": 2}, "bonus": {"glow_mushroom": 1}, "night": 2.5, "day": 0.3,
                     "base": "spore_toad"},
}
NEW_FAUNA = {
    "volcanic": [("ember_imp", 1.2)], "ashlands": [("ember_imp", 1.4)],
    "snowy_forest": [("frost_wisp", 0.7)], "snowy_mountains": [("frost_wisp", 1.0)], "tundra": [("frost_wisp", 1.1)],
    "frozen_caverns": [("frost_wisp", 1.4)],
    "red_canyon": [("storm_lizard", 1.2)], "savanna": [("storm_lizard", 0.7)], "rocky_mountains": [("storm_lizard", 0.5)],
    "starfall_fields": [("storm_lizard", 1.0)],
    "tropical_forest": [("thorn_crawler", 1.1)], "deep_mire": [("thorn_crawler", 0.8), ("marsh_wraith", 1.2)],
    "ancient_forest": [("thorn_crawler", 0.9)], "swamp": [("marsh_wraith", 1.0)],
    "dense_forest": [("shade_stalker", 0.5)], "autumn_forest": [("shade_stalker", 0.35)],
    "forgotten_ruins": [("shade_stalker", 1.4)], "cave_4": [("shade_stalker", 0.9)], "cave_5": [("shade_stalker", 1.1)],
    "crystal_caverns": [("crystal_sentinel", 1.4)], "cave_3": [("crystal_sentinel", 0.7)],
    "luminous_forest": [("crystal_sentinel", 0.4)],
}
CASTER_SCROLL_DROP = 0.08            # büyü yapan düşmanlardan nadir parşömen

# ------------------------------------------------------------------------------ bosslar
ATTACK_INFO = {     # boss saldırısı -> element / durum (oyuncuya)
    "fire_breath": {"elem": "fire", "status": ("burn", 0.7, 3.0, 4.0)},
    "lava_rain": {"elem": "fire", "status": ("burn", 0.6, 3.0, 3.0)},
    "poison_spit": {"elem": "nature", "status": ("poison", 0.7, 1.5, 6.0)},
    "quake": {"status": ("stun", 0.35, 1.0, 0.8)},
    "slam": {"status": ("stun", 0.2, 1.0, 0.6)},
    "bite": {"status": ("bleed", 0.25, 2.0, 3.0)},
    "fire_ring": {"elem": "fire", "status": ("burn", 0.8, 3.5, 4.0)},
    "frost_nova": {"elem": "ice", "status": ("freeze", 0.5, 1.0, 1.4)},
    "chain_bolt": {"elem": "lightning", "status": ("shock", 0.8, 1.0, 2.5)},
    "shadow_rain": {"elem": "dark", "status": ("curse", 0.7, 0.15, 6.0)},
    "prism_beam": {"elem": "crystal", "status": ("bleed", 0.5, 2.0, 4.0)},
    "warden_strike": {"elem": None, "status": ("stun", 0.2, 1.0, 0.6)},
}
NEW_ATTACKS = {
    "fire_ring": {"type": "circle", "r": 105, "windup": 1.0, "dmg": 18, "cd": 3.0, "name": "Ateş Halkası"},
    "frost_nova": {"type": "circle", "r": 115, "windup": 1.1, "dmg": 14, "cd": 3.4, "name": "Buz Patlaması"},
    "chain_bolt": {"type": "shot", "dmg": 10, "speed": 360, "cd": 2.0, "name": "Zincir Yıldırım", "count": 3},
    "shadow_rain": {"type": "rain", "r": 42, "n": 5, "windup": 1.2, "dmg": 16, "cd": 3.4, "name": "Gölge Yağmuru"},
    "prism_beam": {"type": "cone", "len": 190, "w": 64, "windup": 1.0, "dmg": 20, "cd": 3.0, "name": "Prizma Işını"},
    "warden_strike": {"type": "melee", "reach": 48, "windup": 0.5, "dmg": 17, "cd": 1.4, "name": "Muhafız Darbesi"},
}
WARDEN = {
    "name": "Element Muhafızı", "hp": 640, "armor": 3, "radius": 24, "speed": 48, "sprite": "boss_warden",
    "weak": {}, "hint": "Her aşamada başka bir elemente bürünür: o elemente bağışık, karşıtına zayıftır.",
    "phases": [(1.0, ["warden_strike", "fire_ring", "lava_rain"]), (0.75, ["warden_strike", "frost_nova", "prism_beam"]),
               (0.5, ["chain_bolt", "warden_strike", "frost_nova"]),
               (0.25, ["shadow_rain", "chain_bolt", "fire_ring", "prism_beam"])],
    "shrine": "element_altar", "where": "Kendi yaptığın Element Sunağı (Kristal İşleme Masası)",
    "summon": {"ruby": 1, "sapphire": 1, "crystal_shard": 4}, "respawn_days": 4,
    "loot_first": {"star_alloy": 2, "refined_crystal": 4, "grimoire_crystal": 1}, "recipes_first": [],
    "loot": {"refined_crystal": 2, "ancient_scroll": 1}, "gear_drop": ("crystal_staff", 3),
}
WARDEN_ELEM = ("fire", "ice", "lightning", "dark")
BOSS110 = {
    "stone_golem": {"res": {"crystal": 0.2, "nature": 0.3, "lightning": 0.3, "fire": 0.2, "dark": 0.2},
                    "immune": ("bleed", "poison"), "cc_res": 0.5, "tags": ("earth",),
                    "mech": {1: "shell", 2: "core"},
                    "desc": {1: "Taş Kabuk: kabuk varken yalnızca ezici darbe işler ve kabuğu kırar.",
                             2: "Çekirdek Açık: kristal ve ezici hasara zayıf, daha hızlı saldırır."}},
    "spider_queen": {"res": {"nature": 0.6, "fire": -0.4, "ice": 0.1}, "immune": ("poison",), "cc_res": 0.3,
                     "mech": {1: "cocoon", 2: "frenzy"},
                     "desc": {1: "Ağ Kozası: kozadayken yalnızca ateş koza ipeğini yakar.",
                              2: "Çılgınlık: çevresine zehir yayar."}},
    "ember_wyrm": {"res": {"fire": 0.75, "ice": -0.4, "water": -0.5}, "immune": ("burn",), "cc_res": 0.4,
                   "tags": ("fire",), "mech": {1: "ember_armor", 2: "molten"},
                   "desc": {1: "Kor Zırhı: yakın vuranları yakar (buz zırhı/kalkanı korur).",
                            2: "Erime: buz dondurabilir, su direncini kırar (Buhar)."}},
    "element_warden": {"res": {}, "cc_res": 0.5, "mech": {0: "warden", 1: "warden", 2: "warden", 3: "warden"},
                       "desc": {0: "Ateş aşaması: buz ve suya zayıf.", 1: "Buz aşaması: ateşe zayıf.",
                                2: "Fırtına aşaması: suya ve doğaya dayanıklı değil.",
                                3: "Gölge aşaması: ışığa zayıf."}},
}
SHELL_EVERY, SHELL_T = 12.0, 4.0
COCOON_EVERY, COCOON_T = 15.0, 3.0
PHASE_INVULN = 1.5


def ensure(a):
    """Varlığa profilini bağlar (tembel): res110, tags110, prof110, c110."""
    if hasattr(a, "c110"):
        return a
    if getattr(a, "is_boss", False):
        prof = BOSS110.get(a.bid, {})
    else:
        prof = PROFILES.get(getattr(a, "kind", None), {})
    try:
        a.prof110 = prof
        a.res110 = dict(prof.get("res", {}))
        a.tags110 = tuple(prof.get("tags", ()))
        a.c110 = {}
    except AttributeError:
        pass
    return a


def cause_table():
    """Hayvan saldırı adları -> element/durum (oyuncu mitigate_damage)."""
    from ..entities import SPECS
    out = {}
    for kind, prof in PROFILES.items():
        spec = SPECS.get(kind)
        if not spec or not spec.get("attack") or not prof.get("melee"):
            continue
        el, st = prof["melee"]
        out[spec["attack"]] = {"elem": el, "status": st}
    return out


# ------------------------------------------------------------------------------ yapay zekâ sarmalayıcıları
def _wrap_animals():
    from ..entities import AnimalManager
    if getattr(AnimalManager, "_v110", False):
        return
    AnimalManager._v110 = True
    orig_step = AnimalManager._step
    orig_vel = AnimalManager._set_vel

    def _set_vel(self, a, dx, dy, speed):
        st = getattr(a, "st110", None)
        if st and st.s:
            speed *= st.speed_mult()
        orig_vel(self, a, dx, dy, speed)

    def _step(self, a, dt):
        ensure(a)
        c = a.c110
        for k in ("sunder_t", "guard_t", "cast_t", "dodge_cd", "block_cd", "counter_t", "cast_cd"):
            if c.get(k, 0) > 0:
                c[k] -= dt
        st = getattr(a, "st110", None)
        if st and st.s and not st.can_act():
            a.vx = a.vy = 0.0
            a.windup = 0.0
            a.attack_cd = max(a.attack_cd, 0.4)
            a.hurt = max(0.0, a.hurt - dt)
            return
        if _combat_ai(self, a, dt):
            return
        orig_step(self, a, dt)

    AnimalManager._step = _step
    AnimalManager._set_vel = _set_vel


def _combat_ai(mgr, a, dt):
    """Büyü yapma, kaçınma, karşı saldırı. True = bu kare burada çözüldü."""
    prof = a.prof110
    if not prof or a.pet or a.spec.get("ai") not in ("predator", "defensive"):
        return False
    g = mgr.game
    p = g.player
    c = a.c110
    dx, dy = p.x - a.x, p.y - a.y
    d = math.hypot(dx, dy) or 1.0
    engaged = a.angry > 0 or (a.spec["ai"] == "predator" and d < a.spec.get("aggro_r", 120) * g.rules["detect"]
                              and not getattr(g, "hidden_t", 0.0) > 0)
    if not engaged or p.health <= 0 or getattr(g, "dead", False):
        return False
    if a.flee_timer > 0:
        return False
    # karşı saldırı (blok/kaçınma sonrası)
    if c.get("counter_t", 0) > 0 and d < a.radius + p.radius + 18:
        c["counter_t"] = 0.0
        a.attack_cd = 0.0
        if p.damage(a.spec.get("damage", 5) * 1.2 * g.rules["enemy_dmg"] * mgr.power(),
                    a.spec.get("attack", "Hayvan saldırısı")):
            g.last_attacker = a.uid
        return False
    # mermiden kaçınma
    if prof.get("dodge") and c.get("dodge_cd", 0) <= 0 and g.projectiles:
        for pr in g.projectiles:
            if pr.get("owner") != "player" or pr.get("zone"):
                continue
            if (pr["x"] - a.x) ** 2 + (pr["y"] - a.y) ** 2 < 70 ** 2:
                vx, vy = pr["vx"], pr["vy"]
                if (a.x - pr["x"]) * vx + (a.y - pr["y"]) * vy > 0 and g.rng.random() < prof["dodge"]:
                    c["dodge_cd"] = 2.2
                    g._enemy_sidestep(a)
                break
    # büyü
    sp_id = prof.get("cast")
    if sp_id:
        sp = ENEMY_SPELLS[sp_id]
        if c.get("cast_t", 0) > 0:
            a.vx = a.vy = 0.0
            if c["cast_t"] <= dt:
                c["cast_t"] = 0.0
                g.enemy_projectile(a.x, a.y, p.x, p.y, sp["dmg"] * g.rules["enemy_dmg"] * mgr.power(), sp_id,
                                   sp["name"], speed=sp["speed"], rng=sp["range"] + 60)
                pr = g.projectiles[-1]
                pr["elem"] = sp["elem"]
                pr["status"] = sp["status"]
            return True
        if c.get("cast_cd", 0) <= 0 and 70 < d < sp["range"]:
            c["cast_t"] = 0.55
            c["cast_cd"] = sp["cd"] * (0.8 + 0.4 * g.rng.random())
            g.sound("warn")
            a.vx = a.vy = 0.0
            return True
        if prof.get("kite") and d < 95:
            mgr._set_vel(a, -dx, -dy, a.spec["run"] * 0.8)
            mgr._move(a, dt)
            a.attack_cd = max(0.0, a.attack_cd - dt)
            return True
    return False


def _wrap_bosses():
    from .. import bosses as B
    if getattr(B.Boss, "_v110", False):
        return
    B.Boss._v110 = True
    B.ATTACKS.update(NEW_ATTACKS)
    B.BOSSES.setdefault("element_warden", WARDEN)
    B.SHRINE_BOSS["element_altar"] = "element_warden"
    orig_update = B.Boss.update
    orig_hit = B.Boss.take_hit

    def update(self, dt, g):
        ensure(self)
        c = self.c110
        st = getattr(self, "st110", None)
        for k in ("invuln", "shell", "cocoon", "cool"):
            if c.get(k, 0) > 0:
                c[k] -= dt
        if st and st.s and not st.can_act():
            self.zones = [z for z in self.zones if z.get("t", 0) > 0]
            self.hurt = max(0.0, self.hurt - dt)
            return
        prev = self.phase
        _resolve_zones_v110(self, dt, g)
        self.zones = [z for z in self.zones if not z.get("_done")]
        orig_update(self, dt, g)
        if self.phase != prev:
            _phase_change(self, g)
        _mechanics(self, dt, g)
        if st and st.s:
            sm = st.speed_mult()
            if sm < 1.0:
                self.global_cd += dt * (1.0 - sm)            # yavaşlatılan boss daha seyrek saldırır

    def take_hit(self, dmg, dtype, game):
        ensure(self)
        c = self.c110
        if c.get("invuln", 0) > 0:
            game.floater(self.x, self.y + 50, "Dokunulmaz")
            return False
        mech = BOSS110.get(self.bid, {}).get("mech", {}).get(self.phase)
        d = E.norm(dtype)
        if c.get("shell", 0) > 0:
            if d == "blunt":
                c["shell"] = 0.0
                S.of(self).apply("stun", 1.0, 1.5)
                game.floater(self.x, self.y + 50, "Kabuk kırıldı!")
                dmg *= 1.3
            else:
                dmg *= 0.2
        if c.get("cocoon", 0) > 0:
            if d == "fire":
                c["cocoon"] = 0.0
                game.floater(self.x, self.y + 50, "Koza yandı!")
                dmg *= 1.5
            else:
                game.floater(self.x, self.y + 50, "Koza")
                return False
        if mech == "ember_armor" and d in E.PHYS:
            p = game.player
            if math.hypot(p.x - self.x, p.y - self.y) < self.radius + 70 and not (
                    game.spellfx.get("armor", {}).get("sid") == "ice_armor" or
                    game.spellfx.get("barrier", {}).get("sid") in ("ice_shield", "water_shield")):
                game.player_status("burn", 0.4, 2.5, 3.0)
        if mech == "molten" and d == "water" and c.get("cool", 0) <= 0:
            c["cool"] = 5.0
            self.res110["fire"] = 0.3
            game.floater(self.x, self.y + 50, "Buhar! Kor soğudu")
        return orig_hit(self, dmg, dtype, game)

    B.Boss.update = update
    B.Boss.take_hit = take_hit


def _phase_change(b, g):
    c = b.c110
    c["invuln"] = PHASE_INVULN
    st = getattr(b, "st110", None)
    if st:
        st.s.clear()
    info = BOSS110.get(b.bid, {})
    txt = info.get("desc", {}).get(b.phase)
    if b.bid == "element_warden":
        el = WARDEN_ELEM[min(b.phase, 3)]
        b.res110 = {el: 0.75, E.OPPOSITE.get(el, "light"): -0.5}
        if el == "lightning":
            b.res110.update({"water": -0.4, "nature": -0.3})
        b.phase110 = el
    else:
        b.phase110 = info.get("mech", {}).get(b.phase)
    if txt:
        g.msg(txt, 4)


def _mechanics(b, dt, g):
    c = b.c110
    mech = BOSS110.get(b.bid, {}).get("mech", {}).get(b.phase)
    c["mt"] = c.get("mt", 0.0) + dt
    if b.bid == "element_warden" and getattr(b, "phase110", None) is None:
        _phase_change(b, g)
        c["invuln"] = 0.0
    if mech == "shell" and c["mt"] >= SHELL_EVERY:
        c["mt"] = 0.0
        c["shell"] = SHELL_T
        g.msg("Taş Golem taş kabuğa büründü! Ezici darbe gerekli.", 2.5)
    elif mech == "core":
        b.global_cd = max(0.0, b.global_cd - dt * 0.4)
        b.res110["crystal"] = -0.3
    elif mech == "cocoon" and c["mt"] >= COCOON_EVERY:
        c["mt"] = 0.0
        c["cocoon"] = COCOON_T
        g.msg("Kraliçe Örümcek ağ kozasına girdi! Ateş kozayı yakar.", 2.5)
    elif mech == "frenzy" and c["mt"] >= 1.0:
        c["mt"] = 0.0
        for act in g.actors_here():
            q = g.actor_player(act)
            if (q.x - b.x) ** 2 + (q.y - b.y) ** 2 < 80 ** 2:
                with g.acting(act):
                    g.player_status("poison", 0.5, 1.2, 4.0)
    if b.bid == "ember_wyrm" and c.get("cool", 0) <= 0 and b.res110.get("fire", 0.75) < 0.75:
        b.res110["fire"] = 0.75


def _resolve_zones_v110(b, dt, g):
    """Boss uyarı alanları: süre dolunca saldırının elementi ve durum etkisiyle hasar verir. Orijinal çözümleme
    bu alanları atlasın diye '_done' işaretlenir (zaman burada düşülür)."""
    from .. import bosses as B
    for z in b.zones:
        if z.get("warn") or z["t"] - dt > 0:
            continue
        aid = next((k for k, v in B.ATTACKS.items() if v.get("name") == z.get("name")), None)
        info = ATTACK_INFO.get(aid, {})
        z["_done"] = True
        for act in g.actors_here():
            q = g.actor_player(act)
            if q.health > 0 and B.Boss._in_zone(z, q.x, q.y, q.radius):
                with g.acting(act):
                    g._incoming = {"elem": info.get("elem"), "status": info.get("status")}
                    if q.damage(z["dmg"], B.BOSSES[b.bid]["name"]) and z.get("effect") == "burn" and g.rules["needs"]:
                        g.health.body_temp = min(40.5, g.health.body_temp + 0.6)
                    g._incoming = None
        g.burst(z["x"], z["y"], E.COLORS.get(info.get("elem") or "fire", (1, 0.5, 0.2)), 6)
        g.sound("slam")


def wrap_magic_sites(Game):
    """Büyülü keşif alanları: antik sütun ve unutulmuş heykel ilk incelemede okul deneyimi ve büyü bilgisi verir."""
    from . import spells as SP
    if getattr(Game, "_v110_sites", False):
        return
    Game._v110_sites = True
    orig = Game._interact_nature

    def _interact_nature(self, obj, spec, cx, cy):
        if obj["kind"] in ("ancient_pillar", "ruin_statue") and hasattr(self, "spellbook"):
            d = obj.setdefault("data", {})
            if not d.get("mg"):
                d["mg"] = 1
                self.world.mark_changed(obj)
                sc = SP.SCHOOL_ORDER[(obj["tx"] * 7 + obj["ty"] * 13) % len(SP.SCHOOL_ORDER)]
                b = self.spellbook
                b["school_xp"][sc] = b["school_xp"].get(sc, 0.0) + 6.0
                self.msg("Kalıntıdaki yazılar %s bilgisi verdi (+6 okul deneyimi)." % SP.SCHOOLS[sc]["name"], 3)
                cand = [s for s in self.learnable(sc, 2) if "shrine" in SP.SPELLS[s]["src"]]
                if cand and self.rng.random() < 0.35:
                    self.learn_spell(cand[0], "shrine")
        return orig(self, obj, spec, cx, cy)

    Game._interact_nature = _interact_nature


def register():
    from ..entities import SPECS
    from ..biomes import BIOMES
    from ..nature import NATURE
    from .. import world as W
    from .. import equipment as EQ
    from .. import underground as UG
    from . import fight as F
    for k, sp in NEW_SPECS.items():
        if k not in SPECS:
            d = {kk: v for kk, v in sp.items() if kk != "base"}
            SPECS[k] = d
    for bid, lst in NEW_FAUNA.items():
        if bid in BIOMES:
            fa = BIOMES[bid].setdefault("fauna", [])
            have = {k for k, _ in fa}
            fa.extend((k, w) for k, w in lst if k not in have)
    NATURE.setdefault("element_altar", {"name": "Element Sunağı", "type": "shrine", "hp": 99, "block": True,
                                        "light": 70.0})
    W.OBJ_SPECS.setdefault("element_altar", {"hp": 99, "block": True})
    W.OBJ_SPECS.setdefault("arcane_desk", {"hp": 15, "block": True})
    W.STRUCTURES.add("arcane_desk")
    if "element_altar" not in ITEMS:
        EQ._reg_item("element_altar", {"name": "Element Sunağı", "cat": "placeable", "stack": 1,
                                       "place": "element_altar", "sub": "station", "rarity": 3,
                                       "desc": "Element Muhafızı'nı çağırmak için kurulan sunak (adak ister)."})
        EQ._reg_recipe("st_element_altar", "element_altar", {"stone_brick": 6, "relic": 1, "refined_crystal": 2,
                                                             "star_alloy": 1}, "crystal_table", 8.0)
    for depth, table in UG.LOOT.items():                # antik kalıntılar: eski büyü parşömeni
        if depth >= 2 and not any(e[0] == "ancient_scroll" for e in table):
            table.append(("ancient_scroll", 1, 1))
    F.CAUSE_INFO.update(cause_table())
    for aid, inf in ATTACK_INFO.items():
        from .. import bosses as B
        if aid in B.ATTACKS:
            F.CAUSE_INFO.setdefault("__atk_" + aid, inf)
    _wrap_animals()
    _wrap_bosses()
