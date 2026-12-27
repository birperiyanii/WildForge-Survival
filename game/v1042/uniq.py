"""1.0.0.4.2 benzersiz eşyalar (kullanıcı: "Bazı eşyalar yalnızca belirli zindanlarda, özel sandıklarda, gizli odalarda
veya nadir yaratıklardan elde edilebilir. Her eşyanın kendine özgü bir kullanım amacı olmalıdır.").

20 eşya: 8'i tapınakların, 7'si devasa yapıların hazine sandığında, 5'i su altında. Tarifi yok, satın alınmaz.
Kullanılanların bekleme süresi ya da günlük hakkı oyuncuya aittir (Game.u42). Saf Python."""

import math

from ..config import TILE
from ..items import ITEMS
from . import sites as S

DAY = -1                             # bekleme yerine "günde bir"
# kimlik: ad, nerede, bekleme (sn; 0 = elde/çantada kendiliğinden), açıklama
UNIQ = {
    "root_seed": ("Köprü Tohumu", "Kök Tapınağı", 60, "Önündeki suya ya da lava 6 karoluk kök köprü uzatır, 2 dakika durur."),
    "sun_mirror": ("Güneş Aynası", "Güneş Tapınağı", 20, "Gündüz açık havada önündeki düşmanları yakar, sönük ateşi tutuşturur, yerdeki çiğ eti pişirir."),
    "frost_spike": ("Buz Çivisi", "Buz Tapınağı", 60, "Önündeki 5×5 suyu 90 saniye üstünde yürünen buza çevirir."),
    "ember_heart": ("Kor Kalbi", "Kor Tapınağı", DAY, "Çantandaki bütün cevherleri kömürsüz, bir anda külçeye çevirir."),
    "tide_bell": ("Gelgit Çanı", "Gelgit Tapınağı", 45, "Çevrende yere düşmüş her şeyi ayağına getirir."),
    "spore_pouch": ("Spor Kesesi", "Spor Tapınağı", 40, "Çevrendeki düşmanları 7 saniye uyutur."),
    "star_atlas": ("Yıldız Atlası", "Yıldız Tapınağı", DAY, "Çevreni haritaya açar ve en yakın 3 büyük yapıyı işaretler."),
    "mountain_hammer": ("Dağ Çekici", "Dağ Tapınağı", 15, "Önündeki 3×3 alandaki bütün kaya ve cevherleri tek vuruşta kırar."),
    "hollow_whistle": ("Kovuk Düdüğü", "Dev Kovuk Ağaç", 30, "Bu katmandaki bütün dostlarını ve bineğini yanına çağırır."),
    "root_rope": ("Kök Halat", "Kök Labirenti", 120, "Yer altındayken seni bir kat yukarı çıkarır."),
    "cap_parasol": ("Mantar Şemsiyesi", "Dev Mantar", 0, "Elindeyken yüksekten düşünce zarar görmezsin ve yağmurda ıslanmazsın."),
    "echo_stone": ("Yankı Taşı", "Taş Labirent", 45, "Çevredeki mağara girişlerini, çukurları ve gizli odaları haritana işler."),
    "bone_flute": ("Kemik Flüt", "Dev Kemik Kafes", 45, "Kızgın hayvanları sakinleştirir. Maden ve hayal yaratıklarına işlemez."),
    "ice_lantern": ("Buz Feneri", "Buz Sarayı", 0, "Elindeyken yanına gelen düşmanlar yavaşlar, sıcak seni etkilemez."),
    "prism_eye": ("Prizma", "Kristal Kubbe", 0, "Elindeyken tuzaklar, tuzaklı sandıklar ve sahte duvarlar parlar."),
    "wreck_compass": ("Batık Pusulası", "Batık Gemi", 10, "En yakın su altı ganimetini haritana işler."),
    "pearl_flask": ("İnci Şişesi", "İnci Yatağı", DAY, "Günde 3 yudum içilir, her sabah kendiliğinden dolar."),
    "conch_horn": ("Deniz Borusu", "Batık Tapınak", DAY, "Yağmur yağdırır, yağıyorsa dindirir. 3 dakika sürer."),
    "coral_lure": ("Mercan Zoka", "Mercan Bahçesi", 0, "Çantandayken balıklar iki kat çabuk vurur ve kaçmaz."),
    "anchor_charm": ("Küçük Çapa", "Batık Sandıklar", 0, "Çantandayken akıntı seni sürüklemez, dalarken nefesin yarı hızla azalır."),
}
PASSIVE = {k for k, v in UNIQ.items() if v[2] == 0}
SIPS = 3
SMELT = {"copper_ore": ("copper_ingot", 2), "tin_ore": ("tin_ingot", 2), "iron_ore": ("iron_ingot", 2),
         "silver_ore": ("silver_ingot", 2), "gold_ore": ("gold_ingot", 2)}


def register():
    from ..equipment import _reg_item
    if "root_seed" in ITEMS:
        return
    for k, (nm, where, cd, desc) in UNIQ.items():
        tail = {0: "", DAY: " Günde bir kez." if k != "pearl_flask" else ""}.get(cd, " %d sn bekler." % cd)
        d = {"name": nm, "cat": "special", "stack": 1, "rarity": 4, "value": 400, "hold": True, "uniq42": where,
             "desc": "%s%s Yalnız burada bulunur: %s." % (desc, tail, where)}
        if cd != 0:
            d["use"] = "uniq42"
        _reg_item(k, d)


def u42(g):
    d = g.__dict__.get("u42")
    if d is None:
        d = g.__dict__["u42"] = {"cd": {}, "day": {}, "sip": [0, 0]}
    return d


def has(g, iid):
    return g.inventory.count(iid) > 0


def held(g, iid):
    return g.selected_item() == iid


# ====================================================================== geçici zemin (kök köprü, buz)
def lay(g, cells, tile, secs):
    """Sıvı karolarını bir süreliğine zemine çevirir; süre dolunca eski hâline döner (kayda yazılır)."""
    w = g.world
    lst = g.__dict__.setdefault("tmp42", [])
    n = 0
    for x, y in cells:
        old = w.tile_at(x, y)
        if old == tile:
            continue
        lst.append([int(getattr(g, "depth", 0) or 0), x, y, old, tile, round(g.play_time + secs, 1)])
        w.set_tile(x, y, tile)
        n += 1
    return n


def melt(g):
    lst = g.__dict__.get("tmp42")
    if not lst:
        return
    keep = []
    for q in lst:
        d, x, y, old, tile, t = q
        if t > g.play_time:
            keep.append(q)
            continue
        w = g.surface if d == 0 else g.get_layer(d)
        w = w or g.world
        if w.tile_at(x, y) == tile:
            w.set_tile(x, y, old)
    g.tmp42 = keep


def face(g):
    """Bakılan yön (bir karo)."""
    fx, fy = g.player.facing
    if abs(fx) >= abs(fy):
        return (1 if fx > 0 else -1), 0
    return 0, (1 if fy > 0 else -1)


# ====================================================================== kullanımlar: True = iş görüldü
def use(g, iid):
    u = u42(g)
    p = g.player
    nm, _w, cd, _d = UNIQ[iid]
    if p.action_cd > 0:
        return True
    p.action_cd = 0.4
    if cd == 0:
        g.msg("%s kendiliğinden çalışır." % nm, 1.8)
        return True
    if cd == DAY and iid != "pearl_flask" and u["day"].get(iid) == g.day:
        g.msg("%s bugün kullanıldı, yarın yeniden." % nm, 2.0)
        return True
    left = u["cd"].get(iid, 0) - g.play_time
    if cd > 0 and 0 < left <= cd:
        g.msg("%s için %d sn bekle." % (nm, int(left) + 1), 1.5)
        return True
    if FN[iid](g):
        if cd > 0:
            u["cd"][iid] = round(g.play_time + cd, 1)
        elif iid != "pearl_flask":
            u["day"][iid] = g.day
        g.floater(p.x, p.y + 50, nm)
    return True


def f_root_seed(g):
    from ..biomes import DIRT_FLOOR
    from ..liquids import LIQUID_TILES
    w, (dx, dy) = g.world, face(g)
    x, y = int(g.player.x // TILE), int(g.player.y // TILE)
    k = next((i for i in (1, 2) if w.tile_at(x + dx * i, y + dy * i) in LIQUID_TILES), None)
    if k is None:
        g.msg("Önünde su ya da lav olmalı.", 1.8)
        return False
    cells = []
    for i in range(k, k + 6):
        c = (x + dx * i, y + dy * i)
        if w.tile_at(*c) not in LIQUID_TILES:
            break
        cells.append(c)
    lay(g, cells, DIRT_FLOOR, 120.0)
    g.sound("dig_soil")
    for c in cells:
        g.burst((c[0] + 0.5) * TILE, (c[1] + 0.5) * TILE, (0.5, 0.36, 0.2), 4)
    return True


def f_frost(g):
    from ..biomes import ICE, WATER, DEEP, MARSH
    w, (dx, dy) = g.world, face(g)
    cx, cy = int(g.player.x // TILE) + dx * 3, int(g.player.y // TILE) + dy * 3
    cells = [(cx + i, cy + j) for i in range(-2, 3) for j in range(-2, 3) if w.tile_at(cx + i, cy + j) in (WATER, DEEP, MARSH)]
    if not cells:
        g.msg("Önünde su olmalı.", 1.8)
        return False
    lay(g, cells, ICE, 90.0)
    g.sound("sfx_ice_crack")
    g.burst((cx + 0.5) * TILE, (cy + 0.5) * TILE, (0.7, 0.9, 1.0), 26)
    return True


def f_sun(g):
    if getattr(g, "depth", 0) or not 0.24 < g.time < 0.78 or getattr(g.health, "rain", 0) > 0.15:
        g.msg("Güneş Aynası yalnız gündüz ve açık havada çalışır.", 2.2)
        return False
    p, (dx, dy) = g.player, face(g)
    n = 0
    for a in list(g._hostiles(p.x + dx * 80, p.y + dy * 80, 90)):
        if getattr(a, "pet", None) or getattr(a, "trust", False):
            continue
        g.deal_raw(a, 26, "fire")
        g.enemy_status(a, "burn", 1.0, 3.0, 5.0)
        g.enemy_status(a, "blind", 1.0, 0.6, 5.0)
        n += 1
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for i in range(1, 6):
        for j in (-1, 0, 1):
            o = g.world.obj_at(tx + dx * i + (j if dy else 0), ty + dy * i + (j if dx else 0))
            if o is not None and o["kind"] == "campfire" and o["state"] != "lit":
                o["state"] = "lit"
                o["data"]["fuel"] = max(o["data"].get("fuel", 0), 60.0)
                g.world.lit_campfires.add(o["id"])
                g.world.mark_changed(o)
                n += 1
    for d in g.world.drops:
        if d["item"] in ("raw_meat", "raw_fish") and math.hypot(d["x"] - p.x - dx * 70, d["y"] - p.y - dy * 70) < 100:
            d["item"] = "cooked" + d["item"][3:]
            n += 1
    g.sound("zap")
    for i in range(1, 6):
        g.burst(p.x + dx * i * TILE, p.y + dy * i * TILE, (1.0, 0.9, 0.4), 5)
    g.ring24(p.x + dx * 80, p.y + dy * 80, 80, "light")
    return True


def f_ember(g):
    got = {}
    for ore, (ing, per) in SMELT.items():
        n = g.inventory.count(ore) // per
        if n > 0:
            g.inventory.remove(ore, n * per)
            got[ing] = n
    if not got:
        g.msg("Çantanda eritilecek cevher yok (2 cevher = 1 külçe).", 2.2)
        return False
    p = g.player
    for ing, n in got.items():
        left = g.inventory.add(ing, n)
        if left:
            g.world.spawn_drop([ing, left], p.x, p.y, 0.6)
    g.sound("fire")
    g.burst(p.x, p.y + 20, (1.0, 0.55, 0.15), 24)
    g.msg("Eritildi: %s" % ", ".join("%d %s" % (n, ITEMS[i]["name"]) for i, n in got.items()), 3.0)
    return True


def f_tide(g):
    p, n = g.player, 0
    for d in g.world.drops:
        if math.hypot(d["x"] - p.x, d["y"] - p.y) < 13 * TILE:
            a = g.rng.uniform(0, math.tau)
            d["x"], d["y"] = p.x + math.cos(a) * 12, p.y + math.sin(a) * 12
            n += 1
    g.sound("coin")
    g.ring24(p.x, p.y, 13 * TILE, "water")
    if not n:
        g.msg("Yakında yere düşmüş eşya yok.", 1.8)
        return False
    return True


def f_spore(g):
    p, n = g.player, 0
    for a in list(g._hostiles(p.x, p.y, 4.6 * TILE)):
        if g.enemy_status(a, "stun", 1.0, None, 7.0):
            a.vx = a.vy = 0.0
            n += 1
    g.burst(p.x, p.y + 16, (0.75, 0.5, 0.95), 30)
    g.ring24(p.x, p.y, 4.6 * TILE, "nature")
    g.sound("gas")
    if not n:
        g.msg("Yakında uyutulacak düşman yok.", 1.6)
        return False
    return True


def big_near(g, kinds=("temple", "giant"), r=2):
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    out = []
    for n, cs, _f in S.PROVIDERS:
        if n not in kinds:
            continue
        for cy in range(ty // cs - r, ty // cs + r + 1):
            for cx in range(tx // cs - r, tx // cs + r + 1):
                p = S.plan(g.world, n, cx, cy)
                if p:
                    out.append(((p["c"][0] - tx) ** 2 + (p["c"][1] - ty) ** 2, p["name"], p))
    out.sort(key=lambda q: (q[0], q[1]))
    return [q[2] for q in out]


def f_atlas(g):
    if getattr(g, "depth", 0):
        g.msg("Yıldızları görmek için yüzeye çık.", 2.0)
        return False
    p = g.player
    cx, cy = int(p.x // TILE) >> 4, int(p.y // TILE) >> 4
    for j in range(-6, 7):
        for i in range(-6, 7):
            if i * i + j * j <= 40:
                g.world.explored.add((cx + i, cy + j))
    n = 0
    for q in big_near(g):
        n += bool(g.add_marker(q["name"], "s42_big", *q["c"]))
        if n >= 3:
            break
    g.sound("discover")
    g.msg("Harita açıldı, %d büyük yapı işaretlendi." % n, 3.0)
    return True


def f_hammer(g):
    from ..nature import NATURE
    from ..ores import KIND_ORE, ORES
    w, (dx, dy) = g.world, face(g)
    cx, cy = int(g.player.x // TILE) + dx * 2, int(g.player.y // TILE) + dy * 2
    n = 0
    for j in range(-1, 2):
        for i in range(-1, 2):
            o = w.obj_at(cx + i, cy + j)
            if o is None:
                continue
            k, x, y = o["kind"], (cx + i + 0.5) * TILE, (cy + j + 0.5) * TILE
            sp = NATURE.get(k) or {}
            big = 3 if o["data"].get("big") else 1
            if k in KIND_ORE:
                oid = KIND_ORE[k]
                g.drop_items({ORES[oid].get("item", oid): big, "stone": 1}, x, y)
            elif k in ("rock", "boulder"):
                g.drop_items({"stone": 4 if k == "boulder" else 3}, x, y)
            elif sp.get("type") == "rock":
                g.drop_items(g._roll(sp), x, y)
            elif k.startswith("s42_") and S.BREAK.get(k[4:], (0, 0))[1] == "pickaxe" and not o["data"].get("t"):
                g.drop_items(dict(S.BREAK[k[4:]][2] or {}), x, y)
            else:
                continue
            w.remove_object(o)
            g.fx("dust", x, y, 1.0)
            n += 1
    if not n:
        g.msg("Önünde kırılacak kaya ya da cevher yok.", 1.8)
        return False
    g.sound("slam")
    return True


def f_whistle(g):
    p, n = g.player, 0
    for a in g.animals.animals:
        if a.alive and a.pet and not a.pet.get("ko") and a.uid != g.mount:
            t = g.rng.uniform(0, math.tau)
            x, y = p.x + math.cos(t) * 46, p.y + math.sin(t) * 46
            if g.world.collides(x, y, a.radius):
                x, y = p.x, p.y
            a.x, a.y = x, y
            g.fx("dust", x, y, 0.8)
            n += 1
    g.sound("bird")
    if not n:
        g.msg("Bu katmanda çağrılacak dostun yok.", 1.8)
        return False
    return True


def f_rope(g):
    d = getattr(g, "depth", 0)
    if not d:
        g.msg("Kök Halat yalnız yer altında işe yarar.", 1.8)
        return False
    if g.ride or getattr(g, "veh", None) is not None:
        g.msg("Önce araçtan in.", 1.6)
        return False
    g.sound("step_up")
    g.change_depth(d - 1, int(g.player.x // TILE), int(g.player.y // TILE))
    return True


def f_echo(g):
    w = g.world
    tx, ty = int(g.player.x // TILE), int(g.player.y // TILE)
    n, d = 0, getattr(g, "depth", 0)
    for y in range(ty - 34, ty + 35):
        for x in range(tx - 34, tx + 35):
            lab = None
            if d:
                if w.hole_at(x, y) and w.tile_at(x, y) not in (0,) and w.gen_object_kind(x, y, w.gen_tile(x, y)) == "cave_hole":
                    lab = ("Derin çukur", "hole")
                elif w.secret_room_center(x, y) == (x, y):
                    lab = ("Gizli oda", "chest")
            else:
                o = w.obj_at(x, y)
                if o is not None and o["kind"] in ("cave_entrance", "mine_entrance"):
                    lab = ("Mağara girişi", "entrance")
            o = w.obj_at(x, y)
            if o is not None and o["kind"] == "s42_wall_fake":
                lab = ("Sahte duvar", "chest")
            if lab:
                n += bool(g.add_marker(lab[0], lab[1], x, y))
    g.sound("crystal")
    g.ring24(g.player.x, g.player.y, 340, "crystal")
    g.msg("Yankı %d yer buldu, haritana işlendi." % n if n else "Yankı yeni bir yer bulmadı.", 2.6)
    return True


def f_flute(g):
    from ..v1040.temper import mode
    p, n = g.player, 0
    for a in g.animals.animals:
        if a.alive and not a.pet and math.hypot(a.x - p.x, a.y - p.y) < 10 * TILE and mode(a) != "sight":
            if a.angry > 0 or getattr(a, "grudge", 0) > 0:
                n += 1
            a.angry, a.flee_timer, a.foe = 0.0, 0.0, None
            a.grudge = 0.0
            a.vx = a.vy = 0.0
    g.sound("bird")
    g.ring24(p.x, p.y, 10 * TILE, "nature")
    g.msg("%d kızgın hayvan sakinleşti." % n if n else "Hayvanlar ezgiyi dinledi.", 2.0)
    return True


def f_wreck(g):
    if getattr(g, "depth", 0):
        g.msg("Batık Pusulası yalnız yüzeyde çalışır.", 1.8)
        return False
    from ..character import compass_text
    q = big_near(g, ("water",), 4)
    q = [p for p in q if "water:%s" % p["id"] not in g.__dict__.get("dived42", ())]
    if not q:
        g.msg("Pusula dönüp duruyor: yakında batık yok.", 2.2)
        return False
    c = q[0]["c"]
    g.add_marker(q[0]["name"], "s42_big", *c)
    g.msg("%s: %s" % (q[0]["name"], compass_text(c[0] + 0.5 - g.player.x / TILE, c[1] + 0.5 - g.player.y / TILE).replace("Doğma noktası: ", "")), 5.0)
    g.sound("discover")
    return True


def f_flask(g):
    s = u42(g)["sip"]
    if s[0] != g.day:
        s[:] = [g.day, 0]
    if s[1] >= SIPS:
        g.msg("İnci Şişesi boş, sabaha dolar.", 2.0)
        return False
    p = g.player
    if p.thirst > 97:
        g.msg("Susamadın.", 1.2)
        return False
    s[1] += 1
    p.thirst = min(100.0, p.thirst + 35)
    g.sound("drink")
    g.msg("Kalan yudum: %d" % (SIPS - s[1]), 1.6)
    return True


def f_conch(g):
    if getattr(g, "depth", 0):
        g.msg("Deniz Borusu yalnız yüzeyde çalışır.", 1.8)
        return False
    on = getattr(g.health, "rain", 0) > 0.05
    g.__dict__["rain42"] = [round(g.play_time + 180.0, 1), 0.0 if on else 0.8]
    g.sound("rumble")
    g.msg("Yağmur diniyor." if on else "Bulutlar toplanıyor: yağmur geliyor!", 2.6)
    return True


FN = {"root_seed": f_root_seed, "sun_mirror": f_sun, "frost_spike": f_frost, "ember_heart": f_ember, "tide_bell": f_tide,
      "spore_pouch": f_spore, "star_atlas": f_atlas, "mountain_hammer": f_hammer, "hollow_whistle": f_whistle,
      "root_rope": f_rope, "echo_stone": f_echo, "bone_flute": f_flute, "wreck_compass": f_wreck,
      "pearl_flask": f_flask, "conch_horn": f_conch}


# ====================================================================== bağlama
def install(Game):
    register()
    from .. import actors, fishing
    actors.PER_PLAYER = tuple(actors.PER_PLAYER) + tuple(k for k in ("u42",) if k not in actors.PER_PLAYER)
    _new, _dump = Game._v110_new_guest, Game.guest_dump

    def _v110_new_guest(self, actor, saved=None):
        with self.acting(actor):
            q = (saved or {}).get("u42")
            self.u42 = _load(q)
        _new(self, actor, saved)

    def guest_dump(self, actor):
        d = _dump(self, actor)
        with self.acting(actor):
            d["u42"] = u42(self)
        return d
    Game._v110_new_guest, Game.guest_dump = _v110_new_guest, guest_dump
    _us, _sl = Game.use_selected, Game.use_slot

    def use_selected(self):
        it = self.selected_item()
        if it in FN and not getattr(self, "ghost", False) and not self.dead:
            return use(self, it)
        return _us(self)

    def use_slot(self, idx):
        s = self.inventory.slots[idx] if 0 <= idx < self.inventory.size else None
        if s and s[0] in FN:
            return use(self, s[0])
        return _sl(self, idx)
    Game.use_selected, Game.use_slot = use_selected, use_slot

    _fall, _rain, _uf, _sec = Game._fall, Game.rain_override, Game._update_fishing, Game._v050_second

    def _fall42(self, drop):
        if held(self, "cap_parasol"):
            self.fx("wind", self.player.x, self.player.y, 1.0)
            return None
        return _fall(self, drop)

    def rain_override(self, r):
        q = self.__dict__.get("rain42")
        if q and q[0] > self.play_time and self.climate() != "underground":
            return q[1]
        return _rain(self, r)

    def _update_fishing(self, dt):
        f = self.fishing
        if f and has(self, "coral_lure"):
            if f["state"] == "wait":
                f["t"] -= dt                                     # iki kat çabuk
            elif not f.get("lure"):
                f["lure"] = 1
                f["t"] = fishing.BITE_WINDOW * 3
        return _uf(self, dt)

    def _v050_second(self):
        _sec(self)
        if self.is_client:
            return
        melt(self)
        for a in self.all_actors():
            with self.acting(a):
                if self.dead:
                    continue
                if held(self, "ice_lantern"):
                    p = self.player
                    for e in self.foes24(p.x, p.y, 3.8 * TILE):
                        self.enemy_status(e, "slow", 1.0, 0.45, 1.6)
                if held(self, "cap_parasol"):
                    self.health.wet = max(0.0, self.health.wet - 14.0)
    Game._fall, Game.rain_override, Game._update_fishing, Game._v050_second = \
        _fall42, rain_override, _update_fishing, _v050_second

    _stat = Game.stat

    def stat(self, key):
        v = _stat(self, key)
        if key == "res_heat" and self.selected_item() == "ice_lantern":
            v += 0.8
        return v
    Game.stat = stat

    _ts, _fs = Game._to_save, Game.from_save.__func__

    def _to_save(self):
        d = _ts(self)
        d["u42"] = u42(self)
        d["tmp42"] = self.__dict__.get("tmp42", [])
        if self.__dict__.get("rain42"):
            d["rain42"] = self.rain42
        return d
    Game._to_save = _to_save

    def from_save(cls, data):
        g = _fs(cls, data)
        g.u42 = _load(data.get("u42"))
        try:
            g.tmp42 = [[int(q[0]), int(q[1]), int(q[2]), int(q[3]), int(q[4]), float(q[5])] for q in data.get("tmp42", [])]
            if data.get("rain42"):
                g.rain42 = [float(data["rain42"][0]), float(data["rain42"][1])]
        except (TypeError, ValueError, IndexError):
            pass
        return g
    Game.from_save = classmethod(from_save)


def _load(q):
    q = q if isinstance(q, dict) else {}
    s = q.get("sip") or [0, 0]
    return {"cd": {k: float(v) for k, v in (q.get("cd") or {}).items() if k in UNIQ},
            "day": {k: int(v) for k, v in (q.get("day") or {}).items() if k in UNIQ}, "sip": [int(s[0]), int(s[1])]}
