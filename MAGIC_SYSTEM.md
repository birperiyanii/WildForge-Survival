# Büyü Sistemi (v1.1.0)

Kod: `game/v110/spells.py` (veri), `magic.py` (kurallar), `mana.py` (mana arayüzü), `ui/spellbook.py` (Büyü Kitabı).

## Mana
Oyunda tek mana vardır: v1.0.0.3.4'ün `player.mana / max_mana` alanları ve HUD mana barı. Büyü sistemi
`PlayerMana` (get/max/spend/give/regen) üzerinden kullanır. Ek: en yüksek mana (zırh, rün, Büyü Kabı yeteneği),
yenilenme (rün, set, Mana Toniği), mana iksirleri (kendi bekleme süresi), büyü verimliliği (`mana_eff`), büyü gücü,
menzil, alan, kontrol (bekleme süresi). Mana sürekli büyüye yetmez: her büyünün maliyeti ve beklemesi vardır.

## Okullar ve büyüler (8 × 6 = 48)
Ateş: Ateş Topu, Alev Dalgası, Ateş Çemberi, Alevli Silah, Ateş Kalkanı, Alev Patlaması.
Buz: Buz Oku, Buz Mızrağı, Donma Dalgası, Buz Kalkanı, Dondurucu Alan, Buz Zırhı.
Yıldırım: Elektrik Oku, Yıldırım Darbesi, Zincirleme Yıldırım, Elektrik Alanı, Yıldırım Kalkanı, Hızlandırılmış
Elektrik Saldırısı.
Su: Su Darbesi, Su Oku, Su Dalgası, Su Kalkanı, İyileştirici Su, Basınçlı Su Saldırısı.
Doğa: Kök Bağlama, Sarmaşık Saldırısı, Doğal İyileştirme, Bitki Kalkanı, Dikenli Alan, Doğanın Gücü.
Işık: Işık Oku, Işık Patlaması, Koruyucu Işık Kalkanı, Arındırma, İyileştirme, Kutsal Hüküm (karanlığa karşı).
Karanlık: Gölge Oku, Karanlık Dalga, Gölge Alanı, Enerji Emme, Karanlık Kalkan, Karanlık Bağlama.
Kristal: Kristal Mermi, Kristal Dikenler, Kristal Kalkan, Kristal Zırh, Enerji Yansıtma, Kristal Patlaması.

## Öğrenme
Başlangıçta hiçbir büyü bilinmez. Kaynaklar: Çırak/Ustalık Kitapları (kaybolmaz, koleksiyona girer), büyü
parşömenleri (Büyü Masası'nda 1. kademe yazılır), Eski Büyü Parşömeni (yeraltı kalıntı sandıkları, boss ganimeti),
NPC öğretmenler (şifacı: ışık/su/doğa; zanaatkâr: kristal/yıldırım/ateş; demirci, avcı, madenci), görev ve nadir
ganimet (büyücü düşmanlar), büyülü keşif alanları (antik sütun ve unutulmuş heykel ilk incelemede okul deneyimi,
bazen büyü), özel üretim ve Büyü Masası'nda araştırma (malzeme + süre). Kademe 2/3 için okul seviyesi 3/6 gerekir.

## Gelişim
Büyü seviyesi 1-5 kullanımla artar (+%10 etki, -%3 mana/seviye). Her okulda 4 kademe × 2 seçenekli ağaç: hasar, mana,
menzil, alan, süre, bekleme, ek etki, savunma. Bir kademede tek seçim; puanlar v1.0.0.3.4 yetenek puanlarıyla ortak.
Büyü Masası'nda okul ağacı sıfırlanabilir (düğüm başına 20 sikke).

## Kombinasyonlar
`COMBAT_SYSTEM.md` > Element tepkileri.

## Planlanan / doğrulanmadı
- NPC öğretmen için konuşma penceresine düğme bağlanması (oyun yöntemi `teacher_spells`/`learn_from_teacher` hazır;
  NPC diyalog arayüzü v1.0.0.3.5 birleştirmesinde bağlanacak).
- Görev ödül havuzuna parşömen eklenmesi (köy görev üreticisi ortak dosya; birleştirmede).
- Büyü efekt animasyonları mevcut `fx("magic"/"explosion")` kareleriyle çizilir; okul başına yeni efekt çizimi yok.
