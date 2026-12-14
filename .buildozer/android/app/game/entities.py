"""Oyuncu ve canlılar (tavşan, geyik, tilki, kurt) + basit yapay zekâ."""

import math
import random

from .config import (PLAYER_RADIUS, TILE, SIM_RADIUS, POPULATION,
                     NIGHT_EXTRA_WOLVES, DESPAWN_DIST)
from .world import GRASS, FOREST, ROCKY


class Player:
    def __init__(self, x, y):
        self.x = x
        self.y = y
        self.radius = PLAYER_RADIUS
        self.dir = "down"
        self.facing = (0.0, -1.0)
        self.moving = False
        self.anim = 0.0
        self.max_health = 100.0
        self.health = 100.0
        self.hunger = 100.0
        self.thirst = 100.0
        self.action_cd = 0.0
        self.invuln = 0.0
        self.hurt_flash = 0.0
        self.last_damage = ""
        self.damage_log = []      # (miktar, sebep) — oyun döngüsünde işlenir

    def damage(self, amount, cause):
        if self.invuln > 0 or self.health <= 0:
            return False
        self.health = max(0.0, self.health - amount)
        self.hurt_flash = 0.3
        self.last_damage = cause
        self.damage_log.append((amount, cause))
        return True

    def to_dict(self):
        return {"x": self.x, "y": self.y, "dir": self.dir, "health": self.health,
                "hunger": self.hunger, "thirst": self.thirst}

    def load(self, d):
        self.x = float(d["x"])
        self.y = float(d["y"])
        self.dir = d.get("dir", "down")
        self.facing = {"up": (0, 1), "down": (0, -1), "left": (-1, 0), "right": (1, 0)}.get(self.dir, (0, -1))
        self.health = float(d.get("health", 100))
        self.hunger = float(d.get("hunger", 100))
        self.thirst = float(d.get("thirst", 100))


SPECS = {
    "rabbit": {"name": "Tavşan", "hp": 4, "speed": 60, "run": 170, "radius": 7,
               "flee_r": 115, "drops": {"raw_meat": 1}},
    "deer":   {"name": "Geyik", "hp": 12, "speed": 50, "run": 155, "radius": 12,
               "flee_r": 175, "drops": {"raw_meat": 3}},
    "fox":    {"name": "Tilki", "hp": 8, "speed": 70, "run": 150, "radius": 9,
               "flee_r": 75, "hunt_r": 190, "drops": {"raw_meat": 1}},
    "wolf":   {"name": "Kurt", "hp": 22, "speed": 65, "run": 138, "radius": 11,
               "aggro_r": 165, "night_aggro_r": 290, "damage": 9, "drops": {"raw_meat": 2}},
}


class Animal:
    def __init__(self, kind, x, y, rng):
        self.kind = kind
        self.spec = SPECS[kind]
        self.x = x
        self.y = y
        self.hp = float(self.spec["hp"])
        self.radius = self.spec["radius"]
        self.vx = 0.0
        self.vy = 0.0
        self.state = "idle"
        self.timer = rng.uniform(0.5, 3.0)
        self.attack_cd = 0.0
        self.hurt = 0.0
        self.angry = 0.0       # oyuncu saldırdığında artar
        self.flee_timer = 0.0
        self.anim = rng.random()
        self.face_left = False
        self.alive = True

    def to_dict(self):
        return {"kind": self.kind, "x": round(self.x, 1), "y": round(self.y, 1), "hp": self.hp}


def _dist2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2


class AnimalManager:
    def __init__(self, game):
        self.game = game
        self.animals = []
        self.respawn_timer = 10.0

    # ----------------------------------------------------------- doğurma
    def populate(self):
        for kind, n in POPULATION.items():
            if kind == "wolf" and not self.game.rules["hostile"]:
                continue
            n += self.game.rules["extra_wolves"] if kind == "wolf" else 0
            for _ in range(n):
                self.spawn(kind, min_dist=380 if kind != "wolf" else 750)

    def spawn(self, kind, min_dist=500):
        g = self.game
        w = g.world
        rng = g.rng
        px, py = g.player.x, g.player.y
        sx, sy = w.spawn_px
        ptx, pty = int(px // TILE), int(py // TILE)
        for _ in range(60):
            ang = rng.uniform(0, 6.2832)
            dist = rng.uniform(max(min_dist / TILE, 12), 32)
            tx = ptx + int(math.cos(ang) * dist)
            ty = pty + int(math.sin(ang) * dist)
            if not w.in_bounds(tx, ty) or (tx >> 4, ty >> 4) not in w.chunks:
                continue
            if w.tile_at(tx, ty) not in (GRASS, FOREST, ROCKY) or w.tile_blocked(tx, ty):
                continue
            x, y = (tx + 0.5) * TILE, (ty + 0.5) * TILE
            if _dist2(x, y, px, py) < min_dist ** 2:
                continue
            if kind == "wolf" and _dist2(x, y, sx, sy) < 650 ** 2:
                continue  # güvenli başlangıç alanı
            a = Animal(kind, x, y, rng)
            if kind == "wolf":
                a.hp *= self.game.rules["enemy_hp"] * self.power()
            self.animals.append(a)
            return a
        return None

    def power(self):
        """Kıyamet: düşmanlar her gün biraz güçlenir (en fazla 2 kat)."""
        g = self.game
        return min(2.0, 1.0 + g.rules["escalation"] * max(0, g.day - 1))

    def count(self, kind):
        return sum(1 for a in self.animals if a.kind == kind and a.alive)

    # ----------------------------------------------------------- güncelleme
    def update(self, dt):
        g = self.game
        p = g.player
        sim2 = SIM_RADIUS ** 2
        for a in self.animals:
            if not a.alive:
                continue
            if _dist2(a.x, a.y, p.x, p.y) > sim2:
                continue
            a.attack_cd = max(0.0, a.attack_cd - dt)
            a.hurt = max(0.0, a.hurt - dt)
            a.angry = max(0.0, a.angry - dt)
            a.flee_timer = max(0.0, a.flee_timer - dt)
            getattr(self, "_ai_" + a.kind)(a, dt)
            self._move(a, dt)
        far2 = DESPAWN_DIST ** 2
        self.animals = [a for a in self.animals if a.alive and _dist2(a.x, a.y, p.x, p.y) < far2]
        self.respawn_timer -= dt
        if self.respawn_timer <= 0:
            self.respawn_timer = 12.0
            for kind, n in POPULATION.items():
                if kind == "wolf" and not g.rules["hostile"]:
                    continue
                target = n + (NIGHT_EXTRA_WOLVES + g.rules["extra_wolves"] if kind == "wolf" and g.is_night() else 0)
                if self.count(kind) < target:
                    self.spawn(kind)

    def _move(self, a, dt):
        w = self.game.world
        nx = a.x + a.vx * dt
        if not w.collides(nx, a.y, a.radius):
            a.x = nx
        else:
            a.vx = -a.vx
            a.timer = min(a.timer, 0.3)
        ny = a.y + a.vy * dt
        if not w.collides(a.x, ny, a.radius):
            a.y = ny
        else:
            a.vy = -a.vy
            a.timer = min(a.timer, 0.3)
        if abs(a.vx) > 1:
            a.face_left = a.vx < 0
        if abs(a.vx) + abs(a.vy) > 1:
            a.anim += dt * (4 + math.hypot(a.vx, a.vy) / 30)

    def _set_vel(self, a, dx, dy, speed):
        d = math.hypot(dx, dy)
        if d < 0.001:
            a.vx = a.vy = 0.0
        else:
            a.vx = dx / d * speed
            a.vy = dy / d * speed

    def _wander(self, a, dt):
        a.timer -= dt
        if a.timer <= 0:
            rng = self.game.rng
            if a.state == "walk" or rng.random() < 0.4:
                a.state = "idle"
                a.vx = a.vy = 0.0
                a.timer = rng.uniform(1.0, 3.5)
            else:
                a.state = "walk"
                ang = rng.uniform(0, math.tau)
                a.vx = math.cos(ang) * a.spec["speed"]
                a.vy = math.sin(ang) * a.spec["speed"]
                a.timer = rng.uniform(1.5, 4.0)

    def _flee_from(self, a, x, y):
        a.state = "flee"
        self._set_vel(a, a.x - x, a.y - y, a.spec["run"])
        a.timer = 0.6

    def _nearest(self, a, kind, r):
        best, bd = None, r * r
        for o in self.animals:
            if o is a or o.kind != kind or not o.alive:
                continue
            d = _dist2(a.x, a.y, o.x, o.y)
            if d < bd:
                best, bd = o, d
        return best

    def _player_threat(self, a, r):
        p = self.game.player
        return p.health > 0 and _dist2(a.x, a.y, p.x, p.y) < r * r

    # --- türlere özel davranışlar
    def _ai_rabbit(self, a, dt):
        p = self.game.player
        if self._player_threat(a, a.spec["flee_r"]) or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        fox = self._nearest(a, "fox", 100)
        if fox:
            self._flee_from(a, fox.x, fox.y)
            return
        self._wander(a, dt)

    def _ai_deer(self, a, dt):
        p = self.game.player
        if self._player_threat(a, a.spec["flee_r"]) or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        wolf = self._nearest(a, "wolf", 200)
        if wolf:
            self._flee_from(a, wolf.x, wolf.y)
            return
        self._wander(a, dt)

    def _ai_fox(self, a, dt):
        p = self.game.player
        if self._player_threat(a, a.spec["flee_r"]) or a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        prey = self._nearest(a, "rabbit", a.spec["hunt_r"])
        if prey:
            a.state = "hunt"
            self._set_vel(a, prey.x - a.x, prey.y - a.y, a.spec["run"])
            if _dist2(a.x, a.y, prey.x, prey.y) < (a.radius + prey.radius + 3) ** 2:
                prey.alive = False  # tilki tavşanı avladı
                a.state = "idle"
                a.vx = a.vy = 0
                a.timer = 4.0
            return
        self._wander(a, dt)

    def _ai_wolf(self, a, dt):
        g = self.game
        p = g.player
        if a.flee_timer > 0:
            self._flee_from(a, p.x, p.y)
            return
        r = (a.spec["night_aggro_r"] if g.is_night() else a.spec["aggro_r"]) * g.rules["detect"]
        if a.angry > 0:
            r = max(r, 420)
        if not g.rules["hostile"]:
            r = 0                         # Barışçıl / Yaratıcı: oyuncuya saldırmaz
        if p.health > 0 and p.invuln <= 0 and _dist2(a.x, a.y, p.x, p.y) < r * r:
            a.state = "chase"
            self._set_vel(a, p.x - a.x, p.y - a.y, a.spec["run"])
            reach = a.radius + p.radius + 6
            if _dist2(a.x, a.y, p.x, p.y) < reach * reach:
                a.vx *= 0.2
                a.vy *= 0.2
                if a.attack_cd <= 0:
                    p.damage(a.spec["damage"] * g.rules["enemy_dmg"] * self.power(), "Kurt saldırısı")
                    a.attack_cd = 1.3
            return
        prey = self._nearest(a, "deer", 160) or self._nearest(a, "rabbit", 120)
        if prey:
            a.state = "hunt"
            self._set_vel(a, prey.x - a.x, prey.y - a.y, a.spec["run"] * 0.9)
            if _dist2(a.x, a.y, prey.x, prey.y) < (a.radius + prey.radius + 4) ** 2 and a.attack_cd <= 0:
                prey.hp -= 6
                prey.flee_timer = 2.0
                a.attack_cd = 1.2
                if prey.hp <= 0:
                    prey.alive = False
            return
        self._wander(a, dt)

    # ----------------------------------------------------------- oyuncu etkileşimi
    def nearest_to_point(self, x, y, r):
        best, bd = None, r * r
        for a in self.animals:
            if not a.alive:
                continue
            d = _dist2(a.x, a.y, x, y) - a.radius * a.radius
            if d < bd:
                best, bd = a, d
        return best

    def hit(self, a, dmg):
        a.hp -= dmg
        a.hurt = 0.25
        p = self.game.player
        if a.kind == "wolf":
            a.angry = 15.0
            if a.hp < a.spec["hp"] * 0.3:
                a.flee_timer = 4.0
        else:
            a.flee_timer = 3.0
            self._flee_from(a, p.x, p.y)
        if a.hp <= 0:
            a.alive = False
            return True
        return False

    def to_list(self):
        return [a.to_dict() for a in self.animals if a.alive]

    def load_list(self, data):
        self.animals = []
        for d in data:
            if d.get("kind") in SPECS:
                a = Animal(d["kind"], float(d["x"]), float(d["y"]), self.game.rng)
                a.hp = float(d.get("hp", a.hp))
                self.animals.append(a)
