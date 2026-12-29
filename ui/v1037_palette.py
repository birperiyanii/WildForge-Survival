"""v1.0.0.3.7 arayüz temaları (kullanıcı kararları, 2026-12-22).

7 tema × 3 mod = 21 görünüm. Mod: Klasik (temanın kendi renkleri), Gündüz (beyaz tonları, temanın rengi çerçevede
ve butonlarda), Gece (siyah tonları, temanın rengi çerçevede ve butonlarda). Varsayılan: Klasik tema, Klasik mod.
Kurallar: saf siyah dış hat yok (dış hat parçanın kendi renginin koyu tonu), yumuşak köşe, hafif gölge, iki kademeli
üst parlaklık, yumuşak kontrast. Yazı rengi zeminin parlaklığına göre kendiliğinden koyu ya da açık olur.
Bu dosya Kivy'ye bağlı değildir: doku üreticisi (tools/make_v1037_themes.py) ve oyun aynı renkleri kullanır."""

THEMES = [("liquid", "Liquid Glass"), ("klasik", "Klasik"), ("tas", "Taş"), ("ahsap", "Ahşap"), ("parsomen", "Parşömen"),
          ("koyu", "Koyu fantastik"), ("kristal", "Kristal buz"), ("orman", "Orman"), ("peritick", "Peritick")]
# v1.0.0.3.7 (kullanıcı isteği): "Peritick" arayüzün temasız özgün hâlidir: özgün dokular, renkler ve yazı tipi
PERITICK = "peritick"
MODES = [("klasik", "Klasik"), ("gunduz", "Gündüz"), ("gece", "Gece")]
DEFAULT_THEME, DEFAULT_MODE = "klasik", "klasik"
LIQUID = "liquid"                     # 1.0.0.4.3: varsayılan tema; öteki temaların da cam sürümü var (glass=True)

# o, çerçeve, çerçeve açık, çerçeve koyu, iç, iç açık, buton, buton açık, buton koyu, seçili, yazı, vurgu
_BASE = {
    "liquid": ((10, 14, 24), (64, 78, 102), (150, 170, 200), (30, 38, 54), (34, 42, 58), (52, 62, 82),
               (112, 130, 160), (170, 188, 214), (52, 64, 88), (58, 160, 255), (240, 246, 255), (214, 70, 74)),
    "klasik": ((0, 0, 0), (198, 198, 198), (255, 255, 255), (85, 85, 85), (160, 160, 160), (139, 139, 139),
               (198, 198, 198), (255, 255, 255), (85, 85, 85), (120, 170, 90), (60, 60, 60), (190, 60, 60)),
    "tas": ((18, 18, 22), (110, 112, 120), (150, 152, 160), (70, 72, 80), (52, 54, 62), (70, 72, 82),
            (96, 98, 108), (130, 132, 142), (66, 68, 76), (200, 150, 60), (225, 225, 230), (190, 60, 60)),
    "ahsap": ((30, 18, 10), (128, 78, 42), (170, 112, 64), (84, 48, 24), (96, 64, 40), (86, 60, 40),
              (150, 96, 52), (190, 130, 76), (100, 60, 30), (230, 170, 60), (250, 235, 210), (180, 60, 40)),
    "parsomen": ((60, 40, 24), (200, 170, 120), (232, 210, 166), (150, 120, 80), (236, 220, 182), (214, 194, 150),
                 (186, 150, 100), (220, 190, 140), (140, 110, 70), (120, 160, 90), (90, 60, 40), (170, 70, 50)),
    "koyu": ((10, 8, 16), (44, 34, 60), (70, 58, 92), (28, 20, 40), (22, 18, 32), (40, 32, 56),
             (60, 48, 84), (90, 76, 120), (36, 28, 54), (200, 160, 60), (230, 220, 250), (170, 50, 80)),
    "kristal": ((12, 30, 50), (80, 150, 200), (160, 220, 250), (40, 90, 140), (26, 52, 80), (44, 84, 120),
                (70, 140, 190), (140, 210, 245), (40, 90, 140), (250, 200, 80), (230, 245, 255), (80, 120, 200)),
    "orman": ((16, 30, 14), (70, 120, 50), (110, 166, 72), (40, 80, 30), (36, 56, 30), (54, 82, 44),
              (96, 150, 64), (140, 196, 96), (54, 96, 40), (230, 200, 80), (235, 245, 220), (170, 70, 50)),
}
RED, BLUE, GREEN = (196, 80, 70), (80, 140, 200), (110, 170, 80)


def mix(a, b, t):
    return tuple(int(round(a[i] * (1 - t) + b[i] * t)) for i in range(3))


def lum(c):
    return (c[0] * 299 + c[1] * 587 + c[2] * 114) / 1000.0


def text_on(bg):
    """Zeminin üstündeki yazı rengi: açık zeminde koyu, koyu zeminde açık."""
    return (45, 38, 32) if lum(bg) > 150 else (250, 242, 228)


def sub_of(inner):
    """Panel içindeki alt kutular (bilgi kutusu, satır, yuva): gündüzde iç'ten %8 koyu, gecede %7 açık."""
    return mix(inner, (0, 0, 0), 0.08) if lum(inner) > 128 else mix(inner, (255, 255, 255), 0.07)


def palette(theme=DEFAULT_THEME, mode=DEFAULT_MODE, glass=False):
    o, fr, frl, frd, inner, innerl, btn, btnl, btnd, sel, txt, acc = _BASE.get(theme, _BASE[DEFAULT_THEME])
    if mode == "gunduz":
        fr = mix((214, 214, 220), btn, 0.16)
        inner = mix((240, 240, 244), btn, 0.055)
        ol = mix(btn, (0, 0, 0), 0.35)
    elif mode == "gece":
        fr = mix((46, 46, 52), btn, 0.16)
        inner = mix((20, 20, 24), btn, 0.06)
        ol = mix(btn, (0, 0, 0), 0.2)
    else:
        inner = mix(inner, (255, 255, 255), 0.1)
        ol = mix(fr, (0, 0, 0), 0.55)
    p = {"theme": theme, "mode": mode, "fr": fr, "inner": inner, "sub": sub_of(inner), "btn": btn, "sel": sel,
         "ol": ol, "red": RED, "blue": BLUE, "green": sel, "gold": sel, "acc": acc}
    # "green" = seçili / açık / onay rolü: temanın vurgu rengi (kullanıcı kuralı: seçili seçenek vurgu renginde)
    if glass or theme == LIQUID:
        glass_tones(p, theme, mode, inner, btn)
        inner, btn, fr = p["inner"], p["btn"], p["fr"]
    p["txt"] = text_on(inner)
    p["title"] = text_on(fr)
    p["muted"] = mix(p["txt"], inner, 0.3)
    p["btn_txt"] = text_on(btn)
    # başlık vurgusu: koyu zeminde temanın seçili rengi (açık), açık zeminde onun koyu tonu
    p["banner"] = mix(fr, (0, 0, 0), 0.3) if lum(fr) > 128 else mix(fr, (255, 255, 255), 0.1)
    p["banner_txt"] = mix(sel, (255, 255, 255), 0.45) if lum(p["banner"]) <= 150 else mix(sel, (0, 0, 0), 0.5)
    p["banner_g"] = p["banner"]
    p["accent_txt"] = mix(sel, (255, 255, 255), 0.25) if lum(inner) <= 150 else mix(sel, (0, 0, 0), 0.45)
    return p


def glass_tones(p, theme, mode, inner, btn):
    """1.0.0.4.3 cam tonları: renkler yarı saydamdır (arkadaki görüntü merceğe girer). Yazı, tonun parlaklığına göre seçilir;
    ton gücü (pa, sa, ba...) her arka planda okunacak kadardır."""
    b = _BASE["ahsap"][6] if theme == PERITICK else btn
    if mode == "gunduz":
        # aydınlık, gök rengi cam; açık renk yazılar (pencerelerin çoğunda sabit) her yerinde okunur
        pan = mix((92, 124, 166), b, 0.05 if theme == LIQUID else 0.24)
        if lum(pan) > 128:
            pan = mix(pan, (0, 0, 0), 1 - 128.0 / lum(pan))
        g = {"panel": pan, "pa": 0.62, "sub": mix(pan, (20, 34, 60), 0.30), "sa": 0.42, "well": mix(pan, (14, 26, 50), 0.52), "wa": 0.40,
             "btn": mix(mix((150, 184, 226), b, 0.10 if theme == LIQUID else 0.35), (0, 0, 0), 0.12), "ba": 0.66, "ra": 0.42}
    elif mode == "gece":
        pan = mix((8, 10, 16), b, 0.05 if theme == LIQUID else 0.12)
        g = {"panel": pan, "pa": 0.68, "sub": mix(pan, (255, 255, 255), 0.12), "sa": 0.40, "well": (0, 0, 0), "wa": 0.42,
             "btn": mix((40, 46, 60), b, 0.22), "ba": 0.70, "ra": 0.46}
    else:
        light = lum(inner) > 150
        pan = mix(inner, (0, 0, 0), 1 - 112.0 / lum(inner)) if light else mix(inner, (0, 0, 0), 0.15)
        g = {"panel": pan, "pa": 0.60 if light else 0.50, "sub": mix(pan, (0, 0, 0), 0.25) if light else mix(pan, (255, 255, 255), 0.18),
             "sa": 0.36, "well": mix(pan, (20, 26, 40), 0.6), "wa": 0.36, "btn": b, "ba": 0.62, "ra": 0.40}
    if lum(g["btn"]) > 146:                        # düğme yazısı açık kalsın
        g["btn"] = mix(g["btn"], (0, 0, 0), 1 - 146.0 / lum(g["btn"]))
    p["glass"] = g
    p["inner"], p["sub"], p["fr"], p["btn"] = g["panel"], g["sub"], g["panel"], g["btn"]


def glass_dir(theme, mode):
    return "c43_%s_%s" % (theme, mode)


def theme_dir(theme, mode, glass=False):
    if glass or theme == LIQUID:
        return glass_dir(theme, mode)
    if theme == PERITICK:
        return "fantezi"                     # 3.6.n varsayılan arayüzü (özgün dokular)
    return "t37_%s_%s" % (theme, mode)
