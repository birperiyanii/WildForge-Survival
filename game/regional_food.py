"""v0.5.0 (PDF §11) bölgesel yemek kültürü: NPC görevleri ve ticaretle bağlantı.

- Her köyün biyomu bir yemek bölgesine bağlanır (orman, çöl, kar, bataklık, tropikal, volkanik, mantar).
- Köyün aşçısı, tüccarı, çiftçisi, balıkçısı ve avcısı o bölgenin geleneksel yemeğini isteyen görevler verir
  ("Geleneksel Lezzet"): yemeği pişirip getirmek gerekir; ödül sikke + baharat ve köye katkıdır.
- Köy aşçısı her gün bölgesinin yemeğinden bir tane satar (ilk tadım günlüğe ve başarıma yazılır).
- Görev, mevcut 'bring' görev türünü kullanır: ilerleme, teslim ve kayıt sistemi aynen çalışır."""

REGION_OF_BIOME = {
    "green_forest": "forest", "dense_forest": "forest", "autumn_forest": "forest", "ancient_forest": "forest",
    "meadow": "forest", "blossom_valley": "forest", "waterfall_valley": "forest", "rocky_mountains": "snow",
    "desert": "desert", "savanna": "desert", "red_canyon": "desert", "snowy_forest": "snow",
    "snowy_mountains": "snow", "tundra": "snow", "swamp": "swamp", "deep_mire": "swamp",
    "tropical_forest": "tropical", "coral_shores": "tropical", "volcanic": "volcanic", "ashlands": "volcanic",
    "mushroom_forest": "mushroom", "luminous_forest": "mushroom",
}
REGION_NAMES = {"forest": "orman", "desert": "çöl", "snow": "karlı dağ", "swamp": "bataklık", "tropical": "tropikal",
                "volcanic": "volkanik", "mushroom": "mantar ormanı"}
QUEST_PROFS = ("cook", "merchant", "farmer", "fisher", "hunter")


def dishes_of(region):
    from .items import ITEMS
    return sorted(k for k, d in ITEMS.items() if d.get("dish") and d.get("region") == region)


def village_region(lay):
    v = (lay or {}).get("v") or {}
    return REGION_OF_BIOME.get(v.get("biome"))


def regional_quest(npc, lay, rng):
    """Köyün bölgesel yemeğini isteyen görev (ya da uygun yemek yoksa None)."""
    from .items import ITEMS
    region = village_region(lay)
    pool = dishes_of(region) if region else []
    if not pool:
        return None
    t = rng.choice(pool)
    n = 1 if ITEMS[t].get("value", 10) >= 14 else 2
    val = int(ITEMS[t].get("value", 10))
    return {"id": "q%d" % int(rng.random() * 1e9), "npc": npc.id, "vid": npc.d["vid"], "cat": "cook",
            "type": "bring", "title": "Geleneksel Lezzet", "n": n, "prog": 0, "target": t, "regional": region,
            "desc": "%s, %s mutfağının geleneksel yemeği %s istiyor: pişir ve %d tane getir." % (
                npc.name, REGION_NAMES.get(region, region), ITEMS[t]["name"], n),
            "reward": {"coin": min(120, val * n * 3 + 10), "friend": 14, "vp": 16,
                       "items": {"spice_mix": 1} if "spice_mix" in ITEMS else {}}}


def maybe_regional_quest(npc, lay, rng, chance=0.3):
    if npc.prof not in QUEST_PROFS or rng.random() >= chance:
        return None
    return regional_quest(npc, lay, rng)


def add_regional_stock(npc_d, lay):
    """Köy aşçısının günlük stoğuna bölgenin yemeğinden bir tane ekler (stok yeni yenilendiyse)."""
    if npc_d.get("prof") != "cook" or npc_d.get("stock") is None:
        return
    region = village_region(lay)
    pool = dishes_of(region) if region else []
    if not pool:
        return
    from .npcs import PRICE
    it = pool[int(npc_d.get("bday", 0)) % len(pool)]
    if it not in PRICE or any(s[0] == it for s in npc_d["stock"]):
        return
    npc_d["stock"].append([it, 1])
