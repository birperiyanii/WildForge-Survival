"""v1.1.0 hasar ve direnç sistemi.

Hasar türleri: fiziksel (genel, kesici, delici, ezici) ve sekiz element (ateş, buz, yıldırım, su, doğa, ışık,
karanlık, kristal). Eski "energy" (asa enerjisi) türü korunur; direnç açısından kristal sayılır.

Direnç kuralları (tek yerden):
  * Her direnç -0.50 (zayıflık) ile +0.75 (tavan) arasına kırpılır: sınırsız birikme yoktur.
  * Ekipmandan gelen element dirençlerinin toplamı da ayrı bir tavanla sınırlanır (RES_GEAR_CAP).
  * Eski çevresel dirençler sayılır: res_heat ateşe, res_cold buza %50 katkı verir.
  * Fiziksel hasar önce düz zırh puanıyla (armor), sonra yüzde dirençle azalır; element hasarı yalnızca dirençle."""

PHYS = ("physical", "slash", "pierce", "blunt")
ELEMS = ("fire", "ice", "lightning", "water", "nature", "light", "dark", "crystal",
         "earth", "wind", "spirit", "toxin", "arcane")      # 1.0.0.4: Toprak, Rüzgâr, Ruh, Zehir, Enerji
# 1.0.0.4 öncesi canlıların yeni elementlere direnci yazılı değildir: en yakın eski elementinki sayılır
FALLBACK = {"toxin": "nature", "arcane": "crystal", "spirit": "dark"}
ALL_TYPES = PHYS + ELEMS
LEGACY = {"energy": "crystal", "poison": "nature", "heat": "fire", "cold": "ice"}

TYPE_NAMES = {
    "physical": "Fiziksel", "slash": "Kesici", "pierce": "Delici", "blunt": "Ezici", "fire": "Ateş", "ice": "Buz",
    "lightning": "Yıldırım", "water": "Su", "nature": "Doğa", "light": "Işık", "dark": "Karanlık",
    "crystal": "Kristal", "energy": "Enerji", "earth": "Toprak", "wind": "Rüzgâr", "spirit": "Ruh", "toxin": "Zehir",
    "arcane": "Enerji",
}
RES_NAMES = {
    "res_phys": "Fiziksel direnç", "res_fire": "Ateş direnci", "res_ice": "Buz direnci",
    "res_lightning": "Yıldırım direnci", "res_water": "Su direnci", "res_nature": "Doğa direnci",
    "res_light": "Işık direnci", "res_dark": "Karanlık direnci", "res_crystal": "Kristal direnci",
    "res_earth": "Toprak direnci", "res_wind": "Rüzgâr direnci", "res_spirit": "Ruh direnci",
    "res_toxin": "Zehir direnci", "res_arcane": "Enerji direnci",
}
RES_KEYS = tuple(RES_NAMES)
COLORS = {
    "physical": (0.85, 0.85, 0.85), "slash": (0.9, 0.9, 0.9), "pierce": (0.8, 0.85, 0.9), "blunt": (0.8, 0.7, 0.6),
    "fire": (1.0, 0.45, 0.15), "ice": (0.55, 0.85, 1.0), "lightning": (1.0, 0.95, 0.35), "water": (0.25, 0.55, 1.0),
    "nature": (0.4, 0.85, 0.3), "light": (1.0, 0.95, 0.75), "dark": (0.55, 0.3, 0.75), "crystal": (0.75, 0.55, 1.0),
    "energy": (0.6, 0.8, 1.0), "earth": (0.80, 0.60, 0.36), "wind": (0.72, 0.95, 0.82), "spirit": (0.62, 0.92, 0.95),
    "toxin": (0.62, 0.85, 0.15), "arcane": (0.98, 0.62, 0.95),
}
HEX = {k: "%02x%02x%02x" % tuple(int(c * 255) for c in v) for k, v in COLORS.items()}
OPPOSITE = {"fire": "ice", "ice": "fire", "light": "dark", "dark": "light", "water": "fire", "nature": "fire",
            "lightning": "water", "crystal": "blunt",
            "earth": "wind", "wind": "earth", "spirit": "light", "toxin": "fire", "arcane": "dark"}

RES_CAP = 0.75
RES_FLOOR = -0.5
RES_GEAR_CAP = 0.6          # ekipman + rün + set + iksir toplamı bu değeri geçemez (tavanın altında)


def norm(dtype):
    return LEGACY.get(dtype, dtype)


def res_key(dtype):
    d = norm(dtype)
    if d in PHYS:
        return "res_phys"
    if d in ELEMS:
        return "res_" + d
    return None


def clamp_res(v):
    return max(RES_FLOOR, min(RES_CAP, v))


def mitigate(amount, res):
    """Yüzde direnç uygular (negatif direnç = zayıflık, hasar artar)."""
    return amount * (1.0 - clamp_res(res))


def player_res(stat, dtype):
    """Oyuncunun bir hasar türüne direnci. stat(key) -> ekipman/iksir/durum toplamı (CombatMixin.stat)."""
    key = res_key(dtype)
    if key is None:
        return 0.0
    v = stat(key)
    d = norm(dtype)
    if d == "fire":
        v += 0.5 * stat("res_heat")
    elif d == "ice":
        v += 0.5 * stat("res_cold")
    elif d == "nature":
        v += 0.3 * stat("res_poison")
    elif d == "toxin":
        v += stat("res_poison")
    return min(RES_GEAR_CAP, v)


def parts_of(st):
    """Saldırı istatistiğinden {tür: miktar}. st["damage"] fiziksel kısım (st["dtype"]), st["elem"] ek parçalar.
    Saf büyü saldırılarında dtype bir elementtir."""
    out = {}
    base = float(st.get("damage", 0) or 0)
    if base > 0:
        out[norm(st.get("dtype", "physical"))] = base
    for k, v in (st.get("elem") or {}).items():
        if v > 0:
            k = norm(k)
            out[k] = out.get(k, 0.0) + float(v)
    return out


def target_res(target, dtype):
    """Düşman/boss direnci: profil (v110 enemies) + eski 'weak' çarpanları (çarpan 1.6 → direnç -0.6)."""
    d = norm(dtype)
    prof = getattr(target, "res110", None)
    r = 0.0
    if prof:
        r += prof[d] if d in prof else prof.get(FALLBACK.get(d), 0.0)
        if d in PHYS and d != "physical":
            r += prof.get("physical", 0.0) * 0.5
    spec = getattr(target, "spec", None) or {}
    w = spec.get("weak", {})
    if d in w:
        r += 1.0 - w[d]
    elif dtype in w:
        r += 1.0 - w[dtype]
    st = getattr(target, "st110", None)
    if st is not None:
        r -= st.dmg_taken_bonus()
    return clamp_res(r)


def describe_res(res):
    """Arayüz için: [(ad, yüzde, renk)] — sıfır olmayanlar."""
    out = []
    for k in RES_KEYS:
        v = res.get(k, 0)
        if abs(v) >= 0.005:
            el = k[4:] if k != "res_phys" else "physical"
            out.append((RES_NAMES[k], int(round(v * 100)), HEX.get(el, "ffffff")))
    return out
