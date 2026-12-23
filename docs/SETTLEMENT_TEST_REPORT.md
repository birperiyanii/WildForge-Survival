# Yerleşim Test Raporu — 1.0.0.3.8 çalışma kopyası (PDF v1.2.3)

Tarih: 2026-12-23. Dal: `v1.0.0.3.8` (son işleme `2902a7b3`). Bu rapor gerçekten çalıştırılan testleri
yazar; yapılmayanları yapılmış göstermez.

## Ortam
- Linux, Python 3.11 sanal ortamı, Kivy; görüntü için `xvfb-run` (sanal ekran 1600×900).
- **Gerçek Android cihaz yok.** Telefon dokunuşu, performans ve pil davranışı bu turda denenmedi.
- Çok oyunculu (iki cihaz / iki örnek) denenmedi.

## Çalıştırılan komutlar ve sonuçlar
| Komut | Sonuç |
|---|---|
| `timeout 900 xvfb-run -a python -m unittest -v tests.test_v1037.Settlements` | **4 test, 4 geçti, 0 kaldı** (1,9 sn) |
| `timeout 900 xvfb-run -a python -m unittest tests.test_v1037` (bütün dosya) | 18 test, 18 geçti, 0 kaldı (7,4 sn) |
| `WF_ONLY=v1037 xvfb-run -a -s "-screen 0 1600x900x24" python tools/uitest.py` | 141 adım, 141 geçti, 0 kaldı; bunların 31'i Topluluk/Yerleşim adımı |

### Birim testleri (`tests/test_v1037.py`, sınıf `Settlements`)
| Test | Ne denetler |
|---|---|
| `test_catalog` | 6 kademe var, katalogda en az 38 yapı var |
| `test_found_build_grow_and_save` | Sancakla yerleşim kurulur; 5 yapıdan (2 Küçük Ev, Depo, Kuyu, Bahçe) en az 4'ü önizleme + Onayla ile kurulur; 6 gün telafiden sonra en az 1 yerleşik var; kayıt → yükleme sonrası yerleşim ve yapı sayısı aynı |
| `test_linked_village_is_fed` | Köy ziyaret edilince yerleşim olarak bağlanır; 5 gün sonra yiyecek günü > 0,5 |
| `test_price_bounds` | `settle_price` odun, taş, ekmek için 0'dan büyük. **Not:** adına rağmen ×0,5–×2,2 sınırını denetlemiyor |

### Dokunuş testi (Topluluk ve Yerleşim adımları, hepsi GEÇTİ)
Yerleşim kuruldu · Duraklat > Topluluk tek dokunuşla açılır · Topluluk'un 9 sekmesi · Topluluk > Yönet > Yerleşim
penceresi · Yerleşim'in 9 sekmesi (Genel, Yerleşim Haritası, İnşa, Yapılar, Halk, Depo, Talepler, Olaylar,
Yetkiler) · İnşa > Yerleştir: önizleme ve Onayla/İptal çubuğu · Döndür · İptal · Onayla yapıyı kurar ·
Topluluk > Kapat. (Pazar, anlaşma, meslek, lonca adımları TRADE_ ve GUILD_TEST_REPORT.md'de.)

## PDF §23 senaryoları — kapsam
| # | Senaryo | Durum |
|---|---|---|
| 1 | Sıfırdan yerleşim kurma | Birim + dokunuş testiyle denendi |
| 2 | Mevcut köyü geliştirme | Kısmen: köy bağlanıyor ve besleniyor; köyde inşa/kademe atlama testi yok |
| 3 | Konut inşası | Denendi (Küçük Ev, önizleme, Onayla) |
| 4 | NPC yerleşimi ve göçü | Kısmen: en az 1 yerleşik geliyor; ayrılma denenmedi |
| 5 | Meslek ataması | Test yok |
| 6 | NPC günlük rutinleri | Bu sürümde test yok (köy rutini eski testlerde) |
| 7 | Nüfus ve konut kapasitesi | Dolaylı (istatistik okunuyor), ayrı test yok |
| 8 | Depolama | Kısmen: test depoyu doğrudan dolduruyor; Bağışla/Al düğmeleri denenmedi |
| 9 | Üretim ve ticaret | Üretim ayrı denenmedi; ticaret TRADE_TEST_REPORT.md'de |
| 10 | Gelişim aşamaları | **Test yok** (kademe atlama hiç denenmiyor) |
| 11 | Oyuncu itibarı | Test yok |
| 12 | NPC talepleri ve görevleri | Talepler sekmesi açılıyor; talep tamamlama denenmedi |
| 13 | Yerleşim savunması | Test yok |
| 14 | Biyoma özgü mimari | Test yok (görseller UI_ASSET_AUDIT.md'de dosya olarak denetlendi) |
| 15 | Dinamik olaylar | Test yok |
| 16 | Kayıt ve yükleme | Denendi |
| 17 | Çok oyunculu eşzamanlama | Denenmedi; yerleşim verisi eşitlenmiyor (1.0.0.4.5) |
| 18 | Oyun modlarıyla uyumluluk | Test yok |
| 19 | Chunk yükleme ve boşaltma | Test yok |
| 20 | Android performansı | Denenmedi (cihaz yok) |

## Kodu okurken görülen konular (düzeltilmedi, bu rapor yalnız kayıt)
| Önem | Konu | Yer |
|---|---|---|
| Orta | Avcı, zanaatkâr ve arkeolog oyuncu yerleşiminde hiç üretmez; arkeolog oyuncu yerleşimine hiç gelmez (iş yeri yapısı yok) | `_settle_daily`, `_settle_migration` |
| Düşük | Misafirhane'nin açıklaması tüccar ziyaretinin arttığını söylüyor, kodda yalnız göç olasılığını artırıyor | `B["guesthouse"]` |
| Düşük | Toplantı Alanı, Uzman Konutu, Kütüphane, Okul, Atölyeli Ev üstündeki simge (banner/book/hammer) dosyası yok, taş ikonu çiziliyor | `bld_sprite`, `Sprites.icon` |
| Düşük | `test_price_bounds` fiyat sınırını denetlemiyor | `tests/test_v1037.py` |

Kritik ya da çökme hatası görülmedi. Senaryoların yarısından fazlasının testi olmadığı için PDF v1.2.3'ün
"tamamlandı" ölçütü bu raporla karşılanmış sayılmaz.
