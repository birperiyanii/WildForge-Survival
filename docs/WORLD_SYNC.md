# Dünya Senkronizasyonu

- **Katılma:** Host misafire dünyanın kaydını gönderiyor. İçinde seed, keşfedilen alan, karo değişiklikleri, değişmiş/kaldırılmış doğal nesneler, yapılar, katmanlar ve misafirin kendi durumu var. Sıkıştırılıyor (yeni bir dünya ~5 KB).
- **Dünya üretimi:** aynı seed ve aynı üretim sürümü ile iki cihazda deterministik. Bağlanırken sürümler eşleşmiyorsa bağlantı reddediliyor. Kalan farklar Host'un chunk listeleriyle düzeltiliyor.
- **Chunk farkı (2.5 Hz):**
  - Host, misafirin görüş alanındaki (±30×±20 karo) her chunk'ın nesne listesinin özetini tutuyor. Özet değişen chunk'ın tam listesi gönderiliyor; misafir o chunk'ı Host'un listesiyle **birebir** değiştiriyor.
  - Bu yaklaşım şunları kapsıyor: kesilen ağaçlar, toplanan kaynaklar, inşa ve yıkım, sandık içeriği, kamp ateşi, kapılar, tuzaklar.
  - Karo değişiklikleri (kazı, çökme) ayrı bir değişiklik günlüğüyle gidiyor.
  - Hiç değişiklik yoksa veri gönderilmiyor.
- **Durum (15 Hz):**
  - Misafirin kendi değerleri: can, açlık, susuzluk, sağlık durumu (0.4 sn'de bir), iksirler.
  - Envanter ve ekipman yalnızca değişince gönderiliyor.
  - Ayrıca: mesajlar, sesler, açılacak pencere (sandık / kamp ateşi / üretim), Host'un görünümü, görüş alanındaki canlılar, yerdeki eşyalar, boss (faz ve uyarı alanları dahil), mermiler, uçan yazılar, gün ve saat.
- **Hareket:** misafir hareketi yerelde tahmin ediyor (çarpışma dahil) ve konumunu Host'a gönderiyor. Host konumu hız ve duvar denetiminden geçiriyor; geçmezse `fix` ile düzeltiyor.
- **Katman:** misafir katmanı tek başına değiştiremiyor (Beta). Host bir geçitten geçince misafir de onunla aynı katmana, Host'un yanına taşınıyor; yeni katmanın karo değişiklikleri de gönderiliyor.
- **Ortak dünya kuralları:**
  - Toplanan kaynak iki tarafta da yok oluyor.
  - Sandıktan alınan eşya ikinci kez alınamıyor; sandığı aynı anda yalnızca bir oyuncu kullanabiliyor.
  - Boss iki oyuncuya göre ölçekleniyor, en yakın oyuncuyu hedefliyor; ölümü ve ödülü dünya kaydına bir kez işleniyor.
