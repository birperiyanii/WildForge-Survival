"""Çok oyunculu (Beta) altyapısı: oyuncuya özgü durumun değiştirilebilir 'aktör' olarak tutulması.

Game sınıfı tek oyunculu tasarlandı (self.player, self.inventory, self.health ...). Host, ikinci oyuncunun
işlemlerini aynı oyun kurallarıyla doğrulamak için o oyuncunun durumunu geçici olarak 'içeri alır'
(acting), kuralı çalıştırır ve geri koyar. Böylece toplama, üretim, savaş, inşa gibi bütün sistemler
ikinci oyuncu için de aynı kodla ve Host yetkisiyle çalışır; kurallar iki kez yazılmaz."""

from contextlib import contextmanager

from .entities import Player
from .health import Health
from .inventory import Inventory
from .equipment import EQUIP_SLOTS

# Oyuncuya özgü alanlar (dünya, zaman, hayvanlar, bosslar ortaktır)
PER_PLAYER = ("player", "inventory", "health", "hotbar_index", "equipment", "buffs", "potion_cd", "blocking",
              "dodge_t", "dodge_cd", "_dodge_v", "slow_t", "attack_anim", "open_chest", "open_campfire",
              "open_craft", "interact_held", "build", "sitting", "warm", "shelter", "_near_water", "running",
              "_run_req", "_slide", "ride", "dead", "death_cause", "craft_queue", "messages", "sounds",
              "_biome", "_gas_t", "_warned", "spawn_bed", "mount", "ui_request", "fishing", "last_attacker", "boat",
              "pstatus", "ammo_sel", "mana", "spells", "quick", "spell_cd", "ward", "spell_buffs",
              "mana_cd", "spec_xp", "_block_t0", "_counter_t", "bash_cd", "power_cd", "lock_uid",   # v1.1.0
              "ds_free", "ds_on", "ds_idle", "ghost_mode", "_spec_return", "_ghost_warn_t",   # v1.1.1
              "look")



def _default_look():
    from .transport import DEFAULT_LOOK
    return dict(DEFAULT_LOOK)

class Actor:
    """Bir oyuncunun ayrı durumu. Host oyuncusu için state None'dur (alanlar Game üzerinde yaşar)."""

    def __init__(self, name, token=None):
        self.name = name
        self.token = token
        self.state = None
        self.connected = True

    @property
    def p(self):
        return self.state["player"] if self.state else None


class ActorMixin:
    def _init_actors(self):
        self.host_actor = Actor("Host")
        self._cur_actor = self.host_actor
        self.guests = {}               # ad -> Actor (Beta: en fazla 1)
        self.remote_players = {}       # çizim için: ad -> uzak oyuncu (istemcide Host, Host'ta misafir)

    def new_guest(self, name, token, x=None, y=None, saved=None):
        """Misafir oyuncu için temiz bir durum (ya da kayıttan geri yüklenen durum) oluşturur."""
        a = Actor(name, token)
        hp = self.player
        px = hp.x + 40 if x is None else x
        py = hp.y if y is None else y
        p = Player(px, py)
        st = {k: getattr(self, k) for k in PER_PLAYER if hasattr(self, k)}
        st.update({"player": p, "inventory": Inventory(self.inventory.size), "hotbar_index": 0,
                   "equipment": {s: None for s in EQUIP_SLOTS}, "buffs": {}, "potion_cd": 0.0, "blocking": False,
                   "dodge_t": 0.0, "dodge_cd": 0.0, "_dodge_v": (0.0, 0.0), "slow_t": 0.0, "attack_anim": 0.0,
                   "open_chest": None, "open_campfire": None, "open_craft": False, "interact_held": False,
                   "build": None, "sitting": None, "warm": False, "shelter": {"sheltered": False},
                   "_near_water": False, "running": False, "_run_req": False, "_slide": [0.0, 0.0], "ride": None,
                   "dead": False, "death_cause": "", "craft_queue": [], "messages": [], "sounds": [],
                   "_biome": getattr(self, "_biome", None), "_gas_t": 0.0, "_warned": set(), "spawn_bed": None,
                   "mount": None, "ui_request": None, "fishing": None, "last_attacker": None, "boat": None,
                   "pstatus": {}, "ammo_sel": {}, "mana": 60.0, "spells": {}, "quick": [None] * 4,
                   "spell_cd": {}, "ward": [0.0, 0.0], "spell_buffs": {}, "mana_cd": 0.0,
                   "spec_xp": {}, "_block_t0": -9.0, "_counter_t": 0.0, "bash_cd": 0.0, "power_cd": 0.0,
                   "lock_uid": None, "ds_free": 3, "ds_on": False, "ds_idle": 0.0,
                   "ghost_mode": None, "_spec_return": None, "_ghost_warn_t": -9.0,
                   "look": _default_look()})
        a.state = st
        # Health nesnesi oyuna bağlı (Game referansı); ortak oyun nesnesiyle oluşturulur
        st["health"] = Health(self)
        if saved:
            self._load_guest_state(a, saved)
        p.mitigate = lambda amount, cause, dtype=None, _a=a: self.run_as(_a, self.mitigate_damage, amount, cause, dtype)
        self.guests[name] = a
        return a

    # ------------------------------------------------------------ aktör değişimi
    def _swap(self, target):
        cur = self._cur_actor
        if cur is target:
            return
        store = {k: getattr(self, k) for k in PER_PLAYER if hasattr(self, k)}
        if cur is self.host_actor:
            self._host_store = store
        else:
            cur.state = store
        src = self._host_store if target is self.host_actor else target.state
        for k, v in src.items():
            setattr(self, k, v)
        self._cur_actor = target

    @contextmanager
    def acting(self, actor):
        prev = self._cur_actor
        if actor is prev:
            yield
            return
        self._swap(actor)
        try:
            yield
        finally:
            self._swap(prev)

    def run_as(self, actor, fn, *args):
        with self.acting(actor):
            return fn(*args)

    @property
    def is_guest_turn(self):
        return self._cur_actor is not self.host_actor

    def actor_state(self, actor, key):
        """Aktör içeri alınmadan bir alanını oku."""
        if actor is self._cur_actor:
            return getattr(self, key)
        if actor is self.host_actor:
            return self._host_store[key]
        return actor.state[key]

    def all_actors(self):
        return [self.host_actor] + [a for a in self.guests.values() if a.connected]

    def actor_player(self, actor):
        return self.actor_state(actor, "player")

    def nearest_actor(self, x, y):
        best, bd = self.host_actor, None
        for a in self.all_actors():
            if self.actor_state(a, "dead"):
                continue
            p = self.actor_player(a)
            d = (p.x - x) ** 2 + (p.y - y) ** 2
            if bd is None or d < bd:
                best, bd = a, d
        return best

    # ------------------------------------------------------------ misafir kaydı (Host dünyasında)
    def guest_dump(self, actor):
        with self.acting(actor):
            return {"name": actor.name, "token": actor.token, "player": self.player.to_dict(),
                    "inventory": self.inventory.to_list(), "hotbar_index": self.hotbar_index,
                    "combat": self.combat_dump(), "health": self.health.to_dict(), "craft_queue": self.craft_queue,
                    "stats": dict(getattr(actor, "stats", {})),          # v1.0.0 kişisel istatistikler
                    "deep_sleep": self.deep_sleep_dump(),                 # v1.1.0
                    "look": dict(self.look or {}),                       # v1.1.1 (acting içinde: misafirinki)
                    "ach": dict(getattr(actor, "achievements", {})),     # v1.1.1 kişisel başarımlar
                    "cosmetics": sorted(getattr(actor, "cosmetics", set()))}

    def _load_guest_state(self, a, d):
        st = a.state
        p = st["player"]
        for k, v in d.get("player", {}).items():
            if hasattr(p, k) and isinstance(v, (int, float, str)):
                setattr(p, k, v)
        st["inventory"].load_list(d.get("inventory", []))
        from .game_state import HOTBAR
        st["hotbar_index"] = int(d.get("hotbar_index", 0)) % HOTBAR
        cb = d.get("combat", {})
        from .items import ITEMS
        for s, v in cb.get("equipment", {}).items():
            if s in st["equipment"] and v and v[0] in ITEMS:
                st["equipment"][s] = list(v)
        st["buffs"] = {k: list(v) for k, v in cb.get("buffs", {}).items()}
        ext = cb.get("ext") or {}                                         # v1.1.0
        from .combat_ext import STATUS
        st["pstatus"] = {k: list(v) for k, v in (ext.get("pstatus") or {}).items() if k in STATUS}
        st["ammo_sel"] = dict(ext.get("ammo_sel") or {})
        mg = cb.get("magic") or {}
        from .magic import SPELLS
        st["mana"] = float(mg.get("mana", 60.0))
        st["spells"] = {k: dict(v) for k, v in (mg.get("spells") or {}).items() if k in SPELLS}
        st["quick"] = [q if q in st["spells"] else None for q in (mg.get("quick") or [None] * 4)][:4]
        st["quick"] += [None] * (4 - len(st["quick"]))
        st["spec_xp"] = {k: int(v) for k, v in ((cb.get("adv") or {}).get("spec_xp") or {}).items()}
        if isinstance(d.get("look"), dict):                               # v1.1.1 karakter görünümü
            st["look"].update({k: v for k, v in d["look"].items() if k in st["look"]})
        ds = d.get("deep_sleep") or {}                                    # v1.1.0 derin uyku hakları
        st["ds_free"] = int(ds.get("free", 3))
        st["ds_on"] = bool(ds.get("on", False))
        st["ds_idle"] = float(ds.get("idle", 0.0))
        st["craft_queue"] = [list(q) for q in d.get("craft_queue", [])]
        if d.get("health"):
            st["health"].load(d["health"])
        if isinstance(d.get("ach"), dict):                                # v1.1.1 kişisel başarımlar
            a.achievements = {k: v for k, v in d["ach"].items() if isinstance(k, str)}
        if isinstance(d.get("cosmetics"), list):
            a.cosmetics = {c for c in d["cosmetics"] if isinstance(c, str)}
        if isinstance(d.get("stats"), dict):
            a.stats = {k: float(v) for k, v in d["stats"].items() if isinstance(v, (int, float))}

    # ------------------------------------------------------------ misafir zaman adımı (Host)
    def update_guests(self, dt):
        for a in list(self.guests.values()):
            if a.connected:
                with self.acting(a):
                    self._guest_tick(a, dt)

    def _guest_tick(self, a, dt):
        p = self.player
        if self.dead:
            return
        p.action_cd = max(0.0, p.action_cd - dt)
        p.invuln = max(0.0, p.invuln - dt)
        p.hurt_flash = max(0.0, p.hurt_flash - dt)
        if self.interact_held and p.action_cd <= 0 and self.open_chest is None:
            self.interact()
        if self.ride:                                  # v1.1.1 misafirin maden arabası Host'ta işler
            self._update_ride(dt, *getattr(a, "ride_in", (0.0, 0.0)))
        self._update_survival(dt)
        self._process_damage()
        self.health.update(dt, p.moving, bool(self.sitting), self.shelter.get("sheltered", False), self.warm,
                           self._near_water)
        self.update_crafting(dt)
        self._pickup_drops(dt)
        a.status_t = getattr(a, "status_t", 0.0) - dt
        if a.status_t <= 0:
            a.status_t = 1.0
            self.update_status()
            self.guest_progress(a)                              # v1.1.1 kişisel başarımlar
        self._lava_check(dt)
        self._update_underground(dt)
        self.combat_player_tick(dt)
        if p.health <= 0:
            self._die()

    def guest_respawn(self, a):
        """Misafir yeniden doğar: Host'un yanına (yoksa başlangıç noktasına)."""
        with self.acting(a):
            p = self.player
            hp = self.actor_player(self.host_actor)
            x, y = hp.x + 40, hp.y
            if self.world.collides(x, y, p.radius):
                x, y = hp.x, hp.y
            p.x, p.y = x, y
            p.health = 70.0
            p.hunger = max(p.hunger, 60.0)
            p.thirst = max(p.thirst, 60.0)
            p.invuln = 5.0
            p.last_damage = ""
            self.health.conditions.clear()
            self.health.body_temp = 37.0
            self.health.stamina = 100.0
            self.dead = False
            self.msg("Arkadaşının yanında yeniden doğdun.", 4)
