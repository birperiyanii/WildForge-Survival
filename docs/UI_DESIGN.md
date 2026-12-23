# Arayüz Tasarım Sistemi — 1.0.0.3.8 (PDF v1.0.1 §5–§9)

Bu belge arayüzün bugünkü tasarım dilini, kodda nerede tanımlandığını ve kuralları anlatır. Ekran ekran görsel
listesi ve eksikler: UI_ASSET_AUDIT.md.

## Temel kural (kullanıcı kararları)
- Var olan pencerelerin özgün düzeni ve görünümü korunur; bir değişiklikte yalnız istenen parça değişir, ekranlar
  baştan çizilmez.
- Arayüzdeki her yeni parça bütün temalarda ve modlarda çizilir; koddan çizilen renkler de temaya uyar
  (1.0.0.3.8: `ui/uicolors.py`).
- Arayüz ikonları Icons Essential tarzındadır; her yeni eşya onaylı 16×16 ikon tarzında çizilir.

## Temalar ve modlar
| Ayar | Değerler | Kod |
|---|---|---|
| Arayüz teması | Klasik (varsayılan), Taş, Ahşap, Parşömen, Koyu fantastik, Kristal buz, Orman, Peritick | `ui/v1037_palette.py` `THEMES` |
| Tema modu | Klasik (temanın renkleri), Gündüz (beyaz tonlar, renk çerçevede), Gece (siyah tonlar, renk çerçevede) | `MODES` |
- 7 tema × 3 mod = 21 doku klasörü: `assets/themes/t37_<tema>_<mod>/` (her birinde 52 `ui_*` doku).
- **Peritick** 1.0.0.3.6'nın varsayılan arayüzüdür: `theme_dir` onu `assets/themes/fantezi` klasörüne bağlar
  (118 dosya, 59'u ikon; olmayan ikonlar `_icons37`'den gelir), özgün yazı renkleri ve yazı tipiyle; tema boyaması
  uygulanmaz.
- Seçim: Ayarlar > Görünüm > Arayüz teması / Tema modu (`ui/frontend.py`); uygulama `set_ui_theme37`
  (`ui/sprites.py`) ve `apply_palette` (`ui/theme.py`). Tema değişince ekranlar yeniden kurulur, oyun sürer.
- Doku arama sırası (`ui_path`): arayüz paketi modu → seçili tema klasörü → (yalnız `ui_ic_*`)
  `assets/themes/_icons37` → `assets/sprites`.
- Tema dokuları `tools/make_v1037_themes.py` ile klasik dokuların renk dönüşümünden üretilir. Kurallar
  (`v1037_palette.py`): saf siyah dış hat yok, yumuşak köşe, hafif gölge, iki kademeli üst parlaklık, yumuşak
  kontrast; yazı rengi zeminin parlaklığına göre kendiliğinden koyu ya da açık.
- 1.0.0.3.8: dosyası olmayan, koddan çizilen çerçeve/dolgu/yazı renkleri `uicolors.tc()` ile her tema için
  çıkarılan 3×4 renk dönüşümünden geçer (Günlük, İnşa, Sağlık, Harita, Karakter, Renkler çerçeveleri).

## Renkler
`ui/theme.py` tema rengini yerinde değiştirilen ortak nesneler kullanır: `CREAM` (yazı), `MUTED` (ikincil yazı),
`GOLD` (vurgu, başlık), `BTN_TXT`, `TITLE_TXT`, `BANNER_TXT`. Durum renkleri arayüz metinlerinde sabittir:
yeşil `88ee88` (sağlandı/açık), kırmızı `ff9a88` / `ff8a70` (eksik/uyarı), altın `f0c860` (bilgi), mor `c89cff`
(gizli). Oyun dünyasının üstündeki yazılar temadan bağımsız açık renk + koyu gölgedir (`HUD_CREAM`).

## Yazı tipleri (`assets/fonts`)
Başlık: Bitter ExtraBold (`TITLE_FONT`, 2 px dış hatlı). Gövde: temalarda Fira Sans Bold, Peritick'te Fira Sans
SemiBold (`set_regular_font`). Lisanslar `OFL-*.txt`.

## Düğmeler
`IconButton` (`ui/theme.py`): simge + yazı, `kind` ile görünüm.
| kind | Doku (normal / basılı) | Kullanım |
|---|---|---|
| wood | `ui_btn_wood` / `_down` | genel |
| green | `ui_btn` / `ui_btn_down` | onay, olumlu |
| red | `ui_btn_red` / `_down` | kapat, sil, iptal |
| gold | `ui_btn_gold` / `_down` | satış, öne çıkan |
| sel | `ui_btn_sel` | seçili sekme |
| round, square, act | `ui_round*`, `ui_square` | HUD düğmeleri |
Durumlar: **normal**, **basılı** (`_down` dokusu), **seçili** (`sel`/yeşil), **devre dışı** (gri boyama, soluk yazı),
**fare üstünde** (masaüstünde vurgu, `set_hover`), **başarılı / hatalı** (`flash("success"|"error")`, kısa yeşil
ya da kırmızı parlama). Duraklatma menüsü kendi düğmesini kullanır (`PButton`, `ui_pbtn_*`). Gösterim biçimi
Ayarlar'dan: yalnız simge / simge + yazı / yalnız yazı (`set_show`).

## Pencereler
- **Ortak yan panel** (`ui/sidepanel.py`, `SidePanel`): üstte başlık; sağ üstte arama kutusu (`ui_input`, büyüteç)
  ve küçük kırmızı Kapat (46 dp); solda simgeli sekmeler; sağda kayan içerik. Arama bütün sekmelerdeki
  `search_text` satırlarını süzer. Kullananlar: Ayarlar, Market, Modlar, Topluluk, Yerleşim, Kayıtlar, Büyü Kitabı,
  Uzmanlık, Ekipman Tezgâhı, Gerçekliği Değiştir, Savaş Kontrolleri.
- **Ahşap/parşömen pencereler** (`BasePanel`, `RefPanel`, `WoodModal`): envanter, sandık, üretim, harita,
  günlük, sağlık, duraklatma; zemin `ui_panel_wood`, `ui_parchment`, `ui_pause_frame`, `ui_pause_inset`.
- **Referans ölçülü pencereler** (Karakter, Renkler, Yaratıcı): 1280×720 referansta çizilir ve `k = min(W/1280,
  H/720) × ui_k()` ile ölçeklenir.
- Kapat her pencerede sağ üstte (Karakter'de sol üstte, kullanıcı görseline göre).

## Ölçek ve mobil uyum
- `normalize_density` (`main.py`): yoğunluk, ekran en az ~410–430 dp yükseklik ve 740–760 dp genişlik gösterecek
  biçimde ayarlanır (küçük telefon ve 4:3 tablet).
- Ayarlar > Arayüz boyutu (`ui_scale`, %70–%140); tam ekran tasarımlarda `ui_k()` en çok 1,0'da kırpılır.
- Esc / Android geri tuşu oyunda önce açık pencereyi kapatır, yoksa inşayı bırakır, o da yoksa Duraklat menüsünü
  açar (`main.py` `_kdown`); yazı kutusu odaktayken önce klavye kapanır. Yatay ekran korunur.
- Tuş Yerleşimi düzenleyicisi (`ui/hud2.py` `LayoutEditor`): HUD parçaları taşınır ve boyutlanır; 1.0.0.3.8'de
  ortadaki hedef yazısı da taşınır, büyütülür/küçültülür ve gizlenir.

## HUD göstergeleri
6 bar stili (`ui/v1037_bars.py`, varsayılan 3 "Simge sırası"), 11×11 kalın hatlı can/açlık/su/enerji/mana/yıldız ve
hava baloncuğu simgeleri (`assets/hud37`). Sağlık durumu düğmesi taşınır, boyutlanır, simgeye küçülür.

## 1.0.0.3.8'de eklenen tasarım parçaları
- **Renkler** seçici (`ui/colorpicker.py`, `RenkSecici`, `RenklerPanel`): Izgara (18×16), Spektrum, Kaydırıcı
  (K/Y/M ve HEX) sekmeleri, önizleme ve opaklık, 12 kayıtlı renk, damlalık.
- **Karakter** ekranı (`ui/panels5.py`, `CharacterPanel`): dikey Kafa / Kıyafet / Aksesuar sekmeleri, gömülü Renkler.
- Harita renkleri ve Yaratıcı blokları seçili doku paketine uyar; Yaratıcı penceresi diğer pencerelerle aynı düzende.
- Olay yazıları Ayarlar > Arayüz'den açılıp kapatılır.

## Bilinen sapmalar
- Topluluk/Yerleşim haritaları (`ui/v1037.py` `MapView`) sabit koyu yeşil zeminle çizilir, temaya uymaz.
- Uzmanlık ağacı ve kategori düğmeleri ikonsuzdur (`_btn("", …)`).
- Renk seçicinin damlalık ikonu (`ui_ic_dropper`) Icons Essential klasöründe yok; temalarda özgün ikon görünür.
