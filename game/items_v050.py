"""v0.5.0 eşyaları, istasyonları ve tarifleri: tarım ürünleri ve tohumları, tarım araçları, gübre, çiftlik ürünleri,
balık türleri ve yemler, yemekler (bölgesel), pişirme istasyonları, tarihî eserler, sergiler, dekor, kamp, sal/tekne,
kıyafetler. Merkezî eşya ve tarif modeline eklenir (aynı işi yapan ikinci bir sistem yoktur)."""

from .items import ITEMS
from .recipes import STATIONS
from .equipment import _reg_item, _reg_recipe
from .farming import CROPS
from .fishing import FISH
from .archaeology import ARTIFACTS
from . import npcs

PRODUCE = {  # ürün: (ad, açlık, su, besin, değer, açıklama)
    "wheat": ("Buğday", 0, 0, 0, 2, "Un yapılır."), "corn": ("Mısır", 8, 2, 6, 3, "Ateşte közlenir."),
    "potato": ("Patates", 6, 0, 5, 2, "Pişirince doyurucu."), "carrot": ("Havuç", 7, 3, 7, 2, "Çiğ de yenir."),
    "onion": ("Soğan", 3, 1, 3, 2, "Yemeklere lezzet katar."), "tomato": ("Domates", 6, 6, 6, 3, "Sulu ve taze."),
    "pumpkin": ("Kabak", 6, 3, 6, 5, "Turta ve çorbaya."), "beans": ("Fasulye", 5, 0, 7, 2, "Pişirilmeli."),
    "rice": ("Pirinç", 2, 0, 2, 2, "Pişirilmeli."), "strawberry": ("Çilek", 7, 4, 6, 3, "Tatlı bir meyve."),
    "blueberry": ("Yaban Mersini", 6, 3, 7, 3, "Küçük ve besleyici."), "grape": ("Üzüm", 7, 5, 6, 3, "Salkım salkım."),
    "watermelon": ("Karpuz", 8, 20, 4, 6, "Susuzluğu giderir."), "melon": ("Kavun", 9, 14, 5, 5, "Kokulu ve tatlı."),
    "cotton": ("Pamuk", 0, 0, 0, 2, "Dokuma tezgâhında kumaş olur."),
    "healing_herb": ("Şifalı Ot", 2, 0, 3, 4, "İlaç ve yemeklerde."),
    "glowcap": ("Işıl Mantar", 6, 0, 6, 6, "Mantar Ormanı'na özgü; karanlıkta parlar."),
    "ember_pepper": ("Kor Biberi", 3, 0, 3, 6, "Volkanik toprakta yetişir; ağzı yakar."),
}
RAW_EDIBLE = {"corn", "carrot", "tomato", "strawberry", "blueberry", "grape", "watermelon", "melon", "onion",
              "glowcap", "healing_herb", "ember_pepper"}
# yemekler: kimlik -> (ad, açlık, su, besin, değer, bölge ya da None, güçlendirme ya da None, açıklama)
DISHES = {
    "roasted_corn": ("Közlenmiş Mısır", 18, 0, 14, 6, None, None, "Kamp ateşinde közlenmiş mısır."),
    "baked_potato": ("Fırın Patates", 22, 0, 16, 5, None, None, "Közde pişmiş patates."),
    "vegetable_soup": ("Sebze Çorbası", 30, 18, 26, 12, None, ("stamina_regen", 0.3, 240), "Sıcak ve besleyici."),
    "mushroom_soup": ("Mantar Çorbası", 28, 16, 22, 10, None, None, "Ormanın mantarlarından."),
    "porridge": ("Sütlü Lapa", 26, 8, 22, 9, None, ("stamina_regen", 0.2, 180), "Kahvaltılık."),
    "rice_beans": ("Pilav ve Fasulye", 34, 0, 30, 12, None, None, "Doyurucu bir tabak."),
    "bread": ("Ekmek", 26, 0, 18, 8, None, None, "Fırından taze ekmek."),
    "omelette": ("Omlet", 26, 0, 26, 10, None, None, "Yumurta ve soğan."),
    "stir_fry": ("Sebze Sote", 28, 6, 28, 11, None, None, "Mısır, havuç ve fasulye."),
    "pumpkin_pie": ("Kabak Turtası", 34, 0, 26, 16, None, ("stamina_regen", 0.3, 300), "Sonbaharın tadı."),
    "grilled_fish": ("Izgara Balık", 30, 2, 26, 10, None, None, "Herhangi bir balıktan."),
    "forest_pie": ("Orman Meyveli Turta", 36, 4, 30, 18, "forest", ("dmg", 0.1, 240),
                   "Yeşil Orman köylerinin tarifi; meyveler ve tereyağlı hamur."),
    "desert_wrap": ("Kaktüslü Dürüm", 28, 14, 24, 14, "desert", ("res_heat", 0.35, 300),
                    "Vaha kasabalarının serinleten dürümü."),
    "snow_broth": ("Dağ Kulübesi Çorbası", 36, 16, 30, 16, "snow", ("res_cold", 0.4, 360),
                   "Karlı bölgelerin sıcak, yağlı çorbası."),
    "swamp_stew": ("Bataklık Balık Güveci", 34, 14, 30, 16, "swamp", ("res_poison", 0.4, 300),
                   "Kazıklı köylerin pirinçli balık güveci."),
    "tropical_salad": ("Tropikal Meyve Salatası", 24, 18, 26, 14, "tropical", ("stamina_regen", 0.4, 240),
                       "Muz, hindistan cevizi ve tropikal meyve."),
    "ember_skewer": ("Kor Şiş", 34, 0, 26, 18, "volcanic", ("res_heat", 0.5, 360),
                     "Kül Gezginlerinin acı biberli şişi."),
    "glowcap_roast": ("Işıl Mantar Kızartması", 26, 0, 24, 16, "mushroom", ("light", 80, 300),
                      "Işık Halkı'nın tarifi: yiyeni karanlıkta daha iyi görür."),
    "berry_jam": ("Meyve Reçeli", 14, 4, 10, 8, None, None, "Uzun süre bozulmaz."),
    "fish_pie": ("Balık Böreği", 34, 0, 30, 15, None, None, "Fırında balıklı börek."),
}
FISH_FOOD = {0: 6, 1: 8, 2: 10, 3: 12}


def register():
    if "hoe" in ITEMS:
        return
    for k, (nm, fd, wt, nu, val, desc) in PRODUCE.items():
        d = {"name": nm, "cat": "food" if k in RAW_EDIBLE or fd else "resource", "stack": 30, "value": val,
             "desc": desc, "crop_item": True}
        if fd:
            d.update({"food": fd, "water": wt, "nutr": nu})
        if k in ("wheat", "cotton", "rice", "beans", "potato", "pumpkin"):
            d["material"] = True
        _reg_item(k, d)
    for cid, c in CROPS.items():
        _reg_item("seed_" + cid, {"name": "%s Tohumu" % c["name"], "cat": "resource", "stack": 50, "seed": cid,
                                  "value": 1, "desc": "Sürülmüş tarlaya ek (tohumu seç, tarlaya bakıp Kullan). Mevsim: "
                                  + ", ".join({"spring": "İlkbahar", "summer": "Yaz", "autumn": "Sonbahar",
                                               "winter": "Kış"}[s] for s in c["seasons"]) + "."})
    tools = {"hoe": ("Çapa", 120, "Önündeki çimen/toprak karosunu tarla yapar."),
             "watering_can": ("Sulama Kabı", 12, "Suya yakınken Kullan: doldurur. Tarlaya Kullan: 3 tarlayı sular."),
             "sickle": ("Orak", 140, "Olgun ürünü fazladan ürünle hasat eder."),
             "pruning_shears": ("Budama Makası", 100, "Hastalıklı bitkileri iyileştirir."),
             "shovel": ("Kürek", 120, "Kazı alanlarını kazar."),
             "brush": ("Arkeolog Fırçası", 80, "Kazıda nadir eser bulma olasılığını artırır."),
             "fine_rod": ("Usta Oltası", 140, "Daha sağlam olta: yakalama şansı yüksek.")}
    for k, (nm, dur, desc) in tools.items():
        _reg_item(k, {"name": nm, "cat": "tool", "stack": 1, "durability": dur, "hold": True, "desc": desc,
                      "value": 10, "use": "fish" if k == "fine_rod" else ("farm" if k in ("hoe", "watering_can",
                                                                                       "sickle", "pruning_shears")
                                                                           else "dig")})
    for k, nm, desc in (("compost", "Kompost Gübre", "Tarlaya Kullan: ürün daha hızlı büyür, hasat artar."),
                        ("manure", "Gübre", "Hayvanlardan. Kompost yapımında."),
                        ("worm_bait", "Solucan Yemi", "Olta yemi: balık daha çabuk vurur."),
                        ("fish_bait", "Balık Yemi", "Güçlü yem: nadir balık olasılığı artar."),
                        ("feather", "Tüy", "Tavuklardan. Ok ve süs eşyalarında."),
                        ("wool", "Yün", "Koyunlardan. Dokuma tezgâhında kumaş ve atkı."),
                        ("flour", "Un", "Buğdaydan. Ekmek ve hamur işleri."),
                        ("spice_mix", "Baharat Karışımı", "Yemeklere lezzet katar."),
                        ("meteor_fragment", "Meteor Parçası", "Gökten düşmüş yıldız taşı. Nadir ve değerli.")):
        _reg_item(k, {"name": nm, "cat": "resource", "stack": 50, "material": True, "desc": desc, "value": 2})
    _reg_item("egg", {"name": "Yumurta", "cat": "food", "stack": 20, "food": 5, "nutr": 6, "harm": 1, "value": 2,
                      "desc": "Pişirince besleyici."})
    _reg_item("bowl_milk", {"name": "Kase Süt", "cat": "drink", "stack": 10, "water": 18, "food": 6, "nutr": 8,
                            "returns": "wooden_bowl", "value": 4, "desc": "İnek ya da keçiden."})
    for fid, f in FISH.items():
        _reg_item("fish_" + fid, {"name": f["name"], "cat": "food", "stack": 10, "food": FISH_FOOD[f["r"]], "harm": 2,
                                  "nutr": 5, "contam": 15, "value": (3, 8, 20, 50)[f["r"]], "fish": fid,
                                  "desc": "%s. %s" % (("Yaygın", "Nadir", "Çok nadir", "Efsanevi")[f["r"]], f["use"])})
    for k, (nm, fd, wt, nu, val, region, buff, desc) in DISHES.items():
        d = {"name": nm, "cat": "food", "stack": 10, "food": fd, "water": wt, "nutr": nu, "value": val,
             "desc": desc, "dish": True}
        if region:
            d["region"] = region
        if buff:
            d["buff"] = buff
        if k in ("vegetable_soup", "mushroom_soup", "snow_broth", "swamp_stew"):
            d["returns"] = "wooden_bowl"
        _reg_item(k, d)
    for aid, (nm, r, cat, story) in ARTIFACTS.items():
        _reg_item(aid, {"name": nm, "cat": "other", "stack": 5, "artifact_v5": True, "rarity_a": r,
                        "value": (8, 20, 45, 100)[r], "desc": "%s · %s. %s" % (cat, ("Yaygın", "Nadir", "Çok nadir",
                                                                                     "Efsanevi")[r], story)})
    placeables = {
        "cooking_pot": ("Basit Ocak", "Taş ocak ve tencere: çorbalar, güveçler."),
        "stove": ("Mutfak Ocağı", "Sote, omlet, reçel. Evde ısı da verir."),
        "oven": ("Fırın", "Ekmek, turta, börek."),
        "ember_grill": ("Kor Izgarası", "Volkanik malzemelerle: kor şiş ve ışıl mantar kızartması."),
        "display_case": ("Cam Vitrin", "Eser, mücevher ve mineral sergiler."),
        "display_shelf": ("Sergi Rafı", "Her türlü eşyayı sergiler."),
        "aquarium": ("Akvaryum", "Yakaladığın balıkları sergiler."),
        "pedestal": ("Kaide", "Heykel ve tarihî eserler için."),
        "rug": ("Halı", "Dekorasyon (ev konforu)."), "flower_pot": ("Saksı Çiçek", "Dekorasyon (ev konforu)."),
        "painting": ("Tablo", "Dekorasyon (ev konforu)."),
        "tent": ("Çadır", "İçinde uyunur; doğma noktası olur."), "bedroll": ("Basit Yatak", "Hafif kamp yatağı."),
        "camp_flag": ("Kamp Bayrağı", "Haritada kampını gösterir."),
        "raft": ("Sal", "Açık sığ suda rahat gider, bataklıkta zorlanır (orada Kano iyidir). Suya bakarken Kullan ile indir."),
        "boat": ("Ahşap Tekne", "Derin suda da gider. 3x3 deposu var (binince Çanta). Suya bakarken Kullan ile indir."),
    }
    for k, (nm, desc) in placeables.items():
        _reg_item(k, {"name": nm, "cat": "placeable", "stack": 5, "place": k, "desc": desc, "value": 10,
                      "boat": k in ("raft", "boat")})
    _reg_item("camp_kit", {"name": "Kamp Seti", "cat": "placeable", "stack": 2, "desc": "Kullan: çadır, kamp ateşi ve "
                           "bayrağı tek seferde kurar. Bayrağa dokunarak geri toplanır.", "value": 25, "camp": True})
    for k, nm, desc in (("straw_hat", "Hasır Şapka", "Giyilince karakter görünümünde hasır şapka açılır."),
                        ("explorer_jacket", "Kâşif Ceketi", "Karakter görünümünde ceket açılır."),
                        ("wool_scarf", "Yün Atkı", "Karakter görünümünde atkı açılır.")):
        _reg_item(k, {"name": nm, "cat": "other", "stack": 1, "desc": desc, "value": 12, "cosmetic_item": True})
    _reg_item("leather_satchel", {"name": "Deri Kese", "cat": "accessory", "slot": "bag", "stack": 1,
                                  "durability": 100, "bag_slots": 36,
                                  "desc": "Envanterde taşınan 6×6 ek depo. Kullan: içini açar. İstersen Kese yuvasına da kuşanılır.", "value": 18})
    # v1.0.0.3.4: Uyku Tulumu (ekipman). Hareketsiz kalınca derin uykuyu 7 kez daha sağlar.
    _reg_item("sleeping_bag", {"name": "Uyku Tulumu", "cat": "accessory", "slot": "sleepbag", "stack": 1,
                               "sleep_charges": 7, "durability": 7,
                               "desc": "Uyku Tulumu yuvasına kuşanılır. Uzun süre hareketsiz kaldığında 7 kez derin "
                                       "uykuya geçirerek açlık ve susuzluktan korur; sonra yeniden üretilmelidir.",
                               "value": 20})
    # grup malzemeleri (tariflerde "herhangi bir ...")
    _reg_item("any_fish", {"name": "Herhangi bir balık", "cat": "resource", "stack": 1, "hidden": True,
                           "desc": "Tariflerde herhangi bir balık türü kullanılabilir.", "group": ["raw_fish"] + ["fish_" + f for f in FISH]})
    _reg_item("any_berry", {"name": "Herhangi bir meyve (çilek/yaban mersini/orman)", "cat": "resource", "stack": 1,
                            "hidden": True, "desc": "Tariflerde herhangi bir meyve kullanılabilir.",
                            "group": ["strawberry", "blueberry", "berry", "winter_berry", "grape"]})
    # istasyonlar
    for sid, nm in (("cooking_pot", "Basit Ocak"), ("stove", "Mutfak Ocağı"), ("oven", "Fırın"),
                    ("ember_grill", "Kor Izgarası"), ("campfire", "Kamp Ateşi")):
        STATIONS.setdefault(sid, {"name": nm, "object": sid, "range": 2.5})
    R = _reg_recipe
    R("flour", "flour", {"wheat": 3}, None, 1.5)
    R("compost", "compost", {"manure": 1, "fiber": 2}, None, 1.5, n=2)
    R("compost_leaf", "compost", {"fiber": 4, "ash": 1}, None, 1.5, n=1)
    R("compost_berry", "compost", {"fiber": 4, "berry": 2}, None, 1.5, n=1)
    R("worm_bait", "worm_bait", {"fiber": 2, "berry": 1}, None, 1.0, n=3)
    R("fish_bait", "fish_bait", {"any_fish": 1, "flour": 1}, None, 1.5, n=4)
    R("spice_mix", "spice_mix", {"onion": 1, "healing_herb": 1}, None, 1.0, n=2)
    R("straw_hat", "straw_hat", {"wheat": 6, "fiber": 2}, None, 2.0)
    R("cloth_cotton", "cloth", {"cotton": 3}, "loom", 2.0)
    R("cloth_wool", "cloth", {"wool": 2}, "loom", 2.0)
    R("wool_scarf", "wool_scarf", {"wool": 3}, "loom", 3.0)
    R("explorer_jacket", "explorer_jacket", {"leather": 2, "cloth": 2}, "leather_bench", 4.0)
    R("leather_satchel", "leather_satchel", {"leather": 5, "cloth": 2, "rope": 2}, "leather_bench", 4.0)
    R("sleeping_bag", "sleeping_bag", {"cloth": 3, "fiber": 6, "leather": 1}, "workbench", 4.0)
    for rid, needs in (("hoe", {"wood": 3, "stone": 2}), ("watering_can", {"wood": 3, "clay": 3}),
                       ("sickle", {"wood": 2, "stone": 2, "fiber": 1}),
                       ("pruning_shears", {"wood": 1, "stone": 2, "rope": 1}), ("shovel", {"wood": 3, "stone": 3}),
                       ("brush", {"wood": 1, "fiber": 3}), ("fine_rod", {"wood": 3, "rope": 2, "copper_ingot": 1}),
                       ("cooking_pot", {"stone": 6, "clay": 2}), ("oven", {"stone": 12, "clay": 6}),
                       ("stove", {"stone": 8, "iron_ingot": 2, "clay": 2}),
                       ("ember_grill", {"obsidian": 4, "stone": 6}),
                       ("display_shelf", {"wood": 6}), ("display_case", {"wood": 6, "sand": 6}),
                       ("aquarium", {"wood": 4, "sand": 8, "bowl_water": 2}), ("pedestal", {"stone": 8}),
                       ("flower_pot", {"clay": 3, "flower": 2}),
                       ("painting", {"wood": 2, "cloth": 1, "berry": 2}),
                       ("camp_kit", {"wood": 10, "cloth": 3, "rope": 2, "stone": 4}),
                       ("tent", {"wood": 4, "cloth": 3, "rope": 1}), ("bedroll", {"fiber": 8, "cloth": 1}),
                       ("camp_flag", {"wood": 2, "cloth": 1}), ("raft", {"wood": 12, "rope": 4}),
                       ("boat", {"wood": 24, "rope": 4, "iron_ingot": 2})):
        R(rid, rid, needs, "workbench", 3.0)
    R("rug", "rug", {"cloth": 2}, "loom", 3.0)       # v1.0.0.3.8: Çalışma Tezgâhı'ndan Dokuma'ya
    R("rug_wool", "rug", {"wool": 3}, "loom", 2.0)
    # yemekler
    C = {"roasted_corn": ({"corn": 1}, "campfire"), "baked_potato": ({"potato": 1}, "campfire"),
         "grilled_fish": ({"any_fish": 1}, "campfire"),
         "vegetable_soup": ({"carrot": 1, "potato": 1, "onion": 1, "bowl_water": 1}, "cooking_pot"),
         "mushroom_soup": ({"mushroom": 2, "onion": 1, "bowl_water": 1}, "cooking_pot"),
         "porridge": ({"flour": 1, "bowl_milk": 1}, "cooking_pot"),
         "rice_beans": ({"rice": 2, "beans": 2}, "cooking_pot"),
         "snow_broth": ({"raw_meat": 1, "potato": 1, "onion": 1, "bowl_water": 1}, "cooking_pot"),
         "swamp_stew": ({"any_fish": 2, "rice": 1, "healing_herb": 1, "bowl_water": 1}, "cooking_pot"),
         "omelette": ({"egg": 2, "onion": 1}, "stove"), "stir_fry": ({"corn": 1, "carrot": 1, "beans": 1}, "stove"),
         "berry_jam": ({"any_berry": 4}, "stove"),
         "desert_wrap": ({"cactus_flesh": 2, "flour": 1, "beans": 1}, "stove"),
         "tropical_salad": ({"banana": 1, "tropical_fruit": 1, "coconut": 1}, "stove"),
         "bread": ({"flour": 2, "bowl_water": 1}, "oven"),
         "forest_pie": ({"flour": 2, "egg": 1, "any_berry": 3}, "oven"),
         "pumpkin_pie": ({"pumpkin": 1, "flour": 1, "egg": 1, "bowl_milk": 1}, "oven"),
         "fish_pie": ({"any_fish": 1, "flour": 2, "onion": 1}, "oven"),
         "ember_skewer": ({"raw_meat": 1, "ember_pepper": 2}, "ember_grill"),
         "glowcap_roast": ({"glowcap": 3, "spice_mix": 1}, "ember_grill")}
    for k, (needs, st) in C.items():
        R("dish_" + k, k, needs, st, 4.0)
    # ekonomi: fiyatlar ve meslek ürünleri
    P = npcs.PRICE
    for k, v in PRODUCE.items():
        P.setdefault(k, max(1, v[4]))
    for cid in CROPS:
        P.setdefault("seed_" + cid, 2 if not CROPS[cid].get("special") else 6)
    for fid, f in FISH.items():
        P.setdefault("fish_" + fid, (4, 9, 22, 55)[f["r"]])
    for k, v in DISHES.items():
        P.setdefault(k, v[4])
    for aid, a in ARTIFACTS.items():
        P.setdefault(aid, (8, 20, 45, 100)[a[1]])
    for k, v in (("egg", 2), ("bowl_milk", 4), ("wool", 4), ("feather", 1), ("manure", 1), ("compost", 3),
                 ("flour", 3), ("worm_bait", 1), ("fish_bait", 3), ("hoe", 10), ("watering_can", 10), ("sickle", 10),
                 ("pruning_shears", 10), ("shovel", 10), ("brush", 12), ("fine_rod", 30), ("camp_kit", 40),
                 ("meteor_fragment", 30), ("spice_mix", 4), ("straw_hat", 10)):
        P.setdefault(k, v)
    F = npcs.PROFS
    F["farmer"]["sells"] += [("seed_wheat", 6, 1), ("seed_carrot", 6, 1), ("seed_potato", 6, 1),
                             ("seed_tomato", 4, 1), ("seed_strawberry", 4, 2), ("seed_pumpkin", 3, 2),
                             ("seed_corn", 4, 2), ("seed_grape", 2, 3), ("hoe", 1, 1), ("watering_can", 1, 1),
                             ("compost", 6, 2)]
    F["farmer"]["buys"] += list(PRODUCE) + ["egg", "bowl_milk", "wool", "manure"]
    F["fisher"]["sells"] += [("worm_bait", 10, 1), ("fish_bait", 4, 2), ("fine_rod", 1, 3), ("fish_carp", 4, 1)]
    F["fisher"]["buys"] += ["fish_" + f for f in FISH]
    F["cook"]["sells"] += [("bread", 4, 1), ("vegetable_soup", 3, 2), ("forest_pie", 2, 3), ("flour", 6, 1)]
    F["cook"]["buys"] += list(PRODUCE) + ["egg", "bowl_milk", "flour"] + ["fish_" + f for f in FISH]
    F["crafter"]["buys"] += ["wool", "cotton", "feather"]
    F["merchant"]["sells"] += [("shovel", 1, 1), ("brush", 1, 2), ("camp_kit", 1, 2)]
    F["healer"]["buys"] += ["healing_herb"]
    F["glow_sage"]["sells"] += [("seed_glowcap", 4, 1)]
    F["ash_guide"]["sells"] += [("seed_ember_pepper", 4, 1)]


register()
