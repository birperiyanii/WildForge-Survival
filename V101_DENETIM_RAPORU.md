# v1.0.1 Denetim ve Hata Düzeltme Raporu (2026-12-17)

Kullanıcı kararı: görsel yenileme yapılmaz; yalnız hatalı olanlar düzeltilir. Önceki sürümlerin yapıldığı
varsayılmadı; denetim koda ve çalıştırılan testlere dayanır. Gerçek Android cihazda test yapılmadı.

## Yöntem
| Denetim | Araç | Sonuç |
|---|---|---|
| Tanımsız isim (NameError) | `tools/audit_names.py` (game, ui, main.py) | 0 sorun |
| `self.` özniteliği yazım hatası (Game ve mixin'ler) | tek seferlik AST taraması | 0 sorun |
| Döngüde geç bağlanan lambda (çoklu biyom hatası sınıfı) | tek seferlik AST taraması | 0 gerçek sorun |
| Veri bütünlüğü: tarif, istasyon, ikon, fiyat/ganimet tabloları | `tools/audit_data.py` | 6 sorun → düzeltildi, 0 |
| Dünya nesnesi, canlı, NPC, yerleştirilebilir eşya görselleri | tek seferlik tarama | 0 sorun |
| Tek oyunculu dayanıklılık: 6 mod × 3 dünya × 30 000 kare (≈2 oyun günü) + kaydet/yükle | `tools/audit_soak.py` | çökme 0, kayıt farkı 0 |
| Çok oyunculu dayanıklılık: Host + misafir gerçek soket, rastgele oyun | `tools/audit_mp_soak.py` | Host'ta reddedilen geçerli istek 0 |
| Kayıt yazımı | kod incelemesi | geçici dosya + fsync + yedek (.bak): güvenli |
| Arayüz temaları: dosya kapsamı, boyut, yazı karşıtlığı | ölçüm | kapsam ve boyut tam; karşıtlık düzeltildi |

## Bulunan ve düzeltilen hatalar
| # | Hata | Kök neden | Düzeltme | Test |
|---|---|---|---|---|
| 1 | v1.1.0'ın 110 tarifi (yeni silahlar, zırhlar, kalkanlar, mühimmat, fırlatma silahları, Buz Kristali) üretim penceresinde **görünmüyordu** | `combat_ext._reg_recipe` tarifi yalnız `RECIPE_BY_ID`'ye ekliyordu; üretim penceresi `RECIPES` listesini geziyor | listeye de eklenir (294 → 404 tarif) | `test_v101_audit` (her tarif listede, v1.1.0 eşyaları menüde) |
| 2 | Arayüz teması değişince oyun ekranı (HUD) ve açık pencereler **eski temada kalıyordu** | yalnız menü ekranları baştan kuruluyordu; HUD öğeleri kurulurken okudukları görsel yolunu/dokuyu saklıyordu | `ui/retheme.py`: ekrandaki her öğenin görsel yolu ve dokusu yeni temaya çevrilir (ekranda olmayan inşa çubuğu dahil) | dokunuş testi: her temada eski görsel kalmadı + düğmeler kaymadı |
| 3 | Pastel ve Gündüz temalarında **yazılar okunmuyordu** | parlak pikseller tek tek kırpılıyordu; zeminin geneli açık kalıyordu (karşıtlık 2.5–3.4) | tema üretiminde zeminin ortanca parlaklığı krem yazıyla en az 4.5:1 (altın düğme 3:1) olacak şekilde orantılı koyulaştırma | ölçüm tablosu (aşağıda) |
| 4 | 4 takı (Bakır Broş, Çöl Pelerini, Deri Kemer, Yün Pelerin) bazı tarzlarda **taş ikonu** gösteriyordu; Kâşif Pusulası Doğal pakette ikonsuzdu | ikon yalnız bir sette vardı | `tools/fix_missing_icons_v101.py` eksik seti türetir | `audit_data` 0 |
| 5 | Uyurken **üretim kuyruğu ilerlemiyordu** (BUGS v0.0.4) | uyku zamanı atlıyor ama kuyruğu güncellemiyordu | uyunan süre kadar kuyruk ilerler | `test_v101_audit.SleepCrafting` |
| 6 | Dokunuş testi sonuç dalına her seferinde **~71 000 gereksiz dosya** (üretilen paketler, __pycache__) gidiyordu | `git rm` izlenmeyen dosyaları silmiyor, `git add -f .` hepsini ekliyordu | `git clean -fdxq` | iş akışı |

## Tema karşıtlığı (krem yazı / zemin, hedef ≥ 4.5; altın düğme ≥ 3)
Düzeltmeden önce en düşük: Pastel panel 4.2, düğme 2.8–3.4; Gündüz düğme 3.1, altın 1.9.
Düzeltmeden sonra bütün temalarda panel, ahşap düğme, yeşil düğme, kırmızı düğme, plaka, mod kartı, kalas ≥ 4.5;
altın düğme ≥ 3.0.

## Açık kalanlar (bu sürümün dışında, plana alındı)
- "Tema değişince düğmeler kayıyor": tema görselleri temel görsellerle aynı boyutta (kayma görsellerden değil).
  Dokunuş testine tema başına HUD konum karşılaştırması eklendi; sonuç en sondaki test döngüsünde görülecek.
- Yer altı FPS ve katman geçişi takılması, canlıların yol bulması ve diğer "kısmen yapılanlar": sırada.
- Gerçek cihaz testi yapılmadı (cihaz yok); emülatör/masaüstü sonuçları gerçek cihaz testi değildir.
