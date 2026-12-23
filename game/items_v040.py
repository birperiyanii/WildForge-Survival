"""v0.4.0 eşyaları ve tarifleri: para birimi (Sikke), balıkçılık, evcil hayvan ve ağıl eşyaları.
Merkezî eşya modeline (items.ITEMS) ve tariflere (recipes.RECIPES) eklenir."""

from .items import ITEMS
from .equipment import _reg_item, _reg_recipe
from .npcs import PRICE


def register():
    if "coin" in ITEMS:
        return
    _reg_item("coin", {"name": "Sikke", "cat": "other", "stack": 999,
                       "desc": "Köylerde geçen para. Ticaret ve görev ödüllerinden kazanılır."})
    _reg_item("raw_fish", {"name": "Çiğ Balık", "cat": "food", "stack": 10, "food": 6, "harm": 2, "nutr": 5,
                           "contam": 15, "desc": "Kamp ateşinde pişirilmeli. Bazı evcil hayvanlar çiğ sever."})
    _reg_item("cooked_fish", {"name": "Pişmiş Balık", "cat": "food", "stack": 10, "food": 30, "water": 4, "nutr": 22,
                              "desc": "Hafif ve doyurucu."})
    _reg_item("fishing_rod", {"name": "Olta", "cat": "tool", "stack": 1, "durability": 60, "hold": True,
                              "use": "fish", "desc": "Suya yakınken Kullan: bekle ve balık tut. Hareket edersen kaçar."})
    _reg_item("saddle", {"name": "Eyer", "cat": "other", "stack": 1,
                         "desc": "Sana güvenen bir ata ya da deveye takılınca onu binek olarak evcilleştirir."})
    _reg_item("pet_treat", {"name": "Hayvan Ödülü", "cat": "food", "stack": 20, "food": 2, "nutr": 1,
                            "desc": "Evcilleştirmeyi hızlandırır; çoğu evcil hayvan sever."})
    _reg_item("bond_charm", {"name": "Bağ Tılsımı", "cat": "other", "stack": 5,
                             "desc": "Ritüel: şafakta/gece bir kartala kullanılırsa onunla bağ kurarsın. Görev ödülü."})
    _reg_item("seed_pouch", {"name": "Tohum Kesesi", "cat": "resource", "stack": 30, "material": True,
                             "desc": "Çiftçilerden alınır. Tarım sistemi geldiğinde ekilecek; şimdilik ticaret malı."})
    for iid, name, desc in (
            ("wood_fence", "Ahşap Çit", "Hayvanları ağılda tutar; oyuncu ve canlılar geçemez. Kapı ile birleştir."),
            ("feeder", "Yemlik", "İçine yiyecek koy (Kullan); yakındaki evcil hayvanlar acıkınca buradan yer."),
            ("water_trough", "Suluk", "Su dolu kase ile doldur; yakındaki evcil hayvanlar buradan içer."),
            ("pet_bed", "Hayvan Yatağı", "Evcil hayvanların evi: yakınında dinlenir, 'Eve dön' komutu buraya gelir.")):
        _reg_item(iid, {"name": name, "cat": "placeable", "stack": 20 if iid == "wood_fence" else 5, "place": iid,
                        "desc": desc})
    for iid, v in PRICE.items():
        if iid in ITEMS:
            ITEMS[iid].setdefault("price", v)
    _reg_recipe("fishing_rod", "fishing_rod", {"wood": 3, "fiber": 4}, "workbench", 2.0)
    _reg_recipe("pet_treat", "pet_treat", {"raw_meat": 1, "berry": 2}, None, 1.5, n=3)
    _reg_recipe("pet_treat_fish", "pet_treat", {"raw_fish": 1, "berry": 2}, None, 1.5, n=3)
    _reg_recipe("saddle", "saddle", {"leather": 3, "rope": 2, "wood": 2}, "leather_bench", 5.0)
    _reg_recipe("saddle_hide", "saddle", {"hide": 5, "rope": 3, "wood": 3}, "leather_bench", 6.0)
    _reg_recipe("wood_fence", "wood_fence", {"wood": 2}, "workbench", 1.0, n=2)
    _reg_recipe("feeder", "feeder", {"wood": 6, "rope": 1}, "workbench", 2.5)
    _reg_recipe("water_trough", "water_trough", {"wood": 4, "stone": 4}, "workbench", 2.5)
    _reg_recipe("pet_bed", "pet_bed", {"wood": 2, "fiber": 6}, "workbench", 2.0)


register()
