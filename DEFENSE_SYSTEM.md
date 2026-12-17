# Savunma Sistemi (v1.1.0)

> Durum işaretleri: **Uygulandı** = kodda var ve birim/dokunuş testiyle doğrulandı. **Planlanan** = yapılmadı.
> Gerçek telefonda test edilmedi (cihaz yok); emülatör ve masaüstü testleri yapıldı.


## Aktif savunma

- **Bloklama** (Savun düğmesi, basılı): kalkanın blok oranı kadar hasar azalır; dayanıklılık harcar (kalkan kapasitesi azaltır). İki elli silahla kalkan kullanılamaz.
- **Zamanlamalı blok / Kusursuz savunma / Savuşturma**: blok darbeden en çok 0.25 sn önce başladıysa hasar tamamen engellenir, 8 dayanıklılık geri gelir, yakındaki saldıran sersemler, 1.2 sn **karşı saldırı** penceresi açılır.
- **Geri itme (kalkan darbesi)**: bloklarken Vur/Topla. 10 dayanıklılık, 1.2 sn bekleme, geri itme, %50 sersemletme.
- **Yuvarlanma** (Kaçın): dokunulmazlık; 18 dayanıklılık (tam hafif sette %25 az).
- **Kısa sıyrılma**: bloklarken Kaçın; kısa yan adım, 8 dayanıklılık, dokunulmazlık yok.
- Sınırsız değil: hepsi dayanıklılık ve bekleme süresiyle sınırlı.

## Kalkanlar

| Kalkan | Blok | Kapasite | Ağırlık | Özel |
|---|---|---|---|---|
| Tahta Kalkan | %50 | %15 | 3.0 kg | — |
| Bronz Kalkan | %60 | %30 | 4.5 kg | — |
| Çelik Kalkan | %75 | %45 | 6.0 kg | — |
| Kristal Kalkan | %82 | %50 | 4.0 kg | Kusursuz savunmada hasarın %40'ı saldırana döner. |
| Deri Destekli Kalkan | %55 | %20 | 2.5 kg | — |
| Bakır Kalkan | %57 | %25 | 3.5 kg | Bloklanan yıldırım hasarı tamamen söner. |
| Demir Kalkan | %68 | %35 | 5.0 kg | — |
| Gümüş Kalkan | %70 | %40 | 4.0 kg | Karanlık hasarına +%40 blok. |
| Altın Kalkan | %66 | %35 | 5.5 kg | Işık hasarına +%40 blok; bloklayınca kısa Kutsanma. |
| Obsidyen Kalkan | %80 | %50 | 7.0 kg | Ateş hasarına +%40 blok; yanmayı engeller. |
| Rünlü Kalkan | %82 | %55 | 5.0 kg | Kusursuz savunmada hasarın %40'ı saldırana döner. |
| Alev Kalkanı | %70 | %40 | 5.0 kg | Ateş hasarına +%40 blok; yanmayı engeller. |
| Ayaz Kalkanı | %70 | %40 | 5.0 kg | Bloklayınca saldıranı yavaşlatır. |
| Çöl Kalkanı | %60 | %45 | 2.5 kg | Kusursuz savunma penceresi daha geniş. |

## Büyü kalkanları
Kalkan türü büyüler hasarı önce emer (Ateş/Buz/Yıldırım/Su/Bitki/Işık/Karanlık/Kristal Kalkanı); bazıları saldıranı yakar/yavaşlatır/çarpar. Enerji Yansıtma yakın saldırıların %40'ını geri döndürür.

