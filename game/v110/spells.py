"""v1.1.0 aktif büyü verisi: 8 element okulu, 48 büyü, okul gelişim ağaçları.

Büyü alanları:
  kind    bolt (mermi) · lance (delip geçen mermi) · wave (önündeki koni) · nova (çevrende daire) ·
          strike (hedef noktaya ani darbe) · zone (süreli alan) · ring (seni izleyen süreli halka) ·
          chain (zincirleme) · shield (emici kalkan) · armor (savunma güçlendirmesi) · enchant (silaha element) ·
          haste (hızlandırılmış saldırı) · heal (iyileştirme) · purify (arındırma) · drain (emme) ·
          bind (bağlama mermisi) · reflect (mermi yansıtma)
  tier    1-3: öğrenme sırası (okul seviyesi 0 / 3 / 6 ister)
  cost    mana · cd bekleme (sn) · dmg temel hasar · range menzil (px) · r alan yarıçapı · dur süre
  status  (etki, şans, güç, süre) · src öğrenme kaynakları
Büyü seviyesi 1-5 kullanımla artar (her seviye +%10 hasar/iyileşme, -%3 mana). Okul ağacı her kademede
iki seçenekten birini sunar: seçilen diğerini kilitler (uzmanlaşma). Ağaç düğümleri v1.0.0.3.4 yetenek
puanlarıyla açılır (aynı puan havuzu, ikinci bir puan sistemi yok)."""

SCHOOLS = {
    "fire": {"name": "Ateş Büyüsü", "icon": "flame", "gem": "ruby", "desc": "Yakıcı hasar, alan kontrolü."},
    "ice": {"name": "Buz Büyüsü", "icon": "thermo", "gem": "sapphire", "desc": "Yavaşlatma ve dondurma."},
    "lightning": {"name": "Yıldırım Büyüsü", "icon": "bolt", "gem": "gold_ingot", "desc": "Hızlı, zincirleme hasar."},
    "water": {"name": "Su Büyüsü", "icon": "drop", "gem": "winter_berry", "desc": "Geri itme, ıslatma, şifa."},
    "nature": {"name": "Doğa Büyüsü", "icon": "leaf", "gem": "emerald", "desc": "Bağlama, diken, yenilenme."},
    "light": {"name": "Işık Büyüsü", "icon": "sun", "gem": "diamond", "desc": "Şifa, arınma, karanlığa karşı."},
    "dark": {"name": "Karanlık Büyüsü", "icon": "skull", "gem": "obsidian", "desc": "Zayıflatma, emme, lanet."},
    "crystal": {"name": "Kristal Büyüsü", "icon": "sparkle", "gem": "crystal_shard", "desc": "Güçlü mermi, yansıtma."},
}
SCHOOL_ORDER = tuple(SCHOOLS)
ALL_SRC = ("book", "scroll", "ruins", "teacher", "quest", "loot", "shrine", "craft", "research")
SRC_NAMES = {"book": "Büyü kitabı", "scroll": "Eski parşömen", "ruins": "Antik kalıntılar", "teacher": "NPC öğretmen",
             "quest": "Görev ödülü", "loot": "Nadir ganimet", "shrine": "Büyülü keşif alanı", "craft": "Özel üretim",
             "research": "Büyü araştırması"}


def _s(school, name, kind, tier, cost, cd, desc, **kw):
    d = {"school": school, "name": name, "kind": kind, "tier": tier, "cost": cost, "cd": cd, "desc": desc,
         "dmg": 0, "range": 0, "r": 0, "dur": 0, "speed": 360, "status": None, "src": kw.pop("src", ALL_SRC)}
    d.update(kw)
    return d


SPELLS = {
    # ---------------------------------------------------------------- ateş
    "fireball": _s("fire", "Ateş Topu", "bolt", 1, 14, 1.1, "Çarptığı yerde patlayan ateş topu.", dmg=16,
                   range=300, r=34, status=("burn", 0.6, 3.0, 4.0)),
    "flame_wave": _s("fire", "Alev Dalgası", "wave", 1, 18, 3.0, "Önündeki koniyi alevler yakar.", dmg=12,
                     range=140, r=70, status=("burn", 0.5, 2.5, 3.0)),
    "fire_ring": _s("fire", "Ateş Çemberi", "ring", 2, 26, 9.0, "Çevrende yanan bir halka; yaklaşanlar tutuşur.",
                    dmg=6, r=78, dur=6.0, status=("burn", 0.7, 3.0, 3.0)),
    "flaming_weapon": _s("fire", "Alevli Silah", "enchant", 2, 20, 18.0, "Silahın 20 sn ateş hasarı ve yanma verir.",
                         dmg=5, dur=20.0, status=("burn", 0.25, 2.5, 3.0)),
    "fire_shield": _s("fire", "Ateş Kalkanı", "shield", 2, 24, 16.0, "Hasar emer; sana vuranlar yanar.",
                      dmg=30, dur=10.0, status=("burn", 1.0, 3.0, 3.0), res={"res_ice": 0.2}),
    "flame_burst": _s("fire", "Alev Patlaması", "nova", 3, 38, 12.0, "Çevrende güçlü alev patlaması.", dmg=34,
                      r=96, status=("burn", 0.8, 4.0, 4.0)),
    # ---------------------------------------------------------------- buz
    "ice_bolt": _s("ice", "Buz Oku", "bolt", 1, 12, 1.0, "Hızlı buz mermisi; yavaşlatır.", dmg=13, range=320,
                   speed=420, status=("slow", 0.7, 0.4, 3.0)),
    "ice_lance": _s("ice", "Buz Mızrağı", "lance", 2, 22, 2.6, "Sıradaki düşmanları delip geçer, dondurabilir.",
                    dmg=20, range=340, speed=460, pierce=3, status=("freeze", 0.3, 1.0, 1.4)),
    "frost_wave": _s("ice", "Donma Dalgası", "wave", 1, 18, 3.4, "Önündeki koniyi dondurucu soğuk sarar.", dmg=10,
                     range=150, r=80, status=("slow", 1.0, 0.5, 3.5)),
    "ice_shield": _s("ice", "Buz Kalkanı", "shield", 2, 22, 16.0, "Hasar emer; sana vuranlar yavaşlar.", dmg=40,
                     dur=10.0, status=("slow", 1.0, 0.5, 2.5), res={"res_fire": 0.2}),
    "freezing_field": _s("ice", "Dondurucu Alan", "zone", 3, 34, 14.0, "Hedef bölgede donduran buz alanı.", dmg=4,
                         range=220, r=80, dur=6.0, status=("freeze", 0.18, 1.0, 1.3)),
    "ice_armor": _s("ice", "Buz Zırhı", "armor", 3, 28, 24.0, "30 sn savunma ve soğuk direnci; saldıranlar yavaşlar.",
                    dur=30.0, buff={"def": 6, "res_ice": 0.25, "res_fire": 0.1}, status=("slow", 0.6, 0.4, 2.0)),
    # ---------------------------------------------------------------- yıldırım
    "shock_bolt": _s("lightning", "Elektrik Oku", "bolt", 1, 10, 0.8, "Çok hızlı elektrik mermisi.", dmg=11,
                     range=320, speed=560, status=("shock", 0.6, 1.0, 2.5)),
    "thunder_strike": _s("lightning", "Yıldırım Darbesi", "strike", 1, 22, 3.2, "Hedef noktaya yıldırım düşer.",
                         dmg=24, range=240, r=40, status=("stun", 0.35, 1.0, 0.9)),
    "chain_lightning": _s("lightning", "Zincirleme Yıldırım", "chain", 2, 28, 4.5,
                          "Önündeki düşmandan sıçrayarak 4 hedefe ulaşır.", dmg=18, range=220, r=130, jumps=4,
                          status=("shock", 0.7, 1.0, 2.5)),
    "electric_field": _s("lightning", "Elektrik Alanı", "zone", 3, 32, 13.0, "Hedef bölgede çarpan elektrik alanı.",
                         dmg=7, range=220, r=76, dur=6.0, status=("shock", 0.5, 1.0, 2.0)),
    "lightning_shield": _s("lightning", "Yıldırım Kalkanı", "shield", 2, 24, 16.0,
                           "Hasar emer; sana vuranlara elektrik çarpar.", dmg=30, dur=10.0,
                           status=("shock", 1.0, 1.0, 2.5), thorns=8, res={"res_lightning": 0.25}),
    "charged_strikes": _s("lightning", "Hızlandırılmış Elektrik Saldırısı", "haste", 3, 26, 22.0,
                          "15 sn saldırı hızı ve vuruşlara yıldırım hasarı.", dmg=6, dur=15.0, haste=0.25,
                          status=("shock", 0.2, 1.0, 2.0)),
    # ---------------------------------------------------------------- su
    "water_strike": _s("water", "Su Darbesi", "strike", 1, 14, 2.0, "Hedefe su çarpar, geri iter ve ıslatır.",
                       dmg=12, range=200, r=36, knock=34, status=("wet", 1.0, 1.0, 6.0)),
    "water_bolt": _s("water", "Su Oku", "bolt", 1, 10, 0.9, "Islatan su mermisi.", dmg=11, range=300,
                     status=("wet", 1.0, 1.0, 6.0)),
    "tidal_wave": _s("water", "Su Dalgası", "wave", 2, 24, 5.0, "Önündekileri ıslatıp geri iten dalga.", dmg=14,
                     range=170, r=90, knock=50, status=("wet", 1.0, 1.0, 7.0)),
    "water_shield": _s("water", "Su Kalkanı", "shield", 2, 20, 15.0, "Hasar emer, yanmayı söndürür, ateş direnci.",
                       dmg=35, dur=10.0, res={"res_fire": 0.35}, cleanse="water"),
    "healing_water": _s("water", "İyileştirici Su", "heal", 2, 24, 10.0, "25 can ve 5 sn yenilenme.", dmg=25,
                        regen=4.0, cleanse="water"),
    "pressure_jet": _s("water", "Basınçlı Su Saldırısı", "lance", 3, 30, 4.0, "Delip geçen güçlü su jeti.", dmg=28,
                       range=280, speed=600, pierce=4, knock=40, status=("wet", 1.0, 1.0, 6.0)),
    # ---------------------------------------------------------------- doğa
    "root_bind": _s("nature", "Kök Bağlama", "bind", 1, 16, 5.0, "Hedefi köklerle yere bağlar.", dmg=6, range=260,
                    status=("root", 1.0, 1.0, 2.6)),
    "vine_lash": _s("nature", "Sarmaşık Saldırısı", "wave", 1, 12, 1.6, "Dikenli sarmaşık önündekileri keser.",
                    dmg=12, range=110, r=50, status=("bleed", 0.5, 2.0, 4.0)),
    "natural_healing": _s("nature", "Doğal İyileştirme", "heal", 1, 18, 12.0, "12 can ve 10 sn güçlü yenilenme.",
                          dmg=12, regen=5.0, regen_dur=10.0),
    "plant_shield": _s("nature", "Bitki Kalkanı", "shield", 2, 22, 16.0, "Hasar emer ve kalkan sürerken can yeniler.",
                       dmg=32, dur=12.0, regen=2.0, res={"res_nature": 0.25}),
    "thorn_field": _s("nature", "Dikenli Alan", "zone", 2, 28, 12.0, "Hedef bölgede kanatan dikenler.", dmg=5,
                      range=220, r=80, dur=7.0, status=("bleed", 0.5, 1.5, 4.0), slow=0.3),
    "nature_weapon": _s("nature", "Doğanın Gücü", "enchant", 3, 20, 18.0, "Silahın 20 sn doğa hasarı ve zehir verir.",
                        dmg=5, dur=20.0, status=("poison", 0.3, 1.6, 6.0)),
    # ---------------------------------------------------------------- ışık
    "light_bolt": _s("light", "Işık Oku", "bolt", 1, 12, 1.0, "Işık mermisi; karanlık varlıklara iki kat.", dmg=13,
                     range=320, vs_dark=2.0, status=("blind", 0.3, 0.45, 2.5)),
    "light_burst": _s("light", "Işık Patlaması", "nova", 2, 24, 8.0, "Çevrendekileri kör eden parlama.", dmg=14,
                      r=100, vs_dark=1.8, status=("blind", 0.9, 0.5, 3.0)),
    "light_shield": _s("light", "Koruyucu Işık Kalkanı", "shield", 2, 26, 18.0, "Hasar emer ve seni kutsar.", dmg=36,
                       dur=12.0, bless=True, res={"res_dark": 0.25}),
    "purification": _s("light", "Arındırma", "purify", 1, 18, 9.0, "Olumsuz etkileri siler, 5 sn bağışıklık, 10 can.",
                       dmg=10, immune=5.0),
    "healing": _s("light", "İyileştirme", "heal", 2, 30, 12.0, "45 can iyileştirir.", dmg=45),
    "smite": _s("light", "Kutsal Hüküm", "strike", 3, 30, 6.0, "Karanlık varlıklara karşı yıkıcı ışık darbesi.",
                dmg=20, range=240, r=40, vs_dark=3.0, status=("blind", 0.5, 0.5, 2.0)),
    # ---------------------------------------------------------------- karanlık
    "shadow_bolt": _s("dark", "Gölge Oku", "bolt", 1, 12, 1.0, "Zayıflatan gölge mermisi.", dmg=14, range=300,
                      status=("weaken", 0.5, 0.25, 5.0)),
    "dark_wave": _s("dark", "Karanlık Dalga", "wave", 2, 22, 4.5, "Önündekileri lanetleyen karanlık dalga.", dmg=13,
                    range=150, r=80, status=("curse", 0.7, 0.15, 6.0)),
    "shadow_field": _s("dark", "Gölge Alanı", "zone", 2, 28, 13.0, "İçindeki düşmanları kör eden ve zayıflatan alan.",
                       dmg=3, range=220, r=84, dur=7.0, status=("blind", 0.6, 0.45, 2.0), weaken=True),
    "energy_drain": _s("dark", "Enerji Emme", "drain", 1, 14, 2.4, "Önündeki hedeften can ve mana emer.", dmg=12,
                       range=180, leech=0.6, mana_leech=6),
    "dark_shield": _s("dark", "Karanlık Kalkan", "shield", 2, 22, 16.0, "Hasar emer; vuranların enerjisini emer.",
                      dmg=32, dur=10.0, status=("drain", 1.0, 2.0, 3.0), res={"res_light": 0.2}),
    "dark_bind": _s("dark", "Karanlık Bağlama", "bind", 3, 26, 9.0, "Hedefi bağlar ve lanetler.", dmg=10, range=260,
                    status=("root", 1.0, 1.0, 2.8), curse=True),
    # ---------------------------------------------------------------- kristal
    "crystal_shard": _s("crystal", "Kristal Mermi", "bolt", 1, 12, 0.9, "Keskin kristal mermi; yüksek kritik.", dmg=15,
                        range=320, speed=480, crit=0.2),
    "crystal_spikes": _s("crystal", "Kristal Dikenler", "strike", 2, 24, 5.0, "Hedef noktada kanatan dikenler.",
                         dmg=22, range=220, r=56, status=("bleed", 0.6, 2.0, 4.0)),
    "crystal_shield": _s("crystal", "Kristal Kalkan", "shield", 2, 26, 18.0, "Yüksek hasar emen sert kalkan.", dmg=55,
                         dur=10.0, res={"res_phys": 0.1}),
    "crystal_armor": _s("crystal", "Kristal Zırh", "armor", 3, 30, 26.0, "30 sn yüksek fiziksel savunma.", dur=30.0,
                        buff={"def": 10, "res_phys": 0.12, "res_crystal": 0.2}),
    "energy_reflect": _s("crystal", "Enerji Yansıtma", "reflect", 3, 26, 14.0, "4 sn mermileri ve büyüleri geri yollar.",
                         dur=4.0),
    "crystal_burst": _s("crystal", "Kristal Patlaması", "nova", 3, 40, 12.0, "Çevrende parçalanan kristal fırtınası.",
                        dmg=36, r=100, crit=0.15),
}
for _sid, _d in SPELLS.items():
    _d["id"] = _sid
    _d.setdefault("dtype", _d["school"])

MAX_SPELL_LEVEL = 5
SPELL_XP = (0, 6, 16, 32, 56)            # seviye 1..5 için gereken toplam büyü deneyimi
TIER_SCHOOL_LEVEL = {1: 0, 2: 3, 3: 6}   # kademeyi öğrenmek için gereken okul seviyesi
QUICK_SLOTS = 4


def spell_level_of(xp):
    lv = 1
    for i, need in enumerate(SPELL_XP):
        if xp >= need:
            lv = i + 1
    return min(MAX_SPELL_LEVEL, lv)


def school_level_of(xp):
    """Okul seviyesi: okulda kazanılan toplam deneyimden (büyü kullanımı ve öğrenme)."""
    import math
    return int(math.sqrt(max(0.0, xp) / 8.0))


def spells_of(school, tier=None):
    return [s for s, d in SPELLS.items() if d["school"] == school and (tier is None or d["tier"] == tier)]


# ------------------------------------------------------------------------------------ okul ağaçları
# Her okulda 4 kademe x 2 seçenek. mods anahtarları (kesirli): dmg, cost (eksi = ucuz), range, area, dur,
# cd (eksi = kısa), shield (emme/savunma), chance (etki şansı), heal; extra: okula özgü ek etki.
def _n(name, desc, **mods):
    return {"name": name, "desc": desc, "mods": mods}


TREE = {
    "fire": [
        (_n("Kızgın Alev", "+%15 ateş hasarı", dmg=0.15), _n("Verimli Ateş", "-%15 mana", cost=-0.15)),
        (_n("Geniş Alev", "+%25 alan ve menzil", area=0.25, range=0.2), _n("Sönmeyen Kor", "Yanma +%50 uzun", dur=0.5)),
        (_n("Ateş Ustası", "-%20 bekleme", cd=-0.2), _n("Kavurucu", "+%20 yanma şansı ve gücü", chance=0.2,
                                                         extra="burn_power")),
        (_n("Cehennem", "+%25 hasar", dmg=0.25), _n("Alev Perdesi", "Ateş kalkanı +%40", shield=0.4)),
    ],
    "ice": [
        (_n("Keskin Buz", "+%15 buz hasarı", dmg=0.15), _n("Soğuk Akıl", "-%15 mana", cost=-0.15)),
        (_n("Kutup Rüzgârı", "+%25 alan ve menzil", area=0.25, range=0.2), _n("Uzun Kış", "Etkiler +%40 uzun",
                                                                            dur=0.4)),
        (_n("Donduran Dokunuş", "+%15 donma şansı", chance=0.15, extra="freeze_chance"),
         _n("Buzdan Duvar", "Buz kalkanı ve zırhı +%40", shield=0.4)),
        (_n("Mutlak Sıfır", "+%25 hasar", dmg=0.25), _n("Hızlı Kış", "-%25 bekleme", cd=-0.25)),
    ],
    "lightning": [
        (_n("Yüksek Gerilim", "+%15 yıldırım hasarı", dmg=0.15), _n("Kısa Devre", "-%20 bekleme", cd=-0.2)),
        (_n("Uzun Zincir", "Zincir +1 hedef", extra="chain"), _n("Geniş Alan", "+%25 alan ve menzil", area=0.25,
                                                                   range=0.2)),
        (_n("Statik Yük", "+%20 çarpma şansı", chance=0.2), _n("Verimli Akım", "-%15 mana", cost=-0.15)),
        (_n("Gök Gürültüsü", "+%25 hasar", dmg=0.25), _n("Fırtına Zırhı", "Yıldırım kalkanı +%40", shield=0.4)),
    ],
    "water": [
        (_n("Ağır Dalga", "+%15 su hasarı", dmg=0.15), _n("Akıcı Büyü", "-%15 mana", cost=-0.15)),
        (_n("Şifalı Kaynak", "+%30 iyileştirme", heal=0.3), _n("Geniş Dalga", "+%25 alan ve menzil", area=0.25,
                                                                range=0.2)),
        (_n("Derin Islaklık", "Islaklık +%50 uzun", dur=0.5), _n("Hızlı Akış", "-%20 bekleme", cd=-0.2)),
        (_n("Basınç", "+%25 hasar ve geri itme", dmg=0.25, extra="knock"), _n("Gelgit Kalkanı", "Su kalkanı +%40",
                                                                            shield=0.4)),
    ],
    "nature": [
        (_n("Dikenli Sarmaşık", "+%15 doğa hasarı", dmg=0.15), _n("Toprak Bağı", "-%15 mana", cost=-0.15)),
        (_n("Derin Kökler", "Bağlama +%40 uzun", dur=0.4), _n("Yeşil Şifa", "+%30 iyileştirme", heal=0.3)),
        (_n("Zehirli Diken", "+%20 kanama/zehir şansı", chance=0.2), _n("Geniş Orman", "+%25 alan ve menzil",
                                                                         area=0.25, range=0.2)),
        (_n("Doğanın Öfkesi", "+%25 hasar", dmg=0.25), _n("Kabuk Deri", "Bitki kalkanı +%40", shield=0.4)),
    ],
    "light": [
        (_n("Parlak Işık", "+%15 ışık hasarı", dmg=0.15), _n("Saf Ruh", "-%15 mana", cost=-0.15)),
        (_n("Kutsal Şifa", "+%30 iyileştirme", heal=0.3), _n("Göz Kamaştırma", "+%20 körlük şansı", chance=0.2)),
        (_n("Gölge Avcısı", "Karanlığa karşı +%30", extra="vs_dark"), _n("Hızlı Dua", "-%20 bekleme", cd=-0.2)),
        (_n("Güneş Gücü", "+%25 hasar", dmg=0.25), _n("Işık Siperi", "Işık kalkanı +%40", shield=0.4)),
    ],
    "dark": [
        (_n("Derin Gölge", "+%15 karanlık hasarı", dmg=0.15), _n("Bedelsiz Güç", "-%15 mana", cost=-0.15)),
        (_n("Açgözlü Emme", "Emme +%40", extra="leech"), _n("Uzun Lanet", "Lanet ve zayıflık +%40 uzun", dur=0.4)),
        (_n("Gölge Yayılımı", "+%25 alan ve menzil", area=0.25, range=0.2), _n("Karanlık Hız", "-%20 bekleme",
                                                                               cd=-0.2)),
        (_n("Hiçlik", "+%25 hasar", dmg=0.25), _n("Gölge Örtüsü", "Karanlık kalkan +%40", shield=0.4)),
    ],
    "crystal": [
        (_n("Keskin Kristal", "+%15 kristal hasarı", dmg=0.15), _n("Arı Kristal", "-%15 mana", cost=-0.15)),
        (_n("Kırılgan Uç", "+%10 büyü kritiği", extra="crit"), _n("Geniş Kristal", "+%25 alan ve menzil", area=0.25,
                                                                  range=0.2)),
        (_n("Uzun Yansıma", "Yansıtma +%50 uzun", dur=0.5), _n("Kristal Akış", "-%20 bekleme", cd=-0.2)),
        (_n("Prizma", "+%25 hasar", dmg=0.25), _n("Elmas Kalkan", "Kristal kalkan ve zırh +%40", shield=0.4)),
    ],
}
TREE_TIER_LEVEL = (1, 3, 5, 7)          # kademe için gereken okul seviyesi


def node_id(school, tier, opt):
    return "mg_%s_%d%s" % (school, tier, "ab"[opt])


def parse_node(nid):
    """'mg_fire_2a' -> ('fire', 2, 0)"""
    try:
        _, school, rest = nid.split("_", 2)
        return school, int(rest[:-1]), "ab".index(rest[-1])
    except (ValueError, IndexError):
        return None
