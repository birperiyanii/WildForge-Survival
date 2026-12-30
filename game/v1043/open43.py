"""1.0.0.4.3: Tarım ve Doğa modundan normal oyuna da açılanlar (kullanıcının listesi, 30 Aralık 2026).

Makineler: Fıçı, Dokuma Tezgâhı · üç fıskiye · 10 balık · 9 yemek · Ördek ile Keçi (doğada gezer, evcilleşir).
Listede olmayan her şey moda özel kalır. Sayılar moddakiyle aynıdır; yalnız kaynağı normal oyunda olmayan yerler ayrılır."""
from ..config import TILE, DAY_LENGTH
from ..items import ITEMS
from . import ever_data as D
from . import ever_people as P

MACH = ("ev_barrel", "ev_loomm")
FISH_OK = tuple(f for f in D.FISH_EV if f not in D.LEGEND)
# su: nehir ve göl = tatlı su, deniz = derin su, maden = yer altı suyu; mevsim, saat ve hava moddaki gibi
WATER = {"river": "fresh", "lake": "fresh", "sea": "sea", "mine": "cave"}
FISH_DESC = {"reed_perch": "Tatlı suda, sabahtan akşama kadar.", "copper_dace": "Sonbahar sabahları tatlı suda.",
             "rain_eel": "İlkbahar ve yazın, yalnız yağmurda, tatlı suda.", "willow_bream": "Tatlı suda her zaman.",
             "glass_minnow": "Kış gündüzleri tatlı suda, içi görünür.", "dusk_tench": "Yaz akşamları tatlı suda.",
             "fan_flounder": "Derin suda her zaman.", "sail_mackerel": "Yaz ve sonbahar gündüzleri derin suda.",
             "lantern_ray": "Gece derin suda ışık saçar.", "blind_loach": "Yer altındaki sularda."}
# yemek -> pişirildiği istasyon (tarifi baştan açık)
DISH_ST = {"ev_f_garden": "kitchen_bench", "ev_f_melon": "kitchen_bench", "ev_f_stew": "cooking_pot", "ev_f_fisher": "cooking_pot",
           "ev_f_corn": "cooking_pot", "ev_f_pie": "oven", "ev_f_berry": "oven", "ev_f_tea": "campfire", "ev_f_kebab": "ember_grill"}
# İyi ve Usta Fıskiye burada Damla Özü yerine Balçık ister
SPRINK_NEEDS = {"ev_sprinkler2": {"iron_ingot": 1, "slime_gel": 3}, "ev_sprinkler3": {"gold_ingot": 1, "slime_gel": 8, "amethyst": 1}}
SAME = ("ev_barrel", "ev_loomm", "ev_sprinkler1")                       # tarifi iki yerde de aynı
ITEMS_OK = frozenset(MACH + tuple(D.SPRINK) + tuple(DISH_ST) + ("ev_juice", "ev_duck_egg", "ev_goat_milk") + tuple("fish_" + f for f in FISH_OK))
NAME = {"ev_loomm": "Otomatik Dokuma Tezgâhı"}                          # normal oyunun kendi Dokuma Tezgâhı var
DESC = dict({"fish_" + f: t for f, t in FISH_DESC.items()}, **{d: "Çiftlik yemeği. Bir süre güç verir." for d in DISH_ST},
            ev_goat_milk="Keçiden sağılır. Tariflerde Kase Süt yerine geçer.", ev_duck_egg="Ördek verir. Tariflerde Yumurta yerine geçer.",
            ev_loomm="Yün ve pamuktan kendi kendine kumaş dokur. Malzemeyi eline alıp dokun.")
STAND_IN = {"egg": ["egg", "ev_duck_egg"], "bowl_milk": ["bowl_milk", "ev_goat_milk"]}
LIVE = {
    "duck": {"spec": {"name": "Ördek", "ai": "prey", "hp": 4, "speed": 34, "run": 105, "radius": 7, "flee_r": 60, "fears": [("fox", 120)],
                      "drops": {"raw_meat": 1, "feather": 1}, "attacks": "never"},
             "eco": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat", "corn"], "grow": 0.6, "tame": "full",
                     "by": ["feed", "raise"], "foods": ["wheat", "corn", "berry", "seed_wheat"], "need": 3,
                     "cmds": ["follow", "stay", "come", "home"], "helpers": [], "variants": [("white", "Ak Ördek", 0.4, {})]},
             "farm": {"item": "ev_duck_egg", "n": (1, 1), "every": 0.5, "extra": ("feather", 0.4)}, "run": "chicken",
             "biomes": {"green_forest": .8, "meadow": 1.0, "swamp": 1.4}, "names": ["Vakvak", "Badi", "Paytak"], "voice": "amb_duck"},
    "goat": {"spec": {"name": "Keçi", "ai": "prey", "hp": 12, "speed": 34, "run": 110, "radius": 10, "flee_r": 70, "fears": [("wolf", 170)],
                      "drops": {"raw_meat": 2, "hide": 1}, "attacks": "never"},
             "eco": {"cat": "passive", "diet": "herb", "herd": True, "protect": "shield", "breed": ["wheat", "fiber"], "grow": 1.0, "tame": "full",
                     "by": ["feed", "raise"], "foods": ["wheat", "fiber", "carrot", "leaves"], "need": 4,
                     "cmds": ["follow", "stay", "come", "home", "goto"], "helpers": [], "variants": [("brown", "Kahve Keçi", 0.4, {})]},
             "farm": {"item": "ev_goat_milk", "n": (1, 1), "every": 0.6, "needs": "wooden_bowl"}, "run": "sheep",
             "biomes": {"meadow": 1.4, "rocky_mountains": 1.6}, "names": ["Boncuk", "Çakır", "Zilli"], "voice": "amb_goat"},
}


def recipe_ok(rid, farm):
    """Tarif bu dünyada görünür mü: ev_ moda, nev_ normal oyuna özeldir; SAME ikisinde de aynı."""
    return not rid.startswith("nev_") if farm else rid in SAME or not rid.startswith("ev_")


def register():
    """ever_hooks.register'dan hemen sonra bir kez."""
    from .. import creature_voices as CV, equipment as EQ, npcs, pets
    from ..biomes import BIOMES
    from ..ecosystem import ECO
    from ..entities import SPECS
    from ..farming import FARM_ANIMALS
    from ..v1040 import speeds, temper
    from .. import seasonal_life as SL
    if "duck" in SPECS:
        return
    for k, needs in SPRINK_NEEDS.items():
        EQ._reg_recipe("n" + k, k, needs, "carpenter", 3.0)
    for k, st in DISH_ST.items():
        EQ._reg_recipe("n" + k, k, dict(P.DISHES[k][3]), st, 5.0)
        if "bowl_milk" in P.DISHES[k][3]:
            ITEMS[k]["returns"] = "wooden_bowl"
    for k, q in LIVE.items():
        s = dict(q["spec"])
        r = speeds.run_speed(q["run"])
        s.update(run39=s["run"], speed39=s["speed"], run=r, speed=round(min(s["speed"], r * .5), 1))
        SPECS[k], ECO[k], FARM_ANIMALS[k] = s, q["eco"], q["farm"]
        for b, w in q["biomes"].items():
            BIOMES[b]["fauna"].append((k, w))
        pets.PET_NAMES[k] = q["names"]
        CV.VOICE[k] = q["voice"]
        CV.DAY_ONLY.add(k)
        temper.NEVER += (k,)
    SL.HERD.add("goat")
    F = npcs.PROFS
    F["farmer"]["buys"] += ["ev_duck_egg", "ev_goat_milk"]
    for k in ("fisher", "cook"):
        F[k]["buys"] += ["fish_" + f for f in FISH_OK]


_KEEP = {}


def tables(farm):
    """Ad, açıklama, balık satırı ve tarifte yerine geçme moda göre değişir (ever_hooks.mode_tables çağırır)."""
    from ..fishing import FISH
    for i in ITEMS_OK:
        v = ITEMS[i]
        n, d = _KEEP.setdefault(i, (v["name"], v["desc"]))
        v["hidden"] = False
        v["name"], v["desc"] = (n, d) if farm else (NAME.get(i, n), DESC.get(i, d))
    for i, g in STAND_IN.items():
        if farm:
            ITEMS[i].pop("group", None)
        else:
            ITEMS[i]["group"] = list(g)
    if not farm:
        for f in FISH_OK:
            nm, envs, r, size, seas, _h, _w, _v, _d = D.FISH_EV[f]
            FISH[f] = {"name": nm, "env": tuple(dict.fromkeys(WATER[e] for e in envs)), "r": r, "size": size, "use": FISH_DESC[f]}
            if seas:
                FISH[f]["seasons"] = seas


def bites(g, f):
    """Saat ve hava bu balığa uygun mu (mevsimi normal tablo denetler)."""
    q = D.FISH_EV.get(f)
    if q is None:
        return True
    hrs, wx, h = q[5], q[6], g.time * 24
    if hrs and not (hrs[0] <= h < hrs[1] or hrs[0] <= h + 24 < hrs[1]):
        return False
    return not wx or bool(getattr(g, "depth", 0)) or (g.weather_id() in ("rain", "storm")) == (wx == "rain")


def sprinklers(g):
    """Her sabah bir kez: yüklü her fıskiye çevresindeki tarlayı gün boyu ıslak tutar. Yeni konan hemen çalışır."""
    from .ever43 import tiles_of
    w = g.world
    until = g.play_time + max(60.0, (1.0 - g.time) * DAY_LENGTH) + 60.0
    for o in [o for o in w.objects.values() if o["kind"] in D.SPRINK]:
        if o["data"].get("dy") == g.day:
            continue
        o["data"]["dy"] = g.day
        w.mark_changed(o)
        for i, j in tiles_of(o["kind"]):
            f = w.floor_at(o["tx"] + i, o["ty"] + j)
            if f is not None and f["kind"] == "farmland" and f["data"].get("w", -1) < until:
                f["data"]["w"] = until
                w.mark_changed(f)
        if hasattr(g, "fx") and abs(o["tx"] * TILE - g.player.x) < 500 and abs(o["ty"] * TILE - g.player.y) < 400:
            g.fx("splash", (o["tx"] + .5) * TILE, (o["ty"] + .8) * TILE, .7)


def install(Game):
    """Fıskiyeler tarlalar büyütülmeden hemen önce bakılır: uzaktan dönünce de günün suyu yerindedir."""
    from ..farming import FARM_STEP
    _uf = Game.update_farming

    def update_farming(self, dt):
        if self.mode != "farm" and not getattr(self, "is_client", False) and self._farm_t + dt >= FARM_STEP and self.world is self.surface:
            sprinklers(self)
        return _uf(self, dt)
    Game.update_farming = update_farming
