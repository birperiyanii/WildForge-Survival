# Yerleşim Güvenliği, Tehditler ve Olaylar — 1.0.0.3.7 (PDF v1.2.3)

Kod: `game/v1037/settlement.py` (`settle_stats`, `_settle_threat_roll`, `_settle_threat_tick`,
`_settle_resolve_threat`, `_settle_event`, `settle_perm`). Arayüz: Yerleşim > Genel (uyarı satırı),
Olaylar, Yetkiler; Topluluk > Yerleşimler (uyarı rozeti), Ticaret Ağı haritası (kırmızı halka).

## Güvenlik puanı
`security = min(100, savunma × 1,6 + muhafız × 8)`.
- Savunma: her savunma yapısının `defense` değeri × seviye çarpanı × (1 − hasar/140).
- Köylerde ayrıca kulelerin her biri 6, çitlerin her biri 0,4 sayılır.
- Muhafız: `guard` meslekli yerleşikler (Savunma Kulesi ve Koruma Noktası muhafız çeker).
Güvenlik kademe koşuludur (15 / 35 / 55 / 75) ve 2. kademeden sonra güvenlik < 5 ise göç gelmez.

## Tehditler (`THREATS`)
| Tür | Ad | Çözüm |
|---|---|---|
| raid | Yaratık Saldırısı | güvenlik (+25 oyuncu oradaysa) tehdit gücüne karşı |
| fire | Yangın Tehlikesi | 30 + kuyu varsa 25 + sığınak varsa 15 |
| storm | Fırtına | yangınla aynı |
| scarcity | Kıtlık | yiyecek kaybı (zarar varsa %50, yoksa %20) |

**Zar** (`_settle_threat_roll`, günde bir): olasılık 0,04 + 0,03 × biyom tehlikesi; Kıyamet ×1,6; Barışçıl ×0,4 ve
saldırı listeden çıkar. Yerleşik yoksa, terk edilmişse ya da zaten bir tehdit varsa zar atılmaz.
Güç = (10 + kademe × 8 + tehlike × 6) × (Kıyamet 1,4) × `hazard_mult`.

**Uyarı:** tehdit hemen olmaz. Saldırı ertesi günün gecesine, Gözetleme Noktası varsa ya da tür saldırı değilse
bir gün daha sonrasına yazılır. Oyuncuya mesaj, yerleşim günlüğüne kayıt düşer. O gün akşam yerleşimin `alert`
değeri açılır ve NPC'ler (muhafızlar hariç) eve gider.

**Sonuç** (`_settle_resolve_threat`, tehdit gecesi):
- Saldırıda oyuncu yerleşimdeyse ve oyun Barışçıl değilse yerleşimin çevresinde 2 + kademe/2 kurt doğar.
- Zarar = güç − savunma. Zarar varsa rastgele yapılara hasar (15 + zarar) yazılır ve depodaki ilk 3 malın %20'si
  kaybolur, mutluluk −10, günlüğe "Onarım gerekiyor".
- Zarar yoksa "atlatıldı"; oyuncu oradaysa +12 Koruma itibarı.
- Açık "yerleşimi savun" talepleri, saldırı zararsız atlatılınca tamamlanabilir olur.

## Dinamik olaylar (`EVENTS`)
Günde bir, en az 2 yerleşik varsa %30 (Toplantı Alanı varsa %40) olasılıkla mevsime uyan bir olay seçilir:
Pazar Festivali (yaz), Hasat Kutlaması (sonbahar), Tüccar Ziyareti, Özel Kervan, Kaynak Sıkıntısı (kış),
Yeni Zanaatkâr, Ortak Çalışma (ilkbahar), Mevsim Şenliği, Biyom Şenliği. Etkileri SETTLEMENT_ECONOMY.md'de.
Oyuncu yakındaysa mesaj çıkar; Genel sekmesinde "Bugünün olayı" satırı görünür.

## Talepler
`_settle_new_requests` günde en çok 3 açık talep tutar. Adaylar yerleşimin durumuna göre: kuyu yap, yiyecek getir
(20 besin), demirci kur, savunmayı güçlendir (4 çit ya da taş duvar), konut yap, depo kur, rastgele 8–20 kaynak
getir, saldırıda savun, kayıp aile yadigârını bul (%25). Yadigâr talebinde `heirloom` eşyası 14–30 karo uzağa
düşürülür ve konumu talepte yazar. İnşa talepleri yapı kurulunca kendiliğinden tamamlanır. Ödül: Sikke + Görev
itibarı; ayrıca meslek deneyimi (`guild_xp_event("settlement")`).

## Çok oyunculu yetkiler
`rec["perm"]`: inşa, yıkım, depo, yönetim, NPC etkileşimi (varsayılan: inşa, depo, NPC açık; yıkım ve yönetim
kapalı). `settle_perm` yalnız misafir sırasında (`is_guest_turn`) bu bayraklara bakar; dünya sahibi her şeyi yapar.
Yetkiler sekmesindeki düğmeler misafir tarafında çalışmaz. Topluluk düğmesi misafirin duraklatma menüsünde
gösterilmez (`ui/pause.py`, `client`), yani yerleşim yönetimi şu an yalnız dünya sahibindedir.

## Henüz yok / sonraki sürümde
- Yerleşim kayıtlarının (depo, itibar, talepler, tehditler) misafire eşitlenmesi: 1.0.0.4.5'e planlı. Yapı
  nesneleri dünya nesnesi olarak chunk eşitlemesiyle misafire gidebilir; bu iki cihazla denenmedi.
- Saldırıda yalnız kurt doğar; biyoma göre farklı saldırganlar yok.
- Sığınak NPC'leri ayrıca sığınağa götürmez; NPC'ler eve gider, sığınak yalnız yangın/fırtına savunmasına sayılır.
