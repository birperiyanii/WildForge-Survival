# Sürüm Notları — WildForge Survival (1.0.0.3.8'e kadar)

Kaynaklar: `CHANGELOG.md`, `docs/*.md` ve git geçmişi (`git log --oneline`, 318 işleme). Ayrıntılı madde listesi
CHANGELOG.md'dedir; bu belge her sürümün özünü verir. Uygulama sürümleri ile tasarım PDF'lerinin sürümleri ayrıdır;
PDF adları "PDF v…" diye yazıldı. Durum: 1.0.0.3.8 geliştiriliyor; `game/config.py` ve `buildozer.spec` hâlâ
`1.0.0.3.7` (sayısal 10000307) gösteriyor.

## 1.0.0.4.3 — Dişli ve Yol (dal `v1.0.0.4.3`)
- Ayrıntı: `CHANGELOG.md`. Kolay Yolculuk, Tarım ve Doğa, 44 odun, 31 taş, mekanizmalar, büyü basma, cam temalar, mod yükleme.

## 1.0.0.4.2.0 — Kayıp Tapınaklar (dal `v1.0.0.4.2.0`)
- Ayrıntı: `CHANGELOG.md`. Tapınaklar, tuzaklar, devasa yapılar, su altı, 416 biyom yapısı, Sefer Modu, Karakter ekranı,
  20 oynanış ayarı.

## 1.0.0.4.1 — Karanlık Derinlikler (dal `v1.0.0.4.1`)
- Ayrıntı: `CHANGELOG.md`. Canlı ve zehirli madenler, sıcak bölgeler, Yük Platformu, Yük Vagonu, misafirde köy ve
  ticaret pencereleri.

## 1.0.0.4.0 — Yirmi Dört Diyar (dal `v1.0.0.4.0`)
- Ayrıntı: `CHANGELOG.md`. Ekipman, 6 kişilik çok oyunculu, sunucu seçenekleri, ışınlanma, göktaşı, eski madenler,
  tipi ve kum fırtınası, sıvı hareketleri.

## 1.0.0.3.8 — geliştiriliyor (dal `v1.0.0.3.8`, 12 işleme)
- **Renkler** renk seçici: Izgara, Spektrum, Kaydırıcı (K/Y/M, HEX) sekmeleri, opaklık, 12 kayıtlı renk, damlalık;
  işaret penceresinde de kullanılır (`ui/colorpicker.py`).
- **Yeni Karakter ekranı:** dikey Kafa / Kıyafet / Aksesuar sekmeleri, gömülü Renkler, özel renkler
  (`ui/panels5.py`). Karakter ve Renkler çerçeveleri arayüz görsellerinden, temaya uyar.
- Koddan çizilen pencere renkleri seçili temaya uyar (Günlük, İnşa, Sağlık, Harita; `ui/uicolors.py`).
- **Harita:** bütün keşfedilen bölgeler görünür; otomatik, boss ve kamp işaretleri simgeli (eksik simgede iğne);
  lejant ve başlık bandı düzeldi; harita renkleri doku paketine uyar.
- **Yaratıcı Mod** penceresi diğer pencerelerle aynı düzende (başlık solda, arama ve Kapat sağ üstte, sekmeler
  solda); bloklar doku paketine uyar; yinelenen tanımlar temizlendi.
- **Mağara girişi:** ahşap maden kapısı ve fener; harita işareti kapının üstünde.
- **Hedef yazısı** (ortadaki) Tuş Yerleşimi'nde taşınır, büyütülür/küçültülür, gizlenir.
- **Olay yazıları** Ayarlar > Arayüz'den açılıp kapatılır; ayarlar doğru bölümlere taşındı (FPS ve chunk yalnız
  Performans'ta, efekt ve hava Görüntü'de, Koordinatlar Arayüz'de).
- **Can yenilenmesi** yalnız açlık, susuzluk ve enerji 95'in üstündeyken; "−0" hasar yazısı birikimli; kanamada
  kızarma ve renk daha hafif.
- **Hayvanlarda** Cesaret ve Sakinlik davranış genleri.
- **Zor görevler** büyü parşömeni ödülü verir.
- Tek eylem düğmesi: tokken eldeki yemek, susuz değilken içecek, gereksiz bandaj ve suya yakın olmayan kase düğmeyi
  kilitlemez; düğme önündeki işe (topla, vur, su iç) geçer.
- Aile Yadigârı eşyası baştan kayıtlı (Diğer), onaylı 16×16 ikon; sıraya bağlı test kırılması giderildi.
- Testler: `tests/test_v1038.py` (10 test: özel renkler, seçici yardımcıları, tema renk dönüşümü); sürükle-bırak
  dokunuş testi; ekran görüntüleri `shots_v1038/`.
- Bu sürümün APK'sı henüz üretilmedi.

## 1.0.0.3.7 — Yerleşimler, ticaret yolları, loncalar, gerçek dünya ekosistemi
PDF v1.2.3, v1.2.4, v1.2.5 içerikleri: Yerleşim Sancağı, 6 kademe, 45 yapı, ortak depo, göç, itibar, talepler,
tehditler; ticaret rotaları, 10 yol, kervanlar, 10 tüccar türü, pazar ve anlaşmalar; 53 meslek, uzmanlık ağaçları,
13 lonca ve 8 gizli topluluk (ayrıntı ve eksikler: VILLAGE_DEVELOPMENT.md, TRADE_ROUTES.md, PROFESSION_SYSTEM.md ve
test raporları). Gerçek dünya ekosistemi (biyom rev. 13–14), 7 tema × 3 mod arayüz ve Peritick, 6 bar stili,
Icons Essential arayüz ikonları ve 16×16 eşya ikonları, 48 asa ve 8 Usta Asa, renkli sıvılar ve kovayla taşıma,
iksirler, boya, gaz maskesi/bombası, 5 binilebilir araç, ekran uyumu (telefon 410 dp, tablet 760 dp), 1.0.0.3.4 cihaz
testi düzeltmeleri.

## 1.0.0.3.6 — Sıvılar, biyom ayrıntıları, istasyon üretimi, PDF eksikleri
Sıvılar ve renkli gazlar, nefes ve boğulma, takılar, zırh barı, 15 paketten 65 nesne, Fantezi paketi ve teması,
kalıcı harita, tek eylem düğmesi ve kalkanla kendiliğinden savunma, Günlük duraklatma menüsünde.

## 1.0.0.3.5 — Mağaralar, vinç, kirlilik, yeni arayüz parçaları
PDF v1.0.0 Final ve PDF v1.0.1: özel mağaralar ve tehlikeleri, ışığa tepki veren 14 canlı, vinç, kirlilik,
boss alanları, yeni görev türleri, biyom müziği; ana menüde Devam Et/Başarımlar/İstatistikler/Çıkış, dünya
yedekleri, HUD durum ikonları, Performans ayarları, düğme durumları. PDF v1.1.0 savaş ve büyü sistemi (silahlar,
savunma, büyü kitabı, uzmanlık, ekipman tezgâhı) birleştirildi. Windows, macOS, iOS derleme iş akışları.

## 1.0.0.3.4 — Arayüz düzeni, kontroller, inşa, hayatta kalma
Ekipman ve Üretim penceresi referans görsele göre, tek eylem düğmesi, üretim kuyruğu, inşa iyileştirmeleri,
oyun kuralları ve hileler, 24 dakikalık gün, derin uyku, mana, yetenek ağacı; PDF v0.4.0, v0.5.0, v0.6.0 içerikleri.

## 1.0.0.3.3 · 1.0.0.3.2 · 1.0.0.3.1 · 1.0.0.3
- **1.0.0.3.3:** kese ve özel depolama, üretim miktarı, renkli harita işaretleri, örnek modlar, CI'da emülatör.
- **1.0.0.3.2:** katman yükleme çökmesi düzeltmesi, JSON mod yöneticisi (kod çalıştırmayan manifestler).
- **1.0.0.3.1:** yayın sürüm numarası (git: "Set release version to 1.0.0.3.1"); CHANGELOG'da ayrı bölümü yok.
- **1.0.0.3:** görünüm sistemi — 12 tarz × 5 çözünürlük doku paketi, 11 arayüz teması, birleşik mod (Beta).

## 1.0.0.2 · 1.0.0.1 · 1.0.0
- **1.0.0.2:** Karakter ekranı baştan, yeni görünüm seçenekleri ve kişilik özellikleri (Beta).
- **1.0.0.1:** Gerçekçi/Retro/Çizgi Film paketleri, dalgalı biyom geçişleri, L duvarlar, Özelleştir ve
  Özelleştirilmiş Dünya ayrımı (Beta).
- **1.0.0:** son entegrasyon — genetik, evcil hayvan aksesuarları, orman yangını, odun türleri, iki oyuncu
  özellikleri, Yaratıcı menü yenilemesi (Beta).

## 0.x sürümleri
| Sürüm | Öz |
|---|---|
| 0.6.0 | Oyun modları, dünya oluşturma, Yaratıcı Mod |
| 0.5.1 | Referans görsellere birebir arayüz, Sikke marketi, Bluetooth |
| 0.5.0 | Tarım, balıkçılık, mevsimler, keşif ve arkeoloji, başarımlar |
| 0.4.1 | Arayüz ve envanter düzeltmeleri |
| 0.4.0 | Canlı ekosistemi, evcilleştirme, NPC'ler ve köyler |
| 0.3.2 | Telefon geri bildirimi düzeltmeleri |
| 0.3.1 | Arayüz yenilemesi, açılmama hatası, Çok Oyunculu (Beta, 2 oyuncu) |
| 0.3.0 | Gelişmiş üretim, ekipman, simya, savaş, bosslar |
| 0.2.0 | Yeraltı, mağaralar, madencilik |
| 0.1.1–0.1.4 | Biyom veri sistemi; çöl, karlı orman/dağ, bataklık, kayalık dağ, tropik orman, volkanik bölge, mantar ormanı |
| 0.1.0 | Sonsuz chunk dünyası, dünya üretimi v2, 24 biyom altyapısı |
| 0.0.6 | Pixel art görsel kimlik, 5 oyun modu, dünya yuvaları, harita, günlük |
| 0.0.4–0.0.5 | İlk hayatta kalma temelleri: enerji, beslenme, sıcaklık, hastalık ve yaralanmalar |

## Sıradaki (plan)
1.0.0.3.9, ardından 1.0.0.4.0 – 1.0.0.4.9 sırayla. 1.0.0.4.5'e planlananlar: itibar etkileri, gezgin tüccar
anlaşmaları, oyuncunun kendi ticaret işletmesi, kadim ticaret içeriği, lonca merkezi/amblemi/lideri, gizli lonca
hikâyesi, mesleklerin oyuna tam bağlanması, yerleşim/ticaret/meslek verilerinin çok oyunculu eşitlenmesi.
