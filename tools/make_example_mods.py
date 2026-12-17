"""v1.1.1 oyunla gelen örnek modlar (hepsi kapalı başlar): her mod türünden bir tane. Mod yapmak isteyen için
örnek ve sistemin testi. Çıktı: assets/mods/<id>/ (mod.json + images/*.png)."""
import json
import os
import shutil

from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "mods")
SPR = os.path.join(ROOT, "assets", "sprites")

MODS = [
    {"id": "ornek_buz_kurdu", "name": "Örnek: Buz Kurdu", "type": "creature", "author": "WildForge",
     "description": "Karlı biyomlarda yaşayan, mavi tonlu, daha dayanıklı bir kurt.",
     "content": {"creatures": [{"id": "frost_wolf", "base": "wolf", "name": "Buz Kurdu", "hp": 34, "damage": 11,
                                "speed": 70, "run": 145, "tint": [0.7, 0.88, 1.2], "biomes": ["tundra", "snowy_forest"],
                                "weight": 1.5, "drops": {"raw_meat": 2, "hide": 1}}]}},
    {"id": "ornek_hizli_tavsanlar", "name": "Örnek: Çevik Av Hayvanları", "type": "behavior", "author": "WildForge",
     "description": "Tavşanlar ve geyikler daha hızlı kaçar, daha erken fark eder.",
     "content": {"creatures": {"rabbit": {"run": 210, "flee_r": 150}, "deer": {"run": 185, "flee_r": 220}}}},
    {"id": "ornek_guclu_golem", "name": "Örnek: Kadim Taş Golemi", "type": "boss", "author": "WildForge",
     "description": "Taş Golemi %50 daha fazla can ve %20 daha fazla hasarla.",
     "content": {"bosses": {"stone_golem": {"name": "Kadim Taş Golemi", "hp_mult": 1.5, "dmg_mult": 1.2}}}},
    {"id": "ornek_parlak_recine", "name": "Örnek: Parlayan Reçine", "type": "resource", "author": "WildForge",
     "description": "Odun ve meyveden Atölyede yapılan yeni bir malzeme (satılabilir).",
     "content": {"items": [{"id": "glow_resin", "name": "Parlayan Reçine", "cat": "resource", "stack": 50,
                            "price": 12, "desc": "Mod eşyası: ışıl ışıl bir reçine.",
                            "recipe": {"needs": {"wood": 2, "berry": 2}, "station": "workbench", "time": 2.0,
                                       "n": 2}}]}},
    {"id": "ornek_tohum_tuccari", "name": "Örnek: Tohum Tüccarı", "type": "npc", "author": "WildForge",
     "description": "Tarım ve ahşap köylerinde tohum satan yeni bir köylü.",
     "content": {"npcs": [{"id": "seed_trader", "base": "farmer", "name": "Tohumcu",
                           "sells": ["seed_corn", "seed_potato", "seed_onion", "seed_beans", "seed_herb"],
                           "villages": ["farm", "wood"]}]}},
    {"id": "ornek_mor_tezgah", "name": "Örnek: Mor Atölye", "type": "texturepack", "author": "WildForge",
     "description": "Çalışma tezgâhını mor tonla gösterir (doku paketi örneği).", "content": {}},
    {"id": "ornek_mor_dugmeler", "name": "Örnek: Mor Düğmeler", "type": "ui", "author": "WildForge",
     "description": "Yeşil düğmeleri mora çevirir (arayüz paketi örneği).", "content": {}},
]


def tint(src, dst, k):
    im = Image.open(src).convert("RGBA")
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            r, g, b, a = px[x, y]
            px[x, y] = (min(255, int(r * k[0])), min(255, int(g * k[1])), min(255, int(b * k[2])), a)
    im.save(dst)


def resin_icon(dst, n=16):
    im = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    px = im.load()
    c = n / 2.0 - 0.5
    for y in range(n):
        for x in range(n):
            d = ((x - c) ** 2 / (n * 0.32) ** 2 + (y - c - n * 0.06) ** 2 / (n * 0.4) ** 2)
            if d <= 1.0:
                glow = int(80 * (1 - d))
                px[x, y] = (min(255, 230 + glow // 4), min(255, 150 + glow), 40, 255)
            elif d <= 1.25:
                px[x, y] = (110, 60, 20, 255)
    im.save(dst)


def main():
    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    for m in MODS:
        d = os.path.join(OUT, m["id"])
        img = os.path.join(d, "images")
        os.makedirs(img)
        m = dict(m, version="1.0")
        with open(os.path.join(d, "mod.json"), "w", encoding="utf-8") as f:
            json.dump(m, f, ensure_ascii=False, indent=1)
        if m["type"] == "resource":
            resin_icon(os.path.join(img, "icon_glow_resin.png"))
        elif m["type"] == "texturepack":
            tint(os.path.join(SPR, "workbench.png"), os.path.join(img, "workbench.png"), (1.15, 0.7, 1.35))
        elif m["type"] == "ui":
            for n in ("ui_btn", "ui_btn_down"):
                im = Image.open(os.path.join(SPR, n + ".png")).convert("RGBA")
                px = im.load()
                for y in range(im.height):
                    for x in range(im.width):
                        r, g, b, a = px[x, y]
                        if g > r and g > b:                         # yeşil -> mor
                            px[x, y] = (min(255, g), int(r * 0.8), min(255, int(g * 1.05)), a)
                im.save(os.path.join(img, n + ".png"))
        else:
            os.rmdir(img)
        print("mod:", m["id"])


if __name__ == "__main__":
    main()
