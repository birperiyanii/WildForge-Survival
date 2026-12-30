"""1.0.0.4 diyar ekipmanının etki motoru (veri: gear24.py, kayıt: gear24_reg.py, büyüler: spells24.py).

Etki = (tetik, koşul/şans, eylem, *değerler). Tetikleri oyunun var olan noktaları çağırır (vuruş, sıyrılma, hasar alma,
büyü, zaman); eylemler tek yerde (_ACT) durur. Yeni eylem ya da tetik eklemek için yalnız bu tabloya satır eklenir.
Kurallar: ek hasarlar (patlama, alan, sıçrama, yardımcı) yeni etki tetiklemez; yalnız hedefe ve tehdit olan canlılara
vurur, sakin hayvanlara dokunmaz. Bütün durum oyuncuya özgüdür (g24), çok oyunculuda Host hesaplar."""

import math

from ..items import ITEMS
from ..equipment import meta_of
from . import gear24 as D
from . import gear24_reg as RG
from .spells24 import SPELLS24, MINIONS

TILE = 32
RAINBOW = ("fire", "ice", "lightning", "nature", "earth", "water", "toxin", "wind", "light", "dark", "spirit", "arcane")
RAIN_ST = {"fire": ("burn", 0.4), "ice": ("slow", 0.5), "lightning": ("shock", 0.4), "nature": ("root", 0.2),
           "earth": ("stun", 0.15), "water": ("wet", 0.8), "toxin": ("poison", 0.4), "wind": ("blind", 0.25),
           "light": ("blind", 0.25), "dark": ("weaken", 0.4), "spirit": ("soulweak", 0.4), "arcane": ("shock", 0.3)}
ST_CHANCE = {"stun": 0.6, "freeze": 0.6, "root": 0.6, "blind": 0.7, "burn": 0.8, "poison": 0.8, "slow": 1.0, "wet": 1.0,
             "bleed": 0.7, "shock": 0.8, "weaken": 0.8, "sleep": 0.4}
MAX_MINIONS = 6
FX_KIND = {"fire": "explosion", "water": "splash", "earth": "dust", "wind": "wind"}
NO_HURT = {"Lav yanığı", "Lavda yanma", "Düşme", "Açlık", "Susuzluk", "Boğulma", "Mağara çökmesi", "Kaktüs dikeni", "Çiğ et",
           "Yorgunken ağır kaya", "Zehirli su", "Üşüme", "Donma"}


def new_state():
    return {"cd": {}, "nth": {}, "buff": {}, "stealth": 0.0, "dodged": 0.0, "still": 0.0, "combat": 0.0, "store": 0.0,
            "brew": 0, "rain": 0, "fly": 0.0, "absorb": 0.0, "seek": 0.0, "tick": 0.0, "minions": [], "later": [],
            "veil": None, "pos": None, "use": {}}


def _dist(a, x, y):
    return math.hypot(a.x - x, a.y - y)


def install(Game):
    if getattr(Game, "_gear24", False):
        return
    Game._gear24 = True
    RG.register()
    from ..nature import NATURE
    from .. import world as W
    NATURE["ice_wall24"] = {"name": "Buz Duvarı", "type": "rock", "hp": 24, "block": True, "drops": {},
                            "info": "Büyüyle yükselen buz. Kısa sürede erir."}
    W.OBJ_SPECS["ice_wall24"] = {"hp": 24, "block": True}
    from .. import actors
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + ("g24",)
    from ..v110 import runes as R
    from ..v110 import status as S
    from ..v110 import magic as MG
    from ..v110 import arms as A
    from . import temper

    _reset = Game._v110_reset_actor

    def _v110_reset_actor(self, v=None):
        self.g24 = new_state()
        return _reset(self, v)
    Game._v110_reset_actor = _v110_reset_actor
    Game.g24 = None

    def st24(self):
        if self.g24 is None:
            self.g24 = new_state()
        return self.g24
    Game.st24 = st24

    # ================================================================ kuşanılan setler ve elde tutulan silah
    def sets24(self):
        """Üç parçası da giyili diyar setleri (önbellek: ekipman değişince yenilenir)."""
        eq = self.equipment
        key = tuple((eq.get(k) or (None,))[0] if eq.get(k) and (len(eq[k]) < 3 or eq[k][2] > 0) else None
                    for k in ("head", "chest", "legs"))
        c = st24(self).get("setc")
        if c and c[0] == key:
            return c[1]
        ks = {ITEMS[i].get("set_key") if i in ITEMS else None for i in key}
        out = ()
        if len(ks) == 1:
            k = next(iter(ks))
            if k in RG.SETS:
                out = (D.GEAR[RG.SETS[k]]["armor"],)
        self.g24["setc"] = (key, out)
        return out
    Game.sets24 = sets24

    def held24(self):
        it = self.selected_item()
        if it in RG.WEAPONS:
            s = self.inventory.slots[self.hotbar_index]
            if len(s) < 3 or s[2] > 0:
                return RG.WEAPONS[it]
        return None
    Game.held24 = held24

    # ================================================================ değerler
    _stat = Game.stat

    def stat(self, key):
        v = _stat(self, key)
        g = self.g24
        if g is None:
            return v
        b = g["buff"].get(key)
        if b:
            v += b[0]
        it = self.selected_item()
        if it in RG.WEAPONS:
            v += ITEMS[it]["props24"].get(key, 0)
        return v
    Game.stat = stat

    def buff24(self, key, val, dur):
        b = st24(self)["buff"].get(key)
        if b and b[0] > val:
            b[1] = max(b[1], dur * 0.5)
        else:
            self.g24["buff"][key] = [val, max(dur, b[1] if b else 0)]
    Game.buff24 = buff24

    def threat(a):
        if getattr(a, "is_boss", False):
            return True
        return getattr(a, "angry", 0) > 0 or getattr(a, "grudge", 0) > 0 or temper.mode(a) == "sight"

    def foes24(self, x, y, r, tgt=None):
        return [a for a in self._hostiles(x, y, r) if a is tgt or threat(a)]
    Game.foes24 = foes24

    def power24(self):
        return 9.0 + 1.6 * min(12, self.char_level())

    # ================================================================ ek hasar
    def deal24(self, tgt, dmg, el, status=None, chance=None, crit=0.0):
        """İkincil hasar: direnç, tepki ve ganimet kuralları geçerli; yeni etki tetiklemez."""
        if dmg <= 0 or not getattr(tgt, "alive", False):
            return False
        procs = [(status, chance if chance is not None else ST_CHANCE.get(status, 0.7), None, None)] if status else []
        return self.hit_target(tgt, {"damage": dmg, "dtype": RG.el(el), "crit": crit, "crit_mult": 1.6, "spell": True,
                                     "procs": procs, "aoe_hit": True, "no24": True, "counter": True})
    Game.deal24 = deal24

    def nova24(self, x, y, r, dmg, el, status=None, tgt=None, knock=0):
        e = RG.el(el)
        self.fx(FX_KIND.get(e, "magic"), x, y, 0.8 + r / 70.0)
        self.ring24(x, y, r, e)
        for a in foes24(self, x, y, r, tgt):
            deal24(self, a, dmg, e, status)
            if knock and a.alive:
                push24(self, a, x, y, knock)
    Game.nova24 = nova24

    def ring24(self, x, y, r, el):
        """Genişleyen halka (yalnız görünüm)."""
        lst = self.__dict__.setdefault("rings24", [])
        lst.append([x, y, r, el, self.play_time])
        del lst[:-24]
    Game.ring24 = ring24

    def line24(self, x0, y0, x1, y1, el):
        lst = self.__dict__.setdefault("lines24", [])
        lst.append([x0, y0, x1, y1, el, self.play_time])
        del lst[:-24]
    Game.line24 = line24

    def push24(self, a, x, y, d):
        """(x,y)'den uzağa iter; d eksi ise oraya çeker. Bosslar kımıldamaz."""
        if getattr(a, "is_boss", False):
            return
        dx, dy = a.x - x, a.y - y
        L = math.hypot(dx, dy) or 1.0
        if d < 0:
            d = -min(-d, max(0.0, L - 26))
        for k in (1.0, 0.6, 0.3):
            nx, ny = a.x + dx / L * d * k, a.y + dy / L * d * k
            if not self.world.collides(nx, ny, a.radius):
                a.x, a.y = nx, ny
                return
    Game.push24 = push24

    def zone24(self, x, y, r, dur, dmg, el, status=None, chance=None, **kw):
        z = {"zone": True, "v110": True, "g24": True, "x": x, "y": y, "vx": 0.0, "vy": 0.0, "r": r, "t": dur, "T": dur,
             "tick": 0.0, "dmg": dmg, "el": RG.el(el), "st1": status, "ch": chance, "kind": "zone_" + RG.el(el),
             "owner": "player", "actor": self._actor_name(), "left": 999, "st": None}
        z.update(kw)
        zs = [p for p in self.projectiles if p.get("zone")]
        if len(zs) >= 10:
            self.projectiles.remove(zs[0])
        self.projectiles.append(z)
        return True
    Game.zone24 = zone24

    def later24(self, t, fn, *a):
        st24(self)["later"].append([t, fn, a])

    def heal24(self, n, share=False):
        p = self.player
        n *= (1 + self.stat("spell_heal")) * self.st110.heal_mult()
        if p.health < p.max_health and p.health > 0:
            p.health = min(p.max_health, p.health + n)
            if n >= 2:
                self.floater(p.x, p.y + 44, "+%d" % round(n))
        if share or self.stat("heal_share") > 0:
            self._heal_allies(n)
    Game.heal24 = heal24

    # ================================================================ eylemler
    def a_status(self, c, st, power, dur):
        if c["tgt"] is not None:
            self.enemy_status(c["tgt"], st, 1.0, power, dur)

    def a_nova(self, c, r, mult, el, status=None):
        nova24(self, c["x"], c["y"], r, c["base"] * mult + c.get("store", 0), el, status, c["tgt"])

    def a_zone(self, c, r, dur, dmg, el, status=None):
        zone24(self, c["x"], c["y"], r, dur, dmg * c["k"], el, status, 0.45)

    def a_heal(self, c, n):
        heal24(self, n)

    def a_regen(self, c, n, dur):
        self.st110.apply("regen", n * (1 + self.stat("spell_heal")), dur)
        if self.stat("heal_share") > 0:
            self._heal_allies(n * dur * 0.5)

    def a_mana(self, c, n):
        p = self.player
        p.mana = min(p.max_mana, getattr(p, "mana", 0.0) + n)

    def a_buff(self, c, key, val, dur):
        buff24(self, key, val * c.get("scale", 1.0), dur)

    def a_barrier(self, c, n, dur):
        b = self.spellfx.get("barrier")
        if b and b["hp"] >= n:
            return
        self.spellfx["barrier"] = {"hp": n, "t": dur, "sid": "g24", "status": None, "thorns": 0, "res": {}, "regen": 0}

    def a_summon(self, c, kind, dur):
        summon24(self, kind, dur, x=c["x"], y=c["y"])

    def a_shards(self, c, n, mult, el, status=None):
        p = self.player
        tgt = c["tgt"]
        full = n >= 6 or tgt is None
        fx, fy = p.facing
        if tgt is not None:
            L = _dist(tgt, p.x, p.y) or 1.0
            fx, fy = (tgt.x - p.x) / L, (tgt.y - p.y) / L
        a0 = math.atan2(fy, fx)
        hit = {"damage": c["base"] * mult, "dtype": RG.el(el), "crit": 0.0, "crit_mult": 1.6, "spell": True, "no24": True,
               "counter": True, "procs": [(status, 0.6, None, None)] if status else []}
        for i in range(n):
            ang = a0 + (2 * math.pi * i / n if full else (i - (n - 1) / 2.0) * 0.32)
            if self.spawn_spell_proj(c["x"], c["y"], (math.cos(ang), math.sin(ang)), hit, speed=330, rng=130,
                                     kind="shard_" + RG.el(el)):
                if tgt is not None:
                    self.projectiles[-1]["hit"].append(self._uid(tgt))

    def a_pull(self, c, d):
        if c["tgt"] is not None and c["tgt"].alive:
            push24(self, c["tgt"], self.player.x, self.player.y, -d)

    def a_knock(self, c, d):
        if c["tgt"] is not None:
            push24(self, c["tgt"], self.player.x, self.player.y, d)
        else:
            for a in foes24(self, c["x"], c["y"], 100):
                push24(self, a, self.player.x, self.player.y, d)

    def a_stealth(self, c, dur):
        stealth24(self, dur)

    def a_chain(self, c, n, mult, el, status=None):
        src = c["tgt"]
        done = [src]
        x, y = (src.x, src.y) if src is not None else (self.player.x, self.player.y)
        for _ in range(n):
            nx = [a for a in foes24(self, x, y, 130) if a not in done and a.alive]
            if not nx:
                break
            self.line24(x, y, nx[0].x, nx[0].y, RG.el(el))
            deal24(self, nx[0], c["base"] * mult, el, status or RAIN_ST.get(RG.el(el), (None,))[0], 0.3)
            done.append(nx[0])
            x, y = nx[0].x, nx[0].y

    def a_echo(self, c, mult, delay):
        t, b = c["tgt"], c["base"] * mult
        if t is not None:
            def again():
                if t.alive:
                    self.ring24(t.x, t.y, 34, "earth")
                    deal24(self, t, b, "earth")
            later24(self, delay, again)

    def a_rainbow(self, c, mult):
        g = st24(self)
        e = RAINBOW[g["rain"] % len(RAINBOW)]
        g["rain"] += 1
        if c["tgt"] is not None:
            deal24(self, c["tgt"], c["base"] * mult, e, *RAIN_ST[e])

    def a_meteor(self, c, r, mult):
        x, y = c["x"], c["y"]
        if c["ev"] == "combat":
            f = foes24(self, self.player.x, self.player.y, 260)
            if not f:
                return False
            x, y = f[0].x, f[0].y
        meteor24(self, x, y, r, c["base"] * mult)

    def fall24(self, x, y):
        """Gökten düşen yıldız (yalnız görünüm)."""
        lst = self.__dict__.setdefault("falls24", [])
        lst.append([x, y, self.play_time])
        del lst[:-16]
    Game.fall24 = fall24

    def meteor24(self, x, y, r, dmg):
        self.fall24(x, y)
        later24(self, 0.45, lambda: nova24(self, x, y, r, dmg, "arcane", "burn"))
    Game.meteor24 = meteor24

    def a_brew(self, c, r, dur, dmg):
        g = st24(self)
        e, s = (("toxin", "poison"), ("ice", "slow"), ("light", "blind"))[g["brew"] % 3]
        g["brew"] += 1
        self.floater(c["x"], c["y"] + 30, ("Zehir", "Yavaşlık", "Körlük")[(g["brew"] - 1) % 3])
        zone24(self, c["x"], c["y"], r, dur, dmg * c["k"], e, s, 0.9)

    ACT = {"status": a_status, "nova": a_nova, "zone": a_zone, "heal": a_heal, "regen": a_regen, "mana": a_mana,
           "buff": a_buff, "barrier": a_barrier, "summon": a_summon, "shards": a_shards, "pull": a_pull, "knock": a_knock,
           "stealth": a_stealth, "chain": a_chain, "echo": a_echo, "rainbow": a_rainbow, "meteor": a_meteor,
           "brew": a_brew, "leech": lambda self, c, v: None}
    Game._ACT24 = ACT
    HARD = {"nova", "zone", "summon", "shards", "meteor", "chain", "brew"}      # art arda çok hedefte bir kez

    def fx24(self, ev, tgt=None, base=None, x=None, y=None, only=None, scale=1.0, store=0.0):
        """ev tetiğini kuşanılan set ve elde tutulan silah için çalıştırır."""
        g = st24(self)
        src = []
        w = held24(self)
        if w is not None and only != "armor":
            src.append((w["id"], w["fx"]))
        if only != "weapon":
            src += [(a["id"], a["fx"]) for a in sets24(self)]
        p = self.player
        for sid, fxs in src:
            for i, f in enumerate(fxs):
                if f[0] != ev:
                    continue
                key = "%s%d" % (sid, i)
                cond, act = f[1], f[2]
                if ev == "nth":
                    n = g["nth"].get(key, 0) + 1
                    g["nth"][key] = 0 if n >= cond else n
                    if n < cond:
                        continue
                elif ev in ("hurt", "dodge", "low", "timer", "combat", "death"):
                    if g["cd"].get(key, 0) > 0:
                        continue
                elif ev != "still" and self.rng.random() >= cond:
                    continue
                elif act in HARD and g["cd"].get(key, 0) > 0:
                    continue
                c = {"tgt": tgt, "ev": ev, "base": base if base is not None else power24(self), "k": 1.0 + self.char_level() * 0.05,
                     "x": x if x is not None else (tgt.x if tgt is not None and ev in ("hit", "crit", "kill", "nth") else p.x),
                     "y": y if y is not None else (tgt.y if tgt is not None and ev in ("hit", "crit", "kill", "nth") else p.y),
                     "scale": scale, "store": store}
                if ACT[act](self, c, *f[3:]) is False:
                    continue
                if ev in ("hurt", "dodge", "low", "timer", "combat", "death"):
                    g["cd"][key] = float(cond)
                elif act in HARD:
                    g["cd"][key] = 0.12
    Game.fx24 = fx24

    # ================================================================ silah profili ve vuruş
    _prof = Game.weapon_profile

    def weapon_profile(self, it, s):
        st = _prof(self, it, s)
        g = st24(self)
        if it in RG.WEAPONS:
            st["w24"] = it
            if it in ("gear_repeater",):
                st["cd"] = max(0.12, st["cd"])
        r24 = {}
        for rid in meta_of(s).get("runes", []):
            pr = R.parse_rune(rid)
            if pr and pr[0] in RG.RUNES24:
                for k, v in R.rune_values(rid, "weapon").items():
                    if isinstance(v, (int, float)):
                        r24[k] = r24.get(k, 0) + v
        if r24:
            st["r24"] = r24
            st["cd"] *= 1 - r24.get("spd", 0)
            st["crit_mult"] += r24.get("crit_dmg", 0)
            st["pen"] += r24.get("pen", 0)
        st["cd"] = max(0.12, st["cd"] * (1 - min(0.4, self.stat("atk_speed"))))
        if self.stat("slow_hit") > 0:
            st["procs"].append(("slow", self.stat("slow_hit"), None, None))
        lee = self.stat("leech24")
        if lee:
            st["leech"] += lee
        if g["stealth"] > 0:
            st["crit"] = 1.0
        return st
    Game.weapon_profile = weapon_profile

    def beast(a):
        return temper.mode(a) != "sight" and not getattr(a, "is_boss", False)

    def cond24(self, when, tgt, st):
        k, m = when
        p = self.player
        ts = S.of(tgt)
        if k == "night":
            ok = self.is_night() or getattr(self, "depth", 0) > 0
        elif k == "day":
            ok = not self.is_night() and not getattr(self, "depth", 0)
        elif k == "wet":
            ok = ts.has("wet")
        elif k == "behind":
            fx = -1 if getattr(tgt, "face_left", False) else 1
            vx, vy = getattr(tgt, "vx", 0), getattr(tgt, "vy", 0)
            L = math.hypot(vx, vy)
            fx, fy = (vx / L, vy / L) if L > 5 else (fx, 0.0)
            dx, dy = p.x - tgt.x, p.y - tgt.y
            D_ = math.hypot(dx, dy) or 1.0
            ok = (dx * fx + dy * fy) / D_ < -0.25 or self.g24["stealth"] > 0 or getattr(tgt, "sleep", False)
        elif k == "fast":
            ok = bool(getattr(self, "running", False) or self.mount is not None)
        elif k == "statused":
            ok = any(S.STATUS[q]["neg"] for q in ts.s)
        elif k == "frozen":
            ok = ts.has("freeze")
        elif k == "far":
            ok = _dist(tgt, p.x, p.y) > 150
        elif k == "near":
            ok = _dist(tgt, p.x, p.y) < 60
        elif k == "lowhp":
            ok = p.health < p.max_health * 0.4
        elif k == "full":
            ok = p.health > p.max_health * 0.95
        elif k == "still":
            ok = self.g24["still"] > 1.0
        elif k == "beast":
            ok = beast(tgt)
        elif k == "after_dodge":
            ok = self.g24["dodged"] > 0
        else:
            ok = False
        return m if ok else 1.0

    _hit = Game.hit_target

    def hit_target(self, tgt, st, fx=None):
        if not getattr(tgt, "alive", False):
            return False
        ts = S.of(tgt)
        asleep = ts.has("sleep")
        mk = getattr(tgt, "mark24", 0.0) > self.play_time
        g = st24(self)
        w = RG.WEAPONS.get(st.get("w24"))
        r24 = st.get("r24") or {}
        plain = st.get("no24")
        m = 1.25 if mk else 1.0
        if not plain:
            p = self.player
            if w is not None and w["when"]:
                m *= cond24(self, w["when"], tgt, st)
            if r24:
                m *= 1 + r24.get("day_dmg", 0) * (cond24(self, ("day", 2.0), tgt, st) - 1) + \
                    r24.get("night_dmg", 0) * (cond24(self, ("night", 2.0), tgt, st) - 1) + \
                    r24.get("far_dmg", 0) * (cond24(self, ("far", 2.0), tgt, st) - 1) + \
                    r24.get("dodge_dmg", 0) * (1 if g["dodged"] > 0 else 0)
        crit = False
        if m != 1.0 or not plain:
            st = dict(st)
            st["damage"] = st.get("damage", 0) * m
            if st.get("elem"):
                st["elem"] = {k: v * m for k, v in st["elem"].items()}
            if not plain:
                crit = self.rng.random() < st.get("crit", 0.05)
                st["crit"] = 1.0 if crit else -1.0
        base = st.get("damage", 0) + sum((st.get("elem") or {}).values())
        hp = tgt.hp
        killed = _hit(self, tgt, st, fx)
        if asleep:
            ts.remove("sleep")
        dealt = hp - max(0.0, tgt.hp)
        if dealt <= 0 and not killed:
            return killed
        g["combat"] = 6.0
        dead = killed or not tgt.alive
        if not plain and not st.get("spell"):
            fx24(self, "hit", tgt, base)
            fx24(self, "nth", tgt, base, store=self._take_store(w))
            if crit:
                fx24(self, "crit", tgt, base)
            if w is not None and w["props"].get("heal_ally"):
                self._heal_allies(w["props"]["heal_ally"])
            if r24:
                rnd = self.rng.random
                if r24.get("ally_heal"):
                    self._heal_allies(r24["ally_heal"])
                if r24.get("knock") and tgt.alive:
                    push24(self, tgt, self.player.x, self.player.y, r24["knock"])
                if r24.get("gust") and rnd() < r24["gust"]:
                    a_shards(self, {"tgt": tgt, "base": base, "x": tgt.x, "y": tgt.y}, 5, 0.35, "wind", "bleed")
                if r24.get("blast") and rnd() < r24["blast"]:
                    nova24(self, tgt.x, tgt.y, 54, base * 0.6, "fire", "burn", tgt)
                if r24.get("echo") and rnd() < r24["echo"]:
                    a_echo(self, {"tgt": tgt, "base": base}, 0.6, 0.4)
        if dead:
            if not plain:
                fx24(self, "kill", tgt, base)
                if r24.get("kill_heal"):
                    heal24(self, r24["kill_heal"])
            soul = self.stat("soul")
            if soul:
                heal24(self, soul)
                a_mana(self, None, soul)
        return killed
    Game.hit_target = hit_target

    def _take_store(self, w):
        """Kadim Muhafız: engellenen hasar beşinci vuruşta geri verilir."""
        g = st24(self)
        if w is None or w["id"] != "sentinel_guard":
            return 0.0
        n = g["nth"].get("sentinel_guard0", 0)
        if n + 1 >= 5:
            v, g["store"] = min(80.0, g["store"]), 0.0
            return v
        return 0.0
    Game._take_store = _take_store

    _raw = Game.deal_raw

    def deal_raw(self, tgt, dmg, dtype="physical"):
        ts = getattr(tgt, "st110", None)
        r = _raw(self, tgt, dmg, dtype)
        if ts is not None and dmg > 0:
            ts.remove("sleep")
        return r
    Game.deal_raw = deal_raw

    _est = Game.enemy_status

    def enemy_status(self, tgt, sid, chance=1.0, power=None, dur=None):
        d = S.STATUS.get(sid)
        if d is not None and self.g24 is not None:
            k = self.stat("status_dur")
            if k:
                dur = (d["dur"] if dur is None else dur) * (1 + k)
            if sid == "burn":
                b = self.stat("burn_dmg")
                if b:
                    power = (d["power"] if power is None else power) * (1 + b)
        return _est(self, tgt, sid, chance, power, dur)
    Game.enemy_status = enemy_status

    # ================================================================ saldırı biçimleri
    _ammo = Game.ammo_for

    def ammo_for(self, info):
        a = info.get("ammo24")
        return (a, {}) if a else _ammo(self, info)
    Game.ammo_for = ammo_for

    _fire = Game.fire_v110

    def fire_v110(self, it, s, st, mult=1.0, mode="normal", spread=0, pierce=0, burst=0, ret=False):
        w = RG.WEAPONS.get(it)
        if w is None:
            return _fire(self, it, s, st, mult, mode, spread, pierce, burst, ret)
        t = RG.TYPES[w["type"]]
        cost = t.get("stamina_cost", 0)
        if cost and self.health.stamina < cost and self.rules["needs"]:
            self.msg("Bunun için enerjin yok.", 1.2)
            self.player.action_cd = 0.4
            return True
        if t.get("fan") and not spread:
            spread = t["fan"]
        n0 = len(self.projectiles)
        r = _fire(self, it, s, st, mult, mode, spread, pierce + t.get("pierce", 0) + int(w["props"].get("pierce", 0)), burst,
                  ret or t.get("ret", False))
        new = self.projectiles[n0:]
        if new:
            if cost:
                self.spend_stamina(cost)
            for pr in new:
                pr["kind"] = "w24_" + w["type"]
                pr["it"] = it
                pr["el"] = RG.el(w["el"]) if w["el"] else None
                if t.get("home"):
                    pr["home"] = True
                sp = t.get("speed")
                if sp:
                    v = math.hypot(pr["vx"], pr["vy"]) or 1.0
                    pr["vx"], pr["vy"] = pr["vx"] / v * sp, pr["vy"] / v * sp
        return r
    Game.fire_v110 = fire_v110

    _try = Game.try_weapon_attack

    def try_weapon_attack(self, mult=1.0, mode="normal"):
        g = st24(self)
        w = held24(self)
        if w is None or not self.st110.can_act():
            r = _try(self, mult, mode)
            if r and g["stealth"] > 0 and self.weapon()[0]:
                g["stealth"] = 0.0
            return r
        t = RG.TYPES[w["type"]]
        self.anim24 = (w["type"], self.play_time)
        if w["type"] in ("tome", "totem"):
            r = cast_tome(self, w, t, mult)
        else:
            it, s = self.weapon()
            main = None
            if t.get("arc"):
                st = weapon_profile(self, it, s)
                main = self.melee_target(st["reach"])
            r = _try(self, mult, mode)
            if t.get("arc") and mode == "normal" and main is not None:
                for a in self._arc_targets(st["reach"] + 4, 0.05):
                    if a is not main and a.alive and (threat(a) or a.kind == getattr(main, "kind", None)):
                        self.hit_target(a, dict(st, damage=st["damage"] * 0.8 * mult))
        g["stealth"] = 0.0
        g["dodged"] = 0.0
        return r
    Game.try_weapon_attack = try_weapon_attack

    def cast_tome(self, w, t, mult):
        it, s = self.weapon()
        p = self.player
        st = weapon_profile(self, it, s)
        mana = ITEMS[it]["mana"] * (1 - min(0.5, self.stat("mana_eff")))
        if not self.rules["creative"]:
            if getattr(p, "mana", 100.0) < mana:
                self.msg("Manan yetersiz.", 1.5)
                p.action_cd = 0.4
                return True
            p.mana -= mana
        p.action_cd = st["cd"]
        self.attack_anim = 0.18
        base = (st["damage"] + sum(st["elem"].values())) * mult
        if w["type"] == "totem":
            fx24(self, "cast", None, base, p.x + p.facing[0] * 34, p.y + p.facing[1] * 34, only="weapon")
        else:
            x, y, _f, tgt = self._aim(st["range"])
            if w["id"] == "avalanche_horn":
                x, y = p.x + p.facing[0] * 60, p.y + p.facing[1] * 60
            fx24(self, "cast", None, base, x, y, only="weapon")
            if w["id"] != "avalanche_horn":
                e = RG.el(w["el"])
                for a in foes24(self, x, y, 40, tgt)[:3]:
                    self.hit_target(a, dict(st, dtype=e, counter=True))
        self.sound("zap")
        self.use_dur42(self.hotbar_index)
        self.mastery_xp("elemental", 1.0)
        fx24(self, "cast", only="armor")
        return True

    # ================================================================ mermiler ve alanlar
    _step = Game._step_v110

    def _step_v110(self, pr, dt):
        if pr.get("home") and pr.get("delay", 0) <= 0:
            f = [a for a in foes24(self, pr["x"], pr["y"], 170) if self._uid(a) not in pr["hit"]]
            if f:
                sp = math.hypot(pr["vx"], pr["vy"]) or 1.0
                dx, dy = f[0].x - pr["x"], f[0].y - pr["y"]
                L = math.hypot(dx, dy) or 1.0
                k = min(1.0, dt * 6.0)
                vx, vy = pr["vx"] / sp * (1 - k) + dx / L * k, pr["vy"] / sp * (1 - k) + dy / L * k
                n = math.hypot(vx, vy) or 1.0
                pr["vx"], pr["vy"] = vx / n * sp, vy / n * sp
        if pr.get("returned") and pr.get("ret"):
            with self.acting(self._actor_by_name(pr.get("actor"))):
                p = self.player
                dx, dy = p.x - pr["x"], p.y - pr["y"]
                L = math.hypot(dx, dy)
                if L < 16:
                    return False
                sp = math.hypot(pr["vx"], pr["vy"]) or 1.0
                pr["vx"], pr["vy"] = dx / L * sp, dy / L * sp
        return _step(self, pr, dt)
    Game._step_v110 = _step_v110

    _sz = Game._step_zone

    def _step_zone(self, z, dt):
        if not z.get("g24"):
            return _sz(self, z, dt)
        z["t"] -= dt
        if z["t"] <= 0:
            return False
        with self.acting(self._actor_by_name(z.get("actor"))):
            p = self.player
            if z.get("follow"):
                z["x"], z["y"] = p.x, p.y
            sw = z.get("swirl")
            if sw:
                for a in foes24(self, z["x"], z["y"], z["r"]):
                    if getattr(a, "is_boss", False):
                        continue
                    dx, dy = a.x - z["x"], a.y - z["y"]
                    L = math.hypot(dx, dy) or 1.0
                    nx, ny = a.x + (-dy / L * sw - dx / L * sw * 0.35) * dt, a.y + (dx / L * sw - dy / L * sw * 0.35) * dt
                    if not self.world.collides(nx, ny, a.radius):
                        a.x, a.y = nx, ny
            z["tick"] -= dt
            if z["tick"] > 0:
                return True
            z["tick"] = 0.5
            if z["dmg"] > 0:
                for a in foes24(self, z["x"], z["y"], z["r"]):
                    deal24(self, a, z["dmg"], z["el"], z["st1"], z["ch"])
                    if z.get("slow") and a.alive:
                        S.of(a).apply("slow", z["slow"], 1.0)
            elif z["st1"]:
                for a in foes24(self, z["x"], z["y"], z["r"]):
                    self.enemy_status(a, z["st1"], z["ch"] or 0.6)
            if z.get("heal") or z.get("mana"):
                for act in self.actors_here():
                    q = self.actor_player(act)
                    if q.health > 0 and (q.x - z["x"]) ** 2 + (q.y - z["y"]) ** 2 < z["r"] ** 2:
                        q.health = min(q.max_health, q.health + z.get("heal", 0) * 0.5)
                        q.mana = min(getattr(q, "max_mana", 100.0), getattr(q, "mana", 0.0) + z.get("mana", 0) * 0.5)
        return True
    Game._step_zone = _step_zone

    # ================================================================ yardımcılar
    def summon24(self, kind, dur, n=1, x=None, y=None, el=None):
        g = st24(self)
        p = self.player
        m = MINIONS[kind]
        ms = g["minions"]
        same = [q for q in ms if q["k"] == kind]
        for q in same[:max(0, len(same) + n - (2 if kind in ("ghost", "wisp") else 1))]:
            ms.remove(q)
        for i in range(n):
            sx, sy = (x if x is not None else p.x) + (i * 26 - (n - 1) * 13), (y if y is not None else p.y + 10)
            if not m.get("fly") and self.world.collides(sx, sy, 8):
                sx, sy = p.x, p.y
            ms.append({"k": kind, "x": sx, "y": sy, "t": dur * (1 + self.stat("summon_power") * 0.5), "cd": 0.4, "el": el or m["el"],
                       "a": 0.0, "f": False, "hit": 0.0})
        del ms[:-MAX_MINIONS]
        self.fx("magic", p.x if x is None else x, p.y if y is None else y, 1.2)
        self.floater(p.x, p.y + 48, m["name"])
        return True
    Game.summon24 = summon24

    def _minions(self, dt):
        g = self.g24
        p = self.player
        keep = []
        pw = (1 + self.stat("summon_power")) * (1 + 0.5 * self.stat("spell_power")) * (1 + 0.05 * self.char_level())
        for i, q in enumerate(g["minions"]):
            m = MINIONS[q["k"]]
            q["t"] -= dt
            if q["t"] <= 0:
                self.fx("magic", q["x"], q["y"], 0.7)
                continue
            keep.append(q)
            q["a"] += dt
            q["cd"] -= dt
            q["hit"] = max(0.0, q["hit"] - dt)
            f = foes24(self, q["x"], q["y"], m["r"] if m.get("still") else 230)
            t = f[0] if f else None
            if t is None or (not m.get("still") and _dist(t, p.x, p.y) > 330):
                t = None
            if t is not None:
                gx, gy, stop = t.x, t.y, (m["r"] * 0.8 if m.get("shoot") else t.radius + 10)
            else:
                ang = q["a"] * 0.7 + i * 2.1
                gx, gy, stop = p.x + math.cos(ang) * 38, p.y + math.sin(ang) * 26, 6
            dx, dy = gx - q["x"], gy - q["y"]
            L = math.hypot(dx, dy)
            if L > 420:
                q["x"], q["y"] = p.x, p.y
            elif m["spd"] and L > stop:
                v = m["spd"] * dt * (1.0 if t is not None or L > 60 else 0.45)
                nx, ny = q["x"] + dx / L * min(v, L), q["y"] + dy / L * min(v, L)
                if m.get("fly") or not self.world.collides(nx, ny, 6):
                    q["x"], q["y"] = nx, ny
                elif not self.world.collides(nx, q["y"], 6):
                    q["x"] = nx
                elif not self.world.collides(q["x"], ny, 6):
                    q["y"] = ny
            q["f"] = dx < 0
            if t is not None and q["cd"] <= 0 and _dist(t, q["x"], q["y"]) <= m["r"] + t.radius + 6:
                q["cd"] = m["cd"]
                q["hit"] = 0.25
                st = m["st"] or (RAIN_ST.get(q["el"]) if q["k"] == "elemental" else None)
                if m.get("shoot"):
                    d = _dist(t, q["x"], q["y"]) or 1.0
                    self.spawn_spell_proj(q["x"], q["y"] + 6, ((t.x - q["x"]) / d, (t.y - q["y"] - 6) / d),
                                          {"damage": m["dmg"] * pw, "dtype": q["el"], "crit": 0.0, "spell": True, "no24": True,
                                           "counter": True, "procs": [(st[0], st[1], None, None)] if st else []},
                                          speed=430, rng=m["r"] + 40, kind="shard_" + q["el"])
                else:
                    deal24(self, t, m["dmg"] * pw, q["el"], *(st or (None, None)))
        g["minions"] = keep

    def minions_view(self):
        """Çizim ve ağ için bu katmandaki bütün yardımcılar."""
        out = []
        for act in self.actors_here():
            try:
                g = self.actor_state(act, "g24")
            except KeyError:
                g = None
            if g and (act is self._cur_actor or getattr(self, "layer_runtimes", None) is None or
                      self.layer_runtimes.for_actor(act) is self.layer_runtimes.for_actor(self._cur_actor)):
                out += g["minions"]
        return out
    Game.minions_view = minions_view

    # ================================================================ gizlenme
    def stealth24(self, dur):
        g = st24(self)
        if g["stealth"] <= 0:
            self.fx("fog", self.player.x, self.player.y, 0.7)
        g["stealth"] = max(g["stealth"], dur)
        for a in self.animals.animals:                       # peşindekiler izini kaybeder
            if getattr(a, "angry", 0) > 0 and not a.pet:
                a.angry = 0.0
    Game.stealth24 = stealth24

    from ..entities import AnimalManager as AM
    qcache = {}

    def _quiet_spec(a, k):
        key = (id(a.spec), int(k * 50))
        c = qcache.get(key)
        if c is None or c[0] is not a.spec:
            b = a.spec
            c = qcache[key] = (b, dict(b, **{n: b[n] * (1 - k) for n in ("aggro_r", "night_aggro_r", "guard_r") if n in b}))
        return c[1]

    def _soft(fn):
        def ai(self, a, dt):
            k = self.game.stat("quiet") if self.game.g24 is not None else 0
            if k <= 0:
                return fn(self, a, dt)
            b = a.spec
            a.spec = _quiet_spec(a, min(0.6, k))
            try:
                return fn(self, a, dt)
            finally:
                a.spec = b
        return ai
    AM._ai_predator = _soft(AM._ai_predator)
    AM._ai_defensive = _soft(AM._ai_defensive)

    # ================================================================ gelen hasar
    _mit = Game.mitigate_damage

    def mitigate_damage(self, amount, cause):
        g = st24(self)
        p = self.player
        if cause in ("Lav yanığı", "Lavda yanma") and self.stat("lava_safe") > 0:
            return 0.0
        if cause in ("Zehir Etkisi", "Zehirlenme"):
            if self.stat("poison_heal") > 0:
                p.health = min(p.max_health, p.health + amount * 0.8)
                return 0.0
            if self.stat("poison_immune") > 0:
                return 0.0
        combat = cause not in NO_HURT and not self._is_status(cause)
        if g["absorb"] > 0 and combat:
            heal24(self, amount * 0.6)
            return 0.0
        w = held24(self) if combat else None
        att = self._find_attacker() if combat else None
        if w is not None and w["type"] == "guard_blade" and self.dodge_t <= 0:
            cut = amount * RG.TYPES["guard_blade"]["guard"]
            amount -= cut
            g["store"] = min(80.0, g["store"] + cut)
            fx24(self, "block", att, only="weapon")
        out = _mit(self, amount, cause)
        if out > 0.3 and combat:
            g["combat"] = 6.0
            if out >= p.health:                               # Kadim set: bir kez kurtarır
                for a in sets24(self):
                    if a["id"] == "elder" and g["cd"].get("elder_death", 0) <= 0:
                        g["cd"]["elder_death"] = 300.0
                        self.msg("Kabuk seni ölümden kurtardı!", 3)
                        self.fx("heal", p.x, p.y, 1.6)
                        p.health = max(p.health, 1.0)
                        heal24(self, 40)
                        return 0.0
            if att is not None or self.last_attacker:
                fx24(self, "hurt", att)
        return out
    Game.mitigate_damage = mitigate_damage

    def _is_status(self, cause):
        from ..v110.fight import STATUS_CAUSES
        return cause in STATUS_CAUSES
    Game._is_status = _is_status

    _ps = Game.player_status

    def player_status(self, sid, chance=1.0, power=None, dur=None, resist=True):
        if self.g24 is not None:
            if sid == "poison" and self.stat("poison_immune") > 0:
                return False
        return _ps(self, sid, chance, power, dur, resist)
    Game.player_status = player_status

    _fall = Game._fall

    def fall(self, drop):
        if self.stat("glide") > 0:
            self.fx("wind", self.player.x, self.player.y, 1.0)
            return None
        if self.stat("fall_safe") > 0:
            self.sound("fall")
            return None
        r = min(0.9, self.stat("res_fall"))
        if r > 0:
            hm = self.rules.get("hazard_mult", 1.0)
            self.rules["hazard_mult"] = hm * (1 - r)
            try:
                return _fall(self, drop)
            finally:
                self.rules["hazard_mult"] = hm
        return _fall(self, drop)
    Game._fall = fall

    _clm = Game._climb_at

    def _climb_at(self, tx, ty):
        if _clm(self, tx, ty):
            return True
        if self.g24 is not None and self.stat("climb") > 0:
            p, t = self.player, self.terrain()
            if t is not None and abs(t.h(tx, ty) - t.h(int(p.x // TILE), int(p.y // TILE))) <= 2:
                return True
        return False
    Game._climb_at = _climb_at

    _ev = Game._evade

    def _evade(self, cfg, mx, my, name):
        ok = _ev(self, cfg, mx, my, name)
        if ok:
            st24(self)["dodged"] = 2.5
            f = foes24(self, self.player.x, self.player.y, 170)
            fx24(self, "dodge", f[0] if f else None, only="armor", x=self.player.x, y=self.player.y)
        return ok
    Game._evade = _evade

    _ls = Game.liquid_speed

    def liquid_speed(self):
        v = _ls(self)
        k = self.stat("swim")
        return min(1.0, v * (1 + k)) if k and v < 1.0 else v
    Game.liquid_speed = liquid_speed

    _dp = Game.drink_potion

    def drink_potion(self, i):
        before = {k: v[1] for k, v in self.buffs.items()}
        ok = _dp(self, i)
        k = self.stat("potion_dur")
        if ok and k > 0:
            for n, v in self.buffs.items():
                if v[1] > before.get(n, 0) + 0.5:
                    v[1] *= 1 + k
        return ok
    Game.drink_potion = drink_potion

    # ================================================================ ganimet: Diyar Özü ve şans
    _loot = Game._loot_animal

    def _loot_animal(self, a):
        _loot(self, a)
        if not self.rules.get("mob_loot", True) or getattr(a, "age", "") == "baby" or getattr(a, "part43", False):
            return
        w = getattr(self, "surface", self.world)
        b = None
        try:
            b = w.biome_at(int(a.x // TILE), int(a.y // TILE))
        except Exception:
            pass
        e = RG.ESSENCE.get(b)
        if e is None:
            return
        luck = 1 + 2 * self.stat("luck")
        m = temper.mode(a) if hasattr(a, "spec") else "hurt"
        ch = {"sight": 0.55, "hurt": 0.4, "never": 0.16}[m] * luck
        if self.rng.random() < ch:
            self.drop_items({e: 2 if self.rng.random() < 0.2 * luck else 1}, a.x, a.y)
    Game._loot_animal = _loot_animal

    _bd = Game.boss_defeated

    def boss_defeated(self, boss):
        _bd(self, boss)
        b = getattr(self, "surface", self.world).biome_at(int(boss.x // TILE), int(boss.y // TILE))
        e = RG.ESSENCE.get(b)
        if e:
            self.drop_items({e: 5}, boss.x, boss.y)
    Game.boss_defeated = boss_defeated

    # ================================================================ büyüler
    _ss = Game.spell_stats

    def spell_stats(self, sid):
        d = SPELLS24.get(sid)
        if d is None:
            st = _ss(self, sid)
        else:
            sp = self.stat("spell_power") + self.stat("spell_" + d["school"]) + self.mastery_stat("spell_dmg")
            eff = min(0.5, self.stat("mana_eff") + self.mastery_stat("spell_cost"))
            st = dict(d, lv=1, crit=0.05 + self.mastery_stat("spell_crit"), jumps=d.get("jumps", 0), vs_dark=0, leech=0,
                      knock=d.get("knock", 0), dmg=d["dmg"] * (1 + sp) * (1 + 0.04 * self.char_level()),
                      cost=d["cost"] * (1 - eff), r=d["r"] * (1 + self.mastery_stat("area")))
        if st["kind"] in ("heal", "purify"):
            st["dmg"] *= 1 + self.stat("spell_heal")
        k = min(0.5, self.stat("cd_red"))
        if k:
            st["cd"] *= 1 - k
        return st
    Game.spell_stats = spell_stats

    _cast = Game._cast

    def _cast24(self, sid, st):
        r = _cast_new(self, sid, st) if sid in SPELLS24 else _cast(self, sid, st)
        if r:
            fx24(self, "cast", only="armor")
            if st["kind"] in ("heal",) and self.stat("heal_share") > 0:
                self._heal_allies(st["dmg"] * 0.5)
        return r
    Game._cast = _cast24

    def _cast_new(self, sid, st):
        p = self.player
        k, sc = st["kind"], st["school"]
        s1 = st["status"]
        if k == "summon":
            return summon24(self, st["minion"], st["dur"], st["n"], p.x + p.facing[0] * 30, p.y + p.facing[1] * 30)
        if k == "veil":
            st24(self)["veil"] = [p.x, p.y, st["r"], st["dur"]]
            zone24(self, p.x, p.y, st["r"], st["dur"], 0, "dark", None)
            stealth24(self, 0.6)
            return True
        if k == "fan":
            _x, _y, (fx, fy), _t = self._aim(st["range"])
            a0 = math.atan2(fy, fx)
            hit = dict(self._spell_hit(st), no24=True)
            for i in range(st["n"]):
                a = a0 + (i - (st["n"] - 1) / 2.0) * 0.2
                self.spawn_spell_proj(p.x, p.y, (math.cos(a), math.sin(a)), hit, speed=st["speed"], rng=st["range"],
                                      kind="shard_" + sc, pierce=st["pierce"])
            return True
        if k in ("field", "aura"):
            x, y = (p.x, p.y) if k == "aura" or not st["range"] else self._aim(st["range"])[:2]
            return zone24(self, x, y, st["r"], st["dur"], st["dmg"], sc, s1[0] if s1 else None, s1[1] if s1 else None,
                          follow=k == "aura", heal=st.get("heal", 0) * (1 + self.stat("spell_heal")), mana=st.get("mana", 0),
                          swirl=st.get("swirl", 0), slow=st.get("slow", 0), spell=sid)
        if k == "wall":
            return ice_wall(self, st["n"], st["dur"])
        if k == "mark":
            _x, _y, _f, t = self._aim(st["range"])
            if t is None:
                self.msg("Menzilde hedef yok.", 1.0)
                return False
            t.mark24 = self.play_time + st["dur"]
            deal24(self, t, st["dmg"], sc, s1[0], 1.0)
            self.floater(t.x, t.y + 44, "İşaretlendi")
            return True
        if k == "blink":
            x0, y0 = p.x, p.y
            if not blink24(self, 5):
                return False
            zone24(self, x0, y0, st["r"], st["dur"], 0, sc, s1[0], 0.9)
            return True
        if k == "meteors":
            x, y, _f, _t = self._aim(st["range"])
            for i in range(st["n"]):
                a, d = self.rng.random() * 6.283, st["r"] * math.sqrt(self.rng.random())
                tx, ty = x + math.cos(a) * d, y + math.sin(a) * d
                later24(self, 0.1 + i * st["dur"] / st["n"], lambda tx=tx, ty=ty: meteor24(self, tx, ty, 48, st["dmg"]))
            return True
        st = dict(st)
        if k == "armor":
            st["buff"] = dict(st["buff"])
        x, y, _f, _t = self._aim(st["range"]) if st["range"] else (p.x, p.y, None, None)
        ok = _cast(self, sid, st)
        if not ok:
            return False
        if st.get("ally"):
            key, v, dur = st["ally"]
            for act in self.actors_here():
                q = self.actor_player(act)
                if q.health > 0 and (q.x - p.x) ** 2 + (q.y - p.y) ** 2 < 170 ** 2:
                    with self.acting(act):
                        buff24(self, key, v, dur)
        if st.get("leave"):
            r, dur, dmg, e, s2 = st["leave"]
            zone24(self, x, y, r, dur, dmg, e, s2, 0.5)
        if st.get("again"):
            later24(self, st["again"], lambda: _cast(self, sid, dict(st, dmg=st["dmg"] * 0.7)))
        if st.get("pull"):
            t_, d_ = st["pull"]
            fx, fy = p.facing
            cx, cy = p.x + fx * 90, p.y + fy * 90

            def back():
                self.ring24(cx, cy, 110, sc)
                for a in foes24(self, cx, cy, 150):
                    push24(self, a, cx, cy, -d_)
            later24(self, t_, back)
        return True

    def blink24(self, tiles):
        """Baktığı yöne ışınlanma: en uzaktaki boş yere, katı duvarı geçmeden."""
        p = self.player
        fx, fy = p.facing
        best = None
        for i in range(1, tiles * 2 + 1):
            x, y = p.x + fx * 16 * i, p.y + fy * 16 * i
            if self.world.tile_blocked(int(x // TILE), int(y // TILE)) and self.world.obj_at(int(x // TILE), int(y // TILE)) is None:
                break
            if not self.player_collides(x, y, p.radius):
                best = (x, y)
        if best is None or abs(best[0] - p.x) + abs(best[1] - p.y) < 24:
            self.msg("Önün kapalı.", 1.2)
            return False
        self.fx("magic", p.x, p.y, 1.2)
        p.x, p.y = best
        p.invuln = max(p.invuln, 0.35)
        self.fx("magic", p.x, p.y, 1.2)
        self.sound("teleport40")
        return True
    Game.blink24 = blink24

    # buz duvarı: geçici nesneler; kayda girse de yüklemede silinir
    def ice_wall(self, n, dur):
        p = self.player
        fx, fy = p.facing
        cx, cy = int((p.x + fx * 60) // TILE), int((p.y + fy * 60) // TILE)
        ok = 0
        w = self.world
        until = self.play_time + dur
        for i in range(-(n // 2), n // 2 + 1):
            tx, ty = (cx + i, cy) if abs(fy) > abs(fx) else (cx, cy + i)
            if w.obj_at(tx, ty) is not None or w.floor_at(tx, ty) is not None or w.tile_blocked(tx, ty):
                continue
            if any(abs(a.x - (tx + 0.5) * TILE) < 22 and abs(a.y - (ty + 0.5) * TILE) < 22 for a in self.animals.animals):
                continue
            o = w.place("ice_wall24", tx, ty)
            o["data"]["until"] = until
            ok += 1
        if not ok:
            self.msg("Buraya duvar sığmıyor.", 1.2)
            return False
        w.__dict__.setdefault("_ice24", True)
        self.sound("sfx_ice_crack")
        return True

    def ice_tick24(self):
        w = self.world
        if not w.__dict__.get("_ice24", True):
            return
        left = False
        for o in [o for o in w.objects.values() if o["kind"] == "ice_wall24"]:
            u = o["data"].get("until", 0)
            if u <= self.play_time or u > self.play_time + 60:
                w.remove_object(o)
                w.changed.pop(o["id"], None) if isinstance(getattr(w, "changed", None), dict) else None
            else:
                left = True
        w._ice24 = left

    # ================================================================ zaman
    _pt = Game.combat_player_tick

    def combat_player_tick(self, dt):
        _pt(self, dt)
        g = st24(self)
        p = self.player
        for k in ("dodged", "combat", "absorb", "seek"):
            if g[k] > 0:
                g[k] = max(0.0, g[k] - dt)
        if g["fly"] > 0:
            g["fly"] = max(0.0, g["fly"] - dt)
            if g["fly"] == 0:
                land24(self)
        if g["stealth"] > 0:
            g["stealth"] -= dt
            self.hidden_t = max(getattr(self, "hidden_t", 0.0), 0.25)
        for d in (g["cd"], g["use"]):
            for k in list(d):
                d[k] -= dt
                if d[k] <= 0:
                    del d[k]
        for k in list(g["buff"]):
            g["buff"][k][1] -= dt
            if g["buff"][k][1] <= 0:
                del g["buff"][k]
        if g["later"]:
            due = []
            for e in g["later"]:
                e[0] -= dt
                if e[0] <= 0:
                    due.append(e)
            if due:
                g["later"] = [e for e in g["later"] if e[0] > 0]
                for _t, fn, a in due:
                    fn(*a)
        if p.health <= 0 or self.dead:
            g["minions"] = []
            return
        g["still"] = 0.0 if p.moving else g["still"] + dt
        v = g["veil"]
        if v:
            v[3] -= dt
            if v[3] <= 0:
                g["veil"] = None
            elif (p.x - v[0]) ** 2 + (p.y - v[1]) ** 2 < v[2] ** 2:
                g["stealth"] = max(g["stealth"], 0.4)
        hr = self.stat("hp_regen")
        if hr and p.health < p.max_health:
            p.health = min(p.max_health, p.health + hr * dt * self.st110.heal_mult())
        cs = self.stat("cleanse_speed")
        if cs:
            for k, e in self.st110.s.items():
                if S.STATUS[k]["neg"]:
                    e[0] -= dt * cs
            for c in getattr(self.health, "conditions", {}).values():
                if isinstance(c, dict) and isinstance(c.get("t"), (int, float)) and c["t"] > 0:
                    c["t"] = max(0.0, c["t"] - dt * cs)
        if g["minions"]:
            _minions(self, dt)
        g["tick"] -= dt
        if g["tick"] <= 0:
            g["tick"] = 0.25
            slow_tick(self, g, p)
    Game.combat_player_tick = combat_player_tick

    def slow_tick(self, g, p):
        ss = sets24(self)
        w = held24(self)
        if not ss and w is None:
            return
        fx24(self, "timer")
        for src in ss:
            for f in src["fx"]:
                if f[0] == "still" and g["still"] >= f[1]:
                    if f[2] == "stealth" and g["stealth"] <= 0 and g["cd"].get("st_still", 0) <= 0:
                        stealth24(self, f[3])
                        g["cd"]["st_still"] = f[3] + 1.0
                    elif f[2] == "buff":
                        buff24(self, *f[3:])
        if g["combat"] > 0:
            fx24(self, "combat")
        if p.health < p.max_health * 0.3:
            fx24(self, "low")
        if self.is_night():
            fx24(self, "night")
        li = self.liquid_here()
        if (li is not None and li[0] in ("water", "marsh")) or self.st110.has("wet") or \
                (getattr(self.health, "rain", 0) > 0.2 and not getattr(self, "depth", 0)):
            fx24(self, "wet")
        fx24(self, "rage", scale=max(0.0, 1.0 - p.health / max(1.0, p.max_health)))
        if self._ally_near():
            fx24(self, "ally")

    def _ally_near(self):
        p = self.player
        if any(a.pet and a.alive and _dist(a, p.x, p.y) < 200 for a in self.animals.animals) or self.g24["minions"]:
            return True
        return any(q is not p and q.health > 0 and math.hypot(q.x - p.x, q.y - p.y) < 220
                   for q in (self.actor_player(a) for a in self.actors_here()))
    Game._ally_near = _ally_near

    _wt = Game.combat_world_tick

    def combat_world_tick(self, dt):
        _wt(self, dt)
        t = self.__dict__.get("_ice_t", 0.0) - dt
        if t <= 0:
            t = 0.5
            ice_tick24(self)
        self._ice_t = t
    Game.combat_world_tick = combat_world_tick

    # ================================================================ özel saldırı bekleme indirimi
    _sa = Game.special_attack

    def special_attack(self):
        ok = _sa(self)
        if ok:
            k = min(0.5, self.stat("cd_red"))
            it, _s = self.weapon()
            sid = ITEMS.get(it, {}).get("special") if it else None
            if k and sid in self.atk110["special_cd"]:
                self.atk110["special_cd"][sid] *= 1 - k
            w = held24(self)
            if w is not None:
                self.anim24 = (w["type"], self.play_time)
        return ok
    Game.special_attack = special_attack

    # ================================================================ uçuş (Rüzgâr Tüyü)
    _mv = Game._move_player

    def _move_player(self, dt, mx, my):
        g = self.g24
        if g is None or g["fly"] <= 0:
            return _mv(self, dt, mx, my)
        fly, cr = self.__dict__.get("fly", False), self.rules.get("creative")
        self.fly, self.rules["creative"] = True, True
        try:
            return _mv(self, dt, mx, my)
        finally:
            self.fly, self.rules["creative"] = fly, cr
    Game._move_player = _move_player

    def land24(self):
        """Uçuş bitince engelin üstündeyse en yakın boş yere iner."""
        p = self.player
        if not self.player_collides(p.x, p.y, p.radius):
            return
        for r in range(1, 40):
            for i in range(16):
                a = i * math.pi / 8
                x, y = p.x + math.cos(a) * r * 16, p.y + math.sin(a) * r * 16
                if not self.player_collides(x, y, p.radius):
                    p.x, p.y = x, y
                    return
    Game.land24 = land24

    # ================================================================ 12 özel eşya
    def use24(self, iid):
        g = st24(self)
        info = ITEMS[iid]
        cd = g["use"].get(iid, 0)
        if cd > 0:
            self.msg("%s için %d sn bekle." % (info["name"], cd + 1), 1.5)
            return True
        p = self.player
        ok = True
        if iid == "blink_stone":
            ok = blink24(self, 5)
        elif iid == "home_amulet":
            ok = home24(self)
        elif iid == "shadow_cloak":
            stealth24(self, 8.0)
        elif iid == "guard_talisman":
            a_barrier(self, None, 60, 10.0)
        elif iid == "wind_feather":
            if self.mount is not None or self.boat is not None or getattr(self, "veh", None) is not None or self.ride:
                self.msg("Araçtayken ya da binekteyken olmaz.", 1.5)
                ok = False
            elif getattr(self, "depth", 0) > 0:
                self.msg("Mağara tavanı alçak: burada uçamazsın.", 1.8)
                ok = False
            else:
                g["fly"] = 6.0
        elif iid == "element_crystal":
            ok = summon24(self, "elemental", 22.0, el=RAINBOW[self.rng.randrange(len(RAINBOW))])
        elif iid == "spirit_lamp":
            f = foes24(self, p.x, p.y, 230)
            for a in f:
                self.enemy_status(a, "soulweak", 1.0, 0.25, 10.0)
                a.show_hp = self.play_time + 12.0
            self.ring24(p.x, p.y, 230, "spirit")
        elif iid == "magic_compass":
            ok = compass24(self)
        elif iid == "seeker_crystal":
            g["seek"] = 30.0
            self.ring24(p.x, p.y, 320, "arcane")
        elif iid == "guardian_seal":
            ok = summon24(self, "guardian", 20.0)
        elif iid == "absorb_stone":
            g["absorb"] = 5.0
        elif iid == "sun_shard":
            buff24(self, "light", 260, 60.0)
            self.ring24(p.x, p.y, 200, "light")
        if ok:
            g["use"][iid] = info["cd24"] * (1 - min(0.5, self.stat("cd_red")))
            p.action_cd = max(p.action_cd, 0.35)
            self.sound("zap")
            self.floater(p.x, p.y + 50, info["name"])
        return True
    Game.use24 = use24

    def home24(self):
        if self.g24["combat"] > 0:
            self.msg("Savaşırken yuvaya dönemezsin.", 2)
            return False
        if self.mount is not None or self.boat is not None or getattr(self, "veh", None) is not None or self.ride:
            self.msg("Önce araçtan ya da binekten in.", 1.8)
            return False
        ob = self.tp_home24()
        return ob

    def tp_home24(self):
        x, y = self.respawn_point()
        p = self.player
        self.fx("magic", p.x, p.y, 1.8)
        self._enter_layer(0, x, y)
        p.invuln = max(p.invuln, 1.2)
        self.fx("magic", x, y, 1.8)
        self.sound("teleport40")
        self.tp_flash40 = 0.35
        return True
    Game.tp_home24 = tp_home24

    def compass24(self):
        from ..character import compass_text
        p = self.player
        best = self.nearest_site24()
        if best is None:
            self.msg("Yakında mağara, köy ya da kalıntı yok.", 2.5)
            return False
        nm, tx, ty = best
        self.msg("%s: %s" % (nm, compass_text(tx + 0.5 - p.x / TILE, ty + 0.5 - p.y / TILE).replace("Doğma noktası: ", "")), 6)
        return True

    def nearest_site24(self):
        w, p = self.world, self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        best = None
        for o in w.objects.values():
            k = o["kind"]
            nm = "Mağara" if k in ("cave_entrance", "cave_hole") or k.startswith("cave_mouth") else (
                "Kalıntı" if k.startswith("ruin") or k in ("ancient_pillar", "ancient_altar", "statue") else None)
            if nm:
                d = math.hypot(o["tx"] - ptx, o["ty"] - pty)
                if d > 6 and (best is None or d < best[0]):
                    best = (d, nm, o["tx"], o["ty"])
        fn = getattr(w, "_chunk_villages", None)
        if fn and not getattr(self, "depth", 0):
            c = (ptx >> 4, pty >> 4)
            for r in range(0, 14):
                for dx in range(-r, r + 1):
                    for dy in range(-r, r + 1):
                        if max(abs(dx), abs(dy)) != r:
                            continue
                        for lay in fn(c[0] + dx, c[1] + dy) or ():
                            bb = lay.get("bbox")
                            if bb:
                                tx, ty = (bb[0] + bb[2]) // 2, (bb[1] + bb[3]) // 2
                                d = math.hypot(tx - ptx, ty - pty)
                                if best is None or d < best[0]:
                                    best = (d, "Köy", tx, ty)
                if best and best[0] < r * 16:
                    break
        return best[1:] if best else None
    Game.nearest_site24 = nearest_site24

    _us = Game.use_selected

    def use_selected(self):
        it = self.selected_item()
        if it and ITEMS.get(it, {}).get("use24") and not getattr(self, "ghost", False):
            return use24(self, it)
        return _us(self)
    Game.use_selected = use_selected
    _sl = Game.use_slot

    def use_slot(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        if s and ITEMS.get(s[0], {}).get("use24"):
            return use24(self, s[0])
        return _sl(self, idx)
    Game.use_slot = use_slot

    # ================================================================ algılar (harita ve parıltı)
    def sense24(self):
        """[(tx, ty, tür)]: 'ore' / 'trap' / 'chest' / 'foe' / 'star'. Yarım saniyede bir hesaplanır."""
        g = self.g24
        if g is None:
            return ()
        c = g.get("sensec")
        if c and 0 <= self.play_time - c[0] < 0.5:
            return c[1]
        out = []
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        ore, trap, chest = self.stat("ore_sense"), self.stat("trap_sense"), self.stat("chest_sense")
        if g["seek"] > 0:
            ore = max(ore, 20)
            chest = max(chest, 20)
        if ore or trap or chest:
            from ..world import NATURE
            for (tx, ty), oid in self.world.tile_obj.items():
                d = max(abs(tx - ptx), abs(ty - pty))
                if d > 20:
                    continue
                o = self.world.objects.get(oid)
                if o is None:
                    continue
                k = o["kind"]
                if d <= ore and (NATURE.get(k, {}).get("type") == "ore" or k.endswith("_ore") or k.startswith("ore_") or
                                 "_vein" in k):
                    out.append((tx, ty, "ore"))
                elif d <= trap and "trap" in k:
                    out.append((tx, ty, "trap"))
                elif d <= chest and ("chest" in k or k in ("crate", "secret_wall", "supply_crate")):
                    out.append((tx, ty, "chest"))
        r = self.stat("sense")
        if r:
            out += [(int(a.x // TILE), int(a.y // TILE), "foe") for a in self._hostiles(p.x, p.y, r)
                    if threat(a) or temper.mode(a) == "hurt"]
        if self.stat("star_sense") and not getattr(self, "depth", 0) and hasattr(self, "met40"):
            out += [(int(cr[0]), int(cr[1]), "star") for cr in self.met40()["craters"]]
        g["sensec"] = (self.play_time, out)
        return out
    Game.sense24 = sense24

    # ================================================================ bilgi kartı
    _card = Game.item_card

    def item_card(self, slot):
        rows = _card(self, slot)
        if slot:
            rows = rows + [(a, b) for a, b in card24(slot[0], self) if a not in dict(rows)]
        return rows
    Game.item_card = item_card


# ------------------------------------------------------------------ açıklamalar (kart, itemcard, setler)
PROP_NAMES = {"move": "Hareket hızı", "crit": "Kritik", "stamina_regen": "Enerji dolumu", "hp_regen": "Can yenilenmesi (sn)",
              "def": "Savunma", "thirst_save": "Susuzluk yavaşlar", "hunger_save": "Açlık yavaşlar", "sense": "Canlı algılama",
              "quiet": "Sessizlik", "climb": "Tırmanma", "ore_sense": "Cevher algılama (karo)", "trap_sense": "Tuzak algılama (karo)",
              "chest_sense": "Sandık algılama (karo)", "light": "Işık", "swim": "Yüzme hızı", "water_breath": "Suda nefes",
              "glide": "Süzülme", "soul": "Öldürünce can ve mana", "summon_power": "Yardımcı gücü", "burn_dmg": "Yanma hasarı",
              "status_dur": "Verilen etki süresi", "cleanse_speed": "Etkiler çabuk biter", "cd_red": "Bekleme kısalır",
              "dodge_cost": "Sıyrılma yorgunluğu", "mana_max": "En yüksek mana", "mana_regen": "Mana dolumu",
              "max_health": "En yüksek can", "spell_heal": "İyileştirme gücü", "potion_dur": "İksir süresi",
              "lava_safe": "Lavda yanmazsın", "poison_heal": "Zehir iyileştirir", "spell_power": "Büyü gücü", "luck": "Ganimet şansı",
              "star_sense": "Krater haritada", "dmg": "Hasar", "slow_hit": "Yavaşlatma şansı", "res_cold": "Soğuk direnci",
              "res_heat": "Sıcak direnci", "res_poison": "Zehir direnci", "res_fall": "Düşme direnci",
              "res_stun": "Sersemleme direnci", "fall_safe": "Düşmek acıtmaz", "steady": "Geri itilmezsin",
              "poison_immune": "Zehirlenmezsin", "leech24": "Can emme", "heal_share": "İyileştirme dostlara yansır",
              "mana_eff": "Mana tasarrufu"}
FLAGS = {"climb", "water_breath", "glide", "lava_safe", "poison_heal", "star_sense", "fall_safe", "steady", "poison_immune",
         "heal_share"}
COUNTS = {"def", "soul", "max_health", "mana_max", "light", "sense", "ore_sense", "trap_sense", "chest_sense"}


def prop_text(k, v):
    from ..v110.elements import RES_NAMES
    nm = PROP_NAMES.get(k) or RES_NAMES.get(k, k)
    if k in FLAGS:
        return nm
    if k == "sense":
        v = v / TILE
        nm += " (karo)"
    if k in COUNTS:
        return "%s %+g" % (nm, round(v, 1))
    if k in ("hp_regen", "mana_regen"):
        return "%s %+g" % (nm, round(v, 2))
    return "%s %+d%%" % (nm, round(v * 100))


def props_text(d):
    return ", ".join(prop_text(k, v) for k, v in d.items() if v)


def card24(iid, g=None):
    """Diyar ekipmanının ek satırları: [(ad, metin)]."""
    info = ITEMS.get(iid, {})
    b = RG.OWNER.get(iid)
    if b is None:
        return []
    from ..biomes import BIOMES
    from ..v110.elements import TYPE_NAMES
    rows = [("Diyar", BIOMES[b]["name"])]
    w = RG.WEAPONS.get(iid)
    if w is not None:
        rows.append(("Tür", RG.TYPES[w["type"]]["name"]))
        if w["el"]:
            rows.append(("Element", TYPE_NAMES[RG.el(w["el"])]))
        rows.append(("Etki", w["desc"]))
        if info.get("ammo24"):
            rows.append(("Mühimmat", ITEMS[info["ammo24"]]["name"]))
    if iid in RG.ARMOR:
        from ..v110 import arms as A
        sid = info["set_key"]
        sb = A.SET_BONUSES["r24_" + sid]
        n = 0
        if g is not None:
            n = sum(1 for k in ("head", "chest", "legs") if g.equipment.get(k) and
                    ITEMS.get(g.equipment[k][0], {}).get("set_key") == sid)
        rows.append(("Set", "%s (%d/3 parça giyili)" % (sb["name"], n)))
        rows.append(("2 parça", props_text(sb["tiers"][2])))
        full = {k: v for k, v in sb["tiers"][3].items() if sb["tiers"][2].get(k) != v}
        rows.append(("3 parça", sb["desc"] + ((" (" + props_text(full) + ")") if full else "")))
    if iid in RG.SPELLITEMS:
        rows.append(("Element", TYPE_NAMES[info["school"]]))
    if iid in RG.ACCS:
        rows.append(("Etki", props_text(info["props"])))
    return rows
