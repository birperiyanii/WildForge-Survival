# Meslek ve Lonca Arayüzü — 1.0.0.3.7 (PDF v1.2.5)

Kod: `ui/v1037.py`, `CommunityPanel` (Duraklat > **Topluluk**; misafirde düğme gizli). Ortak düzen
`ui/sidepanel.py`: solda simgeli sekmeler, sağda kayan içerik, sağ üstte arama (satırların `search_text`'i) ve
kırmızı Kapat. Renkler seçili arayüz temasına uyar (`CREAM`, `MUTED`, `GOLD`).

## Meslekler (`_t_profs`, simge `medal`)
- Bilgi notu: deneyim yapılan işlerle gelir, tekrar azalır, en çok 3 odak meslek (+%25), kilit yok.
- 6 grup başlığı ve grubun en yüksek rütbesi. Her meslek satırı: ad, rütbe (altın), `deneyim/eşik`,
  **Odakla** (odaktaysa yeşil **Odakta**, tekrar dokununca çıkar; 3 doluysa eklenmez).
- Sinerji listesi (yeşil/gri nokta, iki meslek, ad, açıklama).
- Unvanlar (varsa).

## Uzmanlık Ağacı (`_t_tree`, simge `sparkle`)
- Üstte 6 grup düğmesi (Savaş, Zanaatkârlık, Doğa, Keşif, Ticaret, Büyü; seçili yeşil, ikonsuz).
- Not: grubun rütbesi; Yaratıcı modda açma/kapama bilgisi.
- 6 düğüm satırı: renkli nokta (açık yeşil / açılabilir altın / kilitli gri), ad, gereken rütbe, açıklama;
  **Aç** (Yaratıcı'da **Aç / Kapat**). Ayrıntı ve etkilerin gerçek durumu: SPECIALIZATION_TREES.md.

## Loncalar (`_t_guilds`, simge `flag`)
1. **Üye olduğun loncalar:** ad, lonca rütbesi, puan / sonraki eşik, alınan ödüller, ilişkiler. Altında günün
   görev önerileri (tür, hedef × adet, ödül puanı ve Sikke, aşama sayısı) ve **Al**; ardından "Üye NPC'ler".
2. **Lonca görevlerin:** açık görevler, ilerleme (`guild_quest_state`), aşama; **Teslim** (tamamlanabilirse yeşil).
3. **Dünyadaki loncalar:** üye olmadığın loncalar ve bulduğun gizli topluluklar ("(gizli)" mor etiket), merkez
   yerleşimi ya da "gizli yer", açıklama, katılım koşulları (yeşil/kırmızı nokta); **Katıl** (koşullar tamamsa yeşil).
Loncadan ayrılma düğmesi yok.

## Eğitim (`_t_train`, simge `book`)
Not: eğitim deneyim verir, tekrar azalır, kütüphane %20 ucuzlatır. 8 eğitim satırı: ad → meslek, bedel, verilecek
deneyim, kaç kez alındığı; **Eğitim Al**.

## Bildirimler
Yeni meslek rütbesi, uzmanlık açılması, loncaya katılma, lonca rütbesi, gizli topluluk keşfi ve görev aşaması
oyun mesajı (`game.msg`) olarak görünür; rütbe, katılım ve gizli lonca ayrıca Günlük'e yazılır.

## Kullanılan görseller
Sekme ve düğme ikonları (`ui_ic_*`): medal, sparkle, flag, book, target, check, quest, sync. Hepsi
`assets/sprites` ve `assets/themes/_icons37` içinde var (UI_ASSET_AUDIT.md). Bu sekmelerde eşya ya da NPC
görseli yok; satırlar yazı ve renkli noktadan oluşur.

## Doğrulama (dokunuş testi, WF_ONLY=v1037)
Geçen adımlar: Meslekler, Uzmanlık Ağacı, Loncalar, Eğitim sekmeleri açılır · **Meslekler > Odakla** odak sayısını
1 artırır · **Eğitim > Eğitim Al** (Demircilik Kitabı) deneyimi artırır · **Loncalar > görev Al** görev ekler
(üyelik testte API ile verildi). **Katıl**, **Teslim**, **Aç** (uzmanlık) dokunuşla denenmiyor.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Lonca merkezi penceresi, amblem, lider bilgisi; gizli lonca hikâye ekranı.
- Uzmanlık ağacının görsel ağaç (dallar, bağlantı çizgileri) olarak çizilmesi; şu an liste.
- Misafir için meslek/lonca arayüzü (çok oyunculu eşitlemeyle).
