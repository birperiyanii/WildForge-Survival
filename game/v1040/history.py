"""1.0.0.4.0 Sürüm Geçmişi (kullanıcı isteği): sürümlerin adı ve eklenenler. Ana menüde sağ alttaki düğmeden açılır.

Adlar kullanıcı onaylı (2026-12-23). Sürümler her zaman tam numarayla yazılır. Henüz çıkmamış sürümlerde
yalnız planlananlar kısaca yazar. VERSIONS: (numara, ad, tarih yazısı, [(başlık, metin), ...])."""

RELEASED_UPTO = "1.0.0.4.3.0"

VERSIONS = (
    ("0.0.1", "İlk Kıvılcım", (
        "Yeşil Orman'da seed'e bağlı ilk dünya: göletler, kıyı, çayır, orman ve kayalık.",
        "Yürüme, toplama, su içme; tavşan, geyik, tilki ve kurt; avlanma.",
        "Sağlık, açlık ve susuzluk; 24 yuvalık envanter; ilk 9 üretim tarifi.")),
    ("0.0.2", "Taş ve Balta", (
        "Aletler yıpranır ve kırılır; kaya için kazma gerekir.",
        "Büyük kaya ve çakıl; yere düşen eşyalar kendiliğinden toplanır.",
        "Ağaçlar, çalılar ve mantarlar zamanla yeniden büyür; ilk ses efektleri.")),
    ("0.0.3", "Tezgâh Başında", (
        "Çalışma Tezgâhı, üretim süresi ve üretim kuyruğu.",
        "Halat, Ahşap Kase ve Kase Su.",
        "Yığın bölme ve kategoriye göre sıralama.")),
    ("0.0.4", "İlk Barınak", (
        "İnşa modu: önizleme, döndürme ve kaldırma.",
        "Çatı, yatak, masa, sandalye, raf ve fener direği.",
        "Kapalı alan barınak sayılır; kamp ateşinde pişirme ve ısınma.")),
    ("0.0.5", "Soğuk ve Yara", (
        "Enerji, beslenme, vücut sıcaklığı, ıslaklık ve yağmur.",
        "Hastalıklar ve yaralar; bandaj, ilaç ve panzehir.",
        "Kaynatılmış su ve zehirli mantar.")),
    ("0.0.6", "Yeni Yüz", (
        "El çizimi piksel görünüm.",
        "Beş oyun modu ve birden çok dünya kaydı.",
        "Harita, Keşif Günlüğü, Ayarlar ve koşma.")),
    ("0.1.0", "Sonsuz Ufuk", (
        "Sonu olmayan dünya: kıtalar, okyanus, nehirler, dağlar.",
        "24 biyomluk altyapı ve güvenli başlangıç bölgesi.")),
    ("0.1.1", "Biyomların Doğuşu", (
        "Çayır, Sık Orman ve Sonbahar Ormanı.",
        "Canlılar yaşadıkları biyoma göre doğar; doğal biyom geçişleri.")),
    ("0.1.2", "Kum ve Kar", (
        "Çöl, Karlı Orman ve Karlı Dağlar.",
        "Vahalar, kaktüsler, donmuş göletler; yılan, akrep, ayı ve dağ keçisi.")),
    ("0.1.3", "Bataklık ve Zirve", (
        "Bataklık, Kayalık Dağlar ve Tropikal Orman.",
        "Timsah, jaguar, papağan; kil, bakır cevheri ve tropikal meyveler.")),
    ("0.1.4", "Lav ve Mantar", (
        "Volkanik Bölge: lav gölleri, kül, obsidyen ve kristaller.",
        "Mantar Ormanı: dev ve parlayan mantarlar.",
        "Nadir bölge keşifleri.")),
    ("0.2.0", "Derinlere İniş", (
        "Beş derinlik katı, mağaralar, Kristal ve Donmuş Mağaralar.",
        "14 maden, cevher damarları, maden arabası ve raylar.",
        "Zehirli gaz, çökme ve yeraltı canlıları; hazine sandıkları.")),
    ("0.3.0", "Çelik ve Canavar", (
        "12 üretim istasyonu, alaşımlar, silahlar, zırhlar ve iksirler.",
        "Kritik vuruş, kaçınma ve kalkanla savunma.",
        "Taş Golem, Örümcek Kraliçe ve Kor Ejderi.")),
    ("0.3.1", "İki Yolcu", (
        "İki kişilik çok oyunculu: aynı Wi-Fi ve oda koduyla internet.",
        "Yeni ana menü, HUD, mini harita ve tuş yerleşimi düzenleyici.")),
    ("0.3.2", "Dokunuş", (
        "Her tuş tek dokunuşta çalışır; takılan çubuk düzeldi.",
        "6x6 çanta, 9 yuvalı hızlı erişim, çanta içinden üretim.",
        "Haritaya işaret koyma; balta ve kazmayla yapı yıkma.")),
    ("0.4.0", "Canlı Dünya", (
        "Besin zinciri, üreme ve nadir canlılar; toplam 47 tür.",
        "Evcilleştirme, binekler ve evcil hayvan komutları.",
        "Köyler, köylüler, görevler ve ticaret.")),
    ("0.4.1", "Düzen", (
        "Ekipman çantanın içine taşındı.",
        "Arayüz ve yazı boyutu ayarları; HUD öğelerini gizleme.")),
    ("0.5.0", "Dört Mevsim", (
        "Tarım (18 bitki), hayvancılık, balıkçılık (17 balık) ve 20 yemek.",
        "Dört mevsim, 9 hava olayı ve 8 dünya etkinliği.",
        "Kazı alanları, tarihî eserler, müze; kamp seti, sal ve tekne; 36 başarım.")),
    ("0.5.1", "Pazar Yeri", (
        "Sikkeyle alışveriş yapılan Market.",
        "Yenilenen ekranlar ve Bluetooth ile çok oyunculu.",
        "Klavye ve fare desteği.")),
    ("0.6.0", "Yaratıcının Eli", (
        "Yaratıcı Mod: 14 düzenleme aracı, geri al ve yinele, uçuş, hazır yapılar.",
        "Kıyamet dünyası ve Acımasız koşu arşivi.",
        "Dünya oluşturma ayarları ve paylaşım kodu.")),
    ("1.0.0", "Büyük Birleşme", (
        "Hayvan ve tohum genetiği, evcil hayvan aksesuarları.",
        "Orman yangını, mantar mağaraları, eski maden koridorları, su baskını.",
        "Biyoma göre odun türleri; duvarlar köşelerde birleşir.")),
    ("1.0.0.1", "Oyuncunun Sesi", (
        "Doku paketleri: Gerçekçi, Retro ve Çizgi Film.",
        "Yumuşak biyom geçişleri, L duvarlar, inşada odun seçimi.",
        "Oynanış ayarları ile Özelleştirilmiş Dünya ayrıldı.")),
    ("1.0.0.2", "Kahraman", (
        "Yeni Karakter ekranı: saç, sakal, göz, duruş ve ses.",
        "Beş kişilik ve başlangıç eşyası; Kâşif Pusulası.")),
    ("1.0.0.3", "Yeni Kıyafet", (
        "Arayüz temaları ve 12 doku tarzı.",
        "Beş çözünürlük: 8, 16, 32, 48 ve 64 piksel.")),
    ("1.0.0.3.2", "Katmanlar", (
        "Oyuncular farklı yeraltı katlarında sorunsuz oynar.",
        "Mod Yöneticisi: tarif modlarını indirme, açma ve kapatma.")),
    ("1.0.0.3.3", "Çanta ve Harita", (
        "4x6 özel deposu olan keseler.",
        "Üretim miktarı seçimi; renkli harita işaretleri ve yön takibi.")),
    ("1.0.0.3.4", "Sağlam Temel", (
        "24 dakikalık gün, derin uyku, uyku tulumu, mana ve sığ su.",
        "Tek eylem düğmesi, üretim kuyruğu, TNT, yetenek ağacı.",
        "Oyun kuralları, hileler ve harita işaretlerine ad ile simge.")),
    ("1.0.0.3.5", "Mağara ve Duman", (
        "Özel mağara türleri ve 14 yeraltı canlısı.",
        "Vinç, kirlilik ve filtreler; biyom müzikleri.",
        "Dünya yedekleri, görev takibi ve eşya karşılaştırma.")),
    ("1.0.0.3.6", "Akan Sular", (
        "Akan ve derinliği olan sıvılar, renkli göletler ve gaz bulutları.",
        "Nefes, zırh barı ve kalıcı artış veren takılar.",
        "Yenilenen harita ve sadeleşen oyun ekranı.")),
    ("1.0.0.3.7", "Rüzgâr ve Tekerlek", (
        "Kendi yerleşimini kurma, ticaret yolları, loncalar ve meslekler.",
        "Uçan Balon, Buz Kızağı, Kano, Matkaplı Kazıcı ve Ağaç Biçer.",
        "56 asa, kovayla sıvı taşıma, 7 arayüz teması, gerçek dünya canlıları.")),
    ("1.0.0.3.8", "Tam Takım", (
        "Ayrı Ekipman penceresi, Alet ve İhtiyaç yuvaları.",
        "Yeni Tarz dünya görünümü ve büyük madenler.",
        "Hilelerde her ölüm sebebi için 5 kademe; Karakter renk seçici.")),
    ("1.0.0.3.9", "Kazı ve Tepe", (
        "Karolar yükselir ve alçalır: tepeler, çukurlar, kazma ve doldurma; sıvılar aşağı akar.",
        "25 maden biyomu; cevherler katlara göre dağılır, gece avcıları.",
        "11 odun ve 7 taştan yapı çeşitleri, 4x4 alan inşası, bedensel uyum, Ustalık Kitapları.")),
    ("1.0.0.4.0", "Yirmi Dört Diyar", (
        "24 biyomun her birine özel silah, zırh, büyü, aksesuar ve rün.",
        "6 kişilik çok oyunculu: şifreli ve davetli dünyalar, bilgisayar sunucusu, sürekli açık online sunucu.",
        "Işınlanma ağı, göktaşları, terk edilmiş maden ocakları, mağaralarda tepe ve çukurlar.",
        "Kıyıya vuran dalgalar, kabaran lav, her sıvıya ve karışıma kendi hareketi; Kırmızı Sıvı canı doldurur.",
        "Kışın tipi ve Tozlu Kar, yazın çölde kum fırtınası ve kum birikintisi.",
        "Her canlının kendi koşma hızı; gerçek hayvanlar sen vurmadan saldırmaz.",
        "Koş düğmesi, Normal oyun modu, Yaratıcı'da sürükleyerek biyom yerleştirme ve Sürüm Geçmişi.")),
    ("1.0.0.4.1", "Karanlık Derinlikler", (
        "Canlı madenler: ısıda parlayan Köz, suda canlanan Damla, enerjiyle güçlenen Kıvılcım.",
        "Zehirli gaz yayan Zehir Cevheri ve derin madenlerde sıcak bölgeler.",
        "Katlar arasında 36 yuva taşıyan Yük Platformu; maden arabasına takılan 25 yuvalık Yük Vagonu.",
        "Bilgisayar ve online sunucuda köy, konuşma ve ticaret pencereleri açılır.",
        "Çok oyunculuda misafirler de maden arabasına biner.")),
    ("1.0.0.4.2.0", "Kayıp Tapınaklar", (
        "8 antik tapınak: bulmaca odası, muhafız ve kilitli hazine odası.",
        "Tuzaklı sandıklar, gizli bölmeler, 7 devasa doğal yapı ve dalarak girilen 5 su altı alanı.",
        "Her biyomda 8 doğal yapı, toplam 416; yerleri her dünyada rastgele.",
        "Her biri bir işe yarayan 20 benzersiz eşya.",
        "Sefer Modu: 7 sefer türü, 36 bölge, 4 zorluk, 10 rütbe, 36 antik eser; tek başına ya da 2 kişi.",
        "Karakter ekranında 25 kişilik, 16 başlangıç eşyası ve Kullanıcı Adı; dünya kurarken 20 oynanış ayarı.")),
    ("1.0.0.4.3.0", "Dişli ve Yol", (
        "Kolay Yolculuk ile Tarım ve Doğa modları; Karakter ekranında Kadın / Erkek, yeni saç ve kıyafetler.",
        "44 odun, 31 gerçek taş, 6 yeni ağaç ve 12 mantar ağacı; ağaçlar dört mevsimde değişir.",
        "Dünyadaki bütün yapıların blokları kırınca gelir ve üretilir; Köşe Duvar, Sıva Bloğu ve 16 boya.",
        "Löpür, Tekgöz, Obur ve vurunca bölünen Pelte: 57 biyomun her birinde ayrı görünüş. Doğada Ördek ve Keçi.",
        "Çiftlikten normal oyuna: Fıçı, Otomatik Dokuma Tezgâhı, üç fıskiye, 10 balık ve 9 yemek.",
        "Devreler ve otomasyon, gelişmiş çiftçilik, takvim, özel sandıklar, 52 kamp ve 4 çeşit harita.",
        "7 madenden 98 parça ekipman, 66 büyü basma ve dört Mana İksiri; mana 500'e kadar çıkar.",
        "Yeni çanta, üst üste açılan pencereler, cam temalar ve yeni Evcil Hayvanlar penceresi.",
        "Dosyadan mod yükleme ve yapay zekâ ile mod yapma.")),
    ("1.0.0.4.4", "Kuşatma", (
        "İstilalar, yaratık yuvaları, binekler, dost canlılar ve denizler.",
        "Arenalar, zindanlar ve 49 boss, 200 canlı çeşidi, Ekosistem ve Mutasyonlu Dünya Modu.")),
    ("1.0.0.4.5", "Cila", (
        "Boyutlar Modu, Cep Boyutu ve yeni oyun modları.",
        "Daha hızlı açılış ve hareketli yükleme ekranı.")),
    ("1.0.0.4.6", "Kurucular", (
        "Koloni ve Krallık, Yaşayan Koloni ve Uzay Kolonisi modları, hepsini birleştiren Sonsuz Diyar.",
        "Bütün oyunun son kontrolü ve hızlandırma.")),
)


def split():
    """(çıkanlar yeniden eskiye, yakında gelecekler sırayla)."""
    ids = [v[0] for v in VERSIONS]
    n = ids.index(RELEASED_UPTO) + 1
    return tuple(reversed(VERSIONS[:n])), VERSIONS[n:]
