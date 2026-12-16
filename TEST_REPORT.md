# Test Raporu — v1.0.0

| Test | Ortam | Sonuç |
|---|---|---|
| Birim testleri (`python3 -m unittest discover -s tests`) | Linux, Kivy'siz oyun mantığı | 427 / 427 geçti |
| Dokunuş testi (`tools/uitest.py`, her düğmeye tek dokunuş) | GitHub Actions, Kivy, 3 ekran: 1280×800, 1600×900, 1560×720 | 233 / 233 adım geçti (her boyutta) |
| APK derleme | GitHub Actions, Buildozer | Başarılı (`WildForge-Survival-1.0.0.apk`, ~45,8 MB) |
| APK açılış testi | Android emülatörü | Geçti: ana menü, dünya oluşturma, envanter, üretim, harita, geri tuşu, yeniden açılış |
| Gerçek Android cihaz | — | **Yapılmadı** |
| LAN (iki telefon) | — | **Yapılmadı** (test ortamında iki süreç arasında çalışıyor) |
| İnternet (aracı sunucu) | — | **Yapılmadı** (sunucu kodu birim testli; herkese açık sunucu yok) |
| Bluetooth | — | **Yapılmadı** |
| 60 FPS ölçümü | — | **Yapılmadı** (gerçek cihaz gerekir) |

PDF'teki 75 maddelik plandan gerçek cihaz gerektirenler (52–54, 71–75'in cihaz kısmı) bu ortamda doğrulanamadı.
Diğer maddeler birim testleri ve dokunuş testiyle denendi; ayrıntı PROGRESS.md durum tablosunda.
