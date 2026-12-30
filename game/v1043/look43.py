"""1.0.0.4.3 karakter görünümü (kullanıcı 2026-12-29 00:01-00:02): Kadın / Erkek, ikisine de açık yeni saç ve kıyafetler.

Kadın bedeni aynı 16x24 karaktere oturur; bütün kıyafet, zırh ve pelerin katmanları shape() ile bele göre daralır, bu yüzden
her parça iki bedene de uyar ve ayrı çizim gerekmez."""

GENDERS = ("male", "female")
GENDER_NAMES = {"male": "Erkek", "female": "Kadın"}
HAIR43 = {"ponytail": ("At Kuyruğu", "f"), "bob": ("Küt Saç", "f"), "wavy": ("Dalgalı Uzun", "f"), "twin": ("İki Örgü", "f"),
          "curly": ("Kıvırcık Kabarık", "f"), "bangs": ("Kâküllü Uzun", "f"), "crown": ("Taç Örgü", "f"),
          "fade": ("Yanları Kısa", "m"), "slick": ("Geriye Taranmış", "m"), "mohawk": ("Mohikan", "m"), "curls": ("Kısa Kıvırcık", "m"),
          "manbun": ("Tepe Topuzu", "m"), "fringe": ("Perçemli", "m"), "side": ("Yana Taranmış", "m")}
SHIRT43 = {"dress": ("Elbise", "f"), "blouse": ("Bluz", "f"), "cardigan": ("Hırka", "f"), "sash": ("Kuşaklı Üst", "f"),
           "button": ("Gömlek", "m"), "hoodie": ("Kapüşonlu", "m"), "overalls": ("Tulum", "m"), "coat": ("Uzun Palto", "m")}
PANTS43 = {"skirt": ("Etek", "f"), "long_skirt": ("Uzun Etek", "f"), "leggings": ("Tayt", "f"),
           "baggy": ("Şalvar", "m"), "rolled": ("Kıvrık Paça", "m")}
BARE = ("shorts", "skirt", "long_skirt", "rolled")         # altında bacak çizilen
# eski seçeneklerin hangi cinsiyette önce sıralandığı ("": ortak)
OLD_FIT = {"long": "f", "braid": "f", "tied": "f", "bald": "m", "spiky": "m"}
UNDER_LEGS = {"dress": "blouse", "coat": "jacket", "overalls": "button"}          # pantolon zırhı üstündeyken kısa hâli
SETS43B = ("storm", "tide", "nomad", "polar", "jungle", "wyrm", "cloth", "leather")
CAPES = ("wool_cape", "desert_cloak", "wind_cape", "petal_cape")


def fit_of(key, v):
    for t in (HAIR43, SHIRT43, PANTS43):
        if v in t:
            return t[v][1]
    return OLD_FIT.get(v, "") if key == "hair" else ""


def ordered(key, opts, look):
    """Seçilen cinsiyete uyanlar önce, sonra ortaklar, sonra ötekiler; hiçbiri kapalı değildir."""
    me = "f" if (look or {}).get("gender") == "female" else "m"
    rank = {me: 0, "": 1}
    return tuple(sorted(opts, key=lambda v: rank.get(fit_of(key, v), 2)))


# ---------------------------------------------------------------- kadın bedenine oturtma
_FRONT = {4: 3, 5: 4, 6: 6, 7: 7, 8: 8, 9: 9, 10: 11, 11: 12}              # yeni sütun -> eski (kollu satır)
_SHOULDER = {4: 3, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 10, 11: 12}
_SIDE = {5: 4, 6: 6, 7: 7, 8: 8, 9: 9, 10: 11}
_CHEST = {4: 4, 5: 5, 6: 6, 7: 7, 8: 8, 9: 9, 10: 11}


def shape(b, w, h, y0, d, skin=False):
    """RGBA baytları (ilk satır üstte, 16 geniş) kadın bedenine göre daralır. y0: bedenin tuvaldeki üst boşluğu."""
    out = bytearray(b)
    for y in range(10, 18):
        r = (y + y0) * w * 4
        if r + w * 4 > len(b):
            break
        row = b[r:r + w * 4]
        if d in ("down", "up"):
            if y == 10:
                m = {4: 3, 11: 12} if row[3 * 4 + 3] or row[12 * 4 + 3] else None
                if m:
                    for n, o in m.items():
                        if row[o * 4 + 3]:
                            out[r + n * 4:r + n * 4 + 4] = row[o * 4:o * 4 + 4]
                            out[r + o * 4:r + o * 4 + 4] = b"\0\0\0\0"
                continue
            if y >= 16:
                for n, o in ((4, 3), (11, 12)):              # yürüyen kol
                    if skin and row[o * 4 + 3]:
                        out[r + n * 4:r + n * 4 + 4] = row[o * 4:o * 4 + 4]
                        out[r + o * 4:r + o * 4 + 4] = b"\0\0\0\0"
                continue
            m = _SHOULDER if y < 13 else _FRONT
        else:
            if y == 10 or y >= 16 or skin:
                continue
            m = _CHEST if y in (12, 13) else _SIDE
            if d == "right":
                m = {15 - n: 15 - o for n, o in m.items()}
        for x in range(2, 14):
            o = m.get(x)
            out[r + x * 4:r + x * 4 + 4] = row[o * 4:o * 4 + 4] if o is not None else b"\0\0\0\0"
    return out


def register():
    from .. import transport as T, character as C
    if "ponytail" in T.HAIR_STYLES:
        return
    T.HAIR_STYLES += tuple(HAIR43)
    T.HAIR_NAMES.update({k: v[0] for k, v in HAIR43.items()})
    T.SHIRT_STYLES += tuple(SHIRT43)
    T.SHIRT_NAMES.update({k: v[0] for k, v in SHIRT43.items()})
    C.PANTS_STYLES += tuple(PANTS43)
    C.PANTS_NAMES.update({k: v[0] for k, v in PANTS43.items()})
    T.FREE_COSMETICS |= set(HAIR43) | set(SHIRT43)
    T.DEFAULT_LOOK.setdefault("gender", "male")


register()
