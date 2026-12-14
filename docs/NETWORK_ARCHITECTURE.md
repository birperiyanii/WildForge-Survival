# Ağ Mimarisi

## Host yetkili (host-authoritative)
- Dünyanın tek gerçek kopyası **Host'ta**. Misafirde dünyanın eşzamanlı bir kopyası var (`ClientGame`); bu kopya dünyayı simüle etmiyor.
- **Aktör modeli** (`game/actors.py`): oyuncuya özgü bütün durum (oyuncu, envanter, sağlık, ekipman, iksirler, kuyruk, açık pencere vb.) bir `Actor` nesnesinde tutuluyor.
  - Host, misafirin bir işlemini (toplama, üretim, saldırı, inşa, sandık…) çalıştırırken o oyuncunun durumunu geçici olarak "içeri alıyor" (`with game.acting(guest)`). Ardından **tek oyunculu oyundaki aynı kuralları** çalıştırıyor ve durumu geri koyuyor.
  - Böylece kurallar iki kez yazılmıyor ve misafir hiçbir sonucu kendi belirleyemiyor.
- Ortak olanlar: dünya, zaman, hayvanlar, bosslar, mermiler, yerdeki eşyalar.
- Hayvanlar ve bosslar **en yakın oyuncuyu** hedefliyor (aktör değiştirilerek).
- Düşman mermileri iki oyuncuya da çarpıyor.
- Chunk'lar iki oyuncunun da çevresinde yükleniyor (`World.extra_centers`). Uzaktaki bölgeler simüle edilmiyor.

## Akış
```
Misafir                         Host
hello(ad, belirteç, sürümler) ─▶ sürüm/mod/doluluk denetimi → onay (Host) ya da red
                              ◀─ welcome / lobby
ready ───────────────────────▶ (iki taraf hazır → Host "Başlat")
                              ◀─ start(dünya anlık görüntüsü, misafir durumu)
input 15 Hz (konum, yön, tuşlar) ─▶ hız ve çarpışma denetimi; geçersizse ◀─ fix(x, y)
rpc(craft/equip/build/...)  ──▶ izin + argüman denetimi → aynı oyun kuralı (aktör)
inv_set / chest_set ─────────▶ eşya korunumu denetimi (toplam aynı mı?)
                              ◀─ state 15 Hz (misafirin durumu, Host görüntüsü, canlılar, eşyalar, boss, mermi)
                              ◀─ world 2.5 Hz (değişen chunk'ların nesne listesi + karo değişiklikleri)
                              ◀─ layer (Host katman değiştirdi; misafir birlikte geçer)
ping/pong 1 Hz (gecikme ölçümü), chat, bye
```

## Protokol (`game/net/protocol.py`)
- Her çerçeve şöyle: `b"WF"` + 4 bayt uzunluk + 1 bayt bayrak (zlib) + JSON.
- Protokol sürümü: `PROTO_VERSION = 1`. Bağlanırken oyun sürümü, kayıt sürümü ve dünya üretim sürümü de karşılaştırılıyor; uyuşmazsa bağlantı açık bir mesajla reddediliyor.
- Mesaj türleri, mesajın yönü ve alan tipleri `SCHEMA` içinde tanımlı. Tanımsız, ters yönde gelen ya da tipi yanlış mesajlar işlenmiyor.
- Boyut sınırları: çerçeve en fazla 4 MB. Dünya dışı mesajlar en fazla 96 KB. Açılmış veri en fazla 24 MB (sıkıştırma bombasına karşı).

## Taşıma (`game/net/transport.py`)
- Okuma ve yazma ayrı iş parçacıklarında yapılıyor; ana oyun döngüsü ağda hiç beklemiyor.
- Gönderim kuyruğu tıkanırsa önemsiz durum mesajları atılıyor.
- Bozuk akış oyunu değil yalnızca o bağlantıyı kapatıyor.
- LAN keşfi: Host UDP 47811'e saniyede bir duyuru yapıyor, misafir dinliyor. Android'de Wi-Fi MulticastLock alınıyor.
- TCP portu 47810. Meşgulse boş bir port seçiliyor ve lobide gösteriliyor.
