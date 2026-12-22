"""v1.1.0 element kombinasyonları (açık kurallar, sınırlı etki).

Bir hedefte duran durum etkisi ile gelen element birleşince tepki oluşur. Kurallar:
  * Her tepki hedef başına REACT_CD saniyede en çok bir kez (sonsuz zincir yok).
  * Tepki çarpanları toplamı en fazla MAX_MULT; tepki hasarı kritik olmaz.
  * Yayılan tepkiler (iletim, ısı şoku) en fazla 2 yakın hedefe, %50 güçle ulaşır ve yeniden tepki başlatmaz.

| Gerekli etki | Gelen | Tepki | Sonuç |
| ıslaklık | buz | Donma | ıslaklık biter, 1.5 sn donma |
| ıslaklık | yıldırım | İletim | yıldırım x1.5, 90 px içindeki 2 ıslak hedefe yayılır |
| köklenme | ateş | Tutuşma | kökler yanar, yanma gücü x2 |
| yanma | buz / donma | ateş | Isı Şoku | iki etki biter, +12 ve vuruşun %40'ı 60 px alana |
| yanma | su | Buhar | yanma söner, 50 px içindekiler 1.5 sn kör |
| lanet | ışık | Arınma Patlaması | ışık x1.6, lanet biter |
| kutsanma / ışık hedefi | karanlık | Karşıt Enerji | karanlık x1.4, kutsanma biter |
| herhangi bir element etkisi | kristal | Rezonans | kristal x1.3, o etki +1 sn |
| donma | ezici | Parçalama | x1.5, donma biter |"""

from .status import STATUS

REACT_CD = 2.5
MAX_MULT = 2.0
SPREAD_R = 90.0
SPREAD_N = 2

REACTIONS = (
    ("wet", ("ice",), "freeze_react", "Dondu!"),
    ("wet", ("lightning",), "conduct", "İletim!"),
    ("root", ("fire",), "ignite", "Tutuştu!"),
    ("burn", ("ice",), "thermal", "Isı Şoku!"),
    ("freeze", ("fire",), "thermal", "Isı Şoku!"),
    ("burn", ("water",), "steam", "Buhar!"),
    ("curse", ("light",), "purge", "Arınma!"),
    ("bless", ("dark",), "oppose", "Karşıt Enerji!"),
    ("freeze", ("blunt",), "shatter", "Parçalandı!"),
)
ELEMENTAL_STATUS = ("burn", "freeze", "slow", "poison", "shock", "root", "wet", "curse", "blind", "weaken")
REACTION_NAMES = {"freeze_react": "Donma", "conduct": "İletim", "ignite": "Tutuşma", "thermal": "Isı Şoku",
                  "steam": "Buhar", "purge": "Arınma Patlaması", "oppose": "Karşıt Enerji", "resonance": "Rezonans",
                  "shatter": "Parçalama"}


def _ready(target, rid, now):
    cds = getattr(target, "react110", None)
    if cds is None:
        cds = {}
        try:
            target.react110 = cds
        except AttributeError:
            return True
    if cds.get(rid, -99.0) > now:
        return False
    cds[rid] = now + REACT_CD
    return True


def react(target, st, parts, now, spread=True):
    """parts: {tür: miktar}. Hedefin durum kümesi st. Dönüş: (yeni parts, olaylar listesi)
    olay: (tepki_id, etiket, ek bilgi sözlüğü) — yayılma ve alan etkilerini çağıran uygular."""
    events = []
    mult_total = 1.0
    parts = dict(parts)
    for need, incoming, rid, label in REACTIONS:
        if not st.has(need):
            continue
        hit = [t for t in incoming if parts.get(t, 0) > 0]
        if not hit:
            continue
        if not _ready(target, rid, now):
            continue
        el = hit[0]
        info = {}
        if rid == "freeze_react":
            st.remove("wet")
            info["apply"] = ("freeze", 1.0, 1.5)
        elif rid == "conduct":
            m = min(1.5, MAX_MULT / mult_total)
            parts[el] *= m
            mult_total *= m
            st.remove("wet")
            if spread:
                info["spread"] = ("wet", el, parts[el] * 0.5)
        elif rid == "ignite":
            st.remove("root")
            info["apply"] = ("burn", 6.0, 4.0)
        elif rid == "thermal":
            st.remove("burn")
            st.remove("freeze")
            info["aoe"] = (60.0, 12.0 + 0.4 * sum(parts.values()), "physical")
        elif rid == "steam":
            st.remove("burn")
            info["cloud"] = (50.0, "blind", 1.5)
        elif rid == "purge":
            m = min(1.6, MAX_MULT / mult_total)
            parts[el] *= m
            mult_total *= m
            st.remove("curse")
        elif rid == "oppose":
            m = min(1.4, MAX_MULT / mult_total)
            parts[el] *= m
            mult_total *= m
            st.remove("bless")
        elif rid == "shatter":
            m = min(1.5, MAX_MULT / mult_total)
            parts[el] *= m
            mult_total *= m
            st.remove("freeze")
        events.append((rid, label, info))
    if parts.get("crystal", 0) > 0:
        present = [s for s in ELEMENTAL_STATUS if st.has(s)]
        if present and _ready(target, "resonance", now):
            m = min(1.3, MAX_MULT / mult_total)
            parts["crystal"] *= m
            st.extend(present[0], 1.0)
            events.append(("resonance", "Rezonans!", {}))
    return parts, events


def describe():
    """Büyü kitabı için kural listesi (metin)."""
    rows = []
    for need, inc, rid, label in REACTIONS:
        rows.append("%s + %s → %s" % (STATUS[need]["name"], "/".join(inc), REACTION_NAMES[rid]))
    rows.append("Element etkisi + kristal → Rezonans")
    return rows
