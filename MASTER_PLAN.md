# WildForge Survival — Master Plan

> **v1.1.0 (tamamlandı): silah, savaş, savunma, büyü, zırh, rün ve uzmanlaşma sistemleri. Sonraki: kısmen yapılanların tamamlanması, sonra hiç yapılmayanlar, ardından v1.0.1 (kullanıcı onayıyla).**

Python + Kivy ile Android için 2D top-down sandbox survival oyunu. Yatay ekran, dokunmatik kontrol, 60 FPS hedefi.

## Sürüm yol haritası
| Sürüm | Konu | Durum |
|---|---|---|
| v0.0.1 | İlk oynanabilir sürüm: Yeşil Orman, karakter, kaynaklar, 4 canlı, açlık/susuzluk, envanter, üretim, barınak, gece-gündüz, kayıt | Kod tamam, cihazda test bekliyor |
| v0.0.2 | Kaynak toplama ve dünya etkileşimleri (araç dayanıklılığı, yere düşen eşyalar, yenilenme, sesler) | Kod tamam, cihazda test bekliyor |
| v0.0.3 | Gelişmiş envanter ve üretim (kategoriler, istasyonlar, çalışma tezgâhı) | Kod tamam, cihazda test bekliyor |
| v0.0.4 | İnşa modu ve barınak (önizleme, döndürme, kaldırma, çatı, mobilyalar, yatak) | Kod tamam, cihazda test bekliyor |
| v0.0.5 | Sağlık, beslenme, vücut sıcaklığı, hastalık, yaralanma, tedavi | Kod tamam, cihazda test bekliyor |
| v0.1.0 | Sonsuz dünya, chunk sistemi, seed tabanlı prosedürel üretim, biyom altyapısı | **Kod tamam, cihazda test bekliyor** |
| v0.1.1–v0.3.0 | Biyomlar, yeraltı, üretim/ekipman/savaş, bosslar | Tamam (emülatörde test edildi) |
| v0.3.1–v0.3.2 Beta | Arayüz yenilemesi, Çok Oyunculu (Beta), telefon geri bildirimi düzeltmeleri | Tamam (emülatörde test edildi) |
| v0.4.0 | Canlı ekosistemi, evcilleştirme ve evcil hayvanlar, NPC'ler, köyler, ticaret, görevler | **Kod tamam, emülatörde test edildi, gerçek cihaz testi bekliyor** |
| v0.4.1 | Kopya dokunuş süzgeci, çantada ekipman yuvaları, arayüz/yazı boyutu | Tamam (emülatörde test edildi) |
| v0.5.0 | Tarım, hayvancılık, balıkçılık, yemek, mevsimler/hava/etkinlikler, keşif ve arkeoloji, müze, kamp, konfor, sal/tekne, karakter, başarımlar | **Kod tamam, emülatörde test edildi, gerçek cihaz testi bekliyor** |
| v0.5.1 | 13 görsellik arayüz düzenlemesi (referanslara birebir pencereler), sikke marketi, dünya özelleştirme, klavye/fare, FPS/chunk, Bluetooth (Beta) | **Kod tamam, test ortamında 3 ekranda dokunuş testi; Bluetooth ve gerçek cihaz testi bekliyor** (ayrı dal `v051-bu-oturum`) |
| v0.6.0 | Beş oyun modu (ayrı kurallar), dünya oluşturma ayarları (seed üret/kopyala/paylaş, başlangıç biyomu, üretim ve kural ayarları, temel/gelişmiş kategoriler), mod veri güvenliği, Acımasız koşu arşivi, Kıyamet bölgeleri, Yaratıcı Mod (envanter, düzenleme araçları, geri al/yinele, zaman/hava, canlı/NPC, uçuş) | **Kod tamam, test ortamında 3 ekranda dokunuş testi; gerçek cihaz testi bekliyor** (dal `v051-bu-oturum`) |
| v1.0.0 | Son entegrasyon: sistem denetimi (PROGRESS.md), genetik ve kalıtım, evcil hayvan aksesuarları, mantar mağaraları, terk edilmiş madenler, su baskını, orman yangını ve toparlanma, iki oyunculu yardımlaşma, ortak işaretler, birlikte katman geçişi, kurulum/sunucu/test belgeleri | **Kod tamam, test ortamında 3 ekranda dokunuş testi; gerçek cihaz, internet ve Bluetooth testi bekliyor** |
| v1.0.1 → v1.1.0 | Sonraki güncellemeler (kullanıcının PDF'leri sırasıyla) | Planlandı |

## Değişmez tasarım kararları
- Oyun modu: Infinite Survival (ölünce aynı dünyada yeniden doğ, envanter ve dünya korunur).
- Dünya: Infinite, biyom dağılımı Natural, çeşitlilik Regional, nadir biyom Balanced (v0.1.0).
- 12 ana + 12 özel biyom hedefi (v0.1.0 sonrası).
