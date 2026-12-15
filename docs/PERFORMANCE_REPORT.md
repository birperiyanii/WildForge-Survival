# Performans Raporu — v0.3.1

- **Ölçüm ortamı:** masaüstü (CI, yazılımsal OpenGL) ve Android emülatörü (x86_64, SwiftShader). **Telefonda ölçüm yapılmadı.**
- **Oyun mantığı:** tek oyunculu `update` ~0.04 ms. İki oyunculu Host `update` ~0.08 ms (masaüstü, hayvansız ölçüm). Ağ işlemleri ayrı iş parçacıklarında; render döngüsü ağı beklemiyor.
- **Ağ:** Host → misafir ~5 KB/sn, misafir → Host ~1.3 KB/sn. Durum 15 Hz, dünya farkı 2.5 Hz.
  - Değişiklik yoksa dünya verisi gönderilmiyor.
  - 2 KB'tan büyük mesajlar zlib ile sıkıştırılıyor.
  - Tıkanmada önemsiz durum mesajları atılıyor.
- **Görüntü kalitesi ayarı:**
  - Düşük: 30 FPS sınırı, en fazla 6 ışık, karanlık maskesi 3 karede bir, yağmur %40.
  - Orta: 60 FPS, 10 ışık.
  - Yüksek: 60 FPS, 14 ışık.
- **CI ekran görüntüsü ortamında FPS:** ~10–20. Bu ortam yazılımsal render kullandığı için gerçek cihaz performansını göstermiyor.

## v0.4.0 ölçümleri (masaüstü, yalnızca oyun mantığı, çizim hariç)
| Durum | Kare başına mantık süresi |
|---|---|
| Köyde (3 NPC, ~37 canlı) | ~0,13 ms |
| Yabanda (~37 canlı) | ~0,19 ms |

Alınan önlemler: canlı ihtiyaçları 0,5 sn'de bir; oyuncudan 640 px uzaktaki canlılar seyrek güncelleniyor; sürü merkezi
1,5 sn'de bir; NPC'ler yalnızca köy yakınındayken etkin, hedefleri saatlik rutinden seçiliyor; köy taraması 0,5 sn'de bir;
köy yapıları chunk ile birlikte yüklenip boşaltılıyor (kayda yazılmıyor). Telefonda ölçüm yapılmadı (gerçek cihaz yok);
emülatör açılış testi APK iş akışında.

## v0.5.0 ölçümleri (masaüstü, yalnızca oyun mantığı, çizim hariç)
| Durum | Kare başına mantık süresi |
|---|---|
| Yabanda yürürken (mevsim, başarım, tarla taraması dahil) | ~0,27 ms |
| 144 ekili tarla ile | ~0,15 ms |

Alınan önlemler:
- Tarlalar 2 saniyede bir, zaman damgasıyla güncellenir. Chunk yüklü olmasa da büyüme doğru hesaplanır.
- Başarımlar 2 saniyede bir, konfor 3 saniyede bir denetlenir.
- Mevsim rengi chunk dokusunu yeniden üretmez; çizim rengi olarak uygulanır.
- Karakter 6–9 küçük katmanla çizilir (aynı sprite havuzu).

Telefonda ölçüm yapılmadı.
