"""Çok oyunculu (Beta) altyapısı: oyuncuya özgü durumun değiştirilebilir 'aktör' olarak tutulması.

Game sınıfı tek oyunculu tasarlandı (self.player, self.inventory, self.health ...). Host, ikinci oyuncunun
işlemlerini aynı oyun kurallarıyla doğrulamak için o oyuncunun durumunu geçici olarak 'içeri alır'
(acting), kuralı çalıştırır ve geri koyar. Böylece toplama, üretim, savaş, inşa gibi bütün sistemler
ikinci oyuncu için de aynı kodla ve Host yetkisiyle çalışır; kurallar iki kez yazılmaz."""

from contextlib import contextmanager

from .entities import Player, AnimalManager
from .health import Health
from .inventory import Inventory
from .equipment import EQUIP_SLOTS
from .layer_runtime import LayerRuntime, LayerRuntimeRegistry
from . import config as C

# Oyuncuya özgü alanlar (dünya, zaman, hayvanlar, bosslar ortaktır)
PER_PLAYER = ("player", "inventory", "health", "hotbar_index", "equipment", "buffs", "potion_cd", "blocking",
              "dodge_t", "dodge_cd", "_dodge_v", "slow_t", "attack_anim", "open_chest", "open_campfire",
              "open_craft", "interact_held", "build", "sitting", "warm", "shelter", "_near_water", "running",
              "_run_req", "_slide", "ride", "dead", "death_cause", "craft_queue", "messages", "sounds",
              "_biome", "_warned", "spawn_bed", "mount", "ui_request", "fishing", "last_attacker", "boat")


class Actor:
    """Bir oyuncunun ayrı durumu. Host oyuncusu için state None'dur (alanlar Game üzerinde yaşar)."""

    def __init__(self, name, token=None):
        self.name = name
        self.token = token
        self.state = None
        self.connected = True
        self.layer_runtime = None

    @property
    def p(self):
        return self.state["player"] if self.state else None


class ActorMixin:
    def _init_actors(self):
        self.host_actor = Actor("Host")
        self._cur_actor = self.host_actor
        self.guests = {}               # ad -> Actor (1.0.0.4: en fazla 5 misafir)
        self.remote_players = {}       # çizim için: ad -> uzak oyuncu (öteki oyuncuların hepsi)

    def _same_layer(self, a, b=None):
        """a, b ile (verilmezse o anki oyuncuyla) aynı katmanda mı?"""
        reg = getattr(self, "layer_runtimes", None)
        return reg is None or reg.for_actor(a) is reg.for_actor(b or self._cur_actor)


    def _init_layer_runtimes(self):
        """Create one shared simulation runtime per world layer after all managers exist."""
        depth = int(self.depth)
        current = LayerRuntime(depth, self.world)
        current.capture_from(self)
        self.layer_runtimes = LayerRuntimeRegistry(self.surface, self._create_layer_runtime)
        self.layer_runtimes._runtimes[depth] = current
        self.host_actor.layer_runtime = current
        if depth != 0:
            self.layer_runtimes._runtimes[0] = self._create_layer_runtime(0)

    def _create_layer_runtime(self, depth):
        """Build an isolated layer simulation without disturbing the currently active one."""
        depth = int(depth)
        runtime = LayerRuntime(depth, self.surface if depth == 0 else self.get_layer(depth))
        names = ("world", "depth", "animals", "bosses", "projectiles", "active_npcs",
                 "_wall_hp", "_collapse", "_flood", "_gas_t", "_drip_t", "_chunk_t", "_mech_t", "_portal_t", "_regrow_t")
        previous = {name: getattr(self, name, None) for name in names}
        try:
            self.world = runtime.world
            self.depth = depth
            self.animals = AnimalManager(self)
            self.animals.populate()
            self.bosses = []
            self.projectiles = []
            self.active_npcs = []
            self._wall_hp = {}
            self._collapse = {}
            self._flood = {}
            self._gas_t = 0.0
            self._drip_t = 6.0
            self._chunk_t = 0.0
            self._mech_t = 0.0
            self._portal_t = -99.0
            self._regrow_t = 0.0
            runtime.capture_from(self)
        finally:
            for name, value in previous.items():
                setattr(self, name, value)
        return runtime

    def new_guest(self, name, token, x=None, y=None, saved=None):
        """Misafir oyuncu için temiz bir durum (ya da kayıttan geri yüklenen durum) oluşturur."""
        a = Actor(name, token)
        a.look = self.__dict__.pop("_new_look40", None)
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
                   "_biome": getattr(self, "_biome", None), "_warned": set(), "spawn_bed": None,
                   "mount": None, "ui_request": None, "fishing": None, "last_attacker": None, "boat": None})
        a.state = st
        registry = getattr(self, "layer_runtimes", None)
        if registry is not None:
            saved_depth = int((saved or {}).get("depth", self.depth))
            a.layer_runtime = registry.bind(a, saved_depth)
        # Health nesnesi oyuna bağlı (Game referansı); ortak oyun nesnesiyle oluşturulur
        st["health"] = Health(self)
        if saved:
            self._load_guest_state(a, saved)
        if hasattr(self, "_v110_new_guest"):
            self._v110_new_guest(a, saved)              # v1.1.0 savaş/büyü durumu (kayıttan ya da temiz)
        p.mitigate = lambda amount, cause, _a=a: self.run_as(_a, self.mitigate_damage, amount, cause)
        self.guests[name] = a
        return a

    # ------------------------------------------------------------ aktör değişimi
    def _swap(self, target):
        cur = self._cur_actor
        if cur is target:
            return
        registry = getattr(self, "layer_runtimes", None)
        if registry is not None:
            registry.for_actor(cur).capture_from(self)
        store = {k: getattr(self, k) for k in PER_PLAYER if hasattr(self, k)}
        if cur is self.host_actor:
            self._host_store = store
        else:
            cur.state = store
        if registry is not None:
            registry.for_actor(target).bind_to(self)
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

    def actors_here(self):
        """O an işlenen katmandaki oyuncular (başka katmandaki oyuncuya vurulmaz, kovalanmaz)."""
        reg = getattr(self, "layer_runtimes", None)
        if reg is None or len(reg._runtimes) == 1:
            return self.all_actors()
        here = reg.for_actor(self._cur_actor)
        return [a for a in self.all_actors() if reg.for_actor(a) is here]

    def actor_player(self, actor):
        return self.actor_state(actor, "player")

    def nearest_actor(self, x, y):
        best, bd = None, None
        registry = getattr(self, "layer_runtimes", None)
        active_runtime = registry.for_actor(self._cur_actor) if registry is not None else None
        for a in self.all_actors():
            if active_runtime is not None and registry.for_actor(a) is not active_runtime:
                continue
            if self.actor_state(a, "dead"):
                continue
            p = self.actor_player(a)
            d = (p.x - x) ** 2 + (p.y - y) ** 2
            if bd is None or d < bd:
                best, bd = a, d
        return best or self.host_actor

    # ------------------------------------------------------------ misafir kaydı (Host dünyasında)
    def guest_dump(self, actor):
        with self.acting(actor):
            return {"name": actor.name, "token": actor.token, "player": self.player.to_dict(),
                    "inventory": self.inventory.to_list(), "hotbar_index": self.hotbar_index,
                    "combat": self.combat_dump(), "health": self.health.to_dict(), "craft_queue": self.craft_queue,
                    "depth": self.depth, "stats": dict(getattr(actor, "stats", {}))}          # v1.0.0 kişisel istatistikler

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
        st["craft_queue"] = [list(q) for q in d.get("craft_queue", [])]
        if d.get("health"):
            st["health"].load(d["health"])
        if isinstance(d.get("stats"), dict):
            a.stats = {k: float(v) for k, v in d["stats"].items() if isinstance(v, (int, float))}

    # ------------------------------------------------------------ misafir zaman adımı (Host)
    def update_guests(self, dt):
        reg = getattr(self, "layer_runtimes", None)
        done = {id(reg.for_actor(self.host_actor))} if reg is not None else set()
        for a in list(self.guests.values()):
            if a.connected:
                if reg is not None:            # Host'un olmadığı katmanı oradaki tek bir misafir işletir
                    rt = id(reg.for_actor(a))
                    a.drives_layer = rt not in done
                    done.add(rt)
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
        if self.running and self.player.moving and self.mount is None and getattr(self, "veh", None) is None \
                and self.rules.get("needs", True) and not self.ride:
            self.health.spend_run(C.RUN_COST * dt) if self.boat is None else self.health.spend(3.0 * dt)      # 1.0.0.4.3: misafirin koşusunu Host sayar
        self._update_survival(dt)
        self._process_damage()
        self.health.update(dt, p.moving, bool(self.sitting), self.shelter.get("sheltered", False), self.warm,
                           self._near_water)
        self.update_crafting(dt)
        isolated_layer = getattr(a, "drives_layer", True) and not self._same_layer(a, self.host_actor)
        if isolated_layer:
            self.animals.update(dt)
            self.world.update_campfires(dt)
            self.world.update_drops(dt)
            self._regrow_t = getattr(self, "_regrow_t", 0.0) - dt
            if self._regrow_t <= 0:
                self._regrow_t = 1.0
                self.world.update_regrowth(self.play_time, self._tile_occupied)
            self._chunk_t = float(getattr(self, "_chunk_t", 0.0) or 0.0) - dt
            if self._chunk_t <= 0:
                self._chunk_t = 0.1
                self.world.ensure_chunks(p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=1)
        self._pickup_drops(dt)
        a.status_t = getattr(a, "status_t", 0.0) - dt
        if a.status_t <= 0:
            a.status_t = 1.0
            self.update_status()
        self._lava_check(dt)
        self._update_underground(dt)
        self.combat_player_tick(dt)
        if isolated_layer:
            self.combat_world_tick(dt)
            self.update_bosses(dt)
            self._update_mechanics(dt)
        if p.health <= 0:
            self._die()

    def guest_respawn(self, a):
        """Misafir aynı katmandaki Host'un yanına; ayrı katmandaysa kendi katmanında doğar."""
        with self.acting(a):
            p = self.player
            registry = getattr(self, "layer_runtimes", None)
            same_layer = (registry is None or
                          registry.for_actor(a) is registry.for_actor(self.host_actor))
            if same_layer:
                hp = self.actor_player(self.host_actor)
                x, y = hp.x + 40, hp.y
                if self.world.collides(x, y, p.radius):
                    x, y = hp.x, hp.y
            else:
                tx, ty = int(p.x // C.TILE), int(p.y // C.TILE)
                x, y = self._free_spot(self.world, tx, ty)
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
