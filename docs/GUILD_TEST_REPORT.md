# Meslek ve Lonca Test Raporu — 1.0.0.3.8 çalışma kopyası (PDF v1.2.5)

Tarih: 2026-12-23. Dal: `v1.0.0.3.8` (son işleme `2902a7b3`). Yalnız gerçekten çalıştırılan testler yazıldı.

## Ortam
Linux, Python 3.11 sanal ortamı, Kivy, `xvfb-run` (1600×900 sanal ekran). Gerçek Android cihaz ve iki oyunculu
bağlantı bu turda **kullanılmadı**.

## Çalıştırılan komutlar ve sonuçlar
| Komut | Sonuç |
|---|---|
| `timeout 900 xvfb-run -a python -m unittest -v tests.test_v1037.Guilds` | **2 test, 2 geçti, 0 kaldı** (0,8 sn) |
| `timeout 900 xvfb-run -a python -m unittest tests.test_v1037` | 18 test, 18 geçti, 0 kaldı |
| `WF_ONLY=v1037 xvfb-run -a -s "-screen 0 1600x900x24" python tools/uitest.py` | 141 adım, 141 geçti, 0 kaldı (lonca adımları aşağıda) |
| Elle kısa deneme (`Game(seed=3)`, `stat_add` + `update_guilds`) | kills, crafted, fish sayıldı; gathered sayılmadı |

### Birim testleri (`tests/test_v1037.py`, sınıf `Guilds`)
| Test | Ne denetler |
|---|---|
| `test_catalogs` | 6 rütbe, 13 lonca, 8 gizli topluluk, en az 50 meslek |
| `test_xp_join_tree` | 30 kez `crafted` ve `smelt` olayı deneyim verir; köy ziyaretinden sonra Demirciler'e katılınır; lonca görev önerir; kayıt → yükleme sonrası üyelik durur. **Not:** test `smelt` olayını doğrudan çağırıyor; oyunda bu olay gönderilmediği için aynı katılım normal oyunda olmaz |

### Dokunuş testi (geçen lonca adımları)
Meslekler, Uzmanlık Ağacı, Loncalar, Eğitim sekmeleri açılır · Meslekler > Odakla · Eğitim > Eğitim Al ·
Loncalar > görev Al.

## PDF §23 senaryoları — kapsam
| # | Senaryo | Durum |
|---|---|---|
| 1 | Meslek seçimi ve ilerlemesi | Odak seçimi dokunuşla denendi; rütbe atlama testi yok |
| 2 | Mesleki deneyim kazanımı | Denendi (API olayıyla); gerçek eylemden kazanım ayrıca denenmedi |
| 3 | Uzmanlık ağacı | Sekme açılıyor; düğüm açma denenmedi |
| 4 | Yetenek açma koşulları | Test yok |
| 5 | Meslekler arası sinerjiler | Test yok |
| 6 | Lonca keşfi | Dolaylı (katılım için merkez bulundu) |
| 7 | Lonca üyeliği | Denendi (API) |
| 8 | Rütbe yükseltme | Test yok |
| 9 | Lonca görevleri | Öneri ve kabul denendi; teslim ve çok aşama denenmedi |
| 10 | Eğitim sistemi | Denendi (dokunuş) |
| 11 | NPC lonca üyeleri | Test yok |
| 12 | Özel (gizli) loncalar | Test yok |
| 13 | Ödül dağıtımı | Test yok |
| 14 | Mesleki avantajların gerçek etkileri | **Karşılanmıyor:** `spec_eff` hiç çağrılmıyor |
| 15 | Çok oyunculu ilerleme | Denenmedi; meslek verisi eşitlenmiyor (1.0.0.4.5) |
| 16 | Beş oyun moduyla uyumluluk | Test yok |
| 17 | Kayıt ve yükleme | Denendi (üyelik) |
| 18 | Android arayüz performansı | Denenmedi (cihaz yok) |
| 19 | Bellek ve işlemci | Ölçülmedi |

## Kodu okurken görülen konular (düzeltilmedi)
| Önem | Konu | Yer |
|---|---|---|
| Yüksek | Uzmanlık düğümleri ve sinerjiler oyunda etki vermiyor; `spec_eff` yalnız tanımlı. Arayüz notu "gerçek bir etki verir" diyor | `guilds.py`, `ui/v1037.py` `_t_tree` |
| Yüksek | 30 deneyim anahtarı hiçbir yerden gönderilmiyor; 53 meslekten 27'si oyunda (eğitim dışında) deneyim kazanamıyor | `XP_MAP`, `update_guilds` |
| Orta | `gathered` istatistiği `update_guilds` izleme listesinde yok | `update_guilds` |
| Orta | Demirciler, Simyacılar, Cadılar Meclisi, Doğa Araştırmacıları'nın ön görevi; 8 gizli topluluktan 7'sinin keşfi; Boss, Ritüel ve Yaratık araştırması görevleri normal oyunda tamamlanamaz | `guild_join_check`, `SECRET`, `QUEST_TYPES` |
| Düşük | Görev önerileri `hash()` ile tohumlanıyor; dize hash'i açılıştan açılışa değiştiği için aynı gün öneriler değişebilir | `guild_quest_offers` |
| Düşük | "Özel tarif" ve "lonca kıyafeti" ödülleri gerçek tarif/kozmetik açmıyor, lonca eşyası veriyor | `_guild_rank_check` |
| Düşük | İlişki değerleri (`rel`) başka hiçbir şeyi etkilemiyor | `RELATIONS` |

Çökme ya da kayıt bozulması görülmedi. Yukarıdaki iki "Yüksek" madde PDF v1.2.5'in tamamlanma ölçütlerini
("mesleki yetenekler oyun üzerinde gerçek etki oluşturuyor", "özel loncalar keşfedilebiliyor") karşılamadığı için
bu bölüm tamamlanmış sayılmaz. Bu işler 1.0.0.4.5'e planlı ("meslekler oyuna tam bağlı").
