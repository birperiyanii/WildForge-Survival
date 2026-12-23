# Ticaret Test Raporu — 1.0.0.3.8 çalışma kopyası (PDF v1.2.4)

Tarih: 2026-12-23. Dal: `v1.0.0.3.8` (son işleme `2902a7b3`). Yalnız gerçekten çalıştırılan testler yazıldı.

## Ortam
Linux, Python 3.11 sanal ortamı, Kivy, `xvfb-run` (1600×900 sanal ekran). Gerçek Android cihaz ve iki oyunculu
bağlantı bu turda **kullanılmadı**.

## Çalıştırılan komutlar ve sonuçlar
| Komut | Sonuç |
|---|---|
| `timeout 900 xvfb-run -a python -m unittest -v tests.test_v1037.Trade` | **2 test, 2 geçti, 0 kaldı** (1,2 sn) |
| `timeout 900 xvfb-run -a python -m unittest tests.test_v1037` | 18 test, 18 geçti, 0 kaldı |
| `WF_ONLY=v1037 xvfb-run -a -s "-screen 0 1600x900x24" python tools/uitest.py` | 141 adım, 141 geçti, 0 kaldı (ticaret adımları aşağıda) |

### Birim testleri (`tests/test_v1037.py`, sınıf `Trade`)
| Test | Ne denetler |
|---|---|
| `test_catalogs` | 10 yol türü ve 10 tüccar türü tanımlı |
| `test_route_caravan_market_contract` | Bir köy ziyaret edilir, oyuncu yerleşimi kurulur, ikisi arasında odun ve buğday taşıyan rota kurulur; en çok 4000 adımda kervan en az bir sefer tamamlar; 200 Sikkeyle yerleşimden 2 odun alınır; yerleşim anlaşma önerir; kayıt → yükleme sonrası rota durur |

### Dokunuş testi (geçen ticaret adımları)
Topluluk > Ticaret Ağı, Pazar, Anlaşmalar, Tüccarlar sekmeleri açılır · Pazar > Al (Sikke azaldı) ·
Anlaşmalar > Kabul Et (anlaşma sayısı 1 arttı).

## PDF §22 senaryoları — kapsam
| # | Senaryo | Durum |
|---|---|---|
| 1 | İki yerleşim arasında ticaret bağlantısı | Denendi (birim) |
| 2 | Yeni rota oluşturma | Denendi (API); arayüzdeki **Rotayı Kur** dokunuşla denenmedi |
| 3 | Rota düzenleme ve silme | Test yok |
| 4 | Yol inşası ve geliştirme | Test yok |
| 5 | Kervan oluşturma | Denendi (yola çıkış) |
| 6 | Kervanın hedefe ulaşması | Denendi (`trips ≥ 1`) |
| 7 | Gezgin tüccarların hareketi | Test yok |
| 8 | Alım satım | Alım denendi (birim + dokunuş); satış denenmedi |
| 9 | Arz ve talep değişimleri | Test yok |
| 10 | Fiyat sınırları | Test yok (`test_price_bounds` yalnız fiyat > 0 denetliyor) |
| 11 | Ticaret anlaşmaları | Öneri üretimi ve kabul denendi; teslim, iptal, süre dolması denenmedi |
| 12 | Teslimat takibi | Dolaylı (sefer sayısı); çift teslim koruması denenmedi |
| 13 | Kervan güvenliği | Test yok |
| 14 | Çevresel tehlikeler | Test yok |
| 15 | Mevsimsel etkiler | Test yok |
| 16 | Taşıma araçları | Test yok |
| 17 | Ticaret merkezleri | Test yok |
| 18 | Yerleşim ekonomisiyle entegrasyon | Dolaylı: kervan kaynak depodan alıp hedef depoya koyuyor |
| 19 | Kayıt ve yükleme | Denendi (rota) |
| 20 | Çok oyunculu eşzamanlama | Denenmedi; ticaret verisi eşitlenmiyor (1.0.0.4.5) |
| 21 | Chunk yükleme ve boşaltma | Test yok (güzergâh yüklenmemiş chunk'ta seed'den okunuyor) |
| 22 | Android performansı | Denenmedi (cihaz yok) |

## Kodu okurken görülen konular (düzeltilmedi)
| Önem | Konu | Yer |
|---|---|---|
| Orta | Ticaret uzmanlık düğümleri (Pazarlık, Ürün Değerlendirme, Kervan Yönetimi, Rota Optimizasyonu…) fiyat ve rotaya bağlı değil; `spec_eff` hiçbir yerden çağrılmıyor | `game/v1037/guilds.py` |
| Düşük | Araç dayanıklılığı ve arazi alanları kullanılmıyor | `VEHICLES` |
| Düşük | Büyük Pazar ve Kervan Konaklama Alanı'nın açıklamadaki etkileri koda bağlı değil | `big_market`, `caravan_stop` |
| Düşük | Nadir Eşya ve Özel Görev kervanları arayüzden seçilemiyor | `CommunityPanel._make_route` |

Kritik ya da çökme hatası görülmedi. Senaryoların çoğunun otomatik testi olmadığı için PDF v1.2.4'ün tamamlanma
ölçütü bu raporla karşılanmış sayılmaz.
