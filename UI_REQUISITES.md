# Arayüz Düzenleme İstekleri (13 referans görsel + metin)

> **Sürüm notu:** Bu düzenlemeler **v0.5.0 Beta** kapsamında yapılacak. Bitince APK derlenip GitHub'a (Releases) yüklenecek.

Kaynak: `wildforge_13_gorsel_ve_duzenleme_notlari-v3.pdf`
Referans görseller: `docs/ui_references/` (01–13) — tüm düzenlemeler bu görseller referans alınarak yapılacak.

## A. Ayarlar ve ölçekleme

| # | İstek | Durum |
|---|---|---|
| A1 | Arayüz boyutlandırma seçeneği eklenmeli | ✅ (vardı; artık her ekranlarda geçerli) |
| A2 | Metin (yazı) boyutlandırma seçeneği eklenmeli | ✅ (vardı; artık her ekranlarda geçerli) |
| A3 | Arayüz boyutu + yazı boyutu ayarı tüm uygulamada **stabil ve eşzamanlı** çalışmalı (tüm ekranlarda aynı etki) | ✅ `refresh_scale()` + rebuild deseni; `tools/scale_test.py` 14/14 |
| A4 | Arayüz ayarları tüm oyun sisteminde geçerli olmalı: dünya oluşturma ekranı, oyun içi, menüler; **yazı tipi ayarı da bu ayarlara bağlı olmalı** | ⚠️ kısmen — dünya ekranına Ayarlar düğmesi eklendi; **yazı tipi seçeneği yapılmadı** |
| A5 | FPS ve chunk ayarı (sınırlandırılıp yükseltilebilir) | ⬜ (Faze 3) |
| A6 | Ekran güvenliği ayarı — butonlar ekran dışına taşınmamalı | ⬜ (Faze 3) |
| A7 | Tuş ayarlarından **gizle/göster** seçeneği çalışmıyor → düzelt | ⬜ (Faze 3) |

## B. Kontrol modu

| # | İstek | Durum |
|---|---|---|
| B1 | Ayarlarda **klavye-mouse modu**: açılınca tüm dokunmatik yüzeyler gizlenir | ⬜ |
| B2 | Klavye-mouse için "kontroller" seçeneği; tuşlar oyuncu isteğine göre değişebilsin (yeniden bağlama) | ⬜ |

## C. Envanter, hotbar ve üretim

| # | İstek | Durum |
|---|---|---|
| C1 | Envanter **9×4** slot olacak | ⬜ |
| C2 | Ekipman kısmı envanterin **tam üstünde** olacak | ⬜ |
| C3 | Sağ tarafta **üretim (craft) bölümü** — craftlara buradan ulaşılacak (ref. görsel 01) | ⬜ |
| C4 | **İnşa Et** butonu artık sadece envanterden erişilebilecek | ⬜ |
| C5 | Alt hotbar **9 slot + 10. slot = çanta butonu** | ⬜ |
| C6 | Envanterde **Üret butonu** olmalı; basınca **daha detaylı arayüz**: arama kutusu, üretim kategorileri, tüm tariflerin bir arada olduğu bölüm | ⬜ |
| C7 | Çantada üret tuşu yok → ekle | ⬜ |
| C8 | Sol üst HUD bilgileri yeniden boyutlandırılabilir + görünüş seçenekleri (düz bar **veya** rakamlı gösterim) | ⬜ |

## D. Dünya ve menü

| # | İstek | Durum |
|---|---|---|
| D1 | Oyun başlangıcında (ana menü) **market** seçeneği | ⬜ |
| D2 | Oluşturulan dünyada **isim değişikliği** + **küçük kapak fotoğrafı (thumbnail)** | ⬜ |
| D3 | Yeni dünya oluştururken **hiç özelleştirme yapılmıyor** → düzelt (mod, ayarlar vb.) | ⬜ |
| D4 | Kayıtlı dünyalarda **isim değiştirme + birkaç ayar** eklenmeli | ⬜ |
| D5 | Açıklama metinleri hiç okunaklı değil → okunaklı yap (dünya oluşturma vb.) | ⬜ |

## E. Çok oyunculu

| # | İstek | Durum |
|---|---|---|
| E1 | **Bluetooth** özelliğini aktifleştir — kullanıcı test edecek | ⬜ |

## F. Görsel referanslar

Tüm oyun içi düzenlemelerde şu görseller referans alınacak:
`docs/ui_references/01_envanter_uretim_birlesik.jpg` … `13_basarimlar_genis.png`
(Envanter+üretim birleşik pencere, yeni dünya, duraklatma, sağlık, keşif günlüğü 5 sekme, başarımlar, istatistikler, harita.)
