"""v1.0.0.3.7 — PDF v1.2.4 "Ticaret Yolları": yerleşimler arası ticaret ağı, rotalar, yollar, kervanlar, tüccar
NPC'leri, arz/talep, anlaşmalar, kervan güvenliği, oyuncunun katılımı, ticaret merkezleri, yol geliştirmeleri,
kadim ticaret yolları, mevsim/hava etkileri ve taşıma araçları.

Ekonomi yerleşim ekonomisinin üstüne kuruludur (ikinci bir bağımsız ekonomi yoktur): mallar yerleşim depolarından
alınır, depolarına teslim edilir; fiyatlar yerleşimin arz/talep fiyatıdır (settlement.settle_price).
Sikke sınırı: yerleşim oyuncudan yalnız kasasındaki parayla mal alır, alış-satış arası makas %45 → sınırsız para yok.
Kervanlar uzaktayken yalnız ilerleme değeriyle (hafif simülasyon), oyuncu yakınındayken dünyada çizilerek ilerler."""

import math
import random

from ..config import TILE
from ..items import ITEMS
from .settlement import B, _b, FOOD_VALUE, RADIUS, _rng

COIN = "coin"
SELL_SPREAD = 0.55                # yerleşim oyuncudan alırken satış fiyatının oranı
MAX_ROUTE = 320                   # en uzun rota (karo)

# --------------------------------------------------------------------------------------------- yollar
ROADS = {
    "road_dirt": ("Toprak Yol", {"stone": 0, "fiber": 1}, 1.15, 0.05, "#8a6a44"),
    "road_stone": ("Taş Döşeli Yol", {"stone": 3}, 1.35, 0.12, "#8a8a8e"),
    "road_forest": ("Orman Patikası", {"wood": 1, "fiber": 1}, 1.1, 0.04, "#6a5a3a"),
    "road_pass": ("Dağ Geçidi", {"stone": 4, "rope": 1}, 1.25, 0.10, "#7a7470"),
    "road_desert": ("Çöl Yolu", {"stone": 2, "sand": 2}, 1.2, 0.06, "#c8aa70"),
    "road_bridge": ("Köprü", {"wood": 4, "rope": 2}, 1.3, 0.10, "#9a6a3e"),
    "road_boardwalk": ("Ahşap Geçit", {"wood": 3}, 1.25, 0.08, "#a8804e"),
    "road_swamp": ("Bataklık Yolu", {"wood": 2, "clay": 1}, 1.15, 0.06, "#5a5a3a"),
    "road_tunnel": ("Yeraltı Geçidi", {"stone": 5, "torch": 1}, 1.3, 0.12, "#4a4448"),
    "road_crystal": ("Kristal Yol", {"stone": 3, "crystal_shard": 1}, 1.4, 0.14, "#8ac8d8"),
}
ROAD_SPEED = {k: v[2] for k, v in ROADS.items()}

# --------------------------------------------------------------------------------------------- taşıma
VEHICLES = {
    "pack": {"name": "Sırtta Taşıma", "cap": 20, "speed": 1.0, "dur": 999, "terrain": "her yer"},
    "hand_cart": {"name": "El Arabası", "cap": 40, "speed": 0.9, "dur": 120, "terrain": "yol ve düz arazi"},
    "cargo_cart": {"name": "Yük Arabası", "cap": 80, "speed": 0.8, "dur": 200, "terrain": "yol"},
    "horse_cart": {"name": "At Arabası", "cap": 120, "speed": 1.4, "dur": 240, "terrain": "yol ve ova"},
    "pack_animal": {"name": "Yük Hayvanı", "cap": 60, "speed": 1.2, "dur": 999, "terrain": "her yer"},
    "raft": {"name": "Sal", "cap": 50, "speed": 1.1, "dur": 120, "terrain": "sığ su"},
    "boat": {"name": "Ahşap Tekne", "cap": 100, "speed": 1.6, "dur": 260, "terrain": "su"},
    "caravan_wagon": {"name": "Kervan Arabası", "cap": 200, "speed": 1.0, "dur": 320, "terrain": "yol"},
}
VEHICLE_ITEMS = {
    "hand_cart": ({"wood": 10, "iron_ingot": 1}, "El arabası: 40 birimlik yük, yavaş."),
    "cargo_cart": ({"wood": 18, "iron_ingot": 2, "rope": 2}, "Yük arabası: 80 birim, yolda iyi gider."),
    "horse_cart": ({"wood": 20, "iron_ingot": 3, "rope": 4, "leather": 2}, "At arabası: 120 birim, hızlı."),
    "caravan_wagon": ({"wood": 30, "iron_ingot": 4, "cloth": 4, "rope": 4}, "Kervan arabası: 200 birim."),
}
CARAVANS = {
    "small": {"name": "Küçük Ticaret Kervanı", "cap": 60, "speed": 1.0, "guards": 1, "vehicle": "pack_animal"},
    "large": {"name": "Büyük Ticaret Kervanı", "cap": 180, "speed": 0.8, "guards": 3, "vehicle": "caravan_wagon"},
    "regional": {"name": "Bölgesel Ürün Kervanı", "cap": 100, "speed": 0.9, "guards": 2, "vehicle": "horse_cart"},
    "rare": {"name": "Nadir Eşya Kervanı", "cap": 30, "speed": 1.2, "guards": 3, "vehicle": "horse_cart"},
    "mission": {"name": "Özel Görev Kervanı", "cap": 40, "speed": 1.1, "guards": 2, "vehicle": "pack_animal"},
}
PACK_ANIMAL = {"desert": "camel", "red_canyon": "camel", "savanna": "camel", "tundra": "horse"}

# --------------------------------------------------------------------------------------------- tüccarlar
MERCHANTS = {
    "general": ("Genel Tüccar", ["rope", "torch", "bandage", "cloth", "bread"]),
    "traveling": ("Gezgin Tüccar", ["cloth", "leather", "amethyst", "health_potion", "pet_treat"]),
    "regional": ("Bölgesel Tüccar", []),
    "rare": ("Nadir Eşya Tüccarı", ["ruby", "emerald", "sapphire", "relic", "crystal_shard"]),
    "animal": ("Hayvan Tüccarı", ["saddle", "pet_treat", "feeder", "water_trough"]),
    "ore": ("Maden Tüccarı", ["iron_ore", "copper_ore", "coal", "iron_ingot", "silver_ore"]),
    "alchemy": ("Simya Ürünleri Tüccarı", ["health_potion", "antidote", "herbal_remedy", "stamina_tonic"]),
    "arms": ("Silah ve Zırh Tüccarı", ["spear", "wood_shield", "arrow", "bronze_ingot", "steel_ingot"]),
    "antique": ("Koleksiyon ve Antika Tüccarı", ["ancient_coin", "relic", "flower_pot"]),
    "caravan_lead": ("Kervan Lideri", ["rope", "cloth", "leather"]),
}
REGIONAL_GOODS = {"desert": ["cactus_flesh", "sand", "coconut"], "tropical_forest": ["banana", "tropical_fruit",
                                                                                    "coconut"],
                  "snowy_forest": ["winter_berry", "hide"], "swamp": ["clay", "mushroom"],
                  "volcanic": ["obsidian", "ash"], "mushroom_forest": ["glow_mushroom", "mushroom"],
                  "rocky_mountains": ["iron_ore", "copper_ore"], "meadow": ["wheat", "flower"]}

CONTRACTS = {
    "sell_once": "Tek Seferlik Ürün Satışı", "buy_once": "Tek Seferlik Ürün Alımı", "regular": "Düzenli Teslimat",
    "swap": "Kaynak Takası", "supply": "Belirli Miktarda Ürün Sağlama", "order": "Özel Ürün Siparişi",
    "partner": "Ticaret Ortaklığı", "escort": "Kervan Koruma Anlaşması",
}
UPGRADES = {
    "widen": ("Yol Genişletme", {"stone": 20}, 0.08, 0.02), "surface": ("Zemin İyileştirme", {"stone": 30}, 0.12, 0.02),
    "bridge": ("Köprü İnşası", {"wood": 30, "rope": 6}, 0.10, 0.05),
    "secure": ("Tehlikeli Alanları Güvenli Hâle Getirme", {"wood": 20, "stone": 20}, 0.0, 0.15),
    "rest": ("Dinlenme Noktası", {"wood": 16, "stone": 8}, 0.04, 0.04),
    "caravanserai": ("Kervan Konaklama Alanı", {"wood": 30, "stone": 20, "cloth": 4}, 0.05, 0.08),
    "watch": ("Gözetleme Noktası", {"wood": 24, "rope": 2}, 0.0, 0.12),
    "storage": ("Depolama Alanı", {"wood": 20, "stone": 10}, 0.03, 0.02),
    "signs": ("Yol İşaretleri", {"wood": 6}, 0.05, 0.01),
}
TRADE_REP = ((0, "Bilinmeyen"), (25, "Güvenilir Tüccar"), (70, "Tanınmış Tüccar"), (150, "Usta Tüccar"),
             (300, "Ticaret Efendisi"))

# Ticaret merkezi yapıları (yerleşim yapı kataloğuna eklenir)
_b("big_market", "Büyük Pazar", "common", (3, 2), {"wood": 40, "stone": 20, "cloth": 6}, "stall", emb="coin",
   tier=4, job="merchant", svc="big_market", desc="Tüccar sayısı ve ürün çeşidi artar.")
_b("trade_square", "Ticaret Meydanı", "common", (3, 2), {"stone": 40, "wood": 10}, "board", emb="coin", tier=3,
   svc="trade_square", desc="Yerleşim daha fazla rotaya bağlanabilir.")
_b("merchant_inn", "Tüccar Hanı", "common", (3, 2), {"wood": 34, "stone": 16, "cloth": 4}, "house2", emb="coin",
   tier=3, svc="merchant_inn", desc="Gezgin tüccarlar daha sık uğrar ve daha uzun kalır.")
_b("caravan_stop", "Kervan Konaklama Alanı", "common", (3, 2), {"wood": 30, "stone": 14}, "barn", emb="rope",
   tier=3, svc="caravan_stop", desc="Kervanlar burada dinlenir; kervan güvenliği artar.")
_b("storage_center", "Depolama Merkezi", "common", (3, 2), {"wood": 30, "stone": 30}, "barn", emb="chest",
   tier=4, store=800, svc="storage_center", desc="Büyük depo; ticaret mallarını tutar.")
_b("trade_guild", "Ticaret Loncası", "common", (3, 2), {"wood": 30, "stone": 30, "gold_ingot": 1}, "house2",
   emb="coin", tier=5, svc="trade_guild", desc="Anlaşma sayısı artar, kervan maliyeti düşer.")
_b("regional_hub", "Bölgesel Ticaret Merkezi", "common", (3, 2), {"stone": 60, "wood": 30, "iron_ingot": 4},
   "house2", emb="coin", tier=5, svc="regional_hub", desc="Bölgenin bütün yerleşimleri bu merkeze bağlanır.")
HUB_SVCS = ("market", "big_market", "trade_square", "merchant_inn", "caravan_stop", "storage_center", "trade_guild",
            "regional_hub")


def register():
    for rid, (name, cost, sp, safe, col) in ROADS.items():
        if rid not in ITEMS:
            ITEMS[rid] = {"name": name, "cat": "placeable", "stack": 99, "place": rid, "price": 1,
                          "desc": "Yol parçası: üzerinde %%%d daha hızlı yürünür; ticaret rotalarını hızlandırır ve "
                                  "güvenli kılar." % int((sp - 1) * 100), "road": True}
    for vid, (cost, desc) in VEHICLE_ITEMS.items():
        if vid not in ITEMS:
            ITEMS[vid] = {"name": VEHICLES[vid]["name"], "cat": "tool", "stack": 1, "price": 20,
                          "desc": desc + " Kendi ticaret rotanda taşıma aracı olarak seçilir.", "vehicle": vid}
    from ..recipes import RECIPES, RECIPE_BY_ID
    for rid, (name, cost, sp, safe, col) in ROADS.items():
        if rid not in RECIPE_BY_ID:
            needs = {k: v for k, v in cost.items() if v > 0 and k in ITEMS}
            r = {"id": rid, "out": rid, "n": 4, "needs": needs or {"stone": 1}, "station": None, "time": 1.0}
            RECIPES.append(r)
            RECIPE_BY_ID[rid] = r
    for vid, (cost, desc) in VEHICLE_ITEMS.items():
        if vid not in RECIPE_BY_ID:
            r = {"id": vid, "out": vid, "n": 1, "needs": {k: v for k, v in cost.items() if k in ITEMS},
                 "station": "workbench", "time": 5.0}
            RECIPES.append(r)
            RECIPE_BY_ID[vid] = r
    from ..world import OBJ_SPECS, STRUCTURES
    for rid in ROADS:
        OBJ_SPECS.setdefault(rid, {"hp": 8, "block": False, "floor": True})
        STRUCTURES.add(rid)


register()


def trade_rep_level(v):
    lv = 0
    for i, (t, _n) in enumerate(TRADE_REP):
        if v >= t:
            lv = i
    return lv


def tradeable(item):
    it = ITEMS.get(item) or {}
    if it.get("quest_item") or it.get("cat") in ("quest",) or it.get("hidden") or item in (COIN, "heirloom"):
        return False
    return True


def category(item):
    it = ITEMS.get(item) or {}
    if item.endswith("_ore") or item in ("coal", "diamond", "emerald", "ruby", "sapphire", "amethyst"):
        return "Madenler ve cevherler"
    if item.endswith("_ingot"):
        return "İşlenmiş metaller"
    if it.get("wood") or item in ("wood", "stone", "stone_brick", "brick"):
        return "Kereste ve taş"
    if item.startswith("fish_") or item in ("raw_fish", "cooked_fish"):
        return "Balık ve deniz ürünleri"
    if item in FOOD_VALUE or it.get("food"):
        return "Yemekler ve tarım ürünleri"
    if "potion" in item or item in ("antidote", "herbal_remedy", "medicine"):
        return "İksirler"
    if it.get("cat") == "weapon":
        return "Silahlar"
    if it.get("cat") == "armor":
        return "Zırhlar"
    if it.get("artifact") or item in ("relic", "ancient_coin"):
        return "Arkeolojik eserler"
    if it.get("cat") == "accessory":
        return "Mücevherler"
    if item in ("hide", "leather", "raw_meat", "wool", "egg", "milk"):
        return "Hayvansal ürünler"
    return "Ham kaynaklar"


def weight(item):
    it = ITEMS.get(item) or {}
    if item.endswith("_ingot") or item.endswith("_ore") or item in ("stone", "stone_brick", "brick"):
        return 2.0
    if it.get("cat") in ("weapon", "armor"):
        return 3.0
    return 1.0


class TradeMixin:
    # ---------------------------------------------------------------------- durum
    def _trade_init(self, data):
        data = data or {}
        self.trade = {"routes": {}, "merchants": {}, "contracts": [], "rep": float(data.get("rep", 0)),
                      "nr": int(data.get("nr", 1)), "nc": int(data.get("nc", 1)), "seen_tx": [],
                      "history": list(data.get("history", []))[-40:], "own": data.get("own") or {},
                      "ancient": data.get("ancient") or {}}
        for rid, r in (data.get("routes") or {}).items():
            if isinstance(r, dict) and r.get("a") and r.get("b"):
                self.trade["routes"][rid] = r
        for mid, m in (data.get("merchants") or {}).items():
            if isinstance(m, dict):
                self.trade["merchants"][mid] = m
        for c in data.get("contracts") or []:
            if isinstance(c, dict) and c.get("type") in CONTRACTS:
                self.trade["contracts"].append(c)
        self.trade["seen_tx"] = list(data.get("seen_tx", []))[-200:]
        self._tr_t = 0.0

    def _trade_dump(self):
        t = self.trade
        return {"routes": t["routes"], "merchants": t["merchants"], "contracts": t["contracts"], "rep": t["rep"],
                "nr": t["nr"], "nc": t["nc"], "history": t["history"][-40:], "own": t["own"],
                "ancient": t["ancient"], "seen_tx": t["seen_tx"][-200:]}

    def trade_log(self, text):
        self.trade["history"].append([self.day, text])
        del self.trade["history"][:-40]

    # ---------------------------------------------------------------------- ağ
    def trade_nodes(self):
        """Ticarete açık yerleşimler (terk edilmişler hariç)."""
        return [r for r in self.setl["list"].values() if not r.get("abandoned")]

    def trade_links(self, rec):
        """Bu yerleşimin coğrafi olarak ulaşılabilir komşuları: [(kayıt, mesafe, durum)]."""
        out = []
        for o in self.trade_nodes():
            if o["id"] == rec["id"]:
                continue
            d = math.hypot(o["cx"] - rec["cx"], o["cy"] - rec["cy"])
            if d <= MAX_ROUTE * (1.5 if "regional_hub" in self._svcs(rec) else 1.0):
                out.append((o, d))
        out.sort(key=lambda x: x[1])
        return out

    def _svcs(self, rec):
        return {B[b["type"]]["svc"] for b in rec["buildings"].values() if B.get(b["type"]) and B[b["type"]]["svc"]}

    def route_capacity(self, rec):
        s = self._svcs(rec)
        n = 1 + rec["tier"] // 2 + (1 if "trade_square" in s else 0) + (2 if "regional_hub" in s else 0)
        if rec["kind"] == "village":
            n += 1
        return n

    def routes_of(self, sid):
        return [r for r in self.trade["routes"].values() if sid in (r["a"], r["b"])]

    # ---------------------------------------------------------------------- güzergâh
    def plan_path(self, a, b):
        """İki yerleşim arası güzergâh: düz hat, su/engel varsa sapmalı alternatifler. (yol noktaları, rapor)."""
        w = getattr(self, "surface", self.world)
        from ..biomes import WATER, DEEP, BIOMES
        best = None
        ax, ay, bx, by = a["cx"], a["cy"], b["cx"], b["cy"]
        L = math.hypot(bx - ax, by - ay) or 1.0
        nx, ny = -(by - ay) / L, (bx - ax) / L
        for off in (0, 0.25, -0.25, 0.45, -0.45):
            mx, my = (ax + bx) / 2 + nx * L * off, (ay + by) / 2 + ny * L * off
            pts = [(ax, ay), (mx, my), (bx, by)]
            samples = []
            for i in range(2):
                (x0, y0), (x1, y1) = pts[i], pts[i + 1]
                seg = max(1, int(math.hypot(x1 - x0, y1 - y0) / 6))
                for k in range(seg):
                    t = k / float(seg)
                    samples.append((int(x0 + (x1 - x0) * t), int(y0 + (y1 - y0) * t)))
            samples.append((bx, by))
            water = road = danger = 0
            biomes = set()
            for (x, y) in samples:
                t_ = w.tile_at(x, y) if (x >> 4, y >> 4) in w.chunks else w.gen_tile(x, y)
                if t_ in (WATER, DEEP):
                    water += 1
                fl = w.floor_at(x, y) if hasattr(w, "floor_at") else None
                if fl is not None and fl["kind"] in ROADS:
                    road += 1
                bm = w.biome_at(x, y)
                biomes.add(bm)
                danger += BIOMES.get(bm, {}).get("danger", 1)
            n = len(samples)
            length = sum(math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(2))
            cost = length * (1 + water / float(n) * 4)
            rep = {"len": round(length), "water": water / float(n), "road": road / float(n),
                   "danger": danger / float(n), "biomes": sorted(biomes), "off": off}
            if best is None or cost < best[0]:
                best = (cost, [[int(p[0]), int(p[1])] for p in pts], rep)
        return best[1], best[2]

    # ---------------------------------------------------------------------- rota oluşturma
    def route_create(self, a_id, b_id, goods=None, method="pack_animal", caravan="small", merchant=None):
        a, b = self.settlement(a_id), self.settlement(b_id)
        if not a or not b or a_id == b_id:
            return False, "Başlangıç ve hedef yerleşim seçilmeli."
        if any({r["a"], r["b"]} == {a_id, b_id} for r in self.trade["routes"].values()):
            return False, "Bu iki yerleşim arasında zaten bir rota var."
        for rec in (a, b):
            if len(self.routes_of(rec["id"])) >= self.route_capacity(rec):
                return False, "%s daha fazla rotaya bağlanamaz (ticaret merkezi yapısı gerekir)." % rec["name"]
        d = math.hypot(a["cx"] - b["cx"], a["cy"] - b["cy"])
        if d > MAX_ROUTE * 1.5:
            return False, "Yerleşimler çok uzak (en çok %d karo)." % MAX_ROUTE
        pts, rep = self.plan_path(a, b)
        note = ""
        if rep["water"] > 0.25 and method not in ("raft", "boat"):
            note = "Güzergâhta su geçişi var: köprü yapılmalı ya da tekne/sal kullanılmalı."
            if rep["water"] > 0.5:
                return False, "Uygun kara yolu yok. %s" % note
        if method in VEHICLE_ITEMS and not self.rules.get("creative") and self.inventory.count(method) <= 0:
            return False, "%s envanterinde yok." % VEHICLES[method]["name"]
        rid = "R%d" % self.trade["nr"]
        self.trade["nr"] += 1
        r = {"id": rid, "a": a_id, "b": b_id, "path": pts, "len": rep["len"], "rep": rep, "status": "open",
             "goods": dict(goods or {}), "back": {}, "method": method, "caravan": caravan, "up": {},
             "merchant": merchant, "day": self.day, "trips": 0, "lost": 0, "prog": None, "note": note,
             "owner": "player"}
        self.trade["routes"][rid] = r
        self.trade_log("Rota kuruldu: %s – %s" % (a["name"], b["name"]))
        self._trade_ancient_roll(r)
        if hasattr(self, "guild_xp_event"):
            self.guild_xp_event("trade_route", 1)
        return True, rid

    def route_set(self, rid, status=None, goods=None, method=None, caravan=None):
        r = self.trade["routes"].get(rid)
        if not r:
            return False
        if status in ("open", "paused"):
            r["status"] = status
        if goods is not None:
            r["goods"] = {k: int(v) for k, v in goods.items() if v > 0 and tradeable(k)}
        if method in VEHICLES:
            r["method"] = method
        if caravan in CARAVANS:
            r["caravan"] = caravan
        return True

    def route_delete(self, rid):
        r = self.trade["routes"].pop(rid, None)
        if r and r.get("prog"):
            a = self.settlement(r["a"])
            if a:                                     # yoldaki mallar kaynağa geri döner
                for k, v in (r["prog"].get("load") or {}).items():
                    a["store"][k] = a["store"].get(k, 0) + v
        return r is not None

    def route_quality(self, r):
        """(hız çarpanı, güvenlik 0-1, açıklama)."""
        rep = r["rep"]
        q = 1.0 + rep.get("road", 0) * 0.4
        safe = 0.75 - rep.get("danger", 1) * 0.08 + rep.get("road", 0) * 0.15
        for u in r["up"]:
            q += UPGRADES[u][2]
            safe += UPGRADES[u][3]
        cv = CARAVANS[r["caravan"]]
        safe += cv["guards"] * 0.05
        q *= VEHICLES.get(r["method"], VEHICLES["pack"])["speed"] * cv["speed"]
        season = getattr(self, "season", "spring")
        wx = self.weather() if hasattr(self, "weather") else None
        why = []
        if season == "winter" and any(bm in ("snowy_mountains", "snowy_forest", "tundra", "rocky_mountains")
                                      for bm in rep.get("biomes", ())):
            q *= 0.7
            why.append("Kar dağ geçitlerini yavaşlatıyor")
        if wx and wx.get("id") in ("rain", "storm", "heavy_rain") and rep.get("road", 0) < 0.5:
            q *= 0.8
            why.append("Yağmur toprak yolları zorlaştırıyor")
        if wx and wx.get("id") == "storm" and r["method"] in ("boat", "raft"):
            safe -= 0.25
            why.append("Fırtına su yolculuğunu tehlikeli kılıyor")
        if not self.rules.get("hostile", True):
            safe += 0.2
        if self.rules.get("apocalypse"):
            safe -= 0.15
        return max(0.3, q), max(0.05, min(0.98, safe)), why

    def route_days(self, r):
        q, _s, _w = self.route_quality(r)
        return max(0.25, r["len"] / (120.0 * q))

    def route_upgrade(self, rid, key):
        r = self.trade["routes"].get(rid)
        if not r or key not in UPGRADES or key in r["up"]:
            return False, "Bu geliştirme yapılamaz."
        if len(r["up"]) >= 6:
            return False, "Bu güzergâhta yeterince yapı var."
        name, cost, _q, _s = UPGRADES[key]
        cost = {k: v for k, v in cost.items() if k in ITEMS}
        if not self.rules.get("creative"):
            if not self.inventory.has_all(cost):
                return False, "Malzeme yetersiz."
            for k, v in cost.items():
                self.inventory.remove(k, v)
        r["up"][key] = self.day
        self.trade_log("%s: %s yapıldı" % (self._route_name(r), name))
        return True, name

    def _route_name(self, r):
        a, b = self.settlement(r["a"]), self.settlement(r["b"])
        return "%s – %s" % (a["name"] if a else "?", b["name"] if b else "?")

    # ---------------------------------------------------------------------- kervan simülasyonu
    def update_trade(self, dt):
        self._tr_t = getattr(self, "_tr_t", 0.0) - dt
        # yakın kervanlar her kare ilerler (görünür hareket); uzaktakiler saniyede bir
        p = self.player
        for r in self.trade["routes"].values():
            pr = r.get("prog")
            if not pr:
                continue
            near = False
            pos = self.caravan_pos(r)
            if pos and math.hypot(pos[0] * TILE - p.x, pos[1] * TILE - p.y) < 900:
                near = True
            if near or self._tr_t <= 0:
                step = dt if near else 1.0
                self._caravan_step(r, step, near)
        if self._tr_t <= 0:
            self._tr_t = 1.0
            self._trade_second()

    def _trade_second(self):
        for r in list(self.trade["routes"].values()):
            if r["status"] == "open" and not r.get("prog") and r.get("next", -1) <= self.day:
                self._caravan_depart(r)
        if self.trade.get("mday") != self.day:
            self.trade["mday"] = self.day
            self._merchants_daily()
            self._contracts_daily()

    def _caravan_depart(self, r):
        a, b = self.settlement(r["a"]), self.settlement(r["b"])
        if not a or not b:
            return
        cap = CARAVANS[r["caravan"]]["cap"]
        cap = min(cap, VEHICLES.get(r["method"], VEHICLES["pack"])["cap"] * (2 if r["caravan"] == "large" else 1))
        load = {}
        used = 0.0
        for item, want in r["goods"].items():
            have = a["store"].get(item, 0)
            n = min(have, want, int((cap - used) / weight(item)))
            if n > 0:
                load[item] = n
                a["store"][item] -= n
                if a["store"][item] <= 0:
                    del a["store"][item]
                used += n * weight(item)
        if not load and not r["goods"]:            # mal seçilmemiş: kaynaktaki fazlalık otomatik gider
            for item, have in sorted(a["store"].items(), key=lambda kv: -kv[1])[:3]:
                if tradeable(item) and have > 10:
                    n = min(have - 10, int((cap - used) / weight(item)))
                    if n > 0:
                        load[item] = n
                        a["store"][item] -= n
                        used += n * weight(item)
        if not load:
            r["next"] = self.day + 1
            return
        days = self.route_days(r)
        r["prog"] = {"t": 0.0, "total": days * 1440.0, "load": load, "dir": 1, "slow": 0.0, "escort": 0.0,
                     "event": None, "tx": "%s:%d:%d" % (r["id"], self.day, r["trips"])}
        self.trade_log("Kervan yola çıktı: %s (%d birim)" % (self._route_name(r), sum(load.values())))

    def caravan_pos(self, r):
        pr = r.get("prog")
        if not pr:
            return None
        f = max(0.0, min(1.0, pr["t"] / max(1.0, pr["total"])))
        pts = r["path"]
        segs = [math.hypot(pts[i + 1][0] - pts[i][0], pts[i + 1][1] - pts[i][1]) for i in range(len(pts) - 1)]
        tot = sum(segs) or 1.0
        d = f * tot
        for i, s in enumerate(segs):
            if d <= s or i == len(segs) - 1:
                t = d / s if s else 0
                return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
            d -= s
        return tuple(pts[-1])

    def _caravan_step(self, r, step, near):
        pr = r["prog"]
        speed = 1.0
        if pr["slow"] > 0:
            pr["slow"] -= step
            speed = 0.5
        p = self.player
        pos = self.caravan_pos(r)
        if pos and math.hypot(pos[0] * TILE - p.x, pos[1] * TILE - p.y) < 12 * TILE:
            pr["escort"] += step                    # oyuncu kervana eşlik ediyor
        pr["t"] += step * speed
        if pr.get("event") is None and pr["t"] > pr["total"] * 0.45:
            self._caravan_hazard(r, near)
        if pr["t"] >= pr["total"]:
            self._caravan_arrive(r)

    def _caravan_hazard(self, r, near):
        pr = r["prog"]
        _q, safe, why = self.route_quality(r)
        if pr["escort"] > 30:
            safe = min(0.98, safe + 0.25)
        rng = _rng(self.seed, r["id"], r["trips"], "hz")
        if rng.random() < safe:
            pr["event"] = "safe"
            return
        kind = rng.choice(["slow", "reroute", "guards", "damage"])
        pr["event"] = kind
        name = self._route_name(r)
        if kind == "slow":
            pr["slow"] = 120.0
            self.trade_log("%s: kervan kötü yol nedeniyle yavaşladı." % name)
        elif kind == "reroute":
            pr["total"] *= 1.25
            self.trade_log("%s: tehlike nedeniyle alternatif güzergâh izlendi; teslimat gecikecek." % name)
        elif kind == "guards":
            self.trade_log("%s: yaratık saldırısı! Koruyucular savunmaya geçti." % name)
            if near and self.rules.get("hostile", True):
                pos = self.caravan_pos(r)
                for k in range(2):
                    try:
                        self.animals.spawn_at("wolf", int(pos[0]) + 4 + k, int(pos[1]) + 3, 0)
                    except Exception:
                        pass
                self.msg("Kervan saldırı altında! Koru.", 3)
            if CARAVANS[r["caravan"]]["guards"] < 2 and pr["escort"] < 30:
                self._caravan_lose(r, 0.15)
        else:
            self._caravan_lose(r, 0.25 if pr["escort"] < 30 else 0.1)

    def _caravan_lose(self, r, frac):
        pr = r["prog"]
        lost = 0
        for k in list(pr["load"]):
            n = int(pr["load"][k] * frac)
            pr["load"][k] -= n
            lost += n
        r["lost"] += lost
        if lost:
            self.trade_log("%s: %d birim mal zarar gördü." % (self._route_name(r), lost))

    def _caravan_arrive(self, r):
        pr = r.pop("prog")
        r["prog"] = None
        if pr["tx"] in self.trade["seen_tx"]:
            return                                    # aynı teslimat iki kez işlenmez
        self.trade["seen_tx"].append(pr["tx"])
        a, b = self.settlement(r["a"]), self.settlement(r["b"])
        if not b:
            return
        income = 0
        for k, n in pr["load"].items():
            if n <= 0:
                continue
            price = self.settle_price(b, k)
            b["store"][k] = b["store"].get(k, 0) + n
            income += int(price * n * 0.5)
        pay = min(income, b.get("coins", 0) + 40)
        b["coins"] = max(0, b.get("coins", 0) - pay)
        if a:
            a["coins"] = a.get("coins", 0) + pay
        r["trips"] += 1
        r["next"] = self.day + 1
        self.trade["rep"] += 2 + (3 if pr["escort"] > 30 else 0)
        for rec in (a, b):
            if rec:
                self.settle_rep_add(rec, "trade", 2, "Ticaret kervanı (%s)" % self._route_name(r))
        if pr["escort"] > 30:
            self.give({COIN: 5 + r["trips"] % 5}) if COIN in ITEMS else None
            self.msg("Kervana eşlik ettin: ticari itibarın arttı.", 3)
        self.trade_log("Kervan ulaştı: %s → %s (%d Sikke ödendi)" % (a["name"] if a else "?", b["name"], pay))
        self._contracts_on_delivery(r, pr["load"])
        if hasattr(self, "guild_xp_event"):
            self.guild_xp_event("caravan", 1)

    # ---------------------------------------------------------------------- oyuncunun alım satımı
    def market_offer(self, sid):
        """Yerleşimin satabileceği mallar: [(eşya, stok, birim fiyat)]."""
        rec = self.settlement(sid)
        out = []
        if not rec:
            return out
        disc = 1 - (1 - self.settle_discount(rec) - self.trade_discount()) * self.trait("price")   # 1.0.0.4.2 Tüccar
        for k, n in sorted(rec["store"].items()):
            if n > 0 and tradeable(k) and k in ITEMS:
                out.append((k, n, max(1, int(round(self.settle_price(rec, k) * (1 - disc))))))
        for m in self.merchants_at(sid):
            for k, n, pr in m.get("stock", []):
                if n > 0 and k in ITEMS:
                    out.append((k, n, max(1, int(round(pr * (1 - disc))))))
        return out

    def trade_discount(self):
        return (0.0, 0.02, 0.04, 0.06, 0.08)[trade_rep_level(self.trade["rep"])]

    def market_buy(self, sid, item, n=1):
        rec = self.settlement(sid)
        if not rec or n <= 0:
            return False, ""
        price = None
        for k, have, pr in self.market_offer(sid):
            if k == item and have >= n:
                price = pr
                break
        if price is None:
            return False, "Stokta yok."
        total = price * n
        if self.inventory.count(COIN) < total:
            return False, "Yeterli Sikke yok (%d gerekli)." % total
        if not self.inventory.can_add_all({item: n}):
            return False, "Envanter dolu!"
        self.inventory.remove(COIN, total)
        if rec["store"].get(item, 0) >= n:
            rec["store"][item] -= n
            if rec["store"][item] <= 0:
                del rec["store"][item]
        else:
            for m in self.merchants_at(sid):
                for row in m.get("stock", []):
                    if row[0] == item and row[1] >= n:
                        row[1] -= n
                        break
        rec["coins"] = rec.get("coins", 0) + total
        self.give({item: n})
        self.trade["rep"] += 0.2 * n
        self.settle_rep_add(rec, "trade", 1, "Alışveriş") if total >= 20 else None
        self.sound("coin")
        return True, "%s x%d alındı (%d Sikke)." % (ITEMS[item]["name"], n, total)

    def sell_price_to(self, sid, item):
        rec = self.settlement(sid)
        if not rec or not tradeable(item):
            return 0
        return max(1, int(self.settle_price(rec, item) * SELL_SPREAD))

    def market_sell(self, sid, item, n=1):
        rec = self.settlement(sid)
        if not rec or n <= 0 or self.inventory.count(item) < n:
            return False, ""
        if not tradeable(item):
            return False, "Bu eşya satılamaz."
        each = self.sell_price_to(sid, item)
        total = each * n
        kasa = rec.get("coins", 0) + 30
        if total > kasa:
            return False, "%s kasasında yeterli Sikke yok (en çok %d)." % (rec["name"], kasa)
        self.inventory.remove(item, n)
        rec["store"][item] = rec["store"].get(item, 0) + n
        rec["coins"] = max(0, rec.get("coins", 0) - total)
        self.give({COIN: total})
        self.trade["rep"] += 0.15 * n
        self.sound("coin")
        if hasattr(self, "guild_xp_event"):
            self.guild_xp_event("sell", n)
        return True, "%s x%d satıldı (%d Sikke)." % (ITEMS[item]["name"], n, total)

    # ---------------------------------------------------------------------- tüccarlar
    def _merchants_daily(self):
        nodes = self.trade_nodes()
        if not nodes:
            return
        rng = _rng(self.seed, "merch", self.day)
        want = min(10, 2 + len(nodes) * 2)
        if len(self.trade["merchants"]) < want:
            kinds = list(MERCHANTS)
            kind = kinds[len(self.trade["merchants"]) % len(kinds)]
            home = rng.choice(nodes)
            from ..npcs import NAMES_M, NAMES_F
            mid = "M%d" % (len(self.trade["merchants"]) + 1)
            f = rng.random() < 0.5
            self.trade["merchants"][mid] = {
                "id": mid, "name": rng.choice(NAMES_F if f else NAMES_M), "female": f, "kind": kind,
                "spec": MERCHANTS[kind][0], "home": home["id"], "at": home["id"], "stock": [], "hist": 0,
                "rep": 0, "terms": "Peşin ödeme · iade yok" if kind != "caravan_lead" else "Teslimatta ödeme",
                "until": self.day + 2, "wander": kind in ("traveling", "caravan_lead", "rare", "antique")}
        for m in self.trade["merchants"].values():
            if m["wander"] and self.day >= m.get("until", 0):
                here = self.settlement(m["at"])
                cand = [o for o, d in self.trade_links(here)] if here else nodes
                cand = cand or nodes
                dest = rng.choice(cand)
                m["at"] = dest["id"]                  # aynı tüccar aynı anda tek yerde bulunur
                stay = 2 + (2 if "merchant_inn" in self._svcs(dest) else 0)
                m["until"] = self.day + stay
            here = self.settlement(m["at"])
            goods = MERCHANTS[m["kind"]][1] or REGIONAL_GOODS.get(here.get("biome") if here else "", ["rope"])
            m["stock"] = []
            for it in goods:
                if it in ITEMS:
                    base = self.settle_price(here, it) if here else 5
                    m["stock"].append([it, rng.randint(1, 5), max(1, int(base * 1.15))])

    def merchants_at(self, sid):
        return [m for m in self.trade["merchants"].values() if m["at"] == sid]

    # ---------------------------------------------------------------------- anlaşmalar
    def contract_offers(self, sid):
        """Yerleşimin önerdiği anlaşmalar (günlük, seed ile)."""
        rec = self.settlement(sid)
        if not rec:
            return []
        rng = _rng(self.seed, sid, self.day, "offers")
        pool = [k for k in ("wood", "stone", "iron_ingot", "cloth", "leather", "bread", "rope", "coal",
                            "cooked_meat", "raw_fish") if k in ITEMS]
        out = []
        n_off = 2 + (1 if "trade_guild" in self._svcs(rec) else 0)
        for i, typ in enumerate(rng.sample(list(CONTRACTS), n_off + 1)):
            it = rng.choice(pool)
            q = rng.randint(5, 25)
            price = self.settle_price(rec, it)
            c = {"type": typ, "sid": sid, "item": it, "n": q, "to": sid, "due": self.day + rng.randint(2, 5),
                 "pay": int(price * q * (1.1 if typ in ("supply", "order", "regular") else 0.9)),
                 "reward": 3 + q // 4, "cancel": "İptal edilirse ticari itibar -5", "key": "%s:%d:%d" % (sid, self.day,
                                                                                                         i)}
            if typ == "swap":
                c["give"] = rng.choice([p for p in pool if p != it])
                c["give_n"] = max(1, q // 2)
            if typ == "regular":
                c["every"] = 3
                c["times"] = 3
            if typ == "escort":
                c["item"], c["n"], c["pay"] = None, 0, 30 + rec["tier"] * 6
            if typ == "partner":
                c["item"], c["n"], c["pay"] = None, 0, 0
                c["share"] = 0.1
            out.append(c)
        return out

    def contract_accept(self, offer):
        if any(c["key"] == offer["key"] for c in self.trade["contracts"]):
            return False, "Bu anlaşma zaten kabul edildi."
        active = [c for c in self.trade["contracts"] if c.get("state") == "active"]
        if len(active) >= 3 + trade_rep_level(self.trade["rep"]):
            return False, "Aynı anda daha fazla anlaşma yürütemezsin."
        c = dict(offer)
        if c["type"] == "buy_once":
            rec = self.settlement(c["sid"])
            if not (rec and rec["store"].get(c["item"], 0) >= c["n"]):
                return False, "%s deposunda yeterli %s yok." % (rec["name"] if rec else "?", ITEMS[c["item"]]["name"])
            if self.inventory.count(COIN) < c["pay"]:
                return False, "Yeterli Sikke yok (%d gerekli)." % c["pay"]
        c["state"] = "active"
        c["id"] = "C%d" % self.trade["nc"]
        self.trade["nc"] += 1
        self.trade["contracts"].append(c)
        if c["type"] == "buy_once":
            rec["store"][c["item"]] -= c["n"]
            self.inventory.remove(COIN, c["pay"])
            self.give({c["item"]: c["n"]}) if self.inventory.can_add_all({c["item"]: c["n"]}) else \
                self.drop_items({c["item"]: c["n"]}, self.player.x, self.player.y)
            c["state"] = "done"
            self.trade["rep"] += c["reward"]
            return True, "Alım tamamlandı."
        return True, "Anlaşma kabul edildi: %s" % CONTRACTS[c["type"]]

    def contract_deliver(self, cid):
        c = next((x for x in self.trade["contracts"] if x.get("id") == cid), None)
        if not c or c.get("state") != "active":
            return False, ""
        rec = self.settlement(c["to"])
        if c["type"] in ("escort", "partner"):
            return False, "Bu anlaşma kervan teslimatlarıyla ilerler."
        if c["type"] == "swap":
            if self.inventory.count(c["item"]) < c["n"]:
                return False, "Envanterde yeterli %s yok." % ITEMS[c["item"]]["name"]
            if not self.inventory.can_add_all({c["give"]: c["give_n"]}):
                return False, "Envanter dolu!"
            self.inventory.remove(c["item"], c["n"])
            rec["store"][c["item"]] = rec["store"].get(c["item"], 0) + c["n"]
            self.give({c["give"]: c["give_n"]})
        else:
            if self.inventory.count(c["item"]) < c["n"]:
                return False, "Envanterde %d %s gerekli." % (c["n"], ITEMS[c["item"]]["name"])
            self.inventory.remove(c["item"], c["n"])
            rec["store"][c["item"]] = rec["store"].get(c["item"], 0) + c["n"]
            self.give({COIN: c["pay"]})
        c["times"] = c.get("times", 1) - 1
        if c["times"] <= 0:
            c["state"] = "done"
        else:
            c["due"] = self.day + c.get("every", 3)
        self.trade["rep"] += c["reward"]
        self.settle_rep_add(rec, "trade", c["reward"], "Anlaşma teslimatı")
        self.trade_log("Anlaşma teslim edildi: %s (%s)" % (CONTRACTS[c["type"]], rec["name"]))
        return True, "Teslim edildi. +%d Sikke" % c["pay"] if c["type"] != "swap" else "Takas tamamlandı."

    def contract_cancel(self, cid):
        c = next((x for x in self.trade["contracts"] if x.get("id") == cid), None)
        if not c or c.get("state") != "active":
            return False
        c["state"] = "cancelled"
        self.trade["rep"] = max(0.0, self.trade["rep"] - 5)
        return True

    def _contracts_daily(self):
        for c in self.trade["contracts"]:
            if c.get("state") == "active" and c.get("due") is not None and self.day > c["due"] and \
                    c["type"] not in ("partner",):
                c["state"] = "failed"
                self.trade["rep"] = max(0.0, self.trade["rep"] - 4)
                self.trade_log("Anlaşma süresi doldu: %s" % CONTRACTS[c["type"]])

    def _contracts_on_delivery(self, r, load):
        for c in self.trade["contracts"]:
            if c.get("state") != "active":
                continue
            if c["type"] == "escort" and c["sid"] in (r["a"], r["b"]):
                c["state"] = "done"
                self.give({COIN: c["pay"]})
                self.trade["rep"] += c["reward"]
            if c["type"] == "partner" and c["sid"] in (r["a"], r["b"]):
                share = int(sum(load.values()) * c.get("share", 0.1))
                if share:
                    self.give({COIN: share})

    # ---------------------------------------------------------------------- kadim ticaret yolları
    def _trade_ancient_roll(self, r):
        rng = _rng(self.seed, "ancient", r["a"], r["b"])
        if rng.random() > 0.35:
            return
        pts = r["path"]
        mx, my = pts[len(pts) // 2]
        w = self.world
        for _ in range(20):
            tx, ty = mx + rng.randint(-8, 8), my + rng.randint(-8, 8)
            if (tx >> 4, ty >> 4) in w.chunks and w.obj_at(tx, ty) is None and not w.tile_blocked(tx, ty):
                o = w.place("old_chest", tx, ty)
                o["data"]["items"] = [["ancient_coin", rng.randint(2, 5)], ["relic", 1]] + [None] * 4
                o["data"]["ancient"] = True
                key = "%d:%d" % (tx, ty)
                self.trade["ancient"][key] = {"route": r["id"], "day": self.day}
                self.trade_log("Rota üzerinde terk edilmiş bir kervan kalıntısı görüldü.")
                try:
                    self.add_marker("Eski Kervan", "chest", tx, ty, layer=0)
                    self.journal_event("Kadim ticaret yolu: eski kervan kalıntısı bulundu")
                except Exception:
                    pass
                return

    def trade_price_mod(self, rec, item):
        """Rotası kapalı/olmayan yerleşimde dışarıdan gelen mallar pahalılaşır."""
        rs = [r for r in self.routes_of(rec["id"]) if r["status"] == "open"]
        if not rs and item not in rec["store"]:
            return 1.2
        return 1.0
