"""1.0.0.3.9 Bedensel Uyarlanma (istek listesi görseli, kullanıcı hızı "Orta", 2026-12-23).

Karakter uzun süre bulunduğu koşullara alışır:
  soğuk, sıcak, karanlık, ağır iş, yüksek rakım ve uzun yolculuk.
Hız: o koşulda yaşamaya devam edilirse 3 oyun gününde tam uyum. Uzak kalınca 5 oyun gününde tamamen kaybolur
(son karşılaşmadan sonra 1 gün aynen kalır, kalan 4 günde düzenli azalır; böylece gece ya da iş arası azaltmaz).
Karanlık, ağır iş ve yolculuk günün yalnız bir bölümünde yaşanır; bu yüzden onların "tam gün" payı küçük tutulur:
her gece dışarıda olan, her gün çalışan ya da yol yapan oyuncu da 3 günde tam uyum sağlar.

Etkiler (tam uyumda):
  soğuk   — ortam soğuğunun etkisi %40 azalır (soğuk direnci gibi)
  sıcak   — ortam sıcağının etkisi %40 azalır
  karanlık— gece ve yeraltında görüş: karanlık %35 azalır
  ağır iş — kazma, kesme, vurma gibi eylemlerin enerji bedeli %35 azalır
  yükseklik — yüksekte soğuk %50 azalır, yüksekte koşma enerjisi %40 azalır
  yol     — koşma enerjisi %30 azalır, yürüme %5 hızlanır
Veri oyuncu başınadır (actors.PER_PLAYER: "adapt39"); kayıt savaş kaydındaki "a39" anahtarında."""

from .. import config as C

KINDS = ("cold", "heat", "dark", "labor", "altitude", "travel")
NAMES = {"cold": "Soğuğa uyum", "heat": "Sıcağa uyum", "dark": "Karanlığa uyum", "labor": "Ağır işe uyum",
         "altitude": "Yüksekliğe uyum", "travel": "Yol kondisyonu"}
SHORT = {"cold": "Soğuk", "heat": "Sıcak", "dark": "Karanlık", "labor": "Ağır iş", "altitude": "Yükseklik",
         "travel": "Yol"}
ICONS = {"cold": "thermo", "heat": "sun2", "dark": "eye", "labor": "pickaxe", "altitude": "flag",
         "travel": "dash"}
EFFECT_TEXT = {"cold": "soğuğun etkisi %d%% az", "heat": "sıcağın etkisi %d%% az", "dark": "karanlıkta %d%% daha iyi görüş",
               "labor": "eylemler %d%% daha az enerji", "altitude": "yüksekte soğuk ve yorgunluk %d%% az",
               "travel": "koşma %d%% daha az enerji"}
EFFECT_MAX = {"cold": 40, "heat": 40, "dark": 35, "labor": 35, "altitude": 45, "travel": 30}
# günün ne kadarı bu koşulda geçerse "tam gün" sayılır (karanlık ~gece, iş ve yol günün bir bölümü)
SHARE = {"cold": 1.0, "heat": 1.0, "dark": 0.4, "labor": 0.2, "altitude": 1.0, "travel": 0.3}
FULL_DAYS = 3.0
LOSS_DAYS = 5.0
GRACE_DAYS = 1.0
COLD_C = 10.0          # ortam bu sıcaklığın altında: soğuk
HOT_C = 30.0           # ortam bu sıcaklığın üstünde: sıcak
DARK_AT = 0.5          # darkness() bu değerin üstünde: karanlık
LABOR_WINDOW = 3.0     # sn: son eylemden bu yana ağır iş sayılır
TRAVEL_PX = 60.0       # sn başına bu kadar yürüyen/koşan: yolda
ALT_C = -2.0           # altitude_temp() bu değerin altında: yüksek rakım


AUTO_EAT_DEFAULT = 80   # 1.0.0.3.9 (kullanıcı 17:27): açlık/susuzluk %80 altında yuvadaki yemek/su kendiliğinden


def new_state():
    st = {k: {"v": 0.0, "idle": 0.0, "note": 0} for k in KINDS}
    st["_auto"] = AUTO_EAT_DEFAULT          # oyuncu Sağlık Durumu penceresinden ayarlar (oyuncu başına)
    return st


def load_state(d):
    st = new_state()
    if isinstance(d, dict):
        for k in KINDS:
            e = d.get(k)
            if isinstance(e, dict):
                try:
                    st[k]["v"] = max(0.0, min(1.0, float(e.get("v", 0.0))))
                    st[k]["idle"] = max(0.0, float(e.get("idle", 0.0)))
                    st[k]["note"] = int(e.get("note", 0)) if e.get("note") in (0, 1, 2) else 0
                except (TypeError, ValueError):
                    continue
        try:
            st["_auto"] = max(10, min(95, int(d.get("_auto", AUTO_EAT_DEFAULT))))
        except (TypeError, ValueError):
            pass
    return st


def dump_state(st):
    out = {k: {"v": round(e["v"], 4), "idle": round(e["idle"], 1), "note": e["note"]} for k, e in st.items()
           if k in KINDS}
    out["_auto"] = int(st.get("_auto", AUTO_EAT_DEFAULT))
    return out


def step(st, exposed, dt):
    """Bir adım: exposed {tür: bool}. Dönüş: [(tür, 'half'|'full'|'lost')] eşik geçişleri."""
    day = C.DAY_LENGTH
    out = []
    for k in KINDS:
        e = st[k]
        before = e["v"]
        if exposed.get(k):
            e["idle"] = 0.0
            e["v"] = min(1.0, e["v"] + dt / (FULL_DAYS * day * SHARE[k]))
        else:
            e["idle"] += dt
            if e["idle"] > GRACE_DAYS * day and e["v"] > 0:
                e["v"] = max(0.0, e["v"] - dt / ((LOSS_DAYS - GRACE_DAYS) * day))
        if before < 0.5 <= e["v"] and e["note"] < 1:
            e["note"] = 1
            out.append((k, "half"))
        if before < 1.0 <= e["v"] and e["note"] < 2:
            e["note"] = 2
            out.append((k, "full"))
        if before > 0 and e["v"] <= 0 and e["note"]:
            e["note"] = 0
            out.append((k, "lost"))
        elif e["v"] < 0.5 and e["note"] == 2:
            e["note"] = 1
    return out


class AdaptMixin:
    def _a39(self):
        st = getattr(self, "adapt39", None)
        if st is None:
            st = self.adapt39 = new_state()
        return st

    def auto_eat_at(self):
        return int(self._a39().get("_auto", AUTO_EAT_DEFAULT))

    def set_auto_eat_at(self, v):
        self._a39()["_auto"] = max(10, min(95, int(v)))
        return self._a39()["_auto"]

    def adapt_level(self, kind):
        return self._a39()[kind]["v"]

    def adapt_rows(self):
        """Arayüz için: [(tür, ad, oran 0..1, etki metni)]."""
        st = self._a39()
        rows = []
        for k in KINDS:
            v = st[k]["v"]
            rows.append((k, NAMES[k], v, EFFECT_TEXT[k] % int(round(EFFECT_MAX[k] * v))))
        return rows

    def _adapt_exposure(self):
        p = self.player
        h = self.health
        needs = self.rules.get("needs", True)
        amb = getattr(h, "ambient", 20.0)
        warm = bool(getattr(self, "warm", False))
        last = getattr(self, "_a39_pos", None)
        moved = 0.0
        if last is not None:
            moved = ((p.x - last[0]) ** 2 + (p.y - last[1]) ** 2) ** 0.5
        self._a39_pos = (p.x, p.y)
        on_foot = getattr(self, "ride", None) is None and getattr(self, "boat", None) is None and \
            getattr(self, "mount", None) is None and not getattr(self, "fly", False)
        acc = max(0.2, getattr(self, "_a39_acc", 1.0))
        alt = 0.0
        if hasattr(self, "_altitude_raw"):
            try:
                alt = float(self._altitude_raw())
            except Exception:
                alt = 0.0
        return {"cold": needs and amb < COLD_C and not warm,
                "heat": needs and amb > HOT_C,
                "dark": self.darkness() > DARK_AT,
                "labor": self.play_time - getattr(self, "_a39_labor", -99.0) < LABOR_WINDOW,
                "altitude": alt <= ALT_C,
                "travel": on_foot and TRAVEL_PX * acc <= moved < 2000.0 * acc}

    def adapt_tick(self, dt):
        """Saniyede bir çağrılır (o anki aktör için)."""
        if getattr(self, "dead", False) or getattr(self, "ghost", False):
            self._a39_pos = None
            return
        self._a39_acc = dt
        ex = self._adapt_exposure()
        for k, ev in step(self._a39(), ex, dt):
            if ev == "half":
                self.msg("%s: vücudun alışmaya başladı." % NAMES[k], 3)
            elif ev == "full":
                self.msg("%s tamamlandı: %s." % (NAMES[k], EFFECT_TEXT[k] % EFFECT_MAX[k]), 3.5)
                if hasattr(self, "journal_event"):
                    self.journal_event("%s tamamlandı" % NAMES[k])
            elif ev == "lost":
                self.msg("%s kayboldu (uzun süre uzak kaldın)." % NAMES[k], 3)

    # ------------------------------------------------------------ etkiler
    def view_darkness(self):
        """Ekranda çizilen karanlık: karanlığa uyum görüşü açar (ortam sıcaklığını etkilemez)."""
        return self.darkness() * (1.0 - 0.35 * self.adapt_level("dark"))


def install(Game):
    from .. import actors
    from ..health import Health
    if "adapt39" not in actors.PER_PLAYER:
        actors.PER_PLAYER = tuple(actors.PER_PLAYER) + ("adapt39", "_a39_labor", "_a39_pos", "_a39_t")
    for k, v in AdaptMixin.__dict__.items():
        if not k.startswith("__"):
            setattr(Game, k, v)

    orig_init = Game.__init__

    def __init__(self, *a, **kw):
        orig_init(self, *a, **kw)
        if not isinstance(getattr(self, "adapt39", None), dict):
            self.adapt39 = new_state()
        self._a39_labor = -99.0
        self._a39_pos = None
        self._a39_t = 0.0

    Game.__init__ = __init__

    orig_update = Game.update

    def update(self, dt, mx=0.0, my=0.0, run=False):
        orig_update(self, dt, mx, my, run)
        if getattr(self, "is_client", False):
            return
        t = getattr(self, "_a39_t", 0.0) + min(dt, 0.1)
        if t >= 1.0:
            self.adapt_tick(t)
            t = 0.0
        self._a39_t = t

    Game.update = update

    if hasattr(Game, "update_guests"):
        orig_guests = Game.update_guests

        def update_guests(self, dt):
            orig_guests(self, dt)
            for a in list(getattr(self, "guests", {}).values()):
                if not getattr(a, "connected", True):
                    continue
                with self.acting(a):
                    t = getattr(self, "_a39_t", 0.0) + min(dt, 0.1)
                    if t >= 1.0:
                        self.adapt_tick(t)
                        t = 0.0
                    self._a39_t = t

        Game.update_guests = update_guests

    orig_resist = Game.resist

    def resist(self, key):
        r = orig_resist(self, key)
        if key == "res_cold":
            r = min(0.9, r + 0.4 * self.adapt_level("cold"))
        elif key == "res_heat":
            r = min(0.9, r + 0.4 * self.adapt_level("heat"))
        return r

    Game.resist = resist

    if hasattr(Game, "altitude_temp"):
        orig_alt = Game.altitude_temp
        Game._altitude_raw = orig_alt

        def altitude_temp(self):
            return orig_alt(self) * (1.0 - 0.5 * self.adapt_level("altitude"))

        Game.altitude_temp = altitude_temp

    orig_mb = Game.move_bonus

    def move_bonus(self):
        return orig_mb(self) + 0.05 * self.adapt_level("travel")

    Game.move_bonus = move_bonus

    orig_move = Game._move_player

    def _move_player(self, dt, mx, my):
        self._a39_moving = True
        try:
            return orig_move(self, dt, mx, my)
        finally:
            self._a39_moving = False

    Game._move_player = _move_player

    orig_spend = Health.spend

    def spend(self, amount):
        g = getattr(self, "game", None)
        if g is not None and amount > 0 and hasattr(g, "adapt39") and getattr(g, "health", None) is self:
            if getattr(g, "_a39_moving", False):
                m = 1.0 - 0.3 * g.adapt_level("travel")
                if hasattr(g, "_altitude_raw"):
                    try:
                        if g._altitude_raw() <= ALT_C:
                            m *= 1.0 - 0.4 * g.adapt_level("altitude")
                    except Exception:
                        pass
                amount *= m
            else:
                g._a39_labor = g.play_time            # eylem: ağır iş sayılır
                amount *= 1.0 - 0.35 * g.adapt_level("labor")
        return orig_spend(self, amount)

    Health.spend = spend

    orig_dump = Game.combat_dump

    def combat_dump(self):
        d = orig_dump(self)
        d["a39"] = dump_state(self._a39())
        return d

    Game.combat_dump = combat_dump

    orig_from = Game.__dict__["from_save"].__func__

    def from_save(cls, data):
        g = orig_from(cls, data)
        cb = data.get("combat") if isinstance(data, dict) else None
        g.adapt39 = load_state((cb or {}).get("a39"))
        return g

    Game.from_save = classmethod(from_save)

    if hasattr(Game, "new_guest"):
        orig_ng = Game.new_guest

        def new_guest(self, name, token, x=None, y=None, saved=None):
            a = orig_ng(self, name, token, x, y, saved)
            cb = (saved or {}).get("combat") if isinstance(saved, dict) else None
            a.state["adapt39"] = load_state((cb or {}).get("a39"))
            a.state["_a39_labor"] = -99.0
            a.state["_a39_pos"] = None
            a.state["_a39_t"] = 0.0
            return a

        Game.new_guest = new_guest


def install_auto_eat(Game):
    """1.0.0.3.9 (kullanıcı 17:27): Alet ve İhtiyaç'taki yemek/su, açlık/susuzluk oyuncunun seçtiği yüzdenin
    (varsayılan %80) altına inince kendiliğinden tüketilir; %95 ve üstünde hiç tüketilmez."""
    from .. import v1038_kit as K
    if getattr(Game, "_v1039_auto_eat", False) or not hasattr(Game, "_kit_tick"):
        return
    Game._v1039_auto_eat = True
    _tick = Game._kit_tick

    def _kit_tick(self, dt):
        old = K.AUTO_EAT_BELOW
        try:
            K.AUTO_EAT_BELOW = float(min(self.auto_eat_at(), C.FULL_LEVEL))      # 1.0.0.4.3: üstünde yemek zaten reddedilir
        except Exception:
            K.AUTO_EAT_BELOW = float(AUTO_EAT_DEFAULT)
        try:
            return _tick(self, dt)
        finally:
            K.AUTO_EAT_BELOW = old
    Game._kit_tick = _kit_tick
