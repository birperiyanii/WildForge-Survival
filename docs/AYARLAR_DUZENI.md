# Ayarlar Düzeni (v1.0.0.3.8)

Kullanıcı isteği (2026-12-23): "Ayarlardaki tüm seçenekler yeniden listelenecek." Hiçbir ayar kaldırılmadı,
yaptığı iş değişmedi; yalnız bölümleri mantıklı gruplara taşındı. Pencerenin görünümü aynı: solda bölümler, sağda
içerik, sağ üstte arama ve Kapat.

| Ayar | Eski bölüm | Yeni bölüm |
|---|---|---|
| Dil | Dil (ayrı bölüm) | Genel |
| Öğretici mod | Genel | Genel |
| Koordinatlar | Arayüz | Genel |
| Olay yazıları | Arayüz | Genel |
| Kontrol türü (Dokunmatik / Klavye-Fare) | Genel | Kontroller |
| Dokunmatik çubuk, Tuş boyutu, Sol el düzeni | Dokunmatik | Kontroller |
| Tuş yerleşimini düzenle, Ekranda göster | Dokunmatik | Kontroller |
| İnşa düğmesi (göster/gizle) | Dokunmatik | Arayüz |
| Klavye / Fare tuşları | Klavye / Fare | Klavye / Fare |
| Kumanda | Kumanda | Kumanda |
| Görüntü kalitesi, Parlaklık, FOV, Efektler, Hava durumu | Görüntü | Görüntü |
| Hızlı ayar, FPS sınırı, Chunk mesafesi, FPS göstergesi | Performans | Performans |
| Güvenli alan | Arayüz | Arayüz |
| Göstergeler, Bar stili, Oyun içi düğmeler | Arayüz | Arayüz |
| İnşa çubuğu boyutu, İnşa düğmeleri, Yaratıcı araç çubuğu | Arayüz | Arayüz |
| Arayüz boyutu, Yazı boyutu | Arayüz | Erişilebilirlik |
| Altyazılar | Erişilebilirlik | Erişilebilirlik |
| Tema, mod, doku paketi, çözünürlük | Tema ve Doku | Tema ve Doku |
| Sesler ve kanallar, Savaş sesleri | Ses | Ses |
| Beta özellikleri | Beta | Beta |
| Modlar | Modlar | Modlar |

Bölüm sırası: Genel, Kontroller, Klavye / Fare, Kumanda, Görüntü, Performans, Arayüz, Tema ve Doku, Ses,
Erişilebilirlik, Beta, Modlar. "Dil" ve "Dokunmatik" bölümleri ayrı olarak kalktı (içerikleri Genel ve Kontroller'de).

Ana menü ve dünya ekranları (aynı istek listesi):
- Ana menüde "Giriş" yerine "Yeni Dünya Oluştur" (yeni dünya formunu açar).
- "Devam Et" yalnız Kayıtlı Dünyalar arayüzünü açar; sekme düğmeleri görünmez. Sağ üstteki Kapat ana menüye döner.
- Kayıtlı dünyalarda sol alttaki "Ana Menü" ve yeni dünya formunda sol alttaki "Geri" düğmeleri kalktı.
- İlk dünya oluşturulurken "Öğretici gösterilsin mi?" sorulur (Evet / Hayır); sonradan Ayarlar > Genel'den değişir.
- Duraklat menüsünde Market şimdilik pasif.
