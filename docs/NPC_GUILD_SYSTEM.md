# Loncalar, Üyelik ve NPC Lonca Üyeleri — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`GUILDS`, `SECRET`, `RELATIONS`, `guilds_known`, `guild_join_check`,
`guild_join`, `guild_leave`, `guild_npcs`). Arayüz: Topluluk > **Loncalar**.

## Loncalar (`GUILDS`, 13)
| Kimlik | Ad | Grup | Ana eylem (ön görev ve lonca puanı) |
|---|---|---|---|
| warriors | Savaşçılar Loncası | Savaş | kills |
| hunters | Avcılar Loncası | Savaş | kills |
| adventurers | Maceracılar Loncası | Keşif | camps |
| explorers | Kaşifler Loncası | Keşif | distance |
| archaeologists | Arkeologlar Birliği | Keşif | artifacts |
| smiths | Demirciler Loncası | Zanaat | smelt |
| artisans | Zanaatkârlar Birliği | Zanaat | crafted |
| traders | Tüccarlar Loncası | Ticaret | sell |
| alchemists | Simyacılar Loncası | Büyü | potion |
| academy | Büyücüler Akademisi | Büyü | spell |
| coven | Cadılar Meclisi | Büyü | ritual |
| fishers | Balıkçılar Birliği | Doğa | fish |
| naturalists | Doğa Araştırmacıları Birliği | Doğa | gathered |

## Dünyada bulunma (`guilds_known`)
Her lonca bir dünyada seed'e bağlı yaklaşık %70 olasılıkla vardır (üye olduğun her zaman listelenir). Lonca
merkezi (`hq`) yerleşim listesinden seçilir: kimlik karmasına göre uygun ya da kademesi ≥ 4 olan ilk yerleşim,
yoksa seed'e göre bir yerleşim. Hiç yerleşim (keşfedilmiş köy dahil) yoksa merkez "henüz yok"tur.
Merkez yalnız bir addır: dünyada ayrı bir bina ya da işaret yok.

## Katılım (`guild_join_check`, `guild_join`)
Koşullar: grubunda Çırak rütbesi · lonca merkezi bulunmuş · ön görev: ana eylemi 10 kez yapmış olmak
(`prof["counts"]`). Akademi, Cadılar Meclisi ve Arkeologlar Birliği ayrıca "lonca sınavı" ister: grupta Kalfa.
Yaratıcı modda koşullar aranmaz. Katılınca mesaj ve günlük kaydı; rakip loncayla (Akademi ↔ Cadılar Meclisi)
ilişki −10 olur ama katılım kilitlenmez. `guild_leave` üyeliği kaldırır (arayüzde düğmesi yok).

**Gerçek durum:** `smelt`, `potion`, `ritual` ve `gathered` sayaçları oyunda artmadığı için Demirciler,
Simyacılar, Cadılar Meclisi ve Doğa Araştırmacıları loncalarının ön görevi Yaratıcı mod dışında tamamlanamaz
(denendi: `stat_add("gathered", 12)` sonrası `update_guilds` çalışınca `counts`'ta `gathered` yok;
kills, crafted, fish ise sayıldı). Bu loncaların lonca puanı da aynı nedenle yalnız
görevlerden gelir.

## Gizli topluluklar (`SECRET`, 8)
| Kimlik | Ad | Keşif tetikleyicisi |
|---|---|---|
| cartographers | Kadim Haritacılar | 8 harita işareti (`map_marker`) |
| crystal_keepers | Kristal Muhafızları | 3 kristal zanaatı |
| lost_alchemists | Kayıp Simyacılar | 25 iksir |
| night_seekers | Gece Araştırmacıları | 6 mağara keşfi |
| spirit_guides | Ruh Rehberleri | 3 ruh olayı |
| archive_keepers | Yasak Arşiv Koruyucuları | 3 yazıt |
| stargazers | Yıldız Gözlemcileri | 1 yıldız taşı (`starstone`) |
| forgotten_crafters | Unutulmuş Zanaatkârlar | 10 eser |
Sayaç eşiği geçilince "Gizli bir topluluk seni fark etti" mesajı çıkar, topluluk "(gizli)" etiketiyle listeye ve
"gizli yer" merkeziyle eklenir; katılım koşulu yalnız bulunmuş olmaktır.
**Gerçek durum:** tetikleyicilerden yalnız `artifacts` oyunda gönderiliyor; Unutulmuş Zanaatkârlar dışındaki 7
gizli topluluk normal oyunda keşfedilemez.

## Loncalar arası ilişkiler (`RELATIONS`)
Demirciler–Tüccarlar iş birliği, Simyacılar–Doğa Araştırmacıları ortak araştırma, Kaşifler–Arkeologlar bilgi
alışverişi, Tüccarlar–Maceracılar ticari ortaklık, Akademi–Cadılar rekabet, Savaşçılar–Avcılar uzmanlık
paylaşımı, Demirciler–Zanaatkârlar tarihsel anlaşmazlık. Görev tesliminde ilişkili loncalara +2 ilişki
(`prof["rel"]`) yazılır. İlişki değeri şu an başka bir şeyi etkilemez; arayüz yalnız ilişki türünü gösterir.

## NPC lonca üyeleri (`guild_npcs`)
Loncaya bağlı NPC'ler yerleşim ve köylerdeki ilgili NPC meslekleridir (hafif simülasyon, en çok 8):
Demirciler → demirci, madenci; Tüccarlar → tüccar; Simyacılar → simyacı, şifacı; Zanaatkârlar → zanaatkâr,
marangoz, terzi, derici, taş ustası, mücevherci; Savaşçılar → muhafız; Akademi → kütüphaneci; vb. Loncalar
sekmesinde üye olduğun loncanın altında ilk 5'i "Üye NPC'ler" olarak yazılır. NPC'lerle etkileşim normal köylü
konuşması ve ticaretidir (`ui/panels4.py`); loncaya özel bir NPC konuşması yok.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Lonca merkezi binası, lonca amblemi ve lonca lideri NPC'si.
- Gizli lonca hikâyesi ve görev zinciri.
- Eksik sayaçların (eritme, iksir, ritüel, toplama, harita işareti, mağara…) oyundan gönderilmesi.
- NPC lonca üyelerinin loncaya özel diyalog ve görevleri; loncaların çok oyunculu eşitlenmesi.
