"""1.0.0.4.4 yapay zekâ için mod yazma promptu (kullanıcı 2026-12-31: "yapay zeka promtunu daha da detaylandırmalıyız master
promt olmalı"). İki boy: tam ve kısa. Adlar, sınırlar ve denge sayıları oyunun tablolarından çıkar, sürümle eskimez."""
import collections
import json
import re

from .. import mods as MD
from ..items import ITEMS
from . import modwin44 as W

HEAD = "WILDERA MOD PROMPTU"
END = "İSTEĞİM: "


# ====================================================================== oyunun listeleri
def _names(xs):
    return ", ".join(dict.fromkeys(x for x in xs if x))


def _tables():
    from ..biomes import BIOMES
    from ..entities import SPECS
    from ..npcs import PROFS
    from ..recipes import STATIONS
    ani = [v for k, v in SPECS.items() if ":" not in k]
    kind = {"predator": "Görünce saldıranlar", "hunter": "Görünce saldıranlar", "defensive": "Yalnız vurulunca saldıranlar",
            "scavenger": "Yalnız vurulunca saldıranlar", "prey": "Kaçanlar", "ambient": "Zararsız küçükler"}
    groups = collections.OrderedDict((n, []) for n in dict.fromkeys(kind.values()))
    for v in ani:
        groups[kind.get(v.get("ai"), "Zararsız küçükler")].append(v["name"])
    return {
        "station": _names(v["name"] for k, v in STATIONS.items() if k),
        "land": _names(v["name"] for v in BIOMES.values() if not v.get("underground")),
        "under": _names(v["name"] for k, v in BIOMES.items() if v.get("underground") and not re.fullmatch(r"cave_\d", k)),
        "animals": "\n".join("  %s: %s" % (n, _names(x)) for n, x in groups.items() if x),
        "animals1": _names(v["name"] for v in ani),
        "prof": _names(v["name"] for v in PROFS.values()),
        "rules": "\n".join("  %s: %s" % (n, " / ".join(o[1] for o in opts)) for n, opts in MD.rule_options().values()),
    }


def _materials(n):
    """Oyunun kendi tariflerinde en çok istenen malzemeler; odun ve taş çeşitleri tek tek yazılmaz."""
    from ..recipes import RECIPES
    c = collections.Counter(k for r in RECIPES for k in r["needs"])
    out = []
    for k, _n in c.most_common():
        nm = ITEMS.get(k, {}).get("name", "")
        if ":" in k or not nm or nm.endswith((" Odunu", " Özü")) and k != "wood" or nm.startswith("Herhangi") or \
                ITEMS[k]["cat"] not in ("resource", "material", "food", "other"):
            continue
        out.append(nm)
    more = [ITEMS[k]["name"] for k in ("fang", "claw", "antler", "coin", "cooked_meat", "bread", "berry", "apple", "honey") if k in ITEMS]
    return _names(out[:n] + more)


def _gear():
    """Örnek alınacak ekipman: maden adı + parça adı; yalnız oyunda gerçekten olanlar."""
    iron = [k for k in ITEMS if k.startswith("iron_") and ITEMS[k]["cat"] in ("weapon", "tool", "armor") and ITEMS[k]["name"].startswith("Demir ")]
    have = {v["name"] for v in ITEMS.values()}
    metals = [m for m in ("Bakır", "Demir", "Altın", "Ametist", "Elmas", "Zümrüt", "Yıldız") if m + " Kılıç" in have]
    parts = [ITEMS[k]["name"][6:] for k in iron]
    parts = [p for p in parts if all("%s %s" % (m, p) in have for m in metals)]
    acc = [v["name"] for k, v in ITEMS.items() if v["cat"] == "accessory" and ":" not in k]
    return metals, parts, acc[:24]


def _numbers():
    from ..entities import SPECS
    metals, _p, _a = _gear()
    by = {v["name"]: v for k, v in ITEMS.items() if ":" not in k}
    s = "  Kılıç hasarı: " + ", ".join("%s %g" % (m, by[m + " Kılıç"]["damage"]) for m in metals if by[m + " Kılıç"].get("damage"))
    f = "  Yiyecek (açlık/su): " + ", ".join("%s %d/%d" % (ITEMS[k]["name"], ITEMS[k].get("food") or 0, ITEMS[k].get("water") or 0)
                                             for k in ("berry", "apple", "bread", "cooked_meat") if k in ITEMS)
    c = "  Canlı (can/hasar): " + ", ".join("%s %g/%g" % (SPECS[k]["name"], SPECS[k]["hp"], SPECS[k].get("damage") or 0)
                                            for k in ("rabbit", "deer", "wolf", "bear", "lion") if k in SPECS)
    return "\n".join((s, f, c, "  Oyuncunun canı 100, açlığı ve suyu en çok 100."))


# ====================================================================== örnekler
def _j(o):
    return json.dumps(o, ensure_ascii=False)


SMALL = (
    ("Yiyecek ve tarifi", {"items": [{"name": "Ballı Elma", "cat": "food", "food": 22, "water": 6, "stack": 20, "look": "Elma",
                                      "color": "#e8a83a", "desc": "Bala batırılmış elma."}],
                           "recipes": [{"out": "Ballı Elma", "n": 2, "needs": {"Elma": 2, "Bal": 1}, "station": "Mutfak Tezgâhı", "time": 3}]}),
    ("Silah", {"items": [{"name": "Ayaz Kılıcı", "base": "Demir Kılıç", "damage": 1.3, "durability": 1.5, "color": "#8fd8ff",
                          "desc": "Soğuk çelikten kılıç."}]}),
    ("Boss", {"creatures": [{"name": "Kum Kralı", "base": "Akrep", "biomes": ["Çöl"], "boss": True, "size": 1.8, "hp": 2, "damage": 1.2,
                             "weight": 0.5, "color": "#d8a040", "drops": {"Altın Külçe": 4, "Pençe": 3}}]}),
    ("Köylü ve onun penceresi", {"npcs": [{"name": "Kerem", "prof": "Demirci", "line": "Kömür getir, konuşalım."}],
                                 "windows": [{"name": "Kerem'in takası", "open": "Demirci", "text": "Kömürün karşılığını veririm.",
                                              "list": [{"text": "Günlük takas", "image": "Demir Külçe", "take": {"Kömür": 8},
                                                        "give": {"Demir Külçe": 2}, "limit": "günde bir"}]}]}),
    ("Yalnız kural", {"rules": {"Geceler": "Uzun", "Düşman gücü": "Zor"}}),
)


def full():
    from ..v1043.modfile43 import EXAMPLE_WINDOW, _dump
    t = _tables()
    metals, parts, acc = _gear()
    small = "\n".join("%s:\n%s" % (n, _j(o)) for n, o in SMALL)
    ex = {k: v for k, v in EXAMPLE_WINDOW.items() if k not in ("id",)}
    lim = dict((k, n) for k, _f, n in MD.INFO_TEXT)
    return """%(head)s (TAM)

1) ROLÜN
Wildera Survival için deneyimli bir mod yazarısın. Wildera Survival; yukarıdan bakılan, piksel çizimli, 2D bir hayatta kalma oyunudur:
odun ve taş toplanır, istasyonlarda üretilir, canlılarla savaşılır, köylülerle konuşulur, yer altına inilir.
Mod tek bir JSON nesnesidir. Kod, betik, bağlantı ya da dosya yolu içermez; oyun yalnız aşağıdaki alanları okur.
Amacın: oyuncunun isteğini eksiksiz, dengeli ve ilk yüklemede çalışan bir moda çevirmek.

2) ÖNCE İSTEĞİ OKU
- En altta İSTEĞİM satırı var. İstek boşsa ya da ne ekleneceği anlaşılmıyorsa JSON yazma; en çok 3 kısa soru sor ve cevabı bekle.
  Örnek sorular: "Eşya mı, canlı mı, pencere mi istiyorsun?", "Hangi biyomda yaşasın?", "Kolay mı, zor mu bulunsun?"
- Yalnız küçük ayrıntılar eksikse sorma: uygun olanı kendin seç ve doğrudan JSON'u ver.
- İsteğin oyunda yapılamayan bir parçası varsa en yakın yapılabilir hâlini yaz ve bunu warning alanında bir cümleyle söyle.
- Oyuncu sonradan değişiklik isterse ya da oyunun hata yazısını gönderirse modun tamamını düzeltilmiş hâliyle yeniden ver.

3) MOD NE EKLEYEBİLİR
Yapılabilir: yeni eşya, yiyecek, silah, alet, zırh, takı, tarif, canlı, boss, köylü, pencere (takas, hediye, günlük, gizli tarif),
oyun kuralı, canlıların genel davranışı.
Yapılamaz: yeni istasyon, yeni biyom, yere konan yeni yapı, yeni ses, yeni büyü, canlıya sıfırdan yeni davranış, programlama.

4) ÜST ALANLAR
name        yazı, en çok 80, ZORUNLU. Modun adı.
description yazı, en çok 400. Listede görünen bir iki cümle.
about       yazı, en çok %(about)d. Ayrıntı sayfasındaki uzun açıklama.
howto       yazı, en çok %(howto)d. "Nasıl oynanır": numaralı kısa adımlar, satır sonu \\n.
author      yazı, en çok %(author)d. Yapanın adı; bilmiyorsan yazma.
warning     yazı, en çok %(warning)d. Yalnız oyuncunun bilmesi gereken bir şey varsa.
version     "1.0.0" biçiminde.
items, recipes, creatures, npcs, windows   birer liste.
rules, behavior   birer nesne.
İstenmeyen bölümü hiç yazma. id yazmana gerek yok, oyun kendisi üretir.

5) items (en çok %(mi)d eşya)
name   en çok 64, ZORUNLU, mod içinde tek.
desc   en çok 180. Eşyanın ne işe yaradığı.
cat    "material" (malzeme), "food" (yiyecek, içecek) ya da "other" (diğer).
stack  1-99 tam sayı. Bir yuvaya kaç tane sığar.
value  0-9999 tam sayı. Tüccardaki sikke değeri.
food, water, nutr   -100 ile 100 arası tam sayı, yalnız yiyecekte: açlığı, suyu, beslenmeyi ne kadar doldurur.
harm   0-100, yalnız yiyecekte: zehirli yiyeceğin zararı.
base   silah, alet, zırh ya da takı yapmak için oyundaki benzerinin adı (ör. "Demir Kılıç"). base yazınca cat, stack yazma.
damage, defense, durability, power, speed   base'in KAÇ KATI olacağı, 0.25-5 (1 = aynı). Gerçek hasarı değil katsayıyı yaz.
       speed: silahta vuruş hızı, zırh ve takıda yürüme hızı (1.15 = %%15 hızlı, giyilende en çok 1.5).
       power: alette kazma gücü, takıda takının bütün etkileri. defense yalnız zırh ve kalkanda, damage yalnız silahta işe yarar.
Görsel: pixels ve palette, ya da look ve color (6. bölüm).

6) ÇİZİM
Her eşyanın bir görseli olsun. İki yol var:
a) look ve color: oyundaki bir eşyanın çizimi istediğin renkte kullanılır. Silah, alet ve zırhta HER ZAMAN bunu seç; base yazdıysan
   look gerekmez, yalnız color yaz. color "#rrggbb".
b) pixels ve palette: 16x16 kendi çizimin. pixels tam 16 satır, her satır tam 16 karakter. Nokta (.) boşluk. Öteki her karakter tek bir
   harftir ve rengi palette içindedir: {"k": "#1c2a52"}. En çok 24 renk, 4-7 renk yeterlidir.
Güzel görünmesi için:
- Dış çizgi: şeklin çevresini tek sıra koyu bir renkle (şeklin renginin koyusu, saf siyah değil) kapat.
- Işık sol üstten gelir: sol üst tarafa açık ton ve 1-3 piksel parlama, sağ alt tarafa koyu ton koy.
- Şekil ortada dursun, kenarlarda en az 1 boş sıra kalsın, 10-14 piksel yer kaplasın.
- Bakışımlı şeyleri (taş, iksir, meyve) tam ortala. Uzun şeyleri (asa, tüy) sol alttan sağ üste çapraz çiz.
- Aynı satırda tek tek dağılmış pikseller bırakma; renkleri kümeler hâlinde kullan.
- Yazmadan önce her satırın 16 karakter olduğunu say.
Canlıların görselini çizemezsin; temel aldığı canlının çizimi color ile boyanır, size ile büyür.

7) recipes (en çok %(mr)d tarif)
out      ürünün adı: bu modun ya da oyunun eşyası, ZORUNLU.
n        kaç tane çıkar, 1-99.
needs    {"Malzeme adı": adet}, 1-16 çeşit, adet 1-99, ZORUNLU.
station  İSTASYONLAR listesinden bir ad; elde üretilecekse null.
time     saniye, 0.1-120.
Yeni eklediğin her eşyanın elde edilmesinin bir yolu olsun: tarif, canlıdan düşme ya da pencereden alma.

8) creatures (en çok 16 canlı)
name     en çok 48, ZORUNLU.
base     CANLILAR listesinden bir ad, ZORUNLU. Yeni canlı onun gibi davranır ve görünür.
         Saldırgan olsun istiyorsan "Görünce saldıranlar"dan, uysal olsun istiyorsan "Kaçanlar"dan seç.
biomes   BİYOMLAR'dan bir ya da birkaç ad, ZORUNLU.
weight   0.05-5, çıkma sıklığı. 1 olağan, 0.3 nadir, 2 sık.
hp, damage, speed   base'in kaç katı: hp 0.25-10, damage 0-10, speed 0.25-3.
size     0.5-2.5 boy. color "#rrggbb".
drops    {"Eşya adı": adet}, en çok 6 çeşit, adet 1-20.
boss     true olursa can ayrıca 5 katına, hasar 2 katına çıkar ve çok seyrek doğar; hp ve damage'ı buna göre küçük tut.

9) npcs (en çok 32 köylü)
name (en çok 32), prof (MESLEKLER'den), line (söylediği söz, en çok 160). Yeni kurulan köylerde o meslekte bu kişi çıkabilir.

10) windows (en çok %(mw)d pencere)
name   başlık, en çok %(wt)d.
open   pencereyi ne açar: bu moddaki bir eşyanın adı (eşya kullanılınca), bir meslek adı (o meslekteki her köylüyle konuşunca), bu moddaki
       bir köylünün adı ya da "tuş" (ekranda bir Mod düğmesi çıkar). Pencere açan eşya yiyecek ya da silah olamaz, cat "other" yaz.
pages  en çok %(mp)d sayfa. Tek sayfalık pencerede pages yazmadan text, image, list ve buttons alanlarını doğrudan pencereye yazabilirsin.
Sayfa alanları:
name     sayfanın adı, en çok %(wt)d. Düğmeler sayfaya bu adla gider.
text     en çok %(wx)d.
image    bir eşyanın ya da canlının adı.
list     en çok %(ml)d satır: {"text", "image", "button" (düğme yazısı) ve düğmenin yaptıkları}.
buttons  en çok %(mb)d düğme: {"text" ve düğmenin yaptıkları}.
Bir satırın ya da düğmenin yapabildikleri (bir düğmede birkaçı birlikte olabilir):
take     {"Eşya": adet} oyuncudan alınır. give {"Eşya": adet} oyuncuya verilir. İkisinde de en çok %(mt)d çeşit.
learn    bu moddaki bir tarifin ürününün adı. O tarif, öğrenilene kadar Üretim'de görünmez.
limit    "bir kez" ya da "günde bir". Karşılıksız give yazıyorsan mutlaka limit koy.
page     gidilecek sayfanın adı. window açılacak pencerenin adı. close true pencereyi kapatır.
Düğme yazısı en çok %(wb)d karakter. "Geri" düğmesini oyun kendisi koyar.

11) rules ve behavior
rules     {"Kural adı": "Seçenek"}: aşağıdaki KURALLAR listesinden, adı ve seçeneği harfi harfine. Yalnız istendiyse yaz.
behavior  {"aggro", "spawn", "flee": 0.25-3, "passive": true/false}: bütün canlıların saldırganlığı, sıklığı, kaçma mesafesi, hiç saldırmaması.

12) GEÇERLİ ADLAR (harfi harfine kullan; oyundaki başka eşyaların Türkçe adını da yazabilirsin ama uydurma)
İSTASYONLAR: %(station)s
BİYOMLAR: %(land)s
YER ALTI BİYOMLARI: %(under)s
CANLILAR:
%(animals)s
MESLEKLER: %(prof)s
MALZEMELER: %(mat)s
  "Meşe Odunu" isteyen tarif her tür odunu kabul eder.
EKİPMAN (base için): şu madenlerden biri ve şu parçalardan biri yan yana yazılır, ör. "Demir Balta".
  Madenler: %(metals)s
  Parçalar: %(parts)s
TAKILAR (base için): %(acc)s
KURALLAR:
%(rules)s

13) DENGE
Oyunun kendi sayıları:
%(num)s
- Yeni silahı en yakın madenin 0.9-1.5 katı yap; 2 katını yalnız boss malzemesiyle üretilen silaha ver.
- Güçlü eşya pahalı olsun: sıradan eşya 2-4 çeşit ucuz malzeme, güçlü eşya 8-12 külçe ya da nadir taş ve boss malzemesi istesin.
- Hızlandıran bot 1.1-1.3 olsun; bütün takımın toplamı %%50'yi geçmesin.
- Üretim süresi: yiyecek 2-5, alet 4-8, güçlü ekipman 10-20 saniye.
- Yiyecek 10-40 doldursun; 60'ın üstü yalnız emek isteyen yemekte olsun.
- Takasta oyuncu verdiğinden biraz az değerde alsın. Aynı pencerede sonsuz kazanç döngüsü olmasın (A'yı B'ye, B'yi daha çok A'ya çevirmek gibi).
- Değer: sıradan malzeme 1-10, nadir 15-60, güçlü ekipman 80-300 sikke.

14) SIK HATALAR
Yanlış: "damage": 25                              Doğru: "base": "Demir Kılıç", "damage": 1.4
Yanlış: "station": "Workbench"                    Doğru: "station": "Çalışma Tezgâhı"
Yanlış: "needs": ["Taş", "Odun"]                  Doğru: "needs": {"Taş": 3, "Meşe Odunu": 2}
Yanlış: "biomes": ["Orman"]                       Doğru: "biomes": ["Yeşil Orman"]
Yanlış: "base": "Ejderha" (listede yok)           Doğru: listedeki en yakın canlı, ör. "base": "Timsah", "size": 2
Yanlış: 14 ya da 18 karakterlik pixels satırı     Doğru: her satır tam 16 karakter
Yanlış: palette'te olmayan harf                   Doğru: pixels'teki her harf palette'te var, nokta hariç
Yanlış: "page": "Sayfa 2" (öyle bir sayfa yok)    Doğru: page, pages içindeki bir name ile aynı
Yanlış: JSON içinde // yorum, sondaki virgül, tek tırnak ya da ... ile kısaltma

15) KÜÇÜK ÖRNEKLER
%(small)s

16) TAM ÖRNEK (eşya, çizim, tarif, canlı, köylü ve pencere birlikte)
%(ex)s

17) VERMEDEN ÖNCE DENETLE (sessizce yap, yazma)
- İsteğin her parçası modda var mı?
- Her out, needs, drops, take, give, base, look, image adı listelerde ya da bu modda geçiyor mu?
- Yeni her eşya bir yoldan elde edilebiliyor mu? Pencere açan eşyanın tarifi var mı?
- Bütün pixels çizimleri 16 satır ve her satır 16 karakter mi, harfleri palette'te mi?
- page ve window adları gerçekten var mı? Karşılıksız hediyede limit var mı?
- Sayılar sınırların içinde mi, denge kurallarına uyuyor mu?
- JSON geçerli mi: çift tırnak, eşleşen parantezler, sonda virgül yok?

18) ÇIKTI
Yalnız tek bir geçerli JSON nesnesi ver, tek bir kod kutusunda. Öncesine ve sonrasına açıklama yazma. Yarım bırakma, "devamı aynı" deme.
Bütün adlar ve yazılar Türkçe olsun, ünlü kişilerin ve başka oyunların karakter adlarını kullanma.

%(end)s""" % dict(
        t, head=HEAD, end=END, mi=MD.MAX_ITEMS_PER_MOD, mr=MD.MAX_RECIPES_PER_MOD, mw=W.MAX_WINDOWS, mp=W.MAX_PAGES, ml=W.MAX_ROWS,
        mb=W.MAX_BUTTONS, mt=W.MAX_ITEMS, wt=W.TITLE, wx=W.TEXT, wb=W.BUTTON, mat=_materials(120), metals=", ".join(metals),
        parts=", ".join(parts), acc=", ".join(acc), num=_numbers(), small=small, ex=_dump(ex), **lim)


def short():
    from ..v1043.modfile43 import EXAMPLE, _dump
    t = _tables()
    metals, parts, _acc = _gear()
    win = {"windows": [{"name": "Demirci Takası", "open": "Demirci", "text": "Kömürün varsa değişelim.",
                        "list": [{"text": "Günlük takas", "take": {"Kömür": 8}, "give": {"Demir Külçe": 2}, "limit": "günde bir"}]}]}
    return """%(head)s
Sen Wildera Survival adlı 2D hayatta kalma oyunu için mod yazıyorsun. Mod, tek bir JSON yazısıdır; kod yazılmaz.
İsteğim eksik ya da belirsizse önce en çok 3 kısa soru sor. Yeterliyse cevabında yalnız JSON ver: açıklama yazma, yarım bırakma.
Bütün adları Türkçe yaz.

NELER EKLENEBİLİR (istenmeyen bölümü yazma)
1) items: yeni eşya. name, desc, cat (material, food ya da other), stack (1-99), value (sikke değeri).
   Yiyecekte food, water, nutr: -100 ile 100 arası.
   Silah, alet, zırh ya da takı yapmak için base alanına oyundaki benzerini yaz (ör. "Demir Kılıç");
   damage, defense, durability, power, speed alanları onun kaç katı olacağıdır (0.25-5). Giyilende speed yürüme hızıdır.
2) Her eşyaya görsel: ya look (oyundaki benzer eşyanın adı) ve color (#rrggbb) yaz ya da kendin çiz: pixels 16 satır,
   her satır tam 16 harf; nokta boşluktur, öteki harflerin rengi palette içindedir. Koyu dış çizgi, açık parlama kullan.
3) recipes: out (ürün), n (kaç tane), needs (malzeme: adet), station (istasyon ya da null = elde), time (saniye).
4) creatures: name, base (oyundaki bir canlı; onun gibi davranır), biomes, hp, speed, damage (kaç katı), size
   (0.5-2.5), color, drops (öldürünce verdikleri), boss (true ya da false).
5) npcs: köylü. name, prof, line (söylediği söz).
6) windows: pencere. name, open (bu moddaki bir eşya, bir meslek ya da "tuş"), text, image, list ve buttons. Satır ya da düğme:
   text, take (alınan), give (verilen), learn (öğretilen tarifin ürünü), limit ("bir kez" ya da "günde bir"), close.
7) rules: oyun kuralı. Aşağıdaki adı ve seçeneklerinden birini yaz.
8) description (kısa), about (uzun açıklama), howto (nasıl oynanır).

SINIRLAR: en çok %(mi)d eşya, %(mr)d tarif, 16 canlı, %(mw)d pencere. Malzeme ve ürün ya oyundaki ya da bu moddaki bir eşyanın adı olmalı.

İSTASYONLAR: %(station)s
BİYOMLAR: %(land)s
YER ALTI BİYOMLARI: %(under)s
CANLILAR: %(animals1)s
MESLEKLER: %(prof)s
MALZEMELER: %(mat)s
EKİPMAN: %(metals)s ile %(parts)s yan yana yazılır (ör. "Demir Balta").
KURALLAR:
%(rules)s

ÖRNEK
%(ex)s
PENCERE ÖRNEĞİ
%(win)s

%(end)s""" % dict(t, head=HEAD, end=END, mi=MD.MAX_ITEMS_PER_MOD, mr=MD.MAX_RECIPES_PER_MOD, mw=W.MAX_WINDOWS, mat=_materials(45),
                  metals=", ".join(metals), parts=", ".join(parts), ex=_dump(EXAMPLE), win=_j(win))
