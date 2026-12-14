# Çok Oyunculu Kayıt

- Dünyanın tek sahibi **Host**. Kayıt, tek oyunculu kayıtla aynı biçimde (atomik yazma + `.bak` yedek) Host cihazında tutuluyor.
- Misafirin durumu Host dünyasının içinde `guests[ad]` altında saklanıyor: konum, envanter, ekipman, iksirler, sağlık, üretim kuyruğu ve kimlik belirteci. Host'un kendi envanteriyle karışmıyor.
- Misafirin bağlantısı koparsa durumu anında `saved_guests`'e alınıyor ve Host dünyası kaydediliyor. Misafir yeniden katılınca kaldığı yerden devam ediyor; eşya çoğalmıyor ya da kaybolmuyor (bu senaryo test edildi).
- Misafir cihazında yalnızca şunlar tutuluyor: oyuncu adı, belirteç, aracı sunucu adresi, bağlantı geçmişi ve kayıtlı arkadaşlar (`multiplayer.json`). Host dünyasının kopyası kaydedilmiyor.
- Eski tek oyunculu kayıtlar açılınca `guests` alanı boş kalıyor; kayıt biçiminde başka bir değişiklik yok.
- Sürüm uyumu: bağlanırken `SAVE_VERSION` ve `WORLDGEN_VERSION` karşılaştırılıyor.
