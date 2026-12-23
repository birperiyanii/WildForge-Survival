# Ustalık İlerlemesi ve Rütbeler — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`RANKS`, `RANK_XP`, `rank_of`, `GUILD_RANKS`, `GUILD_RANK_PTS`,
`guild_rank_of`, `_guild_rank_check`, `REWARDS`, `GUILD_REWARD_ITEMS`), PDF v1.1.0 ustalığı
`game/v110/mastery.py`.

## Meslek rütbeleri (oyuncu)
| Rütbe | Deneyim | Neyi açar |
|---|---|---|
| Acemi | 0 | — |
| Çırak | 60 | 1. kademe uzmanlık düğümleri; lonca katılım koşulu ("alanında Çırak") |
| Kalfa | 180 | 2. kademe düğümler; sinerjiler (iki meslek de Kalfa); Akademi, Cadılar Meclisi ve Arkeologlar Birliği sınavı |
| Uzman | 420 | 3. kademe düğümler |
| Usta | 900 | 4. kademe düğümler |
| Üstat | 1800 | 5. kademe düğümler |

Meslekler sekmesinde her meslek için rütbe ve `deneyim / sonraki eşik` (en üstte "en üst") yazar.

## İlerleme hızı
Deneyim formülü ve azalmalar PROFESSION_SYSTEM.md'de. Özet: aynı işi art arda yapmak her seferinde %1,5 daha
az verir; bir meslekte günde 60'ı aşınca kazanç belirgin azalır (en az %15); odak meslek +%25. Eğitimle doğrudan
deneyim alınır; aynı eğitim her tekrarda %40 daha az verir (`0,6 ^ kaç kez`).

## PDF v1.1.0 savaş ve büyü ustalığıyla bağ
1.0.0.3.5'te gelen ustalık dalları (`game/v110/mastery.py`: melee, heavy, light, ranged, defense, shield,
elemental, support, spellblade) deneyim kazandıkça `mastery_xp` sarmalayıcısı aynı miktarı katsayıyla ilgili
lonca mesleklerine de yazar (ör. `m_ranged` → Okçu ×0,8, Avcı ×0,3; `m_elemental` → Element Uzmanı ×1,0,
Büyücü ×0,6). Ustalık ağacının kendisi ayrı kalır; iki ağaç birleştirilmedi.

## Lonca rütbeleri
| Rütbe | Lonca puanı | Ödül (`REWARDS`) |
|---|---|---|
| Aday | 0 | — |
| Üye | 20 | Lonca Rozeti (lonca eşyası verilir) |
| Kıdemli Üye | 60 | Kıdemli unvanı |
| Uzman | 130 | Özel tarif (lonca eşyası verilir) |
| Usta | 240 | Mesleğe özgü alet (lonca eşyası verilir) |
| Lonca Temsilcisi | 400 | Lonca kıyafeti (lonca eşyası verilir) |
| Lonca Lideri | 650 | Lider unvanı |

**Lonca puanı** iki yoldan gelir: loncanın ana eyleminin her tekrarı +0,5 × tekrar azalması (ör. Savaşçılar için
`kills`), lonca görevi teslimi (8 + 4 × rütbe). Rütbe yükselince mesaj; ödül loncanın ödül listesine yazılır ve
**aynı ödül iki kez verilmez**.

**Eşya ödülü** (`GUILD_REWARD_ITEMS`): Savaşçılar ve Demirciler çelik külçe, Maceracılar ve Kaşifler kamp seti,
Tüccarlar eyer, Arkeologlar eser, Simyacılar can iksiri, Akademi kristal parçası, Cadılar bitkisel ilaç, Avcılar
ok, Balıkçılar iyi olta, Zanaatkârlar dişli, Doğa Araştırmacıları tohum kesesi. Envanterde yer yoksa eşya verilmez
(yine de ödül alınmış sayılır). Gizli loncaların eşya ödülü yok.

**Unvanlar** `prof["titles"]` listesine "<lonca> <rütbe>" olarak yazılır ve Meslekler sekmesinin altında görünür.
Unvanların oyunda başka bir etkisi yok.

## Gerçek durum
- "Özel tarif" ve "lonca kıyafeti" ödülleri gerçek bir tarif ya da kozmetik açmaz; yalnız loncanın eşyası verilir.
- Uzmanlık düğümlerinin etkileri bağlı değil (SPECIALIZATION_TREES.md).

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Lonca lideri olunca lonca merkezi yönetimi, amblem ve liderlik görevleri.
- Ödüllerin gerçek tarif/kozmetik olarak açılması ve mesleklerin oyuna tam bağlanması.
- Çok oyunculu meslek ve lonca ilerlemesi.
