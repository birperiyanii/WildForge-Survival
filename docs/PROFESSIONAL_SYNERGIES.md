# Meslekler Arası Sinerjiler — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`SYNERGIES`, `active_synergies`, `spec_eff`). Arayüz: Topluluk > **Meslekler**,
sayfanın altındaki "Meslekler arası sinerjiler" bölümü.

## Tanım
Bir sinerji iki meslek, bir ad, bir açıklama ve bir etkiden oluşur. İki meslek de en az **Kalfa** (rütbe 2)
olunca sinerji etkin sayılır (`active_synergies`). Ayrıca açılması ya da para ödenmesi gerekmez.

| Meslekler | Sinerji | Açıklama (etki adı) |
|---|---|---|
| Madenci + Demirci | Özel Alaşımlar | Eritmede %20 fazladan külçe şansı (`alloy_bonus`) |
| Çiftçi + Simyacı | Nadir Bitkisel İksirler | Bitkisel iksir tarifleri ucuzlar (`herbal_potions`) |
| Arkeolog + Büyücü | Kadim Büyü Araştırmaları | Kazılarda büyü parşömeni çıkabilir (`ancient_scrolls`) |
| Tüccar + Kaşif | Yeni Pazar Keşifleri | Yeni keşfedilen köylerde %10 indirim (`new_market`) |
| Avcı + Derici | Gelişmiş Deri Ekipman | Deri işlemede %25 fazladan deri (`leather`) |
| Balıkçı + Aşçı | Özel Balık Tarifleri | Balık yemekleri %25 daha doyurucu (`fish_food`) |
| Cadı + Bitki Uzmanı | Gelişmiş Ritüel Malzemeleri | Toplamada ritüel otu bulunabilir (`ritual_herb`) |
| Kristal İşleyicisi + Büyücü | Kristal Odaklı Büyülü Eşyalar | Kristal eşyalar %15 güçlü (`crystal_power`) |

Arayüzde her satırın başındaki nokta etkin sinerjide yeşil, değilse gri.

## Hesaplama
`spec_eff(name)` etkin sinerjilerin etkisini açık uzmanlık düğümleriyle aynı yolla birleştirir (1'den büyük
değerler çarpılır, diğerleri toplanır). Örneğin `alloy_bonus` hem Zanaat ağacındaki Alaşım Üretimi düğümünden
hem Özel Alaşımlar sinerjisinden gelebilir.

## Gerçek durum
- `spec_eff` oyunun hiçbir yerinden çağrılmıyor; bu yüzden **etkin bir sinerjinin oyunda şu an etkisi yok**.
  Eritme, iksir maliyeti, kazı ganimeti, köy fiyatı, deri işleme, yemek doyuruculuğu, toplama ve kristal eşya
  gücü hesapları sinerjilere bakmaz.
- Sinerjilerin çoğu ulaşılamaz, çünkü bir ya da iki mesleği oyunda deneyim kazanamıyor (PROFESSION_SYSTEM.md):
  Madenci, Derici, Cadı, Bitki Uzmanı, Kristal İşleyicisi. Bugün oyun içi yollarla Kalfa'ya ulaşabilecek çiftler:
  Tüccar + Kaşif, Balıkçı + Aşçı, Arkeolog + Büyücü (Büyücü büyüyle ve Akademi Dersi'yle ilerler) ve
  Çiftçi + Simyacı (Simyacı yalnız eğitimle: Usta Simyacı Dersi 3 kez alınınca 100 + 60 + 36 = 196 deneyim, Kalfa).

## Test
Otomatik testi yok. Dokunuş testi yalnız Meslekler sekmesinin açıldığını ve **Odakla** düğmesini denetliyor.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Sinerji etkilerinin ilgili sistemlere bağlanması ve eksik meslek deneyim kancaları ("meslekler oyuna tam
  bağlı" hedefi).
- Sinerji açıldığında bildirim (şu an yalnız listedeki nokta renk değiştirir).
- Çok oyunculuda ortak/ayrı sinerjiler.
