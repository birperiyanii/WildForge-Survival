"""1.0.0.4 cihaz notları (kullanıcı 2026-12-24 22:47, 1.0.0.3.9 denemesi):

1. "Kürekle kazı yapacağımız yer anlaşılmıyor": elde kürek (ya da çukurda kazma, ya da toprak/kum/kil/çakıl/taş)
   varken kazılacak karo yerde köşe işaretiyle görünür; olmuyorsa nedeni renginden anlaşılır (dig_target).
2. "1 karo derinlikten çıkarken veya inerken ... tökezlemeli": 1 seviye inince karakter basamaktan iner gibi alçalıp
   tökezler, çıkarken tırmanır gibi yükselir ve kısa süre yavaşlar (step40; çizim ui/v1040_feel.py).
3. "Yer yüzünden kazıp madene düşünce geri çıkamıyoruz": inilen yerdeki ip ışık verir, üstünde ok durur; düğme
   "Yukarı Çık" / "Aşağı İn" yazar; elde merdiven, kiriş, meşale, yiyecek varken de düğme önce ipi kullanır
   (eskiden "Kullan"a kilitleniyor, eşyayı yere koymaya çalışıyordu). İnince ne yapılacağı yazılır.
5. "Yararıcı modda ... yüzeyler arası ışınlanmıyor": Yaratıcı haritasında seçilen katman hangisiyse oraya ışınlanılır.
Saf Python."""

import math

from ..config import TILE

PORTAL_LABEL = {"cave_up": "Yukarı Çık", "cave_hole": "Aşağı İn", "cave_entrance": "İçeri Gir",
                "mine_entrance": "İçeri Gir"}
STEP_T = 0.30                 # basamak hareketinin süresi (sn)
STEP_UP, STEP_DOWN = 0.5, 0.72        # bu sürede hız çarpanı


def dig_target(g):
    """(tx, ty, tür, seviye) ya da None. tür: 'dig' kazılır, 'raise' yükseltilir, 'no' burada olmaz."""
    from ..v1039.ground import DIG_TOOLS_SHOVEL, RAISE_ITEMS
    from ..v1039.terrain import HMAX, HMIN
    from ..items import ITEMS, tool_base
    if g.dead or g.build is not None or getattr(g, "ghost", False):
        return None
    it = g.selected_item()
    if (not it or ITEMS.get(it, {}).get("tool") != "pickaxe") and hasattr(g, "kit_tile_need") and \
            g.find_target_object() is None and not (it in RAISE_ITEMS):
        t_ = g.terrain()
        q = g.front_tile()
        if t_ is not None and not t_.disabled and t_.h(*q) <= -2 and g.kit_tile_need() == "pickaxe" and \
                g._kit_pick("pickaxe") is not None:           # ekipmandaki kazma taş katmanı kazar
            return q[0], q[1], "dig", t_.h(*q)
    if not it:
        return None
    shovel = tool_base(it) in DIG_TOOLS_SHOVEL
    pick = ITEMS.get(it, {}).get("tool") == "pickaxe"
    if not (shovel or pick or it in RAISE_ITEMS) or g.busy39():
        return None
    t = g.terrain()
    if t is None or t.disabled or g.find_target_object() is not None:
        return None
    tx, ty = g.front_tile()
    lvl = t.h(tx, ty)
    if pick:
        return (tx, ty, "dig", lvl) if lvl <= -2 and g._front_free(tx, ty) else None
    if not g._front_free(tx, ty):
        return tx, ty, "no", lvl
    if shovel:
        if lvl <= -2 or (lvl >= 0 and "%d,%d" % (tx, ty) not in g._g39()["roots"] and
                         g._tree_near(tx, ty) is not None):
            return tx, ty, "no", lvl                     # taş katman (kazma ister) ya da ağaç kökü
        return tx, ty, "dig", lvl
    return tx, ty, ("raise" if lvl < HMAX else "no"), lvl


def step_start(p, d):
    """d: +1 bir seviye çıktı, -1 bir seviye indi."""
    p.step40 = [1 if d > 0 else -1, STEP_T]


def portal_in_front(g):
    from ..underground_play import PORTALS
    if g.dead or getattr(g, "boat", None) is not None or getattr(g, "ride", None) or g.build is not None:
        return None
    o = g.find_target_object()
    return o if o is not None and o["kind"] in PORTALS else None


def install(Game):
    from ..nature import NATURE
    from .. import world as W
    for k, r in (("cave_up", 62.0), ("cave_hole", 46.0)):
        NATURE[k]["light"] = r                              # ip ve çukur karanlıkta belli olsun
        W.GLOW_KINDS.add(k)
    NATURE["cave_up"]["info"] = "Yukarı çıkan ip."
    World = W.World
    _place = World.place

    def place(self, kind, *a, **kw):
        o = _place(self, kind, *a, **kw)
        if o is not None and kind in W.GLOW_KINDS:
            self.glows.add(o["id"])
        return o
    World.place = place
    _apply = World.apply_save

    def apply_save(self, *a, **kw):
        r = _apply(self, *a, **kw)
        for oid, o in self.objects.items():
            if o["kind"] in W.GLOW_KINDS:
                self.glows.add(oid)
        return r
    World.apply_save = apply_save

    # ---- düğme: önündeki ip / çukur / giriş eldeki eşyadan önce gelir
    _ctx = Game.context_action

    def context_action(self):
        if self.player is not None and portal_in_front(self) is not None and self.npc_in_front() is None:
            return "interact"
        return _ctx(self)
    Game.context_action = context_action
    _use = Game.use_selected

    def use_selected(self):
        o = portal_in_front(self) if not self.dead and self.player.action_cd <= 0 else None
        if o is not None:
            self.player.action_cd = 0.3
            self._interact_portal(o)
            return True
        return _use(self)
    Game.use_selected = use_selected

    _cd = Game.change_depth

    def change_depth(self, new_d, tx, ty, portal=None):
        old = self.depth
        r = _cd(self, new_d, tx, ty, portal)
        if r and portal is None and self.depth > old:
            p = self.player                                 # inince ipe dönük dur, ne yapılacağını yaz
            dx, dy = (tx + 0.5) * TILE - p.x, (ty + 0.5) * TILE - p.y
            if abs(dx) > abs(dy):
                p.dir, p.facing = ("right", (1, 0)) if dx > 0 else ("left", (-1, 0))
            else:
                p.dir, p.facing = ("up", (0, 1)) if dy > 0 else ("down", (0, -1))
            self.msg("Geri çıkmak için önündeki ipte Yukarı Çık düğmesine bas.", 5.0)
        return r
    Game.change_depth = change_depth

    # ---- 1 seviyelik basamak
    _mv = Game._move_player

    def _move_player(self, dt, mx, my):
        p = self.player
        st = p.__dict__.get("step40")
        if st:
            st[1] -= dt
            if st[1] <= 0:
                p.step40 = None
            else:
                k = STEP_UP if st[0] > 0 else STEP_DOWN
                mx, my = mx * k, my * k
        t = self.terrain()
        if t is None or t.disabled or not (mx or my) or getattr(self, "fly", False) or self.boat is not None or \
                self.ride or getattr(self, "veh", None) is not None or getattr(self, "mount", None) is not None:
            return _mv(self, dt, mx, my)
        a = (int(p.x // TILE), int(p.y // TILE))
        r = _mv(self, dt, mx, my)
        b = (int(p.x // TILE), int(p.y // TILE))
        if a != b:
            d = t.h(*b) - t.h(*a)
            if abs(d) == 1:
                step_start(p, d)
                if d < 0:
                    self.fx("dust", p.x, p.y - 4, 0.55)
                self.sound("step_up" if d > 0 else "step_down")
        return r
    Game._move_player = _move_player

    # ---- Yaratıcı: katmanlar arası ışınlanma
    _tp = Game.reality_teleport

    def reality_teleport(self, tx, ty, layer=None):
        if layer is None or int(layer) == self.depth:
            return _tp(self, tx, ty)
        if not (self.rules.get("creative") and hasattr(self, "layer_runtimes")):
            return False
        from ..underground import MAX_DEPTH, DEPTH_NAMES
        d = max(0, min(MAX_DEPTH, int(layer)))
        dst = self.get_layer(d) if d else self.surface
        dst.ensure_chunks((tx + 0.5) * TILE, (ty + 0.5) * TILE, 1, 3, budget=99)
        spot = None
        rad = self.player.radius
        for r in range(0, 14):
            ring = [(tx + i, ty + j) for i in range(-r, r + 1) for j in range(-r, r + 1) if max(abs(i), abs(j)) == r]
            ring.sort(key=lambda c: (c[0] - tx) ** 2 + (c[1] - ty) ** 2)
            spot = next((c for c in ring if not dst.collides((c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE, rad)), None)
            if spot:
                break
        if spot is None:                                    # her yer kaya: küçük bir oda açılır
            dst.carve_landing(tx, ty, 2)
            spot = (tx, ty)
        self._enter_layer(d, (spot[0] + 0.5) * TILE, (spot[1] + 0.5) * TILE)
        self.msg("Işınlandın: %s." % DEPTH_NAMES[d], 2.0)
        return True
    Game.reality_teleport = reality_teleport

    def _enter_layer(self, d, x, y):
        """Geçit kurmadan ve çevreyi açmadan katman değiştirir (haritadan ışınlanma, ışınlanma ağı)."""
        if self.ride:
            self.stop_ride()
        dst = self.get_layer(d) if d > 0 else self.surface
        dst.ensure_chunks(x, y, 2, 3, budget=99)
        p = self.player
        old = self.depth
        if d != old:
            actor = getattr(self, "_cur_actor", None)
            registry = getattr(self, "layer_runtimes", None)
            mgr = self.animals
            old_animals = list(mgr.animals)
            if registry is not None and actor is not None:
                mgr.animals = [a for a in old_animals if not a.pet]
                registry.get(old).capture_from(self)
                registry.bind(actor, d).bind_to(self)
            else:
                self.world, self.depth = dst, d
                self.animals.animals, self.animals.carcasses = [], []
                self.animals.populate()
                self.active_npcs = []
            p.x, p.y = x, y
            if registry is not None:
                self.animals.animals.extend(self.pets_on_layer_change(old_animals, d))
            self.layer_changed = True
            self.open_chest = None
            self.quest_event("depth", d)
            self.update_status()
        p.x, p.y = x, y
        self._slide = [0.0, 0.0]
        self._portal_t = self.play_time
        p.action_cd = 0.8
        p.step40 = None
        return True
    Game._enter_layer = _enter_layer
