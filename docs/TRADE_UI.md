# Ticaret Arayüzü — 1.0.0.3.7 (PDF v1.2.4)

Kod: `ui/v1037.py`, `CommunityPanel` (başlık "Topluluk", arama açık). Açılış: Duraklat > **Topluluk**
(`ui/pause.py`, misafirde gizli). Ticaretle ilgili dört sekme var; diğer beş sekme yerleşim ve lonca içindir.
Ortak pencere düzeni `ui/sidepanel.py`: solda simgeli sekmeler, sağda kayan içerik, sağ üstte arama ve Kapat.

## Ticaret Ağı (`_t_net`, simge `map`)
- Üstte ticari itibar seviyesi, puanı ve alıştaki ek indirim.
- **Dünya haritası** (`MapView` + `_draw_world`): yerleşimler kare (oyuncununki yeşil, köyler krem; boyut kademeyle
  büyür), tehdit altındaki yerleşimde kırmızı halka, açık rotalar altın, durdurulmuşlar gri çizgi, yoldaki kervan
  turuncu nokta, oyuncu mavi nokta, yerleşim adları.
- **Yeni rota kur** (en az iki yerleşim varsa): **Başlangıç: …** ve **Hedef: …** (dokundukça sıradaki yerleşim),
  yöntem düğmesi (Yük Hayvanı → Sırtta → El Arabası → Yük Arabası → At Arabası → Kervan Arabası → Sal → Tekne),
  **Rotayı Kur**. Altında güzergâh önizlemesi: uzunluk, su geçişi %, yol %, tehlike, uygun yol yoksa uyarı.
- **Aktif rotalar:** her satırda rota adı, durum, kervan durumu, mallar, yöntem, süre, güvenlik, sefer sayısı,
  yavaşlatma nedenleri; **Durdur/Aç**, **Mallar** (kaynağın deposundaki ilk 6 malı sırayla ekler; miktar
  0 → 10 → 20 → 40 → 0 döner), **Geliştir** (sıradaki güzergâh geliştirmesi), **Sil**.
- **Son olaylar:** ticaret günlüğünün son 6 kaydı.

## Pazar (`_t_market`, simge `store`)
- **Pazar: <yerleşim>** düğmesi sıradaki yerleşime geçer; yanında oyuncunun Sikkesi, yerleşim kasası ve toplam
  indirim.
- Yerleşimde değilsen turuncu uyarı: "Alışveriş için bu yerleşimde olmalısın. Fiyatlar uzaktan görüntülenir."
- **Satılanlar:** ilk 40 mal (depo + tüccar stoğu). Satır: eşya ikonu, ad × adet, kategori, nadirlik, ağırlık,
  birim fiyat, **Al** (1 adet).
- **Senin envanterin (sat):** envanterdeki ticarete uygun her eşya, oyuncuya ödenecek birim fiyat, **Sat** (1 adet).
- 1.0.0.3.7'de ayrıca köy tüccarının eski Ticaret penceresi (`ui/panels4.py`, `TradePanel`) iki eşit sütuna
  düzenlendi; o pencere köylüyle konuşma penceresinden açılır ve bu sekmeden ayrıdır.

## Anlaşmalar (`_t_contracts`, simge `scroll`)
- **Yürüyen anlaşmalar (N):** tür, yerleşim, mal × adet (koruma/ortaklıkta "Kervan teslimatları"), son gün,
  ödeme, iptal koşulu; **Teslim Et**, **İptal**.
- Her yerleşimin **önerileri:** tür, mal (takasta karşılığı), son gün, ödeme, ticari itibar ödülü; **Kabul Et**.
  Kabul edilen öneri listeden düşer.

## Tüccarlar (`_t_merchants`, simge `handshake`)
Bilgi listesi: ad, uzmanlık, gezgin etiketi, bulunduğu yerleşim, ilk 4 mal, koşullar. Düğme yok.

## Dünyada
- Kervanlar oyuncunun yakınında yürüyerek çizilir (`WorldView._draw_caravans`).
- Yollar inşa çubuğunda zemin parçası olarak seçilir; her yolun kendi dokusu ve ikonu var (`road_*`).
- Mesajlar (`game.msg`): kervan saldırısı, eşlik ödülü, alım/satım sonucu, hata nedenleri.

## Kullanılan görseller
Sekme ve düğme ikonları (`ui_ic_*`): map, store, scroll, handshake, flag, pin, ride, check, pause, play, edit,
build, trash, coin, close. Eşya ikonları `Sprites.icon(item)`; kervan görselleri `camel_*`, `horse_*`,
`horse@bay_*`, `minecart`, `npc_merchant_right_*`, `npc_guard_right_*`. Bütün dosyalar mevcut
(UI_ASSET_AUDIT.md). Harita zemini kodla çizilen sabit koyu yeşildir, temaya göre değişmez.

## Doğrulama
Dokunuş testinde (WF_ONLY=v1037) geçen ticaret adımları: Ticaret Ağı, Pazar, Anlaşmalar, Tüccarlar sekmeleri
açılır; **Pazar > Al** Sikkeyi azaltır; **Anlaşmalar > Kabul Et** yeni anlaşma ekler. Rota kurma, Mallar,
Geliştir, Sil, Durdur, Sat, Teslim Et, İptal düğmeleri dokunuş testinde **denenmiyor** (TRADE_TEST_REPORT.md).

## Henüz yok / sonraki sürümde
- Rota kurarken kervan türünü (Nadir Eşya, Özel Görev) ve mal miktarını doğrudan seçme yok.
- Pazar'da tek dokunuşta 1 adetten fazla alma/satma yok.
- Misafir için ticaret arayüzü: çok oyunculu eşitlemeyle 1.0.0.4.5'e planlı.
