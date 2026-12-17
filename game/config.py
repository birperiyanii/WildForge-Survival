"""Merkezi oyun sabitleri. Denge ayarları tek yerden yönetilir."""

VERSION = "1.1.1"
VERSION_LABEL = "1.1.1"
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
HUNGER_DECAY = 100.0 / 2880.0  # v1.1.0: dururken 2 oyun günü (48 dk); hareketle ACTIVE_NEED_MULT kat hızlı
THIRST_DECAY = 100.0 / 2880.0  # v1.1.0: açlıkla aynı
ACTIVE_NEED_MULT = 2.0         # v1.1.0: hareket / iş yaparken açlık ve susuzluk 2 kat hızlı
STARVE_DAMAGE = 0.8            # can/sn, açlık 0 iken
DEHYDRATE_DAMAGE = 1.1         # can/sn, susuzluk 0 iken
REGEN_RATE = 0.35              # can/sn, tok ve susuz değilken
REGEN_THRESHOLD = 55
DRINK_AMOUNT = 25

# Zaman
DAY_LENGTH = 1440.0       # v1.1.0: bir tam gün (sn) = 24 dakika
DEEP_SLEEP_IDLE = 1440.0  # v1.1.0: bu kadar hareketsiz kalınca derin uyku (1 oyun günü)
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
