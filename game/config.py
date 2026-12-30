"""Merkezi oyun sabitleri. Denge ayarları tek yerden yönetilir."""

VERSION = "1.0.0.4.3.0"
VERSION_LABEL = "1.0.0.4.3.0"
SAVE_VERSION = 8          # Kayıt formatı sürümü (geçişler için)
PET_PERMADEATH = False    # v0.4.0: evcil hayvan kalıcı ölümü henüz kararlaştırılmadı (uygulanmaz)
WORLDGEN_VERSION = 3      # Yeni dünyalar: sonsuz chunk üretimi (1 = v0.0.x sonlu dünya)

TILE = 32                 # Dünya pikseli cinsinden karo boyutu
WORLD_W = 160             # Karo cinsinden dünya genişliği (5120 px)
WORLD_H = 160
CHUNK = 16                # karo cinsinden chunk boyutu (512 px); gerekçe ARCHITECTURE.md
CHUNK_LOAD_R = 2          # 5×5 chunk (80×80 karo) yüklü tutulur
CHUNK_KEEP_R = 3          # 7×7 dışına çıkan chunk bellekten atılır
DESPAWN_DIST = 1800.0     # bu mesafeden uzak canlılar kaldırılır

# Oyuncu
PLAYER_SPEED = 150.0      # px/sn
PLAYER_RADIUS = 10
INTERACT_RANGE = 50       # px
ACTION_COOLDOWN = 0.38    # sn (vuruş/toplama aralığı)

# Hayatta kalma (100 = tam dolu)
# v1.0.0.3.4: açlık ve susuzluk barı 2 oyun gününde (48 dk) biter; hareketsizken yarı hızda
# v1.0.0.3.6 (cihaz testi: "çok gezip blok kırsam da çok yavaş azalıyor"): açlık 36 dk, susuzluk 30 dk.
# Üstüne her çaba (kazma, vurma, koşma, kaçınma) harcanan dayanıklılıkla orantılı açlık ve susuzluk düşürür.
HUNGER_DECAY = 100.0 / 2160.0
THIRST_DECAY = 100.0 / 1800.0
EXERT_HUNGER = 0.05            # harcanan her dayanıklılık puanı başına açlık
EXERT_THIRST = 0.07            # ... ve susuzluk
IDLE_NEEDS_MULT = 0.5
STARVE_DAMAGE = 0.8            # can/sn, açlık 0 iken
DEHYDRATE_DAMAGE = 1.1         # can/sn, susuzluk 0 iken
REGEN_RATE = 0.35              # can/sn, tok ve susuz değilken
ACT_COST = 1.5                # 1.0.0.4.4 (kullanıcı): koşma dışındaki bütün enerji harcamaları 1,5 kat
RUN_COST = 85.0 / 60.0        # 1.0.0.4.4 (kullanıcı "1 dakika"): dolu enerjiyle 60 sn koşulur (100 -> 15 Yorgun)
RUN_AGAIN = 25.0             # yorulunca yeniden koşmak için gereken enerji (sınırda koş/yürü titremesin)
STAM_REST, STAM_WALK = 12.5, 4.5             # 1.0.0.4.3 (kullanıcı): enerji/sn: dururken 8 sn, yürürken 22 sn'de dolar
MANA_BASE = 200.0            # 1.0.0.4.3 (kullanıcı): temel mana
MANA_RANK = 30.0             # Büyü Kabı'nın her kademesi (10 kademe: 500)
MANA_FILL = 45.0             # 0'dan dolması (sn), kademe ne olursa olsun
HEAL_RATE = 0.7               # 1.0.0.4.3 can/sn (15 sn = 1 kalp)
HEAL_HUNGER, HEAL_THIRST = 50.0, 30.0      # 1.0.0.4.3 (kullanıcı): can 5 bar açlık ve 3 bar suyun altında yenilenmez
DRINK_AMOUNT = 25

# Zaman
DAY_LENGTH = 1440.0       # v1.0.0.3.4: bir tam gün (sn) = 24 dakika (eski: 12)
DEEP_SLEEP_IDLE = 1440.0  # 24 dk (1 oyun günü) hareketsiz kalınca derin uyku
DEEP_SLEEP_FREE = 3       # her dünyada ücretsiz derin uyku hakkı
SLEEPING_BAG_CHARGES = 7
START_TIME = 0.30         # 0=gece yarısı, 0.25=şafak, 0.5=öğle, 0.75=gün batımı

# Kamp ateşi
FUEL_PER_WOOD = 90.0      # sn
MAX_FUEL = 600.0
CAMPFIRE_LIGHT = 230.0    # px ışık yarıçapı

# Canlılar
SIM_RADIUS = 1100.0       # Bu mesafenin dışındaki canlılar uyur
POPULATION = {"rabbit": 16, "deer": 9, "fox": 5, "wolf": 4}
NIGHT_EXTRA_WOLVES = 3

AUTOSAVE_INTERVAL = 90.0

FULL_LEVEL = 90.0          # v0.3.2: açlık/susuzluk bu değerin üstündeyse yenmez/içilmez
