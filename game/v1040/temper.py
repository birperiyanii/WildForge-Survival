"""1.0.0.4 kim saldırır? (kullanıcı 2026-12-24 23:08: "biz ona zarar vermedikçe zarar vermemeli"; seçimi 23:09: "1" =
yalnız maden ve hayalî yaratıklar görünce saldırır).

Her canlının tablosunda tek alan: SPECS[tür]["attacks"]
* "sight": görünce ya da yaklaşınca saldırır (maden canlıları, hayalî yaratıklar; bosslar zaten ayrı).
* "hurt": yalnız oyuncu ona, yavrusuna ya da sürüsünden birine vurursa; gündüz gece, aç tok fark etmez. Sakinleşir.
* "never": oyuncuya saldırmaz.
Yeni her canlı buraya yazılmak zorunda (tests/test_v1040_temper.py denetler)."""

SIGHT = ("ember_lizard", "cave_spider", "cave_lurker", "crystal_crawler", "ice_beetle", "lava_crab", "clockwork_beetle",
         "spore_shambler", "lava_salamander", "ruin_sentinel", "shadow_stalker", "cave_eel", "ember_imp", "frost_wisp",
         "storm_lizard", "thorn_crawler", "shade_stalker", "crystal_sentinel", "marsh_wraith", "magma_hound", "tguard")
HURT = ("wolf", "boar", "snake", "scorpion", "bear", "crocodile", "jaguar", "lion", "elephant", "moose", "polar_bear")
NEVER = ("rabbit", "deer", "fox", "squirrel", "butterfly", "bee", "desert_fox", "lizard", "desert_hare", "snow_hare",
         "arctic_fox", "mountain_goat", "eagle", "frog", "mosquito", "heron", "swamp_fish", "monkey", "parrot", "toucan",
         "glow_bug", "bat", "cave_beetle", "cave_rat", "blind_salamander", "owl", "horse", "camel", "hedgehog",
         "spore_toad", "crow", "vulture", "songbird", "chicken", "cow", "sheep", "glow_moth", "frost_moth",
         "crystal_snail", "cave_crayfish", "magma_slug", "golden_beetle", "ghost_fish", "echo_bat", "prism_wisp",
         "zebra", "giraffe", "reindeer", "lynx", "beaver", "beach_crab", "sea_turtle", "seagull", "marmot")
WORDS = {"sight": "Görünce saldırır", "hurt": "Vurursan saldırır", "never": "Saldırmaz"}
PACK_R = 260.0
GRUDGE = 15.0


def fill():
    from ..entities import SPECS
    for v, ks in (("sight", SIGHT), ("hurt", HURT), ("never", NEVER)):
        for k in ks:
            if k in SPECS:
                SPECS[k]["attacks"] = v
    from ..ecosystem import ECO, eco
    for k in HURT:                                          # Günlük'te artık "Nötr"
        ECO[k] = dict(eco(k), cat="neutral")


def mode(a_or_kind):
    """Bir canlının (ya da türün) saldırı alanı; paketten gelen tür kendi alanını söylemezse yapısından anlaşılır."""
    from ..entities import SPECS
    s = SPECS.get(a_or_kind, {}) if isinstance(a_or_kind, str) else a_or_kind.spec
    m = s.get("attacks")
    if m is None:
        m = "sight" if s.get("ai") in ("predator", "defensive") else "never"
    return m


def calm(a):
    """Şu an oyuncuya dokunmayacak mı? Kin yalnız oyuncunun vuruşuyla başlar (evcil dostun ya da tuzağın değil)."""
    return mode(a) == "hurt" and getattr(a, "grudge", 0.0) <= 0


def install(Game):
    from .. import entities as E
    from ..ecosystem import eco
    from ..v110 import enemies as EN
    fill()
    AM = E.AnimalManager
    if getattr(AM, "_v1040_temper", False):
        return
    AM._v1040_temper = True
    quiet = {}

    def _spec(a):
        b = a.spec
        c = quiet.get(id(b))
        if c is None or c[0] is not b:
            c = quiet[id(b)] = (b, dict(b, aggro_r=0, night_aggro_r=0, guard_r=0))
        return c[1]

    def _quiet(fn):
        def ai(self, a, dt):
            if not calm(a):
                return fn(self, a, dt)
            base, ang = a.spec, a.angry
            a.spec, a.angry = _spec(a), 0.0
            try:
                return fn(self, a, dt)
            finally:
                a.spec, a.angry = base, max(ang, a.angry) if a.foe is not None else 0.0
        return ai
    AM._ai_predator = _quiet(AM._ai_predator)
    AM._ai_defensive = _quiet(AM._ai_defensive)

    _prot = AM.protect_young

    def protect_young(self, a):
        """Yavrunun yanına gelmek yetmez: anne ancak yavrusuna vurulursa (kin) saldırır."""
        if mode(a) == "hurt" and calm(a):
            return False
        return _prot(self, a)
    AM.protect_young = protect_young

    _step = AM._step

    def step(self, a, dt):
        g = a.__dict__.get("grudge", 0.0)
        if g > 0:
            a.grudge = max(0.0, g - dt)
        return _step(self, a, dt)
    AM._step = step

    _hit = AM.hit

    def hit(self, a, dmg):
        r = _hit(self, a, dmg)
        g = self.game
        if g.__dict__.get("_no_grudge40"):                       # tuzak, göktaşı: oyuncunun vuruşu sayılmaz
            if mode(a) == "hurt":
                a.angry = 0.0
            return r
        who = [a]
        if a.age == "baby":
            who += [o for o in self.animals if o.uid == a.mother or (o.kind == a.kind and o.age == "adult")]
        if eco(a.kind)["herd"]:
            who += [o for o in self.animals if o.kind == a.kind]
        for o in who:
            if o.alive and not o.pet and not o.trust and mode(o) == "hurt" and o.age != "baby" and \
                    (o.x - a.x) ** 2 + (o.y - a.y) ** 2 < PACK_R ** 2:
                o.grudge = GRUDGE
                o.angry = max(o.angry, GRUDGE)
                o.sleep = False
        return r
    AM.hit = hit

    _mech = Game._update_mechanics

    def _update_mechanics(self, dt):
        self._no_grudge40 = True
        try:
            return _mech(self, dt)
        finally:
            self._no_grudge40 = False
    Game._update_mechanics = _update_mechanics

    _cai = EN._combat_ai

    def _combat_ai(mgr, a, dt):
        return False if calm(a) else _cai(mgr, a, dt)
    EN._combat_ai = _combat_ai

    # savuşturma ve kalkan sakin hayvanı "saldıran" saymaz; hedef kilidi yalnız tehdit olanlar arasında döner
    _find = Game._find_attacker

    def _find_attacker(self, r=110.0):
        q = self.animals.animals
        self.animals.animals = [a for a in q if not (not getattr(a, "is_boss", False) and calm(a))]
        try:
            return _find(self, r)
        finally:
            self.animals.animals = q
    Game._find_attacker = _find_attacker

    # yerleşim baskınındaki kurtlar "saldırgan yaratık" idi: baskına gölge avcıları gelir
    from ..v1037 import settlement as ST
    ST.RAID_KIND = "shade_stalker"
