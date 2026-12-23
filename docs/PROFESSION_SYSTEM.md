# Meslek Sistemi — 1.0.0.3.7 (PDF v1.2.5)

Kod: `game/v1037/guilds.py` (`GROUPS`, `XP_MAP`, `GuildMixin.guild_xp_event`, `prof_*`, `update_guilds`),
bağlantılar `game/v1037/__init__.py` (`mastery_xp`, `cast_spell` sarmalayıcıları). Arayüz: Topluluk > **Meslekler**.

Meslekler mevcut yetenek (`game/skills.py`), savaş/büyü ustalığı (`game/v110/mastery.py`), üretim, ticaret ve
yerleşim sistemlerinin yerine geçmez; üstlerinde bir ilerleme katmanıdır. Oyuncu tek mesleğe kilitlenmez:
bütün mesleklerde aynı anda deneyim kazanılır. NPC meslekleri (`game.npcs.PROFS`) ayrı bir sistemdir
(NPC_SOCIETY.md, NPC_GUILD_SYSTEM.md).

## Meslek grupları (6 grup, 53 meslek)
| Grup | Kimlik | Sayı | Meslekler |
|---|---|---|---|
| Savaş Meslekleri | combat | 8 | Savaşçı, Muhafız, Silah Ustası, Okçu, İz Sürücü, Avcı, Canavar Avcısı, Savunma Uzmanı |
| Zanaatkârlık | craft | 10 | Demirci, Marangoz, Zırh Ustası, Silah Ustası (Zanaat), Derici, Terzi, Mücevher Ustası, Taş Ustası, Mekanik Zanaatkâr, Kristal İşleyicisi |
| Doğa ve Yaşam | nature | 9 | Çiftçi, Bahçıvan, Hayvan Yetiştiricisi, Balıkçı, Avcı (Doğa), Bitki Uzmanı, Doğa Araştırmacısı, Aşçı, Şifalı Bitki Toplayıcısı |
| Keşif ve Araştırma | explore | 9 | Kaşif, Arkeolog, Haritacı, Madenci, Mağara Araştırmacısı, Tarihçi, Koleksiyoncu, Araştırmacı, Kadim Yazıt Uzmanı |
| Ticaret ve Yerleşim | trade | 8 | Tüccar, Kervan Yöneticisi, Lojistik Uzmanı, Yerleşim Yöneticisi, Depo Sorumlusu, Pazar İşletmecisi, Diplomat, Kaynak Yöneticisi |
| Büyü ve Gizem | magic | 9 | Büyücü, Cadı, Simyacı, Ritüel Uzmanı, Rün Ustası, Kristal Büyücüsü, Element Uzmanı, Ruh Araştırmacısı, Büyülü Yaratık Uzmanı |

## Deneyim kazanımı (`guild_xp_event(key, n)`)
Her eylem anahtarı `XP_MAP`'te bir ya da birkaç mesleğe deneyim verir. Kazanç:
`xp × n × tekrar azalması × günlük doygunluk × odak çarpanı`.
- **Tekrar azalması:** aynı gün aynı eylemin her tekrarında `REPEAT_DECAY` = 0,985 ile çarpılır (en çok 200 kez).
- **Günlük doygunluk:** bir meslekte gün içinde 60 deneyimden (`DAILY_SOFT`) sonra kazanç `60 / bugünkü`
  oranına düşer (en az %15).
- **Odak:** en çok 3 odak meslek (`prof_set_active`, "Odakla"); odaktaki meslek %25 fazla kazanır.
Yeni rütbede mesaj, günlük kaydı ve zafer sesi.

### Oyunda gerçekten deneyim veren kaynaklar (1.0.0.3.8 kodu)
| Kaynak | Anahtar | Nereden |
|---|---|---|
| İstatistik artışları (5 sn'de bir okunur) | kills, crafted, fish, dishes, harvested, planted, watered, artifacts, digs, camps, animal_products, distance (tekne mesafesi dahil) | `update_guilds` |
| Savaş/büyü ustalığı (PDF v1.1.0) | m_melee, m_heavy, m_light, m_ranged, m_defense, m_shield, m_elemental, m_support, m_spellblade | `mastery_xp` sarmalayıcısı |
| Büyü yapmak | spell (Büyücü 3, Element Uzmanı 2) | `cast_spell` sarmalayıcısı |
| Ticaret | trade_route, caravan, sell | `game/v1037/trade.py` |
| Yerleşim talebi tamamlamak | settlement (Yerleşim Yöneticisi 10, Diplomat 3) | `settle_request_complete` |
| Eğitim | doğrudan deneyim | `train` (GUILD_QUESTS.md) |
| Lonca görevi teslimi | lonca grubunun ilk mesleğine +15 | `guild_quest_turn_in` |

Bu kaynaklarla 53 meslekten 26'sı oyunda deneyim kazanabilir.

### Tanımlı ama hiçbir yerden gönderilmeyen anahtarlar
`smelt, craft_weapon, craft_armor, craft_leather, craft_cloth, craft_jewel, craft_stone, craft_mech, craft_crystal,
chop, mined, gathered, tamed, blocked, shots, tracks, boss, map_marker, cave, journal, inscription, museum,
deposit, market_buy, potion, ritual, rune, crystal_spell, spirit, magic_beast`.
Sonuç: Madenci, Zırh Ustası, Silah Ustası (Zanaat), Derici, Terzi, Mücevher Ustası, Taş Ustası, Mekanik Zanaatkâr,
Kristal İşleyicisi, Simyacı, Cadı, Ritüel Uzmanı, Kristal Büyücüsü, Ruh Araştırmacısı, Büyülü Yaratık Uzmanı,
Haritacı, Mağara Araştırmacısı, Araştırmacı, Kadim Yazıt Uzmanı, İz Sürücü, Avcı (Doğa), Bitki Uzmanı, Doğa
Araştırmacısı, Şifalı Bitki Toplayıcısı, Depo Sorumlusu, Pazar İşletmecisi, Kaynak Yöneticisi oyunda
(eğitim dışında) deneyim kazanamaz. "gathered" istatistiği oyunda tutuluyor ama `update_guilds` onu okumuyor.

## Rütbeler
`RANKS`: Acemi (0) · Çırak (60) · Kalfa (180) · Uzman (420) · Usta (900) · Üstat (1800) deneyim.
Grup rütbesi (`group_rank`) gruptaki en yüksek meslek rütbesidir; uzmanlık ağacı ve lonca koşulları ona bakar.

## Oyun modları
Yaratıcı modda uzmanlık düğümleri serbestçe açılıp kapatılır (`tree_toggle`), lonca koşulları ve eğitim maliyeti
aranmaz. Diğer modlarda ayrı kural yok.

## Kayıt
`v1037.guilds`: `xp`, `dayn`, `nodes`, `active`, `guilds`, `found`, `quests`, `rewards`, `titles`, `rel`,
`trained`, `counts`, `toggle`. Bilinmeyen meslek ve lonca kimlikleri yüklemede atılır.

## Henüz yok / sonraki sürümde (1.0.0.4.5)
- Mesleklerin oyuna tam bağlanması: yukarıdaki anahtarların ilgili eylemlerden (eritme, zanaat türleri, madencilik,
  toplama, iksir, ritüel, harita işareti, mağara…) gönderilmesi ve uzmanlık etkilerinin uygulanması.
- Mesleklerin çok oyunculu eşitlenmesi (misafirin ayrı meslek ilerlemesi yok).
