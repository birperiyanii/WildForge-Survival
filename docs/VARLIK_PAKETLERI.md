# v1.0.0.3.6 · Gönderilen varlık paketleri ve oyuna eklenenler

Paketler oyuna iki yoldan girdi:

1. **Görünüm:** Ayarlar > Görünüm'de seçilen *Fantezi* doku paketi ve *Fantezi* arayüz teması. Klasik, Doğal ve
   öteki paketler seçenek olarak duruyor; hiçbiri silinmedi.
2. **İçerik:** Paketlerde olup oyunda karşılığı olmayan nesneler, kaynakları ve işleriyle eklendi
   (`game/v1036_packs.py`). Aşağıdaki listede her birinin nereden çıktığı ve ne işe yaradığı var.

Paketlerin ham dosyaları depoda tutulmaz. Oyuna giren kareler `tools/make_v1036_fantasy.py` ile üretilir
(`WF_ASSETS=<paketlerin açıldığı klasör> python tools/make_v1036_fantasy.py`). Hangi ikonun hangi kareden
geldiği `tools/v1036_fantasy_map.json` dosyasında.

## Paket paket ne kullanıldı

| Paket | Nerede |
|---|---|
| Raven Fantasy Icons (16×16) | 219 kare: silahlar, zırhlar, iksirler, tohumlar, balıklar, rünler, parşömenler, deniz ürünleri, yiyecekler |
| 16x16 Icon Pack | 92 ikon: malzemeler, yiyecekler, araçlar, değerli eşyalar, yeni nesnelerin çoğu |
| Fruits & Vegetables | Limon ikonu |
| RPG UI pack Demo (Franuka) | Fantezi temasının panelleri, düğmeleri, sekmeleri, başlık şeridi, yuvaları |
| Pixel UI pack 3 | Fantezi temasının ilerleme çubukları ve küçük çerçeveleri |
| Snoblin Pixel-RPG Animated HUD | Can kalpleri, susuzluk damlaları, zırh kalkanları (zırh barı), zehirli kalp |
| Icons Essential | Fantezi temasının küçük arayüz simgeleri |
| Cozy UI Sounds | 15 arayüz sesi (tıklama, aç/kapat, sekme, onay, hata, ödül…); Ayarlar > Arayüz sesleri |
| Effect and FX Pixel | Büyü, patlama, su sıçraması, iyileşme, kılıç izi, toz, ateş efektleri (Fantezi pakette) |
| Spell effects of wings and skill | Seviye atlayınca oyuncunun arkasında açılan kanat efekti (her pakette) |
| 72 Character Free | 14 insan karakterin bekleme karesi: köylülerle konuşma penceresindeki portreler (Fantezi pakette) |
| Spells effect of separation and decoration 4 | Kullanılmadı: süs çizgileri; oyunda karşılığı olan bir an yok (aşağıda) |
| Cryos Mini Items, Cute Fantasy Icons | Kullanılmadı: içerikleri Raven ve 16x16 paketinde zaten var; Cute Fantasy yalnız ticari olmayan kullanım izni veriyor |
| RFHD_Free_Files.zip | Açılmadı (dosya bozuk geldi); yenisi gelince eklenecek |

## Oyunda olmayıp eklenenler (65)

**Hayvan parçaları ve malzemeler**
- Kemik: kurt, ayı, jaguar, tilki, geyik, domuz, dağ keçisi, timsah, magma tazısından. Kemik Unu ve kemik uçlu ok yapılır.
- Diş: kurt, ayı, jaguar, yılan, timsah, domuz, magma tazısından. Diş Kolye (hasar +%6).
- Pençe: ayı, jaguar, kartal, kurttan. Pençe Eldiveni (hasar +%5, +1 savunma).
- Canavar Pulu: timsah, yılan, kertenkele, kor kertenkelesinden. Pullu Kalkan.
- Balçık: kurbağa ve bataklık balığından. Merhem ve Büyük Sırt Çantası.
- Cam: fırında 2 kumdan. Dürbün ve El Aynası.
- Bambu: tropikal ormanda orman ağacı ve muz ağacı keserken.
- Demir Çivi, Zincir Halkası, Dikiş İğnesi: örste demirden.
- İplik: dokuma tezgâhında pamuktan.
- Tuğla: fırında kilden.
- Şifalı Ot Demeti: tezgâhta şifalı otlardan (+12 can).
- Kemik Unu: taş kesicide kemikten; tezgâhta kompost gübreye döner.

**Yiyecek ve içecekler**
- Elma (meşe ve kayın ağacından), Kiraz (meyve çalısı ve kayından), Limon (palmiyeden).
- Bal: terk edilmiş kamplarda ve tüccarlarda; enerjiyi doldurur.
- Peynir (basit ocak, süt), Kızarmış Ekmek (kamp ateşi), Kruvasan (fırın), Halka Tatlı (mutfak ocağı),
  Çilekli Pasta (fırın), Suşi (basit ocak, pirinç + balık), Ot Çayı (kamp ateşi), Kumanya (tezgâh, büyük öğün).
- Matara: deri tezgâhında yapılır, kamp ateşinde kaynatılmış suyla dolar; kaseden iki kat su taşır.

**Deniz ürünleri (olta ile, başarılı avdan sonra %16 olasılıkla ek ganimet)**
- Yengeç, Karides, Ahtapot: çiğ yenmez, kamp ateşinde Haşlanmış Yengeç, Izgara Karides, Izgara Ahtapot olur.
- Deniz Yıldızı, Deniz Kabuğu, Mercan, İnci: vitrinde sergilenir, tüccara satılır; İnci Kolye yapılır
  (mana %25 hızlı dolar, soğuğa %10 direnç).

**Araçlar**
- Dürbün: Kullan ile çevrende yaklaşık 50 karoluk alanı haritada açar.
- Kancalı Halat: Kullan ile baktığın yöne 7 karoya kadar çekilirsin; dere, lav, çukur üstünden geçer.
- Asma Kilit ve Sandık Anahtarı: sandığı ya da rafı kilitler; anahtarı olmayan açamaz. Anahtarla kilit sökülür.
- Altın Cep Saati: saati ve günü gösterir (antik mezarlarda).
- Altın Kesesi: içinden 15-40 sikke çıkar (yerleşim, maden kazıları, kamplar, antik yığınlar).
- Büyük Sırt Çantası: 6×6 özel bölme (Deri Kese 4×6).

**Silahlar ve kalkan** (mevcut savaş kurallarıyla)
- Sapan (taş atar), Katana (hızlı, yüksek kritik), Tırpan (uzun, iki hedefe birden), Gürz (zırh kırar),
  Av Bıçağı (avda kemik, diş, pençe olasılığı +%25), Kemik Uçlu Ok, Pullu Kalkan (%65 engelleme, zehre %15 direnç).

**Tıbbi**
- İlk Yardım Çantası (+40 can, yara tedavisi), Merhem (+20 can).

**Değerli eserler** (kazı alanlarında; müzede sergilenir, tüccara satılır)
- Eski Taç, Altın Kadeh (mezar), Kraliyet Asası, Küçük Heykel, Aranıyor İlanı (harabe), El Aynası, Eski Mektup
  (eski yerleşim), Eski Kum Saati (maden, buzul kalıntısı).

**Efektler ve görünüm**
- Büyü, patlama, sıçrama, iyileşme, kılıç izi, toz, ateş: Fantezi pakette yeni kareler.
- Seviye atlayınca kanat efekti.
- Köylülerle konuşurken her köylüye bir portre.
- Zırh barı, nefes baloncukları, zehirli kalp.

## Paketlerde olup bilerek eklenmeyenler

Bunlar oyunun dünyasına uymadığı ya da oyunda zaten aynısı olduğu için yalnızca listede:

- **Çağdaş eşyalar:** gazoz kutusu, şırınga, serum torbası, hap, kâğıt para, disket, oyun kolu, kamera, mikrofon.
  Orta çağ fantezi dünyasında karşılıkları yok; bunların yerine Merhem, İlk Yardım Çantası ve sikke var.
- **Oyunda zaten olanların renk/biçim çeşitleri:** 16x16 paketindeki ek iksir renkleri, ek kılıç/balta/yay/asa
  biçimleri, 4 renkte pelerinler, kask/göğüslük/çizme çeşitleri, kitaplar, fener, meşale, örs, kazma, kürek, olta,
  tatar yayı. Oyundaki her eşyanın tek bir ikonu var; bunlar için Raven paketindeki kareler seçildi.
- **Arayüz rozetleri** (yukarı/aşağı ok, artı/eksi, yıldız, ses, müzik, paylaş…): tema simgeleri Icons Essential
  paketinden alındı; aynı işi gören ikinci bir set gerekmedi.
- **Spells effect of separation and decoration 4:** ekran ayırıcı süsler. Oyunda bölüm ayırıcı kullanan bir
  ekran yok.
- **72 Character Free'nin yürüme/koşma kareleri:** karakterler yalnız yandan çizilmiş; oyunun karakterleri dört
  yönden görünüyor. Bu yüzden yalnız portre olarak kullanıldı. Canavar yüzlü 4 karakter köylü portresi olmadı.
