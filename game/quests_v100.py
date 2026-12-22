"""v1.0.0.3.5 (v1.0.0 Final PDF §10): yeni görev türleri ve köylerin mevsimsel etkinliklere katılımı.

Görev sözlükleri npcs.make_quest ile aynı biçimdedir (id, npc, vid, cat, type, title, n, prog, target, desc, reward)
ve village_life'in kabul/ilerleme/teslim akışını kullanır. Yeni türler:
  dig        Arkeoloji: kazı alanlarında n eser çıkar (record_artifact olayı)
  collect    Koleksiyon: bir koleksiyon setinin n farklı parçasını çantada getir (ilerleme = sahip olunan farklı parça)
  village    Köy gelişimi: köyün projesine n malzeme bağışla (donate olayı)
  event      Dünya olayı: bugün süren mevsimsel etkinliğe n kez katıl (event_participate olayı)
"""

import math

# koleksiyon setleri: kimlik -> (ad, parçalar)
COLLECTIONS = {
    "gems": ("Değerli Taşlar", ("ruby", "sapphire", "emerald", "amethyst", "diamond")),
    "ores": ("Maden Cevherleri", ("copper_ore", "tin_ore", "iron_ore", "silver_ore", "gold_ore", "crystal_ore")),
    "forage": ("Orman Hazinesi", ("berry", "mushroom", "acorn", "flower", "moss", "glow_mushroom")),
    "relics": ("Antik Emanetler", ("ancient_coin", "relic", "pottery_shard", "old_pottery", "stone_idol",
                                   "inscribed_tablet")),
    "fish": ("Balık Koleksiyonu", ("raw_fish", "fish_crystal_fish")),
}
COLLECTION_MIN = 3

# meslek -> yeni görev kategorileri (npcs.PROFS anahtarları; bilinmeyen meslek: genel havuz)
PROF_KINDS = {
    "scholar": ("dig", "collect"), "elder": ("village", "event"), "merchant": ("collect", "event"),
    "farmer": ("village", "event"), "miner": ("collect", "dig"), "hunter": ("event",), "builder": ("village",),
    "ash_guide": ("dig",), "glow_sage": ("collect", "dig"),
}
GENERAL = ("dig", "collect", "village", "event")
CHANCE = 0.3          # bir köylünün günlük görevinin yeni türlerden olma olasılığı


def _items():
    from .items import ITEMS
    return ITEMS


def collection_progress(inventory, cid):
    """Çantadaki farklı set parçası sayısı."""
    name, parts = COLLECTIONS[cid]
    return sum(1 for it in parts if inventory.count(it) > 0)


def make_v100_quest(g, npc, lay, rng, kind=None):
    """Yeni türden bir görev; uygun değilse None (npcs.make_quest kendi havuzuna döner)."""
    items = _items()
    kinds = PROF_KINDS.get(getattr(npc, "prof", ""), GENERAL)
    kind = kind or rng.choice(kinds)
    vid = npc.d.get("vid") if hasattr(npc, "d") else None
    q = {"id": "q%d" % int(rng.random() * 1e9), "npc": npc.id, "vid": vid, "cat": "v100_" + kind, "type": kind,
         "n": 1, "prog": 0, "target": None}
    if kind == "dig":
        q["title"] = "Kazı Ekibi"
        q["n"] = rng.randint(1, 3)
        q["desc"] = "Bir kazı alanında %d tarihî eser çıkar. Kazı alanları haritada kürek işaretiyle görünür." % q["n"]
        coins = 25 * q["n"]
    elif kind == "collect":
        cid = rng.choice(sorted(COLLECTIONS))
        name, parts = COLLECTIONS[cid]
        parts = [p for p in parts if p in items]
        if len(parts) < COLLECTION_MIN:
            return None
        q["target"] = cid
        q["n"] = min(len(parts), rng.randint(COLLECTION_MIN, max(COLLECTION_MIN, len(parts) - 1)))
        q["title"] = "Koleksiyon: %s" % name
        q["desc"] = "%s setinden %d farklı parçayı çantanda getir (%s)." % (
            name, q["n"], ", ".join(items[p]["name"] for p in parts))
        coins = 18 * q["n"]
    elif kind == "village":
        st = (getattr(g, "vstates", {}) or {}).get(vid) or {}
        proj = st.get("project") or {}
        missing = [(it, v[0] - v[1]) for it, v in proj.items() if v[1] < v[0] and it in items]
        if not missing:
            return None
        it, left = rng.choice(missing)
        q["target"] = it
        q["n"] = max(1, min(left, rng.randint(4, 12)))
        q["title"] = "Köyü Geliştir"
        q["desc"] = "Köyün projesine %d %s bağışla (köy panosu > Proje)." % (q["n"], items[it]["name"])
        coins = 6 * q["n"]
    elif kind == "event":
        from .seasons import EVENTS
        e = g.event_id() if hasattr(g, "event_id") else None
        if not e:
            return None
        q["target"] = e
        q["n"] = rng.randint(2, 4)
        q["title"] = "Şenliğe Katıl: %s" % EVENTS[e]["name"]
        q["desc"] = "%s sürerken etkinliğe %d kez katıl: %s" % (EVENTS[e]["name"], q["n"], EVENTS[e]["desc"])
        q["day"] = getattr(g, "day", 0)
        coins = 20 + 8 * q["n"]
    else:
        return None
    q["reward"] = {"coin": int(min(160, coins)), "friend": 12, "vp": 14 if kind in ("village", "event") else 10}
    if kind == "dig" and rng.random() < 0.4:
        q["reward"]["items"] = {"brush": 1} if "brush" in items else {}
    return q


def maybe_v100_quest(g, npc, lay, rng):
    if rng.random() >= CHANCE:
        return None
    try:
        return make_v100_quest(g, npc, lay, rng)
    except (KeyError, AttributeError, ValueError, IndexError):
        return None


def quest_progress(g, q):
    """village_life.quest_progress için: yeni türler. None = bu modülün türü değil."""
    t = q.get("type")
    if t == "collect":
        return min(q["n"], collection_progress(g.inventory, q["target"]))
    if t in ("dig", "village", "event"):
        return min(q["n"], q.get("prog", 0))
    return None


def expired(g, q):
    """Etkinlik görevleri etkinlik bitince düşer."""
    if q.get("type") != "event":
        return False
    return (g.event_id() if hasattr(g, "event_id") else None) != q.get("target")


# ------------------------------------------------------------------ köylerin mevsimsel etkinliklere katılımı
VILLAGE_EVENT_ACTS = {
    "bloom": ("Köy meydanı çiçeklerle süslendi; çiçekçi tezgâhı açıldı.", {"sell_flower": 1.5, "mood": 4}),
    "harvest_fest": ("Hasat tezgâhları kuruldu; köylüler ürünleri iki kat fiyata alıyor.", {"sell_crops": 2.0,
                                                                                         "mood": 6}),
    "winter_fest": ("Fenerler yandı; köylüler sıcak çorba ve hediye dağıtıyor.", {"gift": 1.0, "mood": 6, "warm": 1}),
    "migration": ("Avcılar sürüleri izlemeye çıktı; et ve deri fiyatı düştü.", {"buy_meat": 0.8, "mood": 2}),
    "fish_season": ("Balıkçılar iskelede yarışıyor; balık fiyatı yükseldi.", {"sell_fish": 1.4, "mood": 3}),
    "rare_sighting": ("Köylüler nadir canlıyı konuşuyor; kâşifler bilgi satıyor.", {"mood": 2}),
    "meteor": ("Köylüler gece gökyüzünü seyrediyor; yıldız taşı alan tüccar geldi.", {"sell_starstone": 1.6,
                                                                                     "mood": 5}),
    "crystal_bloom": ("Kristal avcıları dağlara çıktı; kristal fiyatı yükseldi.", {"sell_crystal": 1.4, "mood": 3}),
}


def village_event(g, vid=None):
    """Bugünkü etkinlikte köylerin yaptığı: (açıklama, etkiler) ya da None."""
    e = g.event_id() if hasattr(g, "event_id") else None
    return VILLAGE_EVENT_ACTS.get(e) if e else None


def village_price_mult(g, item_id):
    """Köy ticaretinde etkinlik çarpanı (satış). Etkinlik yoksa 1.0."""
    ve = village_event(g)
    if not ve:
        return 1.0
    fx = ve[1]
    items = _items()
    it = items.get(item_id, {})
    if "sell_crops" in fx and it.get("cat") == "food" and it.get("crop", item_id in _CROPS):
        return fx["sell_crops"]
    if "sell_fish" in fx and "fish" in item_id:
        return fx["sell_fish"]
    if "sell_flower" in fx and item_id == "flower":
        return fx["sell_flower"]
    if "sell_starstone" in fx and item_id in ("starstone", "star_fragment", "meteor_shard"):
        return fx["sell_starstone"]
    if "sell_crystal" in fx and "crystal" in item_id:
        return fx["sell_crystal"]
    return 1.0


_CROPS = {"corn", "carrot", "tomato", "strawberry", "blueberry", "grape", "watermelon", "melon", "onion", "potato",
          "wheat", "pumpkin", "cabbage"}


def village_mood_bonus(g):
    ve = village_event(g)
    return ve[1].get("mood", 0) if ve else 0


def event_sell(e):
    """npcs.EVENT_SELL için (çarpan, eşyalar): Hasat Şenliği dışındaki etkinliklerde köy tüccarları."""
    items = _items()
    if isinstance(e, dict):
        e = e.get("kind") or e.get("id")
    fx = VILLAGE_EVENT_ACTS.get(e, (None, {}))[1] if isinstance(e, str) else {}
    if "sell_fish" in fx:
        return fx["sell_fish"], frozenset(i for i in items if "fish" in i and items[i].get("cat") in ("food", "resource"))
    if "sell_starstone" in fx:
        return fx["sell_starstone"], frozenset(i for i in ("starstone", "star_fragment", "meteor_shard") if i in items)
    if "sell_crystal" in fx:
        return fx["sell_crystal"], frozenset(i for i in ("crystal_shard", "crystal_ore", "refined_crystal") if i in items)
    if "sell_flower" in fx:
        return fx["sell_flower"], frozenset(i for i in ("flower", "honey") if i in items)
    return 1.0, frozenset()
