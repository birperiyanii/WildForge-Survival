# 1.0.0.3.9 — paralel bölüm (1.0.0.3.7 üzerinde, 1.0.0.3.8'in son hâline birleşecek)

## Kitaba büyü yazma (Büyü Masası)
- Yeni eşya **Boş Büyü Kitabı**: Büyü Masası'nda 2 Kumaş + 1 Deri.
- Büyü Masası penceresinde sağ altta **Kitaba Büyü Yaz** düğmesi: yalnızca bilinen büyüler (öğrenilmiş ya da
  araştırılıp öğrenilmiş) okul okul listelenir; bir büyüye dokununca 1 boş kitap harcanır, **Kitap: <büyü>** eşyası
  çantaya girer (çanta doluysa yere düşer). Yaratıcı modda boş kitap gerekmez.
- Yazılı kitap Çanta > Kullan ile okunur, büyüyü öğretir; diğer büyü kitapları gibi kaybolmaz, koleksiyona eklenir.
- Çırak Kitabı'nın davranışı değişmedi. Çok oyunculu: misafir isteği Host'a gider (RPC v_write39).

## Ustalık Kitapları (Büyü Masası)
Aynı okulun Çırak Kitabı + 2 okul taşı + okulun I. kademe rünü, 8 sn:
Ateş yakut, Buz elmas, Su safir, Doğa zümrüt, Yıldırım altın külçe, Işık yıldız taşı, Karanlık obsidyen.
Kristal Ustalık Kitabı bosstan düşmeye devam eder.

## Bedensel uyarlanma
Soğuk, sıcak, karanlık, ağır iş, yükseklik, yol. Koşulda yaşamaya devam edilirse 3 oyun gününde tam uyum; son
karşılaşmadan 1 gün sonra azalmaya başlar, toplam 5 günde kaybolur. Etkiler (tam uyumda): soğuk/sıcak etkisi %40 az,
karanlıkta görüş %35 açık, eylem enerjisi %35 az, yüksekte soğuk %50 ve koşma enerjisi %40 az, koşma %30 az + yürüme
%5 hızlı. Sağlık Durumu penceresinin alttaki boş şeridinde "BEDENSEL UYUM" (6 kart, yüzde ve çubuk).
Oyuncu başına (misafirler ayrı), kayıtta savaş kaydının "a39" anahtarı; eski kayıtlar sıfırdan başlar.

## Dosyalar
Yeni: game/v1039/{__init__,books,adapt}.py, ui/v1039_books.py, tools/make_v1039_icons.py, tests/test_v1039.py,
49 ikon (icon_blank_spellbook, icon_wbook_*). Paylaşılan dosyalarda küçük ekler: game_state.py (son 3 satır),
v110/netsync.py (RPC + durum), ui/craftpanel.py (düğme), ui/healthui.py (şerit), ui/renderer.py (görüş), tools/uitest.py.
