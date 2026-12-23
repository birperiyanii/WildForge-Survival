"""1.0.0.3.9 paralel bölüm (2026-12-23, kullanıcı kararları /mnt/.../v1.0.0.3.9/NOTLAR.md):

* books.py  — Büyü Masası'nda Boş Büyü Kitabı'na oyuncunun seçtiği büyü yazılır (yalnız bildiği büyüler);
              7 Ustalık Kitabı Büyü Masası'nda üretilir (Çırak Kitabı + 2 okul taşı + okulun rünü).
* adapt.py  — bedensel uyarlanma: soğuk, sıcak, karanlık, ağır iş, yükseklik, uzun yol. 3 oyun gününde tam uyum,
              uzak kalınca 5 oyun gününde kaybolur.

game_state.py sonunda install(Game) ile bağlanır; diğer sürümlerin dosyalarına dokunmamak için her şey burada.
Kayıt: savaş kaydının ("combat") içinde "a39" anahtarı (oyuncu başına; misafirler de)."""

from . import books


def install(Game):
    if getattr(Game, "_v1039", False):
        return
    Game._v1039 = True
    books.register()
    books.install(Game)
    from . import adapt
    adapt.install(Game)
