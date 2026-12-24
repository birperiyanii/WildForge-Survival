"""1.0.0.4 24 diyar büyüsü. Büyü eşyası elde tutulur, eylem düğmesi büyüyü yapar (öteki asalar gibi: mana + bekleme).

Eski türler (bolt, lance, wave, strike, chain, armor) magic.py'nin kendi kodunu kullanır; yeniler burada:
  summon (yardımcı çağırır) · veil (gizleyen sis) · wall (geçici buz duvarı) · mark (hedefi işaretler) ·
  aura (izleyen halka) · field (dostu iyileştiren / düşmanı etkileyen alan) · blink (ışınlanma) · meteors"""


def _s(name, school, kind, cost, cd, **kw):
    d = {"name": name, "school": school, "kind": kind, "cost": cost, "cd": cd, "tier": 2, "desc": "", "dmg": 0,
         "range": 0, "r": 0, "dur": 0, "speed": 380, "status": None, "src": ()}
    d.update(kw)
    d.setdefault("dtype", school)
    return d


SPELLS24 = {
    "grove_guardian": _s("Koru Muhafızı", "nature", "summon", 34, 32, minion="treant", n=1, dur=26.0),
    "pollen_wind": _s("Polen Rüzgârı", "wind", "wave", 20, 7, dmg=9, range=160, r=86, knock=20,
                      status=("blind", 1.0, 0.45, 3.0), ally=("move", 0.2, 5.0)),
    "leaf_veil": _s("Yaprak Perdesi", "dark", "veil", 26, 22, r=92, dur=8.0),
    "leaf_storm": _s("Yaprak Hortumu", "wind", "field", 28, 12, dmg=7, range=220, r=72, dur=5.0, swirl=70,
                     status=("bleed", 0.3, 1.5, 3.0)),
    "sand_blades": _s("Kum Bıçakları", "earth", "fan", 20, 5, dmg=11, range=270, speed=460, n=5, pierce=2,
                      status=("blind", 0.2, 0.35, 1.5)),
    "blizzard": _s("Kar Fırtınası", "ice", "field", 32, 14, dmg=7, range=230, r=84, dur=6.0, slow=0.5,
                   status=("freeze", 0.16, 1.0, 1.2)),
    "ice_wall": _s("Buz Duvarı", "ice", "wall", 24, 16, n=5, dur=12.0),
    "acid_rain": _s("Asit Yağmuru", "toxin", "field", 30, 14, dmg=5, range=230, r=78, dur=5.0,
                    status=("acid", 0.9, 1.4, 5.0)),
    "rock_throw": _s("Kaya Yağmuru", "earth", "strike", 26, 9, dmg=30, range=240, r=62, status=("stun", 0.7, 1.0, 1.1)),
    "snare_vines": _s("Kapan Sarmaşığı", "nature", "field", 24, 13, dmg=4, range=220, r=74, dur=5.0,
                      status=("root", 0.7, 1.0, 1.8)),
    "stampede": _s("Sürü Akını", "earth", "wave", 28, 10, dmg=24, range=200, r=74, knock=56,
                   status=("weaken", 0.4, 0.2, 4.0)),
    "aurora_veil": _s("Kutup Işığı", "arcane", "aura", 30, 18, dmg=7, r=92, dur=9.0, mana=3.0),
    "lava_eruption": _s("Lav Püskürmesi", "fire", "strike", 32, 12, dmg=30, range=230, r=58,
                        status=("burn", 1.0, 3.5, 4.0), leave=(46, 5.0, 6, "fire", "burn")),
    "spore_cloud": _s("Spor Bulutu", "toxin", "field", 28, 16, dmg=2, range=180, r=78, dur=6.0, heal=3.0,
                      status=("sleep", 0.35, 1.0, 2.2)),
    "bark_skin": _s("Kabuk Deri", "nature", "armor", 26, 40, dur=30.0, dmg=0,
                    buff={"def": 12, "res_phys": 0.15, "res_stun": 0.5, "steady": 1}),
    "firefly_swarm": _s("Ateş Böceği Sürüsü", "light", "summon", 26, 24, minion="fireflies", n=1, dur=18.0),
    "ash_ghosts": _s("Kül Hayaletleri", "spirit", "summon", 32, 28, minion="ghost", n=2, dur=15.0),
    "healing_bloom": _s("Şifa Çiçeği", "nature", "field", 30, 20, range=0, r=78, dur=7.0, heal=6.0),
    "canyon_thunder": _s("Kanyon Gürlemesi", "lightning", "chain", 28, 9, dmg=19, range=250, r=120, jumps=3,
                         status=("shock", 0.6, 1.0, 2.5), again=0.55),
    "riptide": _s("Çekilen Dalga", "water", "wave", 24, 9, dmg=15, range=180, r=90, knock=46,
                  status=("wet", 1.0, 1.0, 6.0), pull=(0.6, 90)),
    "curse_mark": _s("Lanet İşareti", "spirit", "mark", 18, 14, dmg=6, range=260, dur=10.0,
                     status=("soulweak", 1.0, 0.18, 8.0)),
    "sentinel_turret": _s("Kadim Nöbetçi", "arcane", "summon", 36, 30, minion="turret", n=1, dur=22.0),
    "mist_step": _s("Sis Adımı", "water", "blink", 18, 8, range=160, r=58, dur=4.0,
                    status=("blind", 1.0, 0.5, 2.0)),
    "meteor_shower": _s("Yıldız Yağmuru", "arcane", "meteors", 40, 20, dmg=20, range=250, r=100, dur=4.0, n=9),
}

# yardımcılar: ad, vuruş, element, durum(ad, şans), atak arası, vuruş mesafesi, hız, uçar, sabit
MINIONS = {
    "bees": {"name": "Arı Sürüsü", "dmg": 4, "el": "toxin", "st": ("poison", 0.25), "cd": 0.55, "r": 20, "spd": 190,
             "fly": True},
    "sprite": {"name": "Orman Ruhu", "dmg": 5, "el": "nature", "st": ("slow", 0.2), "cd": 1.0, "r": 120, "spd": 170,
               "fly": True, "shoot": True},
    "myconid": {"name": "Mantar Savaşçı", "dmg": 10, "el": "toxin", "st": ("sleep", 0.12), "cd": 1.1, "r": 26, "spd": 120},
    "wraith": {"name": "Bataklık Hortlağı", "dmg": 9, "el": "spirit", "st": ("soulweak", 0.4), "cd": 0.9, "r": 26,
               "spd": 150, "fly": True},
    "wisp": {"name": "Yas Ruhu", "dmg": 8, "el": "spirit", "st": None, "cd": 0.7, "r": 22, "spd": 200, "fly": True},
    "treant": {"name": "Koru Muhafızı", "dmg": 13, "el": "nature", "st": ("root", 0.25), "cd": 1.2, "r": 32, "spd": 110},
    "guardian": {"name": "Kadim Koruyucu", "dmg": 16, "el": "nature", "st": ("stun", 0.15), "cd": 1.1, "r": 32,
                 "spd": 140},
    "ghost": {"name": "Kül Hayaleti", "dmg": 8, "el": "spirit", "st": ("weaken", 0.3), "cd": 0.8, "r": 24, "spd": 170,
              "fly": True},
    "fireflies": {"name": "Ateş Böcekleri", "dmg": 3, "el": "light", "st": ("blind", 0.8), "cd": 0.8, "r": 22, "spd": 200,
                  "fly": True},
    "turret": {"name": "Kadim Nöbetçi", "dmg": 11, "el": "arcane", "st": ("shock", 0.2), "cd": 0.8, "r": 230, "spd": 0,
               "still": True, "shoot": True},
    "elemental": {"name": "Element Canlısı", "dmg": 12, "el": "arcane", "st": None, "cd": 0.9, "r": 26, "spd": 160,
                  "fly": True},
}
