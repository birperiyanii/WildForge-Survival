"""v1.0.0 Genetik çeşitlilik ve kalıtım (oyuncunun gözlemleyebileceği basit bir sistem).

Hayvanlar: boyut, hız, dayanıklılık, ürün verimi, soğuğa uyum, sıcağa uyum (0,70–1,35). Yabani bireyler
türün ortalaması çevresinde küçük farklarla doğar. Yavru her özellikte iki ebeveynin ortalamasını alır, üstüne
küçük bir doğal sapma eklenir; %4 olasılıkla bir özellik belirgin biçimde değişir (nadir varyant). Renk/kürk
görünümü mevcut varyant sistemidir ve ebeveynlerden birinden geçer. Soğuk/sıcak biyomlarda doğan yavrular o
iklime biraz daha uyumlu olur (çevreye uyum).

Bitkiler: her ürün türü için oyuncunun bir "tohum soyu" vardır (büyüme hızı, ürün miktarı, ürün boyutu,
hastalık, kuraklık ve soğuk dayanımı). Hasat edilen bitkinin özellikleri tohum soyuna geçer (ebeveyn bitki),
küçük sapmalarla; zor koşullarda (kuraklık, soğuk) yetişip hasat edilen bitkiler o dayanımı biraz artırır.
Karmaşık bilimsel genetik yoktur."""

ANIMAL_TRAITS = (("size", "Boyut"), ("speed", "Hız"), ("hardy", "Dayanıklılık"), ("yield", "Ürün verimi"),
                 ("cold", "Soğuğa uyum"), ("heat", "Sıcağa uyum"),
                 # v1.0.0.3.8 (PDF v1.0.0 §6.2): davranış genleri. Cesaret: yaralanınca daha kısa kaçar, avcıysa
                 # can azken daha geç kaçar. Sakinlik: oyuncuyu daha yakından fark edip ürker (düşükse uzaktan),
                 # evcilleştirme daha hızlı ilerler.
                 ("brave", "Cesaret"), ("calm", "Sakinlik"))


def behavior(a, key):
    """Canlının davranış geni (yoksa 1.0)."""
    return (getattr(a, "genes", None) or {}).get(key, 1.0)
PLANT_TRAITS = (("grow", "Büyüme hızı"), ("amount", "Ürün miktarı"), ("fruit", "Ürün boyutu"),
                ("disease", "Hastalık dayanımı"), ("drought", "Kuraklık dayanımı"), ("cold", "Soğuk dayanımı"))
LO, HI = 0.70, 1.35
MUTATION = 0.04


def _clamp(v):
    return round(max(LO, min(HI, v)), 3)


BEHAVIOR_KEYS = ("brave", "calm")
PHYS_TRAITS = tuple(t for t in ANIMAL_TRAITS if t[0] not in BEHAVIOR_KEYS)


def _side_rng(values):
    """v1.0.0.3.8: davranış genleri ayrı bir zarla çekilir; dünyanın ana zar sırası (ve eski tohumlarla aynı
    dünya) değişmez. Zarın tohumu fiziksel genlerden gelir, bu yüzden sonuç yine belirlenimlidir."""
    import random as _r
    return _r.Random(hash(tuple(sorted(values.items()))) & 0xFFFFFFFF)


def wild_genes(rng, climate=None):
    g = {k: _clamp(rng.gauss(1.0, 0.06)) for k, _ in PHYS_TRAITS}
    side = _side_rng(g)
    for k in BEHAVIOR_KEYS:
        g[k] = _clamp(side.gauss(1.0, 0.08))
    if climate == "cold":
        g["cold"] = _clamp(g["cold"] + 0.08)
    elif climate in ("hot", "dry"):
        g["heat"] = _clamp(g["heat"] + 0.08)
    return g


def inherit(a, b, rng, traits=ANIMAL_TRAITS, climate=None):
    """İki ebeveynin ortalaması + küçük sapma; nadiren belirgin değişim. (yeni genler, nadir mi)"""
    a = a or {}
    b = b or a
    out = {}
    phys = PHYS_TRAITS if traits is ANIMAL_TRAITS else traits
    for k, _ in phys:
        out[k] = _clamp((a.get(k, 1.0) + b.get(k, 1.0)) / 2.0 + rng.gauss(0.0, 0.025))
    if traits is ANIMAL_TRAITS:                     # davranış genleri ana zarı tüketmeden kalıtılır
        side = _side_rng(out)
        for k in BEHAVIOR_KEYS:
            out[k] = _clamp((a.get(k, 1.0) + b.get(k, 1.0)) / 2.0 + side.gauss(0.0, 0.03))
    rare = False
    if rng.random() < MUTATION:
        k = rng.choice([t for t, _ in phys])
        out[k] = _clamp(out[k] + rng.choice((-1, 1)) * rng.uniform(0.12, 0.22))
        rare = True
    if climate == "cold" and "cold" in out:
        out["cold"] = _clamp(out["cold"] + 0.02)
    elif climate in ("hot", "dry") and "heat" in out:
        out["heat"] = _clamp(out["heat"] + 0.02)
    return out, rare


def apply_animal(a):
    """Genlerin canlıya etkisi: can (boyut + dayanıklılık), hız, çizim ölçeği."""
    g = getattr(a, "genes", None)
    if not g:
        return
    a.hp *= g.get("size", 1.0) * 0.5 + g.get("hardy", 1.0) * 0.5
    a.speed_k = getattr(a, "speed_k", 1.0) * g.get("speed", 1.0)
    a.size_k = 0.85 + 0.15 * g.get("size", 1.0) / 1.0


def grade(v):
    if v >= 1.15:
        return "çok yüksek"
    if v >= 1.05:
        return "yüksek"
    if v > 0.95:
        return "normal"
    if v > 0.85:
        return "düşük"
    return "çok düşük"


def describe(genes, traits=ANIMAL_TRAITS):
    if not genes:
        return ""
    return ", ".join("%s %s" % (nm, grade(genes.get(k, 1.0))) for k, nm in traits)


def notable(genes, traits=ANIMAL_TRAITS):
    """Ortalamadan belirgin sapan özellikler (kısa etiket)."""
    if not genes:
        return ""
    out = [("%s %s" % (nm, grade(genes[k]))) for k, nm in traits if abs(genes.get(k, 1.0) - 1.0) >= 0.08]
    return ", ".join(out)


# ---------------------------------------------------------------- bitkiler: oyuncunun tohum soyları
def plant_genes(store, crop):
    """Bu ürün için mevcut tohum soyu (yoksa varsayılan)."""
    g = store.get(crop)
    if g is None:
        g = {k: 1.0 for k, _ in PLANT_TRAITS}
        store[crop] = g
    return g


def plant_harvested(store, crop, plant, rng, stress=()):
    """Hasat edilen bitkinin özellikleri soyun yeni nesline geçer (ebeveyn bitki + küçük sapma)."""
    cur = plant_genes(store, crop)
    child, rare = inherit(plant or cur, cur, rng, PLANT_TRAITS)
    for s in stress:                                 # zor koşulda yetişen bitki o dayanımı biraz kazanır
        if s in child:
            child[s] = _clamp(child[s] + 0.03)
    store[crop] = child
    return child, rare
