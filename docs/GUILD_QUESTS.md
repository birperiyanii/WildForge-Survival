# Lonca Görevleri ve Eğitim — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`QUEST_TYPES`, `GUILD_QUESTS`, `guild_quest_offers`, `guild_quest_accept`,
`_guild_quest_progress`, `guild_quest_state`, `guild_quest_turn_in`, `GuildMixin.TRAIN`, `train`).
Arayüz: Topluluk > **Loncalar** (görevler) ve **Eğitim**.

## Görev türleri (`QUEST_TYPES`, 13)
| Tür | Ad | Hedef |
|---|---|---|
| gather | Kaynak toplama | odun, taş, lif, çiçek, mantar ya da kil (eşya) |
| craft | Ürün üretme | ip, bandaj, meşale, demir külçe, deri ya da kumaş (eşya) |
| order | Sipariş hazırlama | pişmiş et, ekmek, can iksiri ya da ok (eşya) |
| hunt | Düşman avlama | `kills` sayacı |
| boss | Boss yenme | `boss` sayacı (yalnız Kıdemli Üye ve üstü lonca rütbesinde önerilir) |
| explore | Bölge keşfetme | `distance` (300 × (1 + rütbe) m) |
| relic | Kadim eser bulma | `artifacts` |
| escort | Kervan koruma | `caravan` (kervan varışları) |
| deliver | Ticaret teslimatı | `sell` (satılan adet) |
| research | Büyü araştırması | `spell` |
| ritual | Ritüel hazırlama | `potion` |
| creature | Özel yaratık araştırması | `journal` |
| help | Yerleşime yardım etme | `settlement` (yerleşim talebi) |

Her loncanın 3 görev türü vardır (`GUILD_QUESTS`; ör. Demirciler: üretim, sipariş, toplama; Tüccarlar:
teslimat, kervan koruma, sipariş).

## Akış
1. **Öneri** (`guild_quest_offers`): üye olunan her lonca günde 3 öneri (boss rütbe şartına takılırsa 2) sunar;
   gizli topluluklarda tür listesi olmadığı için 2 öneri (toplama, üretim) çıkar.
   Eşya hedefinde adet `3–8 × (1 + rütbe/2)`, sayaç hedefinde 2–5. Ödül: `8 + 4 × rütbe` lonca puanı ve
   `10 + 6 × rütbe` Sikke. Lonca rütbesi Uzman (3) ve üstündeyse görev **2 aşamalıdır**.
2. **Kabul** (`guild_quest_accept`, "Al"): aynı anda en çok 4 açık görev; aynı öneri iki kez alınamaz.
3. **İlerleme:** eşya hedefinde envanterdeki adet sayılır. Sayaç hedefinde ilgili `guild_xp_event` anahtarı
   geldikçe artar (`_guild_quest_progress`).
4. **Teslim** (`guild_quest_turn_in`, "Teslim"): eşya hedefinde eşyalar alınır. Aşama kaldıysa sonraki aşamaya
   geçilir (ilerleme sıfırlanır, hedef ×1,5). Son aşamada lonca puanı, Sikke, ilişkili loncalarla ilişki +2 ve
   lonca grubunun ilk mesleğine +15 deneyim verilir.

## Gerçek durum
- `boss`, `journal` ve `potion` anahtarları oyunda hiçbir yerden gönderilmediği için **Boss yenme, Özel yaratık
  araştırması ve Ritüel hazırlama görevleri tamamlanamaz** (PROFESSION_SYSTEM.md, "gönderilmeyen anahtarlar").
- `spell` yalnız `cast_spell` başarılı dönünce gelir; Büyü araştırması bu yolla ilerler.
- Öneriler `random.Random(hash((seed, lonca, gün)))` ile üretilir. Python'un dize hash'i her açılışta değiştiği
  için aynı gün içinde oyun yeniden açılınca öneriler değişebilir; alınmış görevler kayıtta durur.

## Eğitim (`TRAIN`, 8)
| Eğitim | Meslek | Bedel | Deneyim |
|---|---|---|---|
| Demircilik Kitabı | Demirci | 30 Sikke | 80 |
| Usta Simyacı Dersi | Simyacı | 40 Sikke, 3 mantar | 100 |
| Haritacılık Parşömeni | Haritacı | 25 Sikke, 4 lif | 70 |
| Akademi Dersi | Büyücü | 50 Sikke | 120 |
| Lonca Eğitmeni: Pazarlık | Tüccar | 30 Sikke | 90 |
| Avcı Ustası | İz Sürücü | 25 Sikke, 3 çiğ et | 80 |
| Kadim Yazıt Çalışması | Kadim Yazıt Uzmanı | 2 antik sikke | 120 |
| Bahçıvanlık Kursu | Bahçıvan | 20 Sikke, 1 tohum kesesi | 70 |

Herhangi bir yerleşimde Kütüphane varsa bedeller %20 düşer. Aynı eğitimin her tekrarı `0,6^n` kat deneyim verir.
Yaratıcı modda bedel alınmaz. Eğitim için bir NPC'ye gitmek gerekmez; sekmeden alınır.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Gizli loncaların kendi hikâye görevleri (gizli lonca hikâyesi).
- Görevlerin lonca merkezinde bir NPC'den alınması; şu an pencereden alınıyor.
- Boss, yaratık araştırması ve ritüel görevleri için oyun kancaları.
