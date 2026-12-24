"""v1.0.0.3.7 — PDF v1.2.3 "Yerleşimlerin Yükselişi": yerleşim kurma, gelişim kademeleri, yapılar, NPC göçü ve
meslekleri, yerleşim ekonomisi ve deposu, itibar, talepler, güvenlik ve tehditler, dinamik olaylar.

Tasarım:
- İki tür yerleşim vardır: oyuncunun Yerleşim Sancağı ile kurduğu yerleşimler ("S1", "S2"...) ve dünyada seed ile
  oluşan köyler (kimliği köyün vid'i, ör. "3:-2"). Köyler mevcut sistemle (game/village_life.py) yaşamaya devam
  eder; bu modül onlara kademe, yeni yapılar, depo, itibar, talep ve tehdit katmanı ekler.
- Oyuncu yerleşimleri mevcut köy altyapısını kullanır: durum sözlüğü self.vstates'te, NPC'ler self.npcs'te
  durur (kayıt/yükleme, rutin, konuşma ve ticaret kendiliğinden çalışır); yerleşim planı (lay) yapılardan kurulur.
- Yapılar dünyada "s_bld" (görünen) + "s_block" (ayak izi) nesneleridir; kayda yerleştirilmiş nesne olarak yazılır.
- Simülasyon günde bir çalışır (üretim, tüketim, göç, olay, tehdit); uzaktaki yerleşimler yaklaşınca geçen günleri
  en çok 7 gün telafi eder. NPC'ler yalnız oyuncu yakınken adım adım güncellenir."""

import math
import random

from ..config import TILE
from ..items import ITEMS

# v1.0.0.3.8: kayıp yadigâr görevi eşyası artık baştan kayıtlı (eskiden görev çıkınca "quest" gibi tanımsız bir
# kategoriyle ekleniyordu; testler sıraya göre kırılıyordu). İkonu onaylı 16x16 tarzında: icon_heirloom.png.
ITEMS.setdefault("heirloom", {"name": "Aile Yadigârı", "cat": "other", "stack": 1, "quest_item": True,
                              "desc": "Bir yerleşimin kayıp yadigârı. Sahibine geri götür."})

# --------------------------------------------------------------------------------------------- kademeler
TIERS = {1: "Kamp", 2: "Küçük Yerleşim", 3: "Köy", 4: "Gelişmiş Köy", 5: "Kasaba", 6: "Büyük Yerleşim"}
# kademe -> koşullar (konut kapasitesi, yerleşik, üretim yapısı, gerekli yapılar, güvenlik, depo eşyası, itibar)
TIER_REQ = {
    2: {"housing": 4, "residents": 2, "prod": 0, "need": ["depot"], "security": 0, "stored": 20, "rep": 0},
    3: {"housing": 8, "residents": 5, "prod": 2, "need": ["well", "market"], "security": 15, "stored": 60, "rep": 0},
    4: {"housing": 14, "residents": 9, "prod": 4, "need": ["clinic", "canteen"], "security": 35, "stored": 150,
        "rep": 1},
    5: {"housing": 22, "residents": 14, "prod": 6, "need": ["inn", "library", "school"], "security": 55,
        "stored": 300, "rep": 2},
    6: {"housing": 32, "residents": 20, "prod": 8, "need": ["museum", "meeting", "defense_tower", "entrance_gate"],
        "security": 75, "stored": 500, "rep": 3},
}
RADIUS = {1: 9, 2: 11, 3: 13, 4: 15, 5: 18, 6: 22}          # yerleşim sınırı (karo)
MIN_SPACING = 46                                              # yerleşimler arası en kısa mesafe (karo)
FOUND_RANGE = 40

# --------------------------------------------------------------------------------------------- yapılar
# base: görsel tabanı · emb: üstündeki simge (eşya ikonu) · cap: konut kapasitesi · job: çalışan meslek
# store: depo kapasitesi · defense: güvenlik puanı · svc: hizmet · tier: en düşük kademe · rep: gereken itibar
B = {}


def _b(bid, name, cat, foot, cost, base, emb=None, tier=1, **kw):
    B[bid] = dict({"name": name, "cat": cat, "foot": foot, "cost": cost, "base": base, "emb": emb, "tier": tier,
                   "cap": 0, "job": None, "store": 0, "defense": 0, "svc": None, "rep": 0, "desc": ""}, **kw)


# Konutlar (8)
_b("small_house", "Küçük Ev", "home", (3, 2), {"wood": 20, "stone": 6}, "house", cap=2,
   desc="İki kişilik basit ev.")
_b("medium_house", "Orta Ev", "home", (3, 2), {"wood": 30, "stone": 12, "rope": 2}, "house", tier=2, cap=3,
   desc="Üç kişilik, daha ferah ev.")
_b("large_house", "Büyük Ev", "home", (3, 2), {"wood": 40, "stone": 24, "rope": 4}, "house2", tier=3, cap=5,
   desc="Beş kişilik geniş ev; yaşam koşulları iyidir.")
_b("family_house", "Aile Evi", "home", (3, 2), {"wood": 34, "stone": 16, "cloth": 2}, "house2", tier=2, cap=4,
   svc="family", desc="Aileler bir arada yaşar; yeni nüfus daha kolay gelir.")
_b("specialist_house", "Uzman Konutu", "home", (3, 2), {"wood": 30, "stone": 20, "iron_ingot": 2}, "house2",
   emb="book", tier=3, cap=2, rep=2, svc="specialist", desc="Simyacı, kütüphaneci, arkeolog gibi uzmanları çeker.")
_b("work_house", "Atölyeli Ev", "home", (3, 2), {"wood": 28, "stone": 10, "rope": 2}, "house", emb="hammer",
   tier=2, cap=2, svc="workhome", desc="Zanaatkâr ailesinin evi; içinde küçük bir atölye vardır.")
_b("guesthouse", "Misafirhane", "home", (3, 2), {"wood": 26, "stone": 8, "cloth": 2}, "house", emb="bed",
   tier=2, svc="guest", desc="Gezgin tüccarlar ve ziyaretçiler konaklar; tüccar ziyaretleri artar.")
_b("lodge", "Konaklama Hanı", "home", (3, 2), {"wood": 40, "stone": 20, "cloth": 4}, "house2", emb="bed",
   tier=4, cap=2, svc="lodge", desc="Kervanlar ve yolcular kalır; ticaret ve itibar kazancı artar.")
# Üretim yapıları (11)
_b("blacksmith", "Demirci Dükkânı", "prod", (3, 2), {"wood": 20, "stone": 20, "iron_ingot": 2}, "barn",
   emb="anvil", tier=1, job="smith", desc="Alet ve silah üretir; cevheri işler.")
_b("carpentry", "Marangoz Atölyesi", "prod", (3, 2), {"wood": 30, "stone": 6}, "barn", emb="workbench",
   job="carpenter", desc="Yapı malzemesi ve mobilya üretir.")
_b("tailor_shop", "Terzi Dükkânı", "prod", (3, 2), {"wood": 20, "cloth": 4, "rope": 2}, "barn", emb="cloth",
   tier=2, job="tailor", desc="Kumaş ve giysi üretir.")
_b("tannery", "Deri İşleme Atölyesi", "prod", (3, 2), {"wood": 20, "stone": 6, "hide": 3}, "barn",
   emb="leather", tier=2, job="tanner", desc="Postu deriye çevirir.")
_b("alchemy_lab", "Simya Atölyesi", "prod", (3, 2), {"wood": 18, "stone": 14, "glass_bottle": 0}, "barn",
   emb="health_potion", tier=3, job="alchemist", desc="İksir ve ilaç üretir.")
_b("bakery", "Fırın", "prod", (3, 2), {"stone": 24, "clay": 6, "wood": 10}, "barn", emb="bread", tier=1,
   job="cook", desc="Ekmek ve yemek üretir; yiyecek ihtiyacını karşılar.")
_b("mill", "Değirmen", "prod", (3, 2), {"wood": 30, "stone": 14, "rope": 4}, "barn", emb="flour", tier=2,
   job="farmer", desc="Tahılı una çevirir; çiftçi üretimini artırır.")
_b("fish_shop", "Balıkçı Dükkânı", "prod", (3, 2), {"wood": 20, "rope": 4}, "barn", emb="raw_fish",
   job="fisher", desc="Su kenarında balık üretimi.")
_b("mine_hut", "Madenci Atölyesi", "prod", (3, 2), {"wood": 20, "stone": 16, "torch": 4}, "barn",
   emb="pickaxe", job="miner", desc="Taş, kömür ve cevher çıkarır.")
_b("jewelry_shop", "Mücevher Atölyesi", "prod", (3, 2), {"wood": 16, "stone": 16, "silver_ingot": 1}, "barn",
   emb="ruby_ring", tier=4, job="jeweler", desc="Ham taşları keser, takı yapar.")
_b("masonry", "Taş İşleme Atölyesi", "prod", (3, 2), {"wood": 10, "stone": 30}, "barn", emb="stone_brick",
   tier=2, job="mason", desc="Taş tuğla ve yapı taşı üretir.")
# Ortak kullanım (11)
_b("market", "Pazar Meydanı", "common", (2, 1), {"wood": 16, "cloth": 2}, "stall", emb="coin", job="merchant",
   svc="market", desc="Yerleşimin ticaret merkezi; tüccar burada satış yapar.")
_b("depot", "Depo", "common", (3, 2), {"wood": 24, "stone": 10}, "barn", emb="chest", store=400,
   desc="Ortak depo: yerleşimin kaynakları burada tutulur.")
_b("library", "Kütüphane", "common", (3, 2), {"wood": 30, "stone": 20, "paper": 0}, "house2", emb="book",
   tier=3, job="librarian", svc="library", desc="Bilgi ve eğitim; lonca eğitimlerini ucuzlatır.")
_b("inn", "Han", "common", (3, 2), {"wood": 36, "stone": 16, "cloth": 2}, "house2", emb="cooked_meat", tier=3,
   job="cook", svc="inn", desc="Yolcular ve tüccarlar uğrar; ticaret ve mutluluk artar.")
_b("canteen", "Yemekhane", "common", (3, 2), {"wood": 24, "stone": 10}, "house", emb="vegetable_soup", tier=2,
   svc="canteen", desc="Ortak yemekler; yiyecek tüketimi azalır, mutluluk artar.")
_b("clinic", "Şifa Merkezi", "common", (3, 2), {"wood": 24, "stone": 12, "bandage": 4}, "house", emb="bandage",
   tier=2, job="healer", svc="clinic", desc="Hastalık ve yaralanmalara bakar.")
_b("meeting", "Toplantı Alanı", "common", (2, 1), {"wood": 20, "stone": 10}, "board", emb="banner", tier=3,
   svc="meeting", desc="Kararlar ve kutlamalar burada yapılır; olaylar daha sık olur.")
_b("school", "Okul", "common", (3, 2), {"wood": 30, "stone": 14}, "house2", emb="book", tier=3, svc="school",
   desc="Eğitim alanı: NPC üretimi zamanla artar.")
_b("museum", "Müze", "common", (3, 2), {"wood": 20, "stone": 40, "relic": 1}, "house2", emb="relic", tier=4,
   rep=3, svc="museum", desc="Eserler sergilenir; itibar ve ziyaretçi getirir.")
_b("garden", "Bahçe ve Park", "common", (2, 1), {"wood": 6, "flower": 6}, "garden", emb="flower", svc="garden",
   desc="Dinlenme alanı; mutluluk artar.")
_b("well", "Çeşme ve Su Kuyusu", "common", (2, 1), {"stone": 16, "wood": 4}, "well", svc="water",
   desc="Temiz su; susuzluk ve yangın riski azalır.")
# Savunma (8)
_b("palisade", "Ahşap Çit", "defense", (1, 1), {"wood": 4}, "fence", defense=1, desc="Basit sınır çiti.")
_b("stone_wall_s", "Taş Duvar", "defense", (1, 1), {"stone": 6}, "wall", tier=2, defense=2,
   desc="Sağlam savunma duvarı.")
_b("defense_tower", "Savunma Kulesi", "defense", (2, 2), {"wood": 20, "stone": 30, "arrow": 20}, "tower",
   tier=3, defense=14, job="guard", desc="Okçu kulesi; muhafız burada nöbet tutar.")
_b("watch_post", "Gözetleme Noktası", "defense", (2, 2), {"wood": 24, "rope": 2}, "tower", tier=1, defense=6,
   svc="watch", desc="Tehditler bir gün önceden haber alınır.")
_b("entrance_gate", "Giriş Kapısı", "defense", (2, 1), {"wood": 16, "stone": 10}, "gate", tier=2, defense=6,
   desc="Yerleşimin ana kapısı.")
_b("guard_post", "Koruma Noktası", "defense", (2, 1), {"wood": 14, "stone": 6, "spear": 1}, "post", emb="spear",
   tier=2, defense=8, job="guard", desc="Muhafız sayısını artırır.")
_b("defense_gate", "Savunma Kapısı", "defense", (2, 1), {"stone": 20, "iron_ingot": 2}, "gate", tier=4,
   defense=12, desc="Demir takviyeli kapı; saldırıda kapanır.")
_b("shelter", "Acil Durum Sığınağı", "defense", (3, 2), {"stone": 30, "wood": 10}, "shelter", tier=2,
   svc="shelter", defense=4, desc="Tehlike anında NPC'ler sığınağa kaçar; kayıp olmaz.")
CATS = (("home", "Konutlar"), ("prod", "Üretim"), ("common", "Ortak Alanlar"), ("defense", "Savunma"))
PROD = {k for k, v in B.items() if v["cat"] == "prod"}

# Yapı geliştirme: seviye 1 Ahşap → 2 Taş → 3 Gelişmiş (kapasite/dayanıklılık/üretim çarpanı)
LEVELS = {1: ("Ahşap", 1.0), 2: ("Taş", 1.35), 3: ("Gelişmiş", 1.7)}
UPGRADE_COST = {2: {"stone": 20, "stone_brick": 4}, 3: {"stone": 30, "iron_ingot": 2, "brick": 10}}
COLORS = {"natural": ("Doğal", (1, 1, 1, 1)), "red": ("Kırmızı", (1, 0.82, 0.8, 1)),
          "blue": ("Mavi", (0.84, 0.9, 1, 1)), "green": ("Yeşil", (0.86, 1, 0.86, 1)),
          "gold": ("Altın", (1, 0.96, 0.78, 1)), "white": ("Beyaz", (1.08, 1.08, 1.08, 1))}

# --------------------------------------------------------------------------------------------- biyom mimarisi
from ..villages import STYLE_OF, STYLES  # noqa: E402

STYLE_ARCH = {
    "wood": "Ahşap evler, doğal yollar ve bahçeler", "farm": "Tarlalar arasında ahşap çiftlik evleri",
    "tree": "Ağaç gövdelerine yaslanmış evler", "autumn": "Sonbahar renkli ahşap evler",
    "oasis": "Kumtaşı yapılar, gölgelikler ve su depoları", "cabin": "Kalın duvarlı, ocaklı karlı kulübeler",
    "mountain": "Taş temelli dağ evleri", "stilt": "Yükseltilmiş ahşap yapılar ve köprüler",
    "stone": "Isıya ve rüzgâra dayanıklı taş yapılar", "jungle": "Bitki örtülü ahşap ağaç tepesi evleri",
    "ash": "Isıya dayanıklı volkanik taş yapılar", "glow": "Organik görünümlü ışıklı mantar yapılar",
}
STONE_STYLES = {"mountain", "stone", "oasis", "ash"}
STALL_OF = {"ash": "ash", "glow": "glow", "autumn": "mushroom", "oasis": "oasis"}


def style_of_biome(biome):
    return STYLE_OF.get(biome, "wood")


def bld_sprite(btype, style, lvl=1):
    """Yapının görsel tabanı (köy görselleri biyom tarzına göre). (doku adı, ayak genişliği)."""
    spec = B[btype]
    base = spec["base"]
    stone = lvl >= 2 or style in STONE_STYLES
    if base == "house":
        return ("vh_%s_2" % style) if lvl >= 3 else ("vh_%s" % style)
    if base == "house2":
        return "vh_%s_2" % style
    if base == "barn":
        return "v_barn_stone" if stone else "v_barn_wood"
    if base == "stall":
        return "v_stall_" + STALL_OF.get(style, "wood")
    if base == "tower":
        return "v_tower_stone" if stone else "v_tower_wood"
    if base == "well":
        return "v_oasis_well" if style == "oasis" else "v_well"
    if base in ("fence", "gate"):
        return "v_fence_stone" if (stone or btype in ("stone_wall_s", "defense_gate")) else "v_fence_wood"
    if base == "wall":
        return "v_fence_stone"
    if base == "post":
        return "v_banner"
    if base == "board":
        return "v_board"
    if base == "garden":
        return "v_crop"
    if base == "shelter":
        return "vh_stone" if style != "glow" else "vh_glow"
    return "vh_wood"


# --------------------------------------------------------------------------------------------- meslekler
# Yeni NPC meslekleri (PDF v1.2.3 §8): game.npcs.PROFS'a eklenir
NEW_PROFS = {
    "tailor": {"name": "Terzi", "sells": [("cloth", 6, 1), ("rope", 4, 1)], "buys": ["fiber", "cloth", "wool"],
               "barter": [({"fiber": 6}, {"cloth": 1}, 3)], "quests": ["craft", "gather"],
               "likes": ["cloth", "flower", "berry"]},
    "tanner": {"name": "Derici", "sells": [("leather", 4, 1), ("hide", 3, 1)], "buys": ["hide", "raw_meat"],
               "barter": [({"hide": 2}, {"leather": 1}, 3)], "quests": ["hunt", "gather"],
               "likes": ["hide", "cooked_meat", "rope"]},
    "alchemist": {"name": "Simyacı", "sells": [("health_potion", 2, 1), ("antidote", 2, 1), ("herbal_remedy", 3, 1)],
                  "buys": ["flower", "moss", "poison_herb", "glow_mushroom", "mushroom"],
                  "barter": [({"flower": 3, "mushroom": 2}, {"herbal_remedy": 1}, 3)], "quests": ["gather", "special"],
                  "likes": ["glow_mushroom", "crystal_shard", "flower"]},
    "librarian": {"name": "Kütüphaneci", "sells": [("torch", 4, 1)], "buys": ["ancient_coin", "relic"],
                  "barter": [({"ancient_coin": 1}, {"torch": 4}, 2)], "quests": ["explore", "special"],
                  "likes": ["relic", "ancient_coin", "cooked_fish"]},
    "archaeologist": {"name": "Arkeolog", "sells": [("brush", 1, 1), ("ancient_coin", 2, 2)],
                      "buys": ["relic", "ancient_coin"], "barter": [({"relic": 1}, {"ancient_coin": 3}, 2)],
                      "quests": ["explore", "special"], "likes": ["relic", "ancient_coin", "boiled_water"]},
    "jeweler": {"name": "Mücevherci", "sells": [("amethyst", 1, 1), ("ruby", 1, 3)],
                "buys": ["raw_diamond", "raw_emerald", "raw_ruby", "raw_sapphire", "raw_amethyst", "gold_ingot"],
                "barter": [({"raw_amethyst": 1}, {"amethyst": 1}, 2)], "quests": ["gather", "special"],
                "likes": ["amethyst", "gold_ingot", "ruby"]},
    "mason": {"name": "Taş Ustası", "sells": [("stone", 30, 1), ("stone_brick", 10, 1)], "buys": ["stone", "clay"],
              "barter": [({"stone": 10}, {"stone_brick": 4}, 3)], "quests": ["build", "gather"],
              "likes": ["stone_brick", "cooked_meat", "clay"]},
}
NEW_STORIES = {
    "tailor": ["Kumaşa dokunmadan önce rüzgârın yönüne bakarım; iyi iplik sabırla bükülür."],
    "tanner": ["Deri işlemek kokulu bir iştir ama iyi bir eyer ömür boyu dayanır."],
    "alchemist": ["Bir şişe iksir yüz otun sabrıdır. Yanlış ölçü, zehirdir."],
    "librarian": ["Kitaplarım yerleşimin hafızası. Okumayan halk aynı hatayı iki kez yapar."],
    "archaeologist": ["Toprağın altında bizden önce yaşayanların izleri var; fırçam onları dinler."],
    "jeweler": ["Ham taşın içindeki ışığı görmek için önce yüzlerce taşı kırmak gerekir."],
    "mason": ["Taş sabırlı bir malzemedir; doğru yerden vurursan sana kendiliğinden açılır."],
}
NEW_WORK_LINES = {
    "tailor": "İplik bitmek üzere; lif getirirsen kumaş dokurum.",
    "tanner": "Post getir, sağlam deri yapayım.", "alchemist": "Mantar ve çiçek toplarsan iksir hazırlarım.",
    "librarian": "Eski bir harita buldum; kenarında garip işaretler var.",
    "archaeologist": "Kazı alanlarında fırçayla çalış; kazma eseri kırar.",
    "jeweler": "Ham taş getir; keserim, parlatırım.", "mason": "Taşın damarını izle; öyle kırılır.",
}
# Meslek -> günlük üretim (girdi: depodan harcanır) · tier: seviye çarpanı uygulanır
OUTPUT = {
    "farmer": {"out": {"wheat": 4, "carrot": 2}, "food": 6}, "hunter": {"out": {"raw_meat": 3, "hide": 1}, "food": 3},
    "fisher": {"out": {"raw_fish": 4}, "food": 4, "water": True}, "smith": {"in": {"iron_ore": 2, "coal": 1},
                                                                       "out": {"iron_ingot": 1}, "alt": {"stone": 2}},
    "carpenter": {"out": {"wood": 6}}, "miner": {"out": {"stone": 6, "coal": 2, "iron_ore": 1}},
    "merchant": {"out": {"coin": 4}}, "healer": {"in": {"flower": 1}, "out": {"bandage": 1}},
    "cook": {"in": {"raw_meat": 1}, "out": {"cooked_meat": 2}, "food": 4},
    "crafter": {"in": {"fiber": 3}, "out": {"rope": 1}}, "guard": {"out": {}},
    "tailor": {"in": {"fiber": 4}, "out": {"cloth": 1}}, "tanner": {"in": {"hide": 2}, "out": {"leather": 1}},
    "alchemist": {"in": {"mushroom": 1, "flower": 1}, "out": {"herbal_remedy": 1}},
    "librarian": {"out": {"coin": 2}}, "archaeologist": {"out": {"ancient_coin": 1}},
    "jeweler": {"in": {"raw_amethyst": 1}, "out": {"amethyst": 1}, "alt": {"coin": 3}},
    "mason": {"in": {"stone": 4}, "out": {"stone_brick": 2}},
}
FOOD_VALUE = {"wheat": 1, "carrot": 2, "berry": 1, "raw_meat": 2, "cooked_meat": 4, "raw_fish": 2, "cooked_fish": 4,
              "bread": 4, "vegetable_soup": 5, "mushroom": 1, "banana": 2, "coconut": 2, "tropical_fruit": 2,
              "winter_berry": 1, "potato": 2, "corn": 2, "tomato": 1, "rice": 2}
JOB_OF = {v["job"]: k for k, v in B.items() if v["job"]}

# --------------------------------------------------------------------------------------------- itibar
REP_LEVELS = ((0, "Yabancı"), (30, "Tanıdık"), (80, "Dost"), (160, "Güvenilir"), (300, "Kahraman"))
REP_DISCOUNT = (0.0, 0.03, 0.06, 0.10, 0.15)
REP_CATS = {"build": "İnşa", "supply": "Tedarik", "defend": "Koruma", "trade": "Ticaret", "quest": "Görevler",
            "harm": "Zarar"}

# --------------------------------------------------------------------------------------------- olaylar
EVENTS = {
    "market_festival": ("Pazar Festivali", "Pazar meydanı kalabalık; satışlar bugün %15 daha kârlı.", "summer"),
    "harvest": ("Hasat Kutlaması", "Bol hasat kutlanıyor; depoya fazladan yiyecek girdi.", "autumn"),
    "trader": ("Tüccar Ziyareti", "Gezgin bir tüccar uğradı; depoya nadir mallar geldi.", None),
    "caravan": ("Özel Kervan", "Uzaklardan bir kervan geldi; yerleşimin parası arttı.", None),
    "shortage": ("Kaynak Sıkıntısı", "Depodaki yiyecek beklenenden hızlı bitti.", "winter"),
    "artisan": ("Yeni Zanaatkâr", "Yetenekli bir zanaatkâr yerleşime gelmek istiyor.", None),
    "work_bee": ("Ortak Çalışma", "Halk bugün birlikte çalışıyor; yapı geliştirmeleri %30 ucuz.", "spring"),
    "season_fest": ("Mevsim Şenliği", "Mevsim şenliği yapılıyor; mutluluk arttı.", None),
    "biome_fest": ("Biyom Şenliği", "Bu topraklara özgü bir gelenek kutlanıyor.", None),
}
RAID_KIND = "wolf"                       # 1.0.0.4: gölge avcısı (v1040/temper.py)
THREATS = {
    "raid": ("Yaratık Saldırısı", "Yerleşimin etrafında saldırgan yaratıklar toplanıyor."),
    "fire": ("Yangın Tehlikesi", "Kuru hava ve rüzgâr: yangın riski yüksek."),
    "storm": ("Fırtına", "Şiddetli bir fırtına geliyor; yapılar zarar görebilir."),
    "scarcity": ("Kıtlık", "Yiyecek azalıyor; depo hızla boşalabilir."),
}


def rep_level(total):
    lv = 0
    for i, (t, _n) in enumerate(REP_LEVELS):
        if total >= t:
            lv = i
    return lv


def _rng(*parts):
    import zlib
    return random.Random(zlib.crc32(repr(parts).encode("utf-8")) & 0x7FFFFFFF)


WORK_SOUND = {"tailor": "sfx_work_loom", "tanner": "sfx_work_saw", "alchemist": "sfx_work_mortar",
              "librarian": "open", "archaeologist": "dig", "jeweler": "crystal", "mason": "mine"}


def register():
    from .. import npcs as N
    for k, v in NEW_PROFS.items():
        N.PROFS.setdefault(k, v)
        N.STORIES.setdefault(k, NEW_STORIES[k])
        N.WORK_LINES.setdefault(k, NEW_WORK_LINES[k])
    try:                                     # v1.0.0.3.6 köy iş sesleri: yeni mesleklerin de kendi sesi var
        from .. import v1036 as V6
        V6.WORK_SOUNDS.update({k: v for k, v in WORK_SOUND.items() if k not in V6.WORK_SOUNDS})
    except ImportError:
        pass
    for iid, spec in (("settlement_banner", {"name": "Yerleşim Sancağı", "cat": "tool", "stack": 1, "use": "settle",
                                             "price": 30,
                                             "desc": "Uygun bir yerde kullanınca yeni bir yerleşim kurar. Arazi, su, "
                                                     "kaynak ve tehlike durumu değerlendirilir."}),):
        if iid not in ITEMS:
            ITEMS[iid] = spec
    from ..recipes import RECIPES, RECIPE_BY_ID
    if "settlement_banner" not in RECIPE_BY_ID:
        r = {"id": "settlement_banner", "out": "settlement_banner", "n": 1,
             "needs": {"wood": 12, "cloth": 2, "rope": 2}, "station": "workbench", "time": 4.0}
        RECIPES.append(r)
        RECIPE_BY_ID["settlement_banner"] = r
    from ..world import OBJ_SPECS
    OBJ_SPECS.setdefault("s_bld", {"hp": 999, "block": True})
    OBJ_SPECS.setdefault("s_block", {"hp": 999, "block": True})
    OBJ_SPECS.setdefault("s_center", {"hp": 999, "block": True})


register()


def bld_cost(btype, creative=False):
    if creative:
        return {}
    return {k: v for k, v in B[btype]["cost"].items() if v > 0 and k in ITEMS}


def footprint(btype, tx, ty, rot=0):
    w, h = B[btype]["foot"]
    if rot % 2:
        w, h = h, w
    return [(x, y) for y in range(ty, ty + h) for x in range(tx - w // 2, tx - w // 2 + w)]


# ============================================================================================ oyun tarafı
class SettlementMixin:
    # ---------------------------------------------------------------------- durum
    def _settle_init(self, data):
        data = data or {}
        self.setl = {"list": {}, "next": int(data.get("next", 1)), "last_day": int(data.get("last_day", -1))}
        for sid, rec in (data.get("list") or {}).items():
            if isinstance(rec, dict) and rec.get("id") == sid:
                rec.setdefault("buildings", {})
                rec.setdefault("store", {})
                rec.setdefault("rep", {"pts": {}, "log": []})
                rec.setdefault("requests", [])
                rec.setdefault("log", [])
                rec.setdefault("perm", {"build": True, "demolish": False, "store": True, "manage": False,
                                        "npc": True})
                self.setl["list"][sid] = rec
        for sid, rec in self.setl["list"].items():
            if rec["kind"] == "player":
                self._settle_ensure_state(rec)
                self._settle_relayout(rec)
        self.s_place = None
        self._s_t = 0.0

    def _settle_dump(self):
        return {"list": self.setl["list"], "next": self.setl["next"], "last_day": self.setl["last_day"]}

    def settlements(self):
        return list(self.setl["list"].values())

    def settlement(self, sid):
        return self.setl["list"].get(sid)

    # ---------------------------------------------------------------------- arazi değerlendirme
    def settle_site(self, tx, ty):
        """Yerleşim kurulabilirliği: (puan 0-100, uygun mu, [(madde, olumlu mu, açıklama)])."""
        w = getattr(self, "surface", self.world)
        if getattr(self, "depth", 0) != 0:
            return 0, False, [("Yeraltı", False, "Yerleşim yalnız yüzeyde kurulur.")]
        from ..biomes import BIOMES, LAND_WALK, WATER, DEEP
        biome = w.biome_at(tx, ty)
        bd = BIOMES.get(biome, {})
        notes = []
        score = 40
        water = land = trees = rocks = 0
        for dy in range(-12, 13, 2):
            for dx in range(-12, 13, 2):
                t = w.tile_at(tx + dx, ty + dy)
                if t in (WATER, DEEP):
                    water += 1
                elif t in LAND_WALK:
                    land += 1
                o = w.obj_at(tx + dx, ty + dy)
                if o:
                    k = o["kind"]
                    if "tree" in k or k in ("oak", "beech", "palm", "pine_snow", "fir_snow", "birch_yellow",
                                            "maple_red", "maple_orange", "jungle_tree", "swamp_tree"):
                        trees += 1
                    elif "rock" in k or k in ("boulder", "pebble"):
                        rocks += 1
        if water:
            score += 15
            notes.append(("Su kaynağı", True, "Yakında su var: tarım ve yaşam için iyi."))
        else:
            score -= 15
            notes.append(("Su kaynağı", False, "Yakında su yok: kuyu gerekir."))
        flat = land / 169.0
        if flat > 0.7:
            score += 10
            notes.append(("Arazi", True, "Geniş, yürünebilir düz arazi."))
        elif flat < 0.45:
            score -= 20
            notes.append(("Arazi", False, "Arazi engebeli ya da sulak; inşa alanı dar."))
        else:
            notes.append(("Arazi", True, "Yeterli inşa alanı."))
        if trees >= 6:
            score += 8
            notes.append(("Orman kaynağı", True, "Odun bol: yapı malzemesi kolay."))
        else:
            notes.append(("Orman kaynağı", False, "Odun az; dışarıdan taşınmalı."))
        if rocks >= 4:
            score += 6
            notes.append(("Taş kaynağı", True, "Taş ve kaya yakında."))
        danger = bd.get("danger", 1)
        score -= max(0, danger - 2) * 10
        notes.append(("Tehlike", danger <= 3, "Biyom tehlikesi: %d/5." % danger))
        # mesafe kuralı
        near = None
        for rec in self.setl["list"].values():
            d = math.hypot(rec["cx"] - tx, rec["cy"] - ty)
            if d < MIN_SPACING:
                near = rec["name"]
        try:
            from ..villages import villages_near_tile
            for v in villages_near_tile(w, tx, ty, 1):
                if math.hypot(v["cx"] - tx, v["cy"] - ty) < MIN_SPACING:
                    near = v["name"]
        except Exception:
            pass
        if near:
            notes.append(("Komşu yerleşim", False, "%s çok yakın; sınırlar ve nüfus karışır (en az %d karo)." % (
                near, MIN_SPACING)))
        else:
            notes.append(("Komşu yerleşim", True, "Yakında başka yerleşim yok."))
        style = style_of_biome(biome)
        notes.append(("Mimari", True, "%s: %s." % (bd.get("name", biome), STYLE_ARCH.get(style, ""))))
        score = max(0, min(100, score))
        ok = score >= 25 and not near and flat >= 0.35
        return score, ok, notes

    def found_settlement(self, name=None, tx=None, ty=None):
        """Yerleşim Sancağı ile yeni yerleşim kurar. (başarılı mı, mesaj)."""
        p = self.player
        if tx is None:
            tx, ty = int(p.x // TILE), int(p.y // TILE)
        score, ok, notes = self.settle_site(tx, ty)
        if not ok:
            bad = [n[2] for n in notes if not n[1]]
            return False, "Burası yerleşim için uygun değil. " + (bad[0] if bad else "")
        if not self.rules.get("creative") and self.inventory.count("settlement_banner") <= 0:
            return False, "Yerleşim kurmak için Yerleşim Sancağı gerekli (Çalışma Tezgâhı)."
        w = self.world
        spot = None
        for r in range(0, 4):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    if w.obj_at(tx + dx, ty + dy) is None and not w.tile_blocked(tx + dx, ty + dy):
                        spot = (tx + dx, ty + dy)
                        break
                if spot:
                    break
            if spot:
                break
        if spot is None:
            return False, "Sancağı dikecek boş bir karo yok."
        if not self.rules.get("creative"):
            self.inventory.remove("settlement_banner", 1)
        sid = "S%d" % self.setl["next"]
        self.setl["next"] += 1
        biome = w.biome_at(*spot)
        style = style_of_biome(biome)
        name = (name or "").strip()[:24] or self._settle_name(sid)
        rec = {"id": sid, "kind": "player", "name": name, "cx": spot[0], "cy": spot[1], "biome": biome,
               "style": style, "founded": self.day, "tier": 1, "buildings": {}, "store": {}, "nb": 1,
               "rep": {"pts": {"build": 10}, "log": [[self.day, "Yerleşimi kurdun", 10]]}, "requests": [],
               "log": [[self.day, "%s kuruldu." % name]], "happy": 60.0, "food_days": 0.0, "threat": None,
               "event": None, "perm": {"build": True, "demolish": False, "store": True, "manage": False, "npc": True},
               "site": {"score": score}, "last": self.day, "res": self._settle_resources(spot)}
        o = w.place("s_center", spot[0], spot[1])
        o["data"].update({"sid": sid, "style": style})
        rec["center_oid"] = o["id"]
        self.setl["list"][sid] = rec
        self._settle_ensure_state(rec)
        self._settle_relayout(rec)
        rng = _rng(self.seed, sid)
        self._settle_arrive(rec, rng, "farmer", why="İlk yerleşimci")
        try:
            self.add_marker(name, "village", spot[0], spot[1], layer=0)
        except Exception:
            pass
        self.journal_event("Yerleşim kuruldu: %s" % name)
        self.sound("village")
        self.msg("%s kuruldu! Yönetim için Duraklat > Topluluk." % name, 4)
        return True, sid

    def _settle_name(self, sid):
        from ..villages import NAMES_A, NAMES_B
        r = _rng(self.seed, sid, "name")
        return r.choice(NAMES_A) + r.choice(NAMES_B)

    def _settle_resources(self, spot):
        from ..biomes import WATER, DEEP
        w = getattr(self, "surface", self.world)
        out = {"wood": 0, "stone": 0, "water": 0, "ore": 0}
        tx, ty = spot
        for dy in range(-16, 17, 2):
            for dx in range(-16, 17, 2):
                t = w.tile_at(tx + dx, ty + dy)
                if t in (WATER, DEEP):
                    out["water"] += 1
                o = w.obj_at(tx + dx, ty + dy)
                if o:
                    k = o["kind"]
                    if k.startswith("ore_") or k == "mineral_rock":
                        out["ore"] += 1
                    elif "rock" in k or k == "boulder":
                        out["stone"] += 1
                    elif k not in ("tall_grass", "pebble", "bush") and ("tree" in k or k in (
                            "oak", "beech", "palm", "pine_snow", "fir_snow", "birch_yellow", "maple_red",
                            "maple_orange", "swamp_tree")):
                        out["wood"] += 1
        return out

    # ---------------------------------------------------------------------- köyleri yerleşime bağlama
    def settle_link_village(self, vid):
        """Dünyadaki bir köyü (seed köyü) yerleşim olarak yönetime alır (keşfedilince otomatik)."""
        if vid in self.setl["list"] or vid not in self.vstates:
            return self.setl["list"].get(vid)
        lay = self.lay_of(vid)
        if lay is None:
            return None
        v = lay["v"]
        st = self.vstates[vid]
        rec = {"id": vid, "kind": "village", "name": v["name"], "cx": v["cx"], "cy": v["cy"],
               "biome": (getattr(self, "surface", self.world)).biome_at(v["cx"], v["cy"]), "style": v["style"],
               "founded": self.day, "tier": min(5, int(st.get("level", 1)) + 1), "buildings": {},
               "store": {"wheat": 24, "carrot": 12, "bread": 8},
               "nb": 1, "rep": {"pts": {}, "log": []}, "requests": [], "log": [[self.day, "Köy keşfedildi."]],
               "happy": 65.0, "food_days": 3.0, "threat": None, "event": None, "last": self.day,
               "perm": {"build": True, "demolish": False, "store": True, "manage": False, "npc": True},
               "abandoned": bool(st.get("abandoned"))}
        self.setl["list"][vid] = rec
        return rec

    # ---------------------------------------------------------------------- yerleşim planı (NPC rutinleri için)
    def _settle_ensure_state(self, rec):
        sid = rec["id"]
        if sid not in self.vstates:
            self.vstates[sid] = {"level": 1, "points": 0, "donated": {}, "project": {}, "needs": [], "damage": 0.0,
                                 "npcs": [], "events": {}, "watered": {}, "nday": -1, "bday": -1, "built": 0,
                                 "alert": 0.0, "player_settlement": True}
        st = self.vstates[sid]
        st["level"] = max(1, min(4, rec["tier"] - 1 if rec["tier"] > 1 else 1))
        return st

    def _settle_relayout(self, rec):
        """Oyuncu yerleşimi için köy planı (lay) kurar: evler, iş yerleri, meydan, kuleler."""
        if rec["kind"] != "player":
            return
        sid = rec["id"]
        cx, cy = rec["cx"], rec["cy"]
        items, homes, work = [], [], {}
        for bid, b in rec["buildings"].items():
            spec = B.get(b["type"])
            if spec is None:
                continue
            foot = footprint(b["type"], b["tx"], b["ty"], b.get("rot", 0))
            door = (b["tx"], b["ty"] - 1)
            role = None
            if spec["cap"]:
                role = "home"
            if spec["job"]:
                role = "work:" + spec["job"]
            if b["type"] in ("defense_tower", "watch_post"):
                role = "tower"
            if b["type"] == "garden":
                role = "field"
            it = {"kind": "s_bld", "tx": b["tx"], "ty": b["ty"], "spr": None, "min": 1, "role": role, "foot": foot,
                  "data": {"door": list(door), "bid": bid}}
            items.append(it)
            if spec["cap"]:
                homes.append(it)
            if spec["job"] and spec["job"] not in work:
                work[spec["job"]] = door
        r = RADIUS[rec["tier"]]
        lay = {"v": {"vid": sid, "cx": cx, "cy": cy, "style": rec["style"], "name": rec["name"], "cell": (0, 0),
                     "biome": rec.get("biome")},
               "items": items, "paths": set(), "homes": homes, "work": work, "plaza": (cx, cy - 2),
               "bbox": (cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3), "tiles": {}}
        for it in items:
            for c in it["foot"]:
                lay["tiles"][c] = it
        self._lays[sid] = lay
        return lay

    # ---------------------------------------------------------------------- istatistikler
    def settle_stats(self, rec):
        """Konut kapasitesi, yerleşik, meslekler, üretim, depo, güvenlik, hizmetler, yiyecek."""
        st = self.vstates.get(rec["id"], {})
        npcs = [self.npcs[i] for i in st.get("npcs", []) if i in self.npcs]
        housing = 0
        prod = 0
        store_cap = 120
        defense = 0
        svcs = set()
        types = {}
        for b in rec["buildings"].values():
            spec = B.get(b["type"])
            if not spec:
                continue
            k = LEVELS.get(b.get("lvl", 1), LEVELS[1])[1]
            dmg = b.get("dmg", 0.0)
            ok = dmg < 70
            types[b["type"]] = types.get(b["type"], 0) + 1
            housing += int(round(spec["cap"] * k)) if ok else 0
            store_cap += int(spec["store"] * k)
            defense += spec["defense"] * k * (1 - dmg / 140.0)
            if spec["cat"] == "prod" and ok:
                prod += 1
            if spec["svc"]:
                svcs.add(spec["svc"])
        if rec["kind"] == "village":
            lay = self.lay_of(rec["id"])
            lvl = int(st.get("level", 1))
            if lay:
                housing += sum(2 for h in lay["homes"])
                prod += len([r_ for r_ in lay["work"]])
                svcs |= {"water", "market"}
                defense += 6 * len([it for it in lay["items"] if it["role"] == "tower" and it["min"] <= lvl])
                defense += 0.4 * len([it for it in lay["items"] if it["role"] == "fence" and it["min"] <= lvl])
            for nm in ("well", "market"):
                types[nm] = types.get(nm, 0) + 1
        guards = len([n for n in npcs if n.prof == "guard"])
        security = min(100, int(defense * 1.6 + guards * 8))
        profs = {}
        for n in npcs:
            profs[n.prof] = profs.get(n.prof, 0) + 1
        stored = sum(v for k, v in rec["store"].items() if k != "coin")
        food = sum(FOOD_VALUE.get(k, 0) * v for k, v in rec["store"].items())
        need_food = max(1, len(npcs)) * (2 if "canteen" not in svcs else 1.5)
        return {"housing": housing, "residents": len(npcs), "prod": prod, "store_cap": store_cap, "stored": stored,
                "security": security, "svcs": svcs, "types": types, "profs": profs, "food": food,
                "food_days": round(food / need_food, 1), "guards": guards, "npcs": npcs}

    def settle_tier_check(self, rec, tier=None):
        """Bir sonraki kademe koşulları: [(açıklama, sağlandı mı)]."""
        tier = tier or rec["tier"] + 1
        if tier not in TIER_REQ:
            return []
        r = TIER_REQ[tier]
        s = self.settle_stats(rec)
        out = [("Konut kapasitesi %d/%d" % (s["housing"], r["housing"]), s["housing"] >= r["housing"]),
               ("Yerleşik NPC %d/%d" % (s["residents"], r["residents"]), s["residents"] >= r["residents"]),
               ("Üretim yapısı %d/%d" % (s["prod"], r["prod"]), s["prod"] >= r["prod"]),
               ("Güvenlik %d/%d" % (s["security"], r["security"]), s["security"] >= r["security"]),
               ("Depodaki kaynak %d/%d" % (s["stored"], r["stored"]), s["stored"] >= r["stored"]),
               ("Yiyecek en az 2 gün (%.1f)" % s["food_days"], s["food_days"] >= 2 or s["residents"] == 0)]
        for need in r["need"]:
            out.append(("Yapı: %s" % B[need]["name"], s["types"].get(need, 0) > 0))
        lv = rep_level(self.settle_rep(rec))
        if r["rep"]:
            out.append(("İtibar: %s" % REP_LEVELS[r["rep"]][1], lv >= r["rep"]))
        return out

    def settle_try_tier(self, rec):
        if rec["tier"] >= 6:
            return False
        chk = self.settle_tier_check(rec)
        if chk and all(ok for _t, ok in chk):
            rec["tier"] += 1
            nm = TIERS[rec["tier"]]
            self._settle_log(rec, "%s artık bir %s!" % (rec["name"], nm))
            self.msg("%s gelişti: %s" % (rec["name"], nm), 4)
            self.journal_event("%s → %s" % (rec["name"], nm))
            self.settle_rep_add(rec, "build", 15, "Yerleşim gelişti")
            st = self.vstates.get(rec["id"])
            if st is not None:
                st["level"] = max(int(st.get("level", 1)), min(4, rec["tier"] - 1))
                if rec["kind"] == "village":
                    (getattr(self, "surface", self.world)).__dict__.setdefault("vlevels", {})[rec["id"]] = st["level"]
            self._settle_relayout(rec)
            o = self.world.objects.get(rec.get("center_oid") or "")
            if o:
                o["data"]["tier"] = rec["tier"]
            self.sound("victory")
            return True
        return False

    # ---------------------------------------------------------------------- itibar
    def settle_rep(self, rec):
        return sum(rec["rep"]["pts"].values())

    def settle_rep_add(self, rec, cat, n, why):
        pts = rec["rep"]["pts"]
        pts[cat] = pts.get(cat, 0) + n
        log = rec["rep"]["log"]
        log.append([self.day, why, n])
        del log[:-30]

    def settle_discount(self, rec):
        return REP_DISCOUNT[rep_level(self.settle_rep(rec))]

    def _settle_log(self, rec, text):
        rec["log"].append([self.day, text])
        del rec["log"][:-40]

    # ---------------------------------------------------------------------- inşa
    def settle_here(self, r_extra=4):
        """Oyuncunun içinde bulunduğu yerleşim kaydı ya da None."""
        if getattr(self, "depth", 0) != 0:
            return None
        p = self.player
        tx, ty = p.x / TILE, p.y / TILE
        best = None
        for rec in self.setl["list"].values():
            d = math.hypot(rec["cx"] - tx, rec["cy"] - ty)
            if d <= RADIUS[rec["tier"]] + r_extra and (best is None or d < best[0]):
                best = (d, rec)
        if best is None:
            try:
                lay, st = self.village_here()
                if lay is not None:
                    return self.settle_link_village(lay["v"]["vid"])
            except Exception:
                pass
        return best[1] if best else None

    def settle_can_build(self, rec, btype):
        spec = B[btype]
        if rec.get("abandoned"):
            return False, "Terk edilmiş yerleşimde inşa yapılamaz."
        if rec["tier"] < spec["tier"] and not self.rules.get("creative"):
            return False, "%s kademesi gerekli." % TIERS[spec["tier"]]
        if spec["rep"] and rep_level(self.settle_rep(rec)) < spec["rep"] and not self.rules.get("creative"):
            return False, "İtibar %s olmalı." % REP_LEVELS[spec["rep"]][1]
        if not self.settle_perm(rec, "build"):
            return False, "Bu yerleşimde inşa yetkin yok."
        cost = bld_cost(btype, self.rules.get("creative"))
        if cost and not self.inventory.has_all(cost):
            return False, "Malzeme yetersiz."
        return True, ""

    def settle_perm(self, rec, what):
        """Çok oyunculu yetkilendirme: dünya sahibi her şeyi yapar, misafir izin verilenleri."""
        if not getattr(self, "is_guest_turn", False):
            return True
        return bool(rec.get("perm", {}).get(what))

    def settle_place_start(self, sid, btype):
        rec = self.settlement(sid)
        if rec is None or btype not in B:
            return False
        ok, why = self.settle_can_build(rec, btype)
        if not ok:
            self.msg(why, 2.5)
            return False
        self.s_place = {"sid": sid, "type": btype, "rot": 0}
        self.msg("Yerleştirmek için konumu seç; Onayla ile kur.", 3)
        return True

    def settle_place_target(self):
        tx, ty = self.front_tile()
        fx, fy = self.front_point(3 * TILE)
        return int(fx // TILE), int(fy // TILE)

    def settle_place_preview(self):
        """(ayak izi, uygun mu, neden) — yerleştirme önizlemesi."""
        sp = self.s_place
        if not sp:
            return None
        rec = self.settlement(sp["sid"])
        tx, ty = self.settle_place_target()
        foot = footprint(sp["type"], tx, ty, sp.get("rot", 0))
        return foot, *self._settle_place_ok(rec, sp["type"], foot)

    def _settle_place_ok(self, rec, btype, foot):
        from ..biomes import LAND_WALK, MARSH, MUD
        w = self.world
        r = RADIUS[rec["tier"]] + (3 if rec["kind"] == "village" else 0)
        wet = rec.get("style") == "stilt"
        p = self.player
        ptx, pty = int(p.x // TILE), int(p.y // TILE)
        for (x, y) in foot:
            if math.hypot(x - rec["cx"], y - rec["cy"]) > r + 0.5:
                return False, "Yerleşim sınırının dışında"
            t = w.tile_at(x, y)
            if t not in LAND_WALK and not (wet and t in (MARSH, MUD)):
                return False, "Zemin uygun değil"
            o = w.obj_at(x, y)
            if o is not None:
                from ..world import STRUCTURES
                if o["kind"] in STRUCTURES or o["kind"] in ("s_bld", "s_block", "s_center") or \
                        o["kind"].startswith("v_"):
                    return False, "Başka bir yapı var"
            if (x, y) == (ptx, pty):
                return False, "Önünden çekil"
        return True, ""

    def settle_place_confirm(self):
        sp = self.s_place
        if not sp:
            return False
        rec = self.settlement(sp["sid"])
        foot, ok, why = self.settle_place_preview()
        if not ok:
            self.msg(why + ".", 2)
            return False
        ok, why = self.settle_can_build(rec, sp["type"])
        if not ok:
            self.msg(why, 2.5)
            return False
        cost = bld_cost(sp["type"], self.rules.get("creative"))
        for it, n in cost.items():
            self.inventory.remove(it, n)
        tx, ty = self.settle_place_target()
        bid = self._settle_add_building(rec, sp["type"], tx, ty, sp.get("rot", 0))
        self.s_place = None
        self.settle_rep_add(rec, "build", 4 + 2 * B[sp["type"]]["tier"], "%s inşa ettin" % B[sp["type"]]["name"])
        self._settle_log(rec, "%s inşa edildi." % B[sp["type"]]["name"])
        self.quest_event("build", sp["type"]) if hasattr(self, "quest_event") else None
        self.burst((tx + 0.5) * TILE, (ty + 0.5) * TILE, (0.7, 0.55, 0.35), 8)
        self.sound("place")
        self.msg("%s tamamlandı." % B[sp["type"]]["name"], 2.5)
        self._settle_requests_check(rec)
        return bid

    def _settle_add_building(self, rec, btype, tx, ty, rot=0, lvl=1):
        bid = "b%d" % rec["nb"]
        rec["nb"] += 1
        w = self.world
        foot = footprint(btype, tx, ty, rot)
        for (x, y) in foot:
            o = w.obj_at(x, y)
            if o is not None:
                w.remove_object(o)
        anchor = w.place("s_bld", tx, ty)
        anchor["data"].update({"sid": rec["id"], "bid": bid, "type": btype, "style": rec["style"], "lvl": lvl,
                               "foot": [list(c) for c in foot], "color": "natural"})
        blocks = []
        for c in foot:
            if c == (tx, ty):
                continue
            o = w.place("s_block", c[0], c[1])
            o["data"].update({"sid": rec["id"], "bid": bid, "of": [tx, ty]})
            blocks.append(o["id"])
        rec["buildings"][bid] = {"type": btype, "tx": tx, "ty": ty, "rot": rot, "lvl": lvl, "oid": anchor["id"],
                                 "blocks": blocks, "dmg": 0.0, "day": self.day, "color": "natural"}
        self._settle_relayout(rec)
        return bid

    def settle_building(self, rec, bid):
        return rec["buildings"].get(bid)

    def settle_upgrade(self, sid, bid):
        rec = self.settlement(sid)
        b = rec and rec["buildings"].get(bid)
        if not b:
            return False, "Yapı bulunamadı."
        lv = b.get("lvl", 1)
        if lv >= 3:
            return False, "Yapı en üst seviyede."
        cost = dict(UPGRADE_COST[lv + 1])
        if (rec.get("event") or {}).get("id") == "work_bee":
            cost = {k: max(1, int(v * 0.7)) for k, v in cost.items()}
        cost = {k: v for k, v in cost.items() if k in ITEMS}
        if not self.rules.get("creative"):
            if not self.inventory.has_all(cost):
                return False, "Malzeme yetersiz: %s" % ", ".join("%s x%d" % (ITEMS[k]["name"], v)
                                                                 for k, v in cost.items())
            for k, v in cost.items():
                self.inventory.remove(k, v)
        b["lvl"] = lv + 1
        b["dmg"] = 0.0
        o = self.world.objects.get(b["oid"])
        if o:
            o["data"]["lvl"] = b["lvl"]
            self.world.mark_changed(o) if hasattr(self.world, "mark_changed") else None
        self.settle_rep_add(rec, "build", 6, "%s geliştirildi" % B[b["type"]]["name"])
        self._settle_log(rec, "%s %s seviyesine geliştirildi." % (B[b["type"]]["name"], LEVELS[b["lvl"]][0]))
        self.sound("place")
        return True, "%s → %s" % (B[b["type"]]["name"], LEVELS[b["lvl"]][0])

    def settle_set_color(self, sid, bid, color):
        rec = self.settlement(sid)
        b = rec and rec["buildings"].get(bid)
        if not b or color not in COLORS:
            return False
        b["color"] = color
        o = self.world.objects.get(b["oid"])
        if o:
            o["data"]["color"] = color
        return True

    def settle_repair(self, sid, bid):
        rec = self.settlement(sid)
        b = rec and rec["buildings"].get(bid)
        if not b or b.get("dmg", 0) <= 0:
            return False, "Onarım gerekmiyor."
        need = {"wood": max(1, int(b["dmg"] / 10)), "stone": max(1, int(b["dmg"] / 15))}
        if not self.rules.get("creative"):
            if not self.inventory.has_all(need):
                return False, "Onarım için odun ve taş gerekli."
            for k, v in need.items():
                self.inventory.remove(k, v)
        b["dmg"] = 0.0
        self.settle_rep_add(rec, "build", 3, "Yapı onardın")
        return True, "Onarıldı."

    def settle_demolish(self, sid, bid):
        rec = self.settlement(sid)
        b = rec and rec["buildings"].pop(bid, None)
        if not b:
            return False
        w = self.world
        for oid in [b["oid"]] + list(b.get("blocks", [])):
            o = w.objects.get(oid)
            if o:
                w.remove_object(o)
        if not self.rules.get("creative"):
            refund = {k: v // 2 for k, v in bld_cost(b["type"]).items() if v // 2 > 0}
            self.give(refund) if refund and self.inventory.can_add_all(refund) else None
        self._settle_relayout(rec)
        self._settle_log(rec, "%s yıkıldı." % B[b["type"]]["name"])
        return True

    def building_at_obj(self, obj):
        d = obj.get("data") or {}
        rec = self.settlement(d.get("sid"))
        return rec, (rec["buildings"].get(d.get("bid")) if rec else None)

    # ---------------------------------------------------------------------- depo
    def settle_deposit(self, sid, item, n):
        rec = self.settlement(sid)
        if rec is None or n <= 0 or self.inventory.count(item) < n:
            return False
        if not self.settle_perm(rec, "store"):
            self.msg("Depoya erişim yetkin yok.", 2)
            return False
        s = self.settle_stats(rec)
        room = s["store_cap"] - s["stored"]
        n = min(n, room)
        if n <= 0:
            self.msg("Depo dolu. Daha büyük depo inşa et.", 2.5)
            return False
        self.inventory.remove(item, n)
        rec["store"][item] = rec["store"].get(item, 0) + n
        val = max(1, int(n * self._base_price(item) * 0.15))
        self.settle_rep_add(rec, "supply", min(12, val), "Depoya %s bağışladın" % ITEMS[item]["name"])
        self._settle_requests_check(rec)
        return n

    def settle_withdraw(self, sid, item, n):
        """Ortak depo oyuncunun envanteri değildir: yalnız yönetim yetkisiyle ve sınırlı alınır."""
        rec = self.settlement(sid)
        if rec is None or rec["store"].get(item, 0) < n or n <= 0:
            return False
        if rec["kind"] != "player" or not self.settle_perm(rec, "manage"):
            self.msg("Bu depodan yalnızca yerleşim yöneticisi alabilir.", 2.5)
            return False
        if not self.inventory.can_add_all({item: n}):
            self.msg("Envanter dolu!", 2)
            return False
        rec["store"][item] -= n
        if rec["store"][item] <= 0:
            del rec["store"][item]
        self.give({item: n})
        return True

    # ---------------------------------------------------------------------- fiyat (arz / talep)
    def _base_price(self, item):
        from ..npcs import PRICE
        return PRICE.get(item) or ITEMS.get(item, {}).get("price") or ITEMS.get(item, {}).get("value") or 2

    def settle_price(self, rec, item):
        """Birim satış fiyatı (Sikke): temel değer × arz/talep × mevsim × bölge; en az ×0.5, en çok ×2.2."""
        base = self._base_price(item)
        stock = rec["store"].get(item, 0)
        pop = max(1, len(self.vstates.get(rec["id"], {}).get("npcs", [])))
        want = 4 + pop * (3 if item in FOOD_VALUE else 1)
        k = 1.5 - 0.7 * min(2.0, stock / float(want))
        season = getattr(self, "season", "spring")
        if season == "winter" and item in ("cloth", "leather", "hide", "warmth_potion", "coal", "wood"):
            k *= 1.3
        if season == "autumn" and item in FOOD_VALUE:
            k *= 0.85
        if rec.get("biome") in ("desert", "red_canyon") and item in ("bowl_water", "boiled_water"):
            k *= 1.6
        if rec.get("style") == "stilt" and item in ("raw_fish", "cooked_fish"):
            k *= 0.7
        if (rec.get("event") or {}).get("id") == "market_festival":
            k *= 0.92
        tr = getattr(self, "trade_price_mod", None)
        if tr:
            k *= tr(rec, item)
        k = max(0.5, min(2.2, k))
        return max(1, int(round(base * k)))

    # ---------------------------------------------------------------------- günlük simülasyon
    def update_settlements(self, dt):
        self._s_t = getattr(self, "_s_t", 0.0) - dt
        if self._s_t > 0:
            return
        self._s_t = 0.5
        if getattr(self, "depth", 0) != 0:
            return
        # keşfedilen köyleri bağla
        for vid in list(self.vstates):
            if vid not in self.setl["list"] and not self.vstates[vid].get("player_settlement"):
                self.settle_link_village(vid)
        p = self.player
        from ..village_life import ACTIVE_DIST
        for rec in self.setl["list"].values():
            if rec.get("last", -1) != self.day:
                d = math.hypot(rec["cx"] * TILE - p.x, rec["cy"] * TILE - p.y)
                if d <= ACTIVE_DIST * 2.5 or self.day - rec.get("last", self.day) >= 1:
                    self._settle_catch_up(rec)
            if rec["kind"] == "player" and math.hypot(rec["cx"] * TILE - p.x, rec["cy"] * TILE - p.y) <= ACTIVE_DIST:
                st = self.vstates.get(rec["id"])
                if st:
                    for nid in st["npcs"]:
                        n = self.npcs.get(nid)
                        if n is not None and n not in self.active_npcs:
                            self.active_npcs.append(n)
            self._settle_threat_tick(rec)

    def _settle_catch_up(self, rec):
        last = rec.get("last", self.day)
        days = max(1, min(7, self.day - last))
        for k in range(days):
            self._settle_daily(rec, last + k + 1)
        rec["last"] = self.day

    def _settle_daily(self, rec, day):
        if rec.get("abandoned"):
            return
        rng = _rng(self.seed, rec["id"], day)
        s = self.settle_stats(rec)
        mult = 0.8 if self.rules.get("apocalypse") else 1.0
        season = getattr(self, "season", "spring")
        # üretim
        made = {}
        res = rec.get("res") or {}
        for n in s["npcs"]:
            spec = OUTPUT.get(n.prof)
            if not spec:
                continue
            if rec["kind"] == "player" and n.prof not in JOB_OF and n.prof != "farmer":
                continue
            ins = spec.get("in") or {}
            if ins and not all(rec["store"].get(k, 0) >= v for k, v in ins.items()):
                out = spec.get("alt") or {}
            else:
                for k, v in ins.items():
                    rec["store"][k] -= v
                out = spec.get("out") or {}
            kmul = mult
            if n.prof == "farmer":
                kmul *= {"winter": 0.3, "autumn": 1.3}.get(season, 1.0) * (1.3 if "garden" in s["svcs"] else 1.0)
            if n.prof == "carpenter" and res.get("wood", 5) < 3:
                kmul *= 0.6
            if n.prof == "miner" and res.get("ore", 0) > 2:
                kmul *= 1.4
            if n.prof == "fisher" and res.get("water", 3) == 0:
                kmul *= 0.3
            if "school" in s["svcs"]:
                kmul *= 1.1
            for k, v in out.items():
                q = int(v * kmul + rng.random())
                if q > 0:
                    made[k] = made.get(k, 0) + q
        if rec["kind"] == "village":
            # köyün kendi tarlaları ve av alanları: sakinlerini temel düzeyde besler
            base = len(s["npcs"]) * (0.6 if season == "winter" else 1.0) * mult
            made["wheat"] = made.get("wheat", 0) + int(base * 1.2 + rng.random())
            made["carrot"] = made.get("carrot", 0) + int(base * 0.5 + rng.random())
            made["bread"] = made.get("bread", 0) + int(base * 0.15 + rng.random())
        coin = made.pop("coin", 0)
        rec["coins"] = rec.get("coins", 0) + coin
        cap = s["store_cap"]
        for k, v in made.items():
            room = cap - sum(x for kk, x in rec["store"].items() if kk != "coin")
            if room <= 0:
                break
            rec["store"][k] = rec["store"].get(k, 0) + min(v, room)
        # tüketim
        need = len(s["npcs"]) * (1.5 if "canteen" in s["svcs"] else 2.0)
        eaten = 0.0
        for k in sorted(FOOD_VALUE, key=lambda x: -FOOD_VALUE[x]):
            while eaten < need and rec["store"].get(k, 0) > 0:
                rec["store"][k] -= 1
                eaten += FOOD_VALUE[k]
            if rec["store"].get(k) == 0:
                rec["store"].pop(k, None)
        short = eaten < need
        happy = rec.get("happy", 60.0)
        happy += -12 if short else 3
        happy += 2 * len(s["svcs"] & {"water", "garden", "canteen", "clinic", "inn", "meeting"})
        happy -= 6 if s["housing"] < s["residents"] else 0
        happy -= 5 if rec.get("threat") else 0
        rec["happy"] = max(0.0, min(100.0, happy - 4))
        rec["short_days"] = rec.get("short_days", 0) + 1 if short else 0
        rec["food_days"] = s["food_days"]
        # göç
        if rec["kind"] == "player":
            self._settle_migration(rec, s, rng)
            st = self._settle_ensure_state(rec)
            from ..npcs import restock, make_quest
            lay = self._lays.get(rec["id"]) or self._settle_relayout(rec)
            for nid in st["npcs"]:
                n = self.npcs.get(nid)
                if n is None:
                    continue
                restock(n.d, day, st["level"], rng)
                n.d["hp"] = 60.0
                if n.state == "ko":
                    n.state = "idle"
                if n.d.get("quest") is None and n.d.get("qday", -1) != day and rng.random() < 0.5:
                    n.d["qday"] = day
                    try:
                        n.d["quest"] = make_quest(self, n, lay, rng)
                    except Exception:
                        n.d["quest"] = None
        # olaylar ve talepler
        self._settle_event(rec, s, rng, day)
        self._settle_new_requests(rec, s, rng)
        self._settle_threat_roll(rec, s, rng, day)
        self.settle_try_tier(rec)

    def _settle_migration(self, rec, s, rng):
        free = s["housing"] - s["residents"]
        if rec["happy"] < 30 and s["residents"] > 1 and (rec.get("short_days", 0) >= 3 or free < 0):
            self._settle_leave(rec, rng)
            return
        if free <= 0 or rec["happy"] < 40 or (s["food_days"] < 1 and s["residents"] > 2):
            return
        if s["security"] < 5 and rec["tier"] >= 2:
            return
        chance = 0.45 + (0.2 if "family" in s["svcs"] else 0) + (0.15 if "guest" in s["svcs"] else 0)
        if rng.random() > chance:
            return
        # boş iş yeri olan meslek önce gelir
        jobs = []
        for b in rec["buildings"].values():
            j = B[b["type"]]["job"]
            if j and s["profs"].get(j, 0) < (2 if j == "guard" else 1):
                jobs.append(j)
        spec_jobs = {"alchemist", "librarian", "archaeologist", "jeweler"}
        if jobs:
            jobs.sort(key=lambda j: (j in spec_jobs and "specialist" not in s["svcs"], rng.random()))
            prof = jobs[0]
            if prof in spec_jobs and "specialist" not in s["svcs"] and rng.random() < 0.6:
                return
        else:
            prof = rng.choice(["farmer", "farmer", "hunter", "crafter"])
        self._settle_arrive(rec, rng, prof)

    def _settle_arrive(self, rec, rng, prof, why=None):
        from ..npcs import new_npc, NPC
        st = self._settle_ensure_state(rec)
        lay = self._lays.get(rec["id"]) or self._settle_relayout(rec)
        idx = 100 + rec.setdefault("nn", 0)
        rec["nn"] += 1
        taken = {}
        for nid in st["npcs"]:
            n = self.npcs.get(nid)
            if n:
                h = tuple(n.d["home"])
                taken[h] = taken.get(h, 0) + 1
        home = None
        for it in lay["homes"]:
            b = rec["buildings"].get(it["data"]["bid"])
            cap = B[b["type"]]["cap"] if b else 2
            door = tuple(it["data"]["door"])
            if taken.get(door, 0) < cap:
                home = list(door)
                break
        if home is None:
            home = [rec["cx"], rec["cy"] - 2]
        d = new_npc(self.seed, rec["id"], idx, prof, home, rng)
        d["x"], d["y"] = (home[0] + 0.5) * TILE, (home[1] + 0.5) * TILE
        for oid in st["npcs"]:
            o = self.npcs.get(oid)
            if o and tuple(o.d["home"]) == tuple(d["home"]) and not o.d["family"] and o.d["female"] != d["female"]:
                d["family"].append(oid)
                o.d["family"].append(d["id"])
            elif o and rng.random() < 0.4:
                d["friends"].append(oid)
                o.d["friends"].append(d["id"])
        n = NPC(d)
        self.npcs[d["id"]] = n
        st["npcs"].append(d["id"])
        from ..npcs import PROFS
        self._settle_log(rec, "%s (%s) yerleşime katıldı%s." % (d["name"], PROFS[prof]["name"],
                                                                 (" · " + why) if why else ""))
        return n

    def _settle_leave(self, rec, rng):
        st = self.vstates.get(rec["id"])
        if not st or not st["npcs"]:
            return
        nid = st["npcs"][-1]
        n = self.npcs.pop(nid, None)
        st["npcs"].remove(nid)
        if n in self.active_npcs:
            self.active_npcs.remove(n)
        if n:
            self._settle_log(rec, "%s mutsuz olduğu için yerleşimden ayrıldı." % n.name)
            self.settle_rep_add(rec, "harm", -5, "%s ayrıldı" % n.name)

    # ---------------------------------------------------------------------- olaylar
    def _settle_event(self, rec, s, rng, day):
        rec["event"] = None
        if rng.random() > (0.3 + (0.1 if "meeting" in s["svcs"] else 0.0)) or s["residents"] < 2:
            return
        season = getattr(self, "season", "spring")
        cands = [k for k, v in EVENTS.items() if v[2] in (None, season)]
        eid = rng.choice(cands)
        name, desc, _s = EVENTS[eid]
        rec["event"] = {"id": eid, "day": day}
        st = rec["store"]
        if eid == "harvest":
            st["wheat"] = st.get("wheat", 0) + 6
        elif eid == "trader":
            for it in rng.sample(["cloth", "rope", "iron_ingot", "leather", "amethyst", "bread"], 2):
                if it in ITEMS:
                    st[it] = st.get(it, 0) + rng.randint(1, 4)
        elif eid == "caravan":
            rec["coins"] = rec.get("coins", 0) + 20
        elif eid == "shortage":
            for k in list(st):
                if k in FOOD_VALUE:
                    st[k] = int(st[k] * 0.7)
        elif eid == "artisan" and rec["kind"] == "player" and s["housing"] > s["residents"]:
            self._settle_arrive(rec, rng, rng.choice(["crafter", "tailor", "mason", "carpenter"]), why="Zanaatkâr")
        elif eid in ("season_fest", "biome_fest", "market_festival"):
            rec["happy"] = min(100.0, rec.get("happy", 60) + 8)
        self._settle_log(rec, "Olay: %s — %s" % (name, desc))
        if self._settle_near(rec):
            self.msg("%s: %s" % (rec["name"], name), 3)

    def _settle_near(self, rec, k=2.0):
        from ..village_life import ACTIVE_DIST
        p = self.player
        return math.hypot(rec["cx"] * TILE - p.x, rec["cy"] * TILE - p.y) <= ACTIVE_DIST * k

    # ---------------------------------------------------------------------- talepler
    REQ_MAX = 3

    def _settle_new_requests(self, rec, s, rng):
        reqs = [r for r in rec["requests"] if not r.get("done")]
        rec["requests"] = reqs[-6:]
        if len(reqs) >= self.REQ_MAX:
            return
        have = {r["key"] for r in reqs}
        cands = []
        if "water" not in s["svcs"]:
            cands.append(("build:well", "Yeni bir kuyu inşa et", {"type": "build", "b": "well"}, 25))
        if s["food_days"] < 2:
            cands.append(("deliver:food", "Depoya yiyecek getir (20 besin değeri)", {"type": "food", "n": 20}, 20))
        if "smith" not in s["profs"] and rec["tier"] >= 2:
            cands.append(("build:blacksmith", "Demirci dükkânı kur", {"type": "build", "b": "blacksmith"}, 30))
        if s["security"] < 20 + rec["tier"] * 8:
            b_ = "stone_wall_s" if rec["tier"] >= 2 else "palisade"
            cands.append(("build:wall", "Savunmayı güçlendir: %s yap" % B[b_]["name"], {"type": "build", "b": b_,
                                                                                     "count": 4}, 22))
        if s["housing"] <= s["residents"]:
            cands.append(("build:house", "Yeni konut yap", {"type": "build", "b": "small_house", "any_home": True},
                          25))
        if "depot" not in s["types"] and rec["kind"] == "player":
            cands.append(("build:depot", "Ortak depo inşa et", {"type": "build", "b": "depot"}, 20))
        res_item = rng.choice(["wood", "stone", "fiber", "clay", "coal", "rope", "leather", "cloth"])
        if res_item in ITEMS:
            n_ = rng.randint(8, 20)
            cands.append(("deliver:" + res_item, "%d %s getir" % (n_, ITEMS[res_item]["name"]),
                          {"type": "deliver", "item": res_item, "n": n_}, 10 + n_ // 2))
        if rec.get("threat") and rec["threat"].get("kind") == "raid":
            cands.append(("defend", "Yaklaşan saldırıda yerleşimi savun", {"type": "defend"}, 30))
        if rng.random() < 0.25:
            cands.append(("lost", "Kayıp bir aile yadigârını bul", {"type": "lost"}, 25))
        rng.shuffle(cands)
        for key, title, data, reward in cands:
            if key in have or len([r for r in rec["requests"] if not r.get("done")]) >= self.REQ_MAX:
                continue
            req = {"key": key, "title": title, "reward": reward, "day": self.day, "done": False}
            req.update(data)
            if data["type"] == "lost":
                self._settle_spawn_lost(rec, req, rng)
            rec["requests"].append(req)
            have.add(key)

    def _settle_spawn_lost(self, rec, req, rng):
        for _ in range(30):
            a = rng.uniform(0, math.tau)
            d = rng.uniform(14, 30)
            tx, ty = int(rec["cx"] + math.cos(a) * d), int(rec["cy"] + math.sin(a) * d)
            if not self.world.tile_blocked(tx, ty):
                self.world.spawn_drop(["heirloom", 1], (tx + 0.5) * TILE, (ty + 0.5) * TILE)
                req["x"], req["y"] = tx, ty
                return

    def settle_request_progress(self, rec, req):
        """(ilerleme metni, tamamlanabilir mi)."""
        s = self.settle_stats(rec)
        t = req["type"]
        if t == "build":
            if req.get("any_home"):
                ok = s["housing"] > s["residents"]
                return ("Boş konut: %s" % ("var" if ok else "yok")), ok
            have = s["types"].get(req["b"], 0)
            need = req.get("count", 1)
            return "%s %d/%d" % (B[req["b"]]["name"], have, need), have >= need
        if t == "deliver":
            have = self.inventory.count(req["item"])
            return "Envanterde %d/%d" % (have, req["n"]), have >= req["n"]
        if t == "food":
            have = sum(FOOD_VALUE.get(sl[0], 0) * sl[1] for sl in self.inventory.slots if sl)
            return "Envanterdeki besin %d/%d" % (have, req["n"]), have >= req["n"]
        if t == "defend":
            return ("Saldırı bekleniyor" if rec.get("threat") else "Saldırı geçti"), not rec.get("threat")
        if t == "lost":
            have = self.inventory.count("heirloom")
            return ("Yadigâr bulundu" if have else "Haritadaki yerine git"), have > 0
        return "", False

    def settle_request_complete(self, sid, idx):
        rec = self.settlement(sid)
        if rec is None or idx >= len(rec["requests"]):
            return False, ""
        req = rec["requests"][idx]
        if req.get("done"):
            return False, "Zaten tamamlandı."
        txt, ok = self.settle_request_progress(rec, req)
        if not ok:
            return False, txt
        if req["type"] == "deliver":
            self.inventory.remove(req["item"], req["n"])
            rec["store"][req["item"]] = rec["store"].get(req["item"], 0) + req["n"]
        elif req["type"] == "food":
            left = req["n"]
            for i, sl in enumerate(self.inventory.slots):
                if not sl or sl[0] not in FOOD_VALUE or left <= 0:
                    continue
                k = min(sl[1], -(-left // FOOD_VALUE[sl[0]]))
                it = sl[0]
                self.inventory.remove(it, k)
                rec["store"][it] = rec["store"].get(it, 0) + k
                left -= k * FOOD_VALUE[it]
        elif req["type"] == "lost":
            self.inventory.remove("heirloom", 1)
        req["done"] = True
        coins = req["reward"]
        self.give({"coin": coins}) if "coin" in ITEMS else None
        self.settle_rep_add(rec, "quest", 8 + req["reward"] // 4, "Talep: %s" % req["title"])
        self._settle_log(rec, "Talep tamamlandı: %s" % req["title"])
        self.sound("victory")
        try:
            self.guild_xp_event("settlement", 1)
        except Exception:
            pass
        return True, "Ödül: %d Sikke" % coins

    def _settle_requests_check(self, rec):
        for i, r in enumerate(rec["requests"]):
            if r.get("done") or r["type"] != "build":
                continue
            _t, ok = self.settle_request_progress(rec, r)
            if ok:
                self.settle_request_complete(rec["id"], i)

    # ---------------------------------------------------------------------- tehditler
    def _settle_threat_roll(self, rec, s, rng, day):
        if rec.get("threat") or rec.get("abandoned") or s["residents"] == 0:
            return
        from ..biomes import BIOMES
        danger = BIOMES.get(rec.get("biome"), {}).get("danger", 1)
        base = 0.04 + 0.03 * danger
        if self.rules.get("apocalypse"):
            base *= 1.6
        if not self.rules.get("hostile", True):
            base *= 0.4
        if rng.random() > base:
            return
        kinds = ["raid", "fire", "storm", "scarcity"]
        if not self.rules.get("hostile", True):
            kinds.remove("raid")
        kind = rng.choice(kinds)
        power = int((10 + rec["tier"] * 8 + danger * 6) * (1.4 if self.rules.get("apocalypse") else 1.0)
                    * self.rules.get("hazard_mult", 1.0))
        warn = 1 if "watch" in s["svcs"] or kind != "raid" else 0
        rec["threat"] = {"kind": kind, "day": day + 1 + warn, "power": power, "warned": True}
        name, desc = THREATS[kind]
        self._settle_log(rec, "Uyarı: %s — %s (gün %d)" % (name, desc, rec["threat"]["day"]))
        self.msg("%s için uyarı: %s, gün %d gecesi." % (rec["name"], name, rec["threat"]["day"]), 4)

    def _settle_threat_tick(self, rec):
        th = rec.get("threat")
        if not th:
            return
        st = self.vstates.get(rec["id"])
        if self.day < th["day"] or (self.day == th["day"] and not self.is_night()):
            if self.day == th["day"] and st is not None and self.time > 0.7:
                st["alert"] = max(st.get("alert", 0), 1.0)     # akşam: NPC'ler eve / sığınağa
            return
        self._settle_resolve_threat(rec)

    def _settle_resolve_threat(self, rec):
        th = rec.pop("threat", None)
        rec["threat"] = None
        if not th:
            return
        s = self.settle_stats(rec)
        rng = _rng(self.seed, rec["id"], "threat", self.day)
        name = THREATS[th["kind"]][0]
        present = self._settle_near(rec, 1.0)
        st = self.vstates.get(rec["id"])
        if st is not None:
            st["alert"] = 60.0
        if th["kind"] == "raid" and present and self.rules.get("hostile", True):
            for k in range(2 + rec["tier"] // 2):
                a = rng.uniform(0, math.tau)
                r = RADIUS[rec["tier"]] + 4
                try:
                    self.animals.spawn_at(RAID_KIND, int(rec["cx"] + math.cos(a) * r), int(rec["cy"] + math.sin(a) * r),
                                          0)
                except Exception:
                    pass
            self.msg("%s saldırı altında! Yerleşimi savun." % rec["name"], 4)
            self.sound("warn")
        defense = s["security"] + (25 if present else 0)
        if th["kind"] in ("fire", "storm"):
            defense = 30 + (25 if "water" in s["svcs"] else 0) + (15 if "shelter" in s["svcs"] else 0)
        lost = max(0, th["power"] - defense)
        if th["kind"] == "scarcity":
            for k in list(rec["store"]):
                if k in FOOD_VALUE:
                    rec["store"][k] = int(rec["store"][k] * (0.5 if lost else 0.8))
        elif lost:
            blds = list(rec["buildings"].values())
            rng.shuffle(blds)
            for b in blds[:max(1, lost // 12)]:
                b["dmg"] = min(100.0, b.get("dmg", 0.0) + 15 + lost)
            for k in list(rec["store"])[:3]:
                rec["store"][k] = int(rec["store"][k] * 0.8)
        if lost:
            self._settle_log(rec, "%s zarar verdi. Onarım gerekiyor." % name)
            rec["happy"] = max(0.0, rec.get("happy", 60) - 10)
        else:
            self._settle_log(rec, "%s atlatıldı; savunma yeterliydi." % name)
            if present:
                self.settle_rep_add(rec, "defend", 12, "%s sırasında yerleşimdeydin" % name)
        for r in rec["requests"]:
            if r["type"] == "defend" and not r.get("done") and not lost:
                r["ready"] = True
        if self._settle_near(rec):
            self.msg("%s: %s %s." % (rec["name"], name, "zarar verdi" if lost else "atlatıldı"), 4)
