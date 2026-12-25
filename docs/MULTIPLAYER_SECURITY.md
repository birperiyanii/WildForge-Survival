# Güvenlik ve Hile Önleme

- **Bağlantı isteği:** protokol, oyun, kayıt ve üretim sürümleri eşleşmeli; mod çok oyunculuya uygun olmalı; dünya dolu olmamalı. Bunlar sağlansa bile varsayılan olarak **Host onayı** gerekiyor.
- **Şifreli dünya (1.0.0.4):** doğru şifre onayın yerine geçer. Kayıtta yalnız tuzlu PBKDF2 özeti durur; 5 yanlışta bağlantı kapanır.
- **Yeniden bağlanma:** cihaza özel rastgele bir belirteçle (`secrets.token_hex`) doğrulanıyor; karşılaştırma `compare_digest` ile yapılıyor. Aynı adla ama farklı belirteçle gelen oyuncu yeniden onaya düşüyor.
- **Paketler:**
  - Tür, yön ve alan tipleri doğrulanıyor; NaN ve aşırı büyük sayılar reddediliyor.
  - Çerçeve ve açılmış veri boyutu sınırlı.
  - 30'dan fazla geçersiz paket gelirse bağlantı kesiliyor.
  - Misafirden gelen hiçbir veri Host'u çökertemiyor (her istek kendi `try` bloğunda).
- **RPC beyaz listesi:** yalnızca tanımlı işlemler kabul ediliyor; argümanların tipi ve aralığı denetleniyor. İzinler Host'ta uygulanıyor.
- **Eşya korunumu:**
  - İstemcinin envanter düzenlemesi (taşıma, bölme, sıralama) ancak eşyaların toplamı aynı kalıyorsa kabul ediliyor.
  - Sandık işleminde envanter + sandık toplamı korunmalı; ayrıca misafirin sandığın yanında ve sandığın kendisinde açık olması gerekiyor.
  - Yığın sınırı aşılamıyor, eşya kimliği geçersiz olamıyor, miktar negatif olamıyor. Reddedilen işlemden sonra doğru envanter yeniden gönderiliyor.
- **Hareket:** imkânsız hız ve duvar içi konumlar reddedilip düzeltiliyor.
- **Hasar ve ölüm:** istemcinin hasar mesajı diye bir mesaj yok. Bütün savaş Host'ta hesaplanıyor ve boss'u istemci öldüremez.
- **Kayıt:** istemci Host dünyasını kaydedemiyor (`ClientGame.to_save` hata veriyor). Misafirin durumu yalnızca Host dünyasının içinde tutuluyor.
- **Aracı sunucu:** oda kodu tek başına yetki vermiyor; Host onayı ve sürüm denetimi yine geçerli. Sunucu oyun verisini okumuyor.
- **Bilinen sınır:** trafik şifrelenmiyor (TLS yok). LAN'da ve kendi aracı sunucunda bu kabul edilebilir; herkese açık bir sunucu kurulursa TLS eklenmeli.
