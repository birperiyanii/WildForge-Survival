"""1.0.0.4.4 Acımasız modda hayalet (kullanıcı 31 Aralık 2026: "hayalet olunca her şeyin içinden geçebilmeliyiz ve
madenlere girebilmeliyiz ama sadece seyirci olarak ama dünya silinmez hep olduğu gibi kalır").

Ölüm anında dünya bir kez hayalet damgasıyla kaydedilir ve bir daha yazılmaz: her girişte oyuncu yine hayalettir. Hayalet
ağaç, duvar, dağ, su ve kayanın içinden geçer, mağara ve maden girişlerinden bütün katmanlara iner. Canlılar ve gece
gündüz görüntü olarak sürer; hiçbir şey toplanmaz, kırılmaz, açılmaz, kazanılmaz."""

import math

from ..config import TILE
from .. import config as C
from ..guard import safe

PORTALS = ("cave_entrance", "mine_entrance", "cave_hole", "cave_up")
LIGHT = 176.0                      # kendi soluk ışığı: 5,5 kare
SPEED, RUN = 1.35, 1.9             # yürüme hızının katı
REACH = 1.7 * TILE
KEY = "ghost44"


def is_ghost(g):
    return bool(getattr(g, "ghost", False))


def sealed(data):
    """Kayıt bir hayalet dünyası mı."""
    return bool(isinstance(data, dict) and data.get(KEY))


def portal(g):
    """Hayaletin altındaki ya da yanındaki en yakın geçit."""
    p, best, bd = g.player, None, REACH * REACH
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for dy in range(-2, 3):
        for dx in range(-2, 3):
            o = g.world.obj_at(tx + dx, ty + dy)
            if o and o["kind"] in PORTALS:
                d = ((o["tx"] + .5) * TILE - p.x) ** 2 + ((o["ty"] + .5) * TILE - p.y) ** 2
                if d < bd:
                    best, bd = o, d
    return best


def label(g):
    """Eylem düğmesinin yazısı ve simgesi; geçit yoksa None."""
    o = portal(g)
    if o is None:
        return None
    return ("Yukarı Çık" if o["kind"] == "cave_up" else "Aşağı İn", "hand")


def move(g, dt, mx, my, run):
    from ..game_state import DIRS
    p, mag = g.player, math.hypot(mx, my)
    g.running = False
    if mag < 0.12:
        p.moving = False
        return
    if mag > 1.0:
        mx, my = mx / mag, my / mag
    v = C.PLAYER_SPEED * (RUN if run else SPEED) * dt
    p.x += mx * v
    p.y += my * v
    p.dir = ("right" if mx > 0 else "left") if abs(mx) > abs(my) else ("up" if my > 0 else "down")
    p.facing = DIRS[p.dir]
    p.moving = True
    p.anim += dt * 6 * min(1.0, mag)


def tick(g, dt, mx, my, run):
    """Hayaletin karesi: dünya yalnız izlenir."""
    p = g.player
    g.play_time += dt
    g.time = (g.time + dt / C.DAY_LENGTH * g.rules.get("time_speed", 1.0)) % 1.0       # gün sayısı ölüm gününde kalır
    p.action_cd = max(0.0, p.action_cd - dt)
    p.hurt_flash, p.invuln = 0.0, 1e9
    move(g, dt, mx, my, run)
    g._chunk_t = float(getattr(g, "_chunk_t", 0.0) or 0.0) - dt
    budget = 0
    if g._chunk_t <= 0:
        g._chunk_t, budget = 0.1, 1
    safe("harita", g.world.ensure_chunks, p.x, p.y, C.CHUNK_LOAD_R, C.CHUNK_KEEP_R, budget=budget)
    if g.interact_held:
        g.interact()
    hp, p.health = p.health, 0.0                    # canlılar yaşamayan oyuncuyu görmez, kovalamaz, ondan kaçmaz
    try:
        safe("animals.update", g.animals.update, dt)
        safe("update_villages", g.update_villages, dt)
    finally:
        p.health = hp
    safe("_update_fx", g._update_fx, dt)
    g._regrow_t -= dt
    if g._regrow_t <= 0:
        g._regrow_t = 1.0
        g._biome = g.world.biome_at(int(p.x // TILE), int(p.y // TILE))
        g.shelter = {"enclosed": False, "roof": 0.0, "sheltered": False}


def install(Game):
    from ..entities import AnimalManager as AM

    _up = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        if is_ghost(self):
            return tick(self, min(dt, 0.1), mx, my, run)
        return _up(self, dt, mx, my, run)
    Game.update = update

    # ---------------------------------------------------------------- yalnız seyirci
    def quiet(name, value=None):
        old = getattr(Game, name)

        def f(self, *a, **kw):
            if is_ghost(self):
                return value() if callable(value) else value
            return old(self, *a, **kw)
        f.__name__ = name
        setattr(Game, name, f)
    for n in ("use_selected", "update_crafting", "quest_event", "journal_event", "_journal_mark", "_die",
              "_drop_on_death", "add_marker"):
        quiet(n)
    for n in ("reality_allowed", "place_from_hand", "toggle_fly"):
        if hasattr(Game, n):
            quiet(n, False)
    quiet("find_target_object")
    quiet("npc_in_front")
    quiet("context_action", "attack")

    def interact(self, *a, **kw):
        if not is_ghost(self):
            return _in(self, *a, **kw)
        o = portal(self)
        if o is not None and self.player.action_cd <= 0:
            self._interact_portal(o)
            self.player.action_cd = max(self.player.action_cd, 0.5)
    _in, Game.interact = Game.interact, interact

    _pl = Game.player_light

    def player_light(self):
        return LIGHT if is_ghost(self) else _pl(self)
    Game.player_light = player_light

    _fc = Game._fog_cleared

    def _fog_cleared(self):
        return is_ghost(self) or _fc(self)
    Game._fog_cleared = _fog_cleared

    def become_ghost(self, greet=True):
        self.ghost, self.dead, self.game_over = True, False, False
        p = self.player
        p.health, p.invuln = p.max_health, 1e9
        self.build = self.ride = self.boat = self.mount = self.fishing = self.sitting = None
        self.open_chest = self.open_campfire = self.ui_request = None
        self.interact_held = False
        if greet:
            self.msg("Hayaletsin: her şeyin içinden geçer, madenlere iner, yalnız izlersin.", 6)
    Game.become_ghost = become_ghost

    # ---------------------------------------------------------------- canlılar
    _pt, _lr = AM._player_threat, AM._light_react

    def _player_threat(self, a, r):
        return False if is_ghost(self.game) else _pt(self, a, r)

    def _light_react(self, a, dt):
        return None if is_ghost(self.game) else _lr(self, a, dt)
    AM._player_threat, AM._light_react = _player_threat, _light_react

    # ---------------------------------------------------------------- kayıt
    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        if is_ghost(self) or (self.dead and self.game_over):
            d[KEY] = {"day": int(self.day), "cause": self.death_cause or "Bilinmeyen"}
        return d
    Game._to_save = _to_save

    def from_save(cls, data, *a, **kw):
        g = _fs(cls, data, *a, **kw)
        if sealed(data):
            g.death_cause = data[KEY].get("cause", "Bilinmeyen")
            g.become_ghost()
        return g
    Game.from_save = classmethod(from_save)
