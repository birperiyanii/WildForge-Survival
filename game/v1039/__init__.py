"""1.0.0.3.9 paralel bölüm (2026-12-23, kullanıcı kararları /mnt/.../v1.0.0.3.9/NOTLAR.md):

* books.py  — Büyü Masası'nda Boş Büyü Kitabı'na oyuncunun seçtiği büyü yazılır (yalnız bildiği büyüler);
              7 Ustalık Kitabı Büyü Masası'nda üretilir (Çırak Kitabı + 2 okul taşı + okulun rünü).
* adapt.py  — bedensel uyarlanma: soğuk, sıcak, karanlık, ağır iş, yükseklik, uzun yol. 3 oyun gününde tam uyum,
              uzak kalınca 5 oyun gününde kaybolur.
* Kristal İşleme Masası: yıldırım element kazandırma 2 Altın Külçe yerine 1 Ametist (kullanıcı 2026-12-23 13:33:
  "Ametist olsun"); masanın maliyet satırı INFUSE_COST'tan okunduğu için kendiliğinden güncellenir.

game_state.py sonunda install(Game) ile bağlanır; diğer sürümlerin dosyalarına dokunmamak için her şey burada.
Kayıt: savaş kaydının ("combat") içinde "a39" anahtarı (oyuncu başına; misafirler de)."""

from . import books


def install(Game):
    if getattr(Game, "_v1039", False):
        return
    Game._v1039 = True
    from ..v110 import gear as G
    G.INFUSE_COST["lightning"] = {"amethyst": 1}
    books.register()
    books.install(Game)
    from . import adapt
    adapt.install(Game)
    adapt.install_auto_eat(Game)
    from . import ground
    ground.install(Game)
    from . import physics
    physics.install(Game)
    from . import zones
    zones.install(Game)
    from . import blocks
    blocks.install(Game)
    from . import cavebiomes
    from .. import underground as U
    cavebiomes.install(U.CaveLayer)
    cavebiomes.install_game(Game)
    from . import mines
    mines.install(Game)
    from . import creatures
    creatures.install(Game)
    from . import fixes
    fixes.install(Game)
