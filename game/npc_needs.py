"""v0.4.0 (PDF §20, §23) NPC'ye özgü ihtiyaçlar: tokluk, dinlenme ve sosyallik.

Hafif ve performanslı: yalnızca oyuncunun yakınındaki (etkin) NPC'ler her karede güncellenir; uzaktaki bir
NPC yeniden etkinleştiğinde geçen süre için rutine uygun bir değere 'yetişir' (simülasyon çalıştırılmaz).
Veri NPC'nin kayıtlı sözlüğünde durur (d["needs"], d["needs_h"]), böylece kayıt/yüklemede kendiliğinden korunur.

Etkiler:
- Rutin: acıkan NPC yemek saatini beklemeden aşçıya/meydana gider; yorgun NPC akşamüstü erken eve döner;
  yalnız kalan NPC akşam meydanda arkadaşını arar.
- Diyalog: düşük ihtiyaç selamlamaya kısa bir satır ekler ("Karnım zil çalıyor...").
- Hediye: acıkmış NPC'ye yiyecek vermek tokluğunu doldurur ve ek dostluk kazandırır."""

NEEDS = ("food", "rest", "social")
NEED_NAMES = {"food": "Tokluk", "rest": "Dinlenme", "social": "Sosyallik"}
# oyun saati başına değişim (durum -> {ihtiyaç: değişim})
DECAY = {"food": -6.0, "rest": -4.5, "social": -3.0}
RESTORE = {"eat": {"food": 45.0}, "sleep": {"rest": 14.0, "food": -2.0}, "home": {"rest": 9.0},
           "social": {"social": 16.0}, "morning": {"social": 4.0}}
LOW = 30.0
CRIT = 15.0
LINES = {"food": ["Karnım zil çalıyor, öğleni zor bekliyorum.", "Bir lokma bir şey yesem fena olmaz."],
         "rest": ["Gözlerim kapanıyor; bu gece erken yatacağım.", "Çok yoruldum, bugün iş bitmek bilmedi."],
         "social": ["Bugün kimseyle doğru dürüst konuşamadım.", "Akşam meydanda biraz sohbet etsem iyi olur."]}


def game_hours(g):
    return (getattr(g, "day", 1) - 1) * 24.0 + (getattr(g, "time", 0.0) % 1.0) * 24.0


def ensure(d, g=None):
    nd = d.get("needs")
    if not isinstance(nd, dict):
        nd = d["needs"] = {"food": 80.0, "rest": 85.0, "social": 70.0}
    for k in NEEDS:
        try:
            nd[k] = max(0.0, min(100.0, float(nd.get(k, 70.0))))
        except (TypeError, ValueError):
            nd[k] = 70.0
    if "needs_h" not in d and g is not None:
        d["needs_h"] = game_hours(g)
    return nd


def catch_up(d, g):
    """Uzakta geçen süreyi tek adımda uygular: günlük rutin ihtiyaçları ortalama düzeyde tutar."""
    nd = ensure(d, g)
    now = game_hours(g)
    last = float(d.get("needs_h", now))
    gap = now - last
    d["needs_h"] = now
    if gap <= 0.5:
        return nd
    hour = now % 24
    if gap >= 8:
        nd["food"] = 70.0 if 13 <= hour < 18 else (55.0 if hour >= 18 or hour < 6 else 75.0)
        nd["rest"] = 90.0 if 6 <= hour < 10 else max(35.0, 90.0 - (hour - 10) * 4.0) if hour >= 10 else 60.0
        nd["social"] = 75.0 if hour >= 21 or hour < 6 else 60.0
    else:
        for k in NEEDS:
            nd[k] = max(10.0, min(100.0, nd[k] + DECAY[k] * gap * 0.5))
    return nd


def step(d, state, dt_hours):
    """Etkin NPC için her karede: durumuna göre ihtiyaçları değiştirir."""
    nd = d.get("needs")
    if not isinstance(nd, dict):
        nd = ensure(d)
    gains = RESTORE.get(state, {})
    for k in NEEDS:
        v = gains.get(k)
        if v is None:
            v = DECAY[k] if state not in ("sleep",) or k != "social" else 0.0
        nd[k] = max(0.0, min(100.0, nd[k] + v * dt_hours))
    if "needs_h" in d:
        d["needs_h"] = float(d["needs_h"]) + dt_hours
    return nd


def override_target(n, hour, state, tile, lay, home):
    """İhtiyaca göre rutini değiştirir. (durum, karo) döner; değişiklik yoksa girdiyi aynen döner."""
    nd = n.d.get("needs")
    if not isinstance(nd, dict) or state in ("sleep", "ko", "patrol"):
        return state, tile
    if nd["food"] < LOW and 7 <= hour < 21 and state in ("work", "morning", "social"):
        cook = lay["work"].get("cook") if lay else None
        return "eat", cook or (lay["plaza"] if lay else tile)
    if nd["rest"] < CRIT and hour >= 15 and state in ("work", "social"):
        return "home", home
    if nd["social"] < LOW and 17 <= hour < 22 and state in ("work", "home"):
        return "social", lay["plaza"] if lay else tile
    return state, tile


def lowest(d):
    nd = d.get("needs")
    if not isinstance(nd, dict):
        return None, 100.0
    k = min(NEEDS, key=lambda x: nd.get(x, 100.0))
    return k, nd.get(k, 100.0)


def need_line(d, rng):
    k, v = lowest(d)
    if k is None or v >= LOW:
        return None
    return rng.choice(LINES[k])


def feed(d, item_def):
    """Acıkmış NPC'ye yiyecek: tokluk artar. Ek dostluk puanı döner (0 = aç değildi)."""
    nd = ensure(d)
    food = float(item_def.get("food", 0) or 0)
    if food <= 0 or item_def.get("poison"):
        return 0.0
    hungry = nd["food"] < 60
    nd["food"] = min(100.0, nd["food"] + max(15.0, food * 1.5))
    return 4.0 if hungry else 0.0


def summary(d):
    """Arayüz için: [(ad, değer 0–100)]."""
    nd = ensure(d)
    return [(NEED_NAMES[k], int(nd[k])) for k in NEEDS]
