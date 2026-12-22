# Gerçek dünya ekosistemi (v1.0.0.3.7, cihaz testi hatası 3)

Kod: `game/v1037/ecology.py`, görseller: `tools/make_v1037_fauna.py`.

Her doğal biyomun gerçek dünya karşılığı (REAL_WORLD) vardır; o biyoma ilk girildiğinde kısa not gösterilir.

| Biyom | Karşılık | Yeni canlılar | Yeni bitki ve yapılar |
|---|---|---|---|
| Savan | Afrika savanı | aslan (dişi aslan varyantı), zebra, zürafa, fil | akasya, baobab, termit tepesi |
| Tundra | Arktik tundra | ren geyiği, kutup ayısı | İnuksuk taş işareti |
| Karlı Orman | Tayga | Kanada geyiği, vaşak, ren geyiği | — |
| Karlı/Kayalık Dağlar | Yüksek dağlar | dağ sıçanı, vaşak | — |
| Bataklık, Şelale Vadisi | Sulak alan | kunduz | kunduz barajı |
| Mercan Kıyıları | Mercan kıyısı | kum yengeci, deniz kaplumbağası, martı | deniz kabukları, mercan |
| Çöl, Kızıl Kanyon | Sahra / Büyük Kanyon | — | saguaro, kerpiç harabesi, kumtaşı kemer |
| Tropikal Orman | Yağmur ormanı | — | bambu |

Yeni odunlar: Akasya, Baobab, Bambu (tariflerde Odun yerine geçer). Yeni eşyalar: Deniz Kabuğu, Mercan, Boynuz,
Baobab Meyvesi. Bitki ve yapılar biyom revizyonu 13 ile yalnızca ilk kez üretilen chunk'larda çıkar.
Fantastik biyomlara (Mantar Ormanı, Işıltılı Orman, Kül Diyarı...) dokunulmaz.
