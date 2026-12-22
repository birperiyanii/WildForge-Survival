# Yerleşim sistemi (v1.0.0.3.7, PDF v1.2.3)

Kod: `game/v1037/settlement.py`, arayüz: `ui/v1037.py` (SettlementPanel, FoundPanel, PlaceBar).

- **Kurma:** Yerleşim Sancağı (Çalışma Tezgâhı: 12 odun, 2 kumaş, 2 ip). Arazi puanı su, zemin, orman, tehlike,
  komşu yerleşim mesafesi (en az 46 karo) ve biyom mimarisine bakar.
- **Kademeler:** Kamp, Küçük Yerleşim, Köy, Kasaba, Büyük Kasaba, Büyük Yerleşim. Nüfus, yapı ve mutluluk eşikleri.
- **Yapılar:** 8 konut, 11 üretim, 11 ortak alan, 8 savunma (+ ticaret merkezleri). Önizleme yeşil/kırmızı;
  Onayla ile kurulur. Ahşap → Taş → Gelişmiş geliştirme, renk, onarım, yıkım.
- **Ekonomi:** ortak depo (oyuncu envanterinden ayrı), günlük üretim ve tüketim, kıtlık, göç.
- **Halk:** 7 yeni NPC mesleği (terzi, tabakçı, simyacı, kütüphaneci, arkeolog, kuyumcu, taş ustası); iş sesleri
  v1.0.0.3.6 sesleriyle.
- **İtibar, talepler, olaylar, tehditler:** baskın, yangın, fırtına, kıtlık; savunma gücüyle çözülür.
- **Çok oyunculu:** veriler dünya sahibinde; misafir yetkileri Yetkiler sekmesinde.
- **Kayıt:** `v1037.settlements`; köy NPC'leri mevcut köy kaydını kullanır.
