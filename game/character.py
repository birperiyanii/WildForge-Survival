"""v1.0.0.1 Karakter ekranı (kullanıcı görseli + ölçü belgesi): yeni görünüm seçenekleri ve oynanış bağları.

Kullanıcı kararları (soru kartı):
- Kişilik / Özellik: beş slottan biri seçilir ve KÜÇÜK bir bonus verir (TRAITS).
- Başlangıç Eşyası: dünya başına BİR KEZ verilir; sonradan değiştirmek yeni eşya vermez.
- Ses / Ton: oyunun ürettiği kısa konuşma sesleri (tools/make_voice.py, lisans gerektirmez).
- Karakter ekranı yalnız Duraklat'tan açılır.

Bütün yeni katmanlar oyundaki gri tonlu karakter katmanları gibi seçilen renkle boyanır (pc_* sprite'ları)."""

import math

from .items import ITEMS

# ---------------------------------------------------------------- yeni görünüm seçenekleri
BEARDS = ("none", "stubble", "short", "full", "mustache")
BEARD_NAMES = {"none": "Yok", "stubble": "Hafif Kirli", "short": "Kısa Sakal", "full": "Gür Sakal",
               "mustache": "Bıyık"}
EYE_TYPES = ("curious", "calm", "sharp", "happy")
EYE_TYPE_NAMES = {"curious": "Meraklı", "calm": "Sakin", "sharp": "Keskin", "happy": "Neşeli"}
PANTS_STYLES = ("trousers", "shorts")
TUCK = ("skirt", "long_skirt", "leggings", "baggy", "rolled")
LONG_TOPS = ("dress", "coat", "overalls", "sash")
BARE_LEGS = ("shorts", "skirt", "long_skirt", "rolled")
PANTS_NAMES = {"trousers": "Gezgin Pantolonu", "shorts": "Şort"}
POSES = ("ready", "relaxed", "lively")
POSE_NAMES = {"ready": "Ayakta / Hazır", "relaxed": "Rahat (nefes alır)", "lively": "Hareketli (yerinde sallanır)"}
VOICES = ("young", "deep", "high", "elder", "cheer")
VOICE_NAMES = {"young": "Genç Macera (Normal)", "deep": "Derin", "high": "İnce", "elder": "Yaşlı Bilge",
               "cheer": "Neşeli"}
VOICE_CLIPS = 4                                   # her ses tonu için kısa hece sayısı (voice_<ton>_<n>.wav)

# Kişilik / Özellik (kullanıcı kararı: küçük bonus). (ad, ikon, açıklama, {etki: çarpan})
TRAITS = {
    "apple": ("Tok Gözlü", "ui_ic_apple", "Açlık %10 daha yavaş azalır.", {"hunger": 0.9}),
    "sword": ("Savaşçı", "icon_steel_sword", "Vuruşların %8 daha fazla hasar verir.", {"damage": 1.08}),
    "compass": ("Kâşif", "ui_ic_compass", "Haritada çevren daha geniş açılır (+1 bölge).", {"explore": 1}),
    "bread": ("Aşçı", "icon_bread", "Yiyecekler %15 daha fazla doyurur.", {"food": 1.15}),
    "potion": ("Şifacı", "icon_health_potion", "Can %20 daha hızlı yenilenir.", {"regen": 1.2}),
}
TRAIT_ORDER = ("apple", "sword", "compass", "bread", "potion")

# Başlangıç eşyası (dünya başına bir kez): (eşya, adet)
START_ITEMS = (("explorer_compass", 1), ("fishing_rod", 1), ("bread", 3), ("torch", 3), ("bandage", 2),
               ("brush", 1))

NEW_LOOK_DEFAULTS = {"beard": "none", "eye_t": "curious", "pants": "trousers", "pose": "ready", "voice": "young",
                     "trait": "compass", "start_item": "explorer_compass"}

# v1.0.0.3.8 Renkler seçici: hazır tonlara ek olarak her renk serbestçe seçilebilir. Özel renk "<anahtar>_rgb"
# alanında "#RRGGBBAA" olarak tutulur (boş: hazır ton kullanılır). Değiştirilemez metin: varsayılan sözlük paylaşılsa da
# güvenli, kayıt ve ağ için JSON'a uygun.
RGB_KEYS = ("hair_c", "hat_c", "skin", "eyes", "shirt_c", "pants_c")
NEW_LOOK_DEFAULTS.update({k + "_rgb": "" for k in RGB_KEYS})


def register():
    if "explorer_compass" not in ITEMS:
        ITEMS["explorer_compass"] = {
            "name": "Kâşif Pusulası", "cat": "tool", "stack": 1, "price": 25, "use": "compass",
            "desc": "Kullan: doğma noktana (yatak ya da başlangıç) yönü ve uzaklığı gösterir."}


register()


# ---------------------------------------------------------------- yardımcılar
def trait_value(look, key, default=1.0):
    t = TRAITS.get((look or {}).get("trait"))
    return t[3].get(key, default) if t else default


def pose_offset(look, t, moving):
    """Duruş / Poz: yalnız dururken çizim kaydırması (piksel, 1× ölçek). Ayakta: hareketsiz; Rahat: yavaş nefes;
    Hareketli: küçük hızlı sallanma (x, y)."""
    if moving:
        return 0.0, 0.0
    p = (look or {}).get("pose", "ready")
    if p == "relaxed":
        return 0.0, round(math.sin(t * 1.7) * 0.5 + 0.5)
    if p == "lively":
        return round(math.sin(t * 3.2)), abs(round(math.sin(t * 6.4)))
    return 0.0, 0.0


def voice_clip(look, n):
    return "voice_%s_%d" % ((look or {}).get("voice", "young"), n % VOICE_CLIPS)


def parse_rgb(h):
    """"#RRGGBB" ya da "#RRGGBBAA" -> (r, g, b, a) 0..255; geçersizse None."""
    h = (h or "").strip().lstrip("#") if isinstance(h, str) else ""
    if len(h) not in (6, 8):
        return None
    try:
        v = tuple(int(h[i:i + 2], 16) for i in range(0, len(h), 2))
    except ValueError:
        return None
    return v if len(v) == 4 else v + (255,)


def look_color(look, key, palette):
    """Görünüm rengi (0..255): özel renk seçildiyse o (opaklıkla), yoksa hazır ton."""
    c = parse_rgb((look or {}).get(key + "_rgb"))
    if c is not None:
        return c
    return palette[(look or {}).get(key, 0) % len(palette)]


def player_layers(look, d, f, colors):
    """Karakter katmanları (çizim sırasıyla): [(sprite adı, renk ya da None)]. colors: (SKIN, HAIR, EYE, CLOTH).
    Renk 3 (r, g, b) ya da özel renkte 4 (r, g, b, a) bileşenlidir."""
    SKIN, HAIR, EYE, CLOTH = colors
    skin = look_color(look, "skin", SKIN)
    hair = look_color(look, "hair_c", HAIR)
    pants_c = look_color(look, "pants_c", CLOTH)
    fem = look.get("gender") == "female"                       # 1.0.0.4.3 Kadın / Erkek (v1043/look43.py)
    layers = [("pc_body%s_%s_%d" % ("f" if fem else "", d, f), skin)]
    pt = look.get("pants", "trousers")
    if pt != "trousers":
        if pt in BARE_LEGS:
            layers.append(("pc_legs_%s_%d" % (d, f), skin))
        layers += [("pc_pants_%s_%s_%d" % (pt, d, f), pants_c), ("pc_x_pants_%s_%s_%d" % (pt, d, f), None)]
    else:
        layers.append(("pc_pants_%s_%d" % (d, f), pants_c))
    if look.get("acc") == "acc_cape" and d != "up":
        layers.insert(0, ("pc_acc_cape_%s" % d, None))
    layers.append(("pc_shirt_%s_%s_%d" % (look["shirt"], d, f), look_color(look, "shirt_c", CLOTH)))
    layers.append(("pc_x_shirt_%s_%s_%d" % (look["shirt"], d, f), None))
    if pt in TUCK and look["shirt"] not in LONG_TOPS:          # üst, yeni altların içine girer: etek ve şalvar bütün görünür
        layers += [("pc_pants_%s_%s_%d" % (pt, d, f), pants_c), ("pc_x_pants_%s_%s_%d" % (pt, d, f), None)]
    layers.append(("pc_eyew_%s" % d, None))
    layers.append(("pc_eye_%s" % d, look_color(look, "eyes", EYE)))
    if fem:
        layers.append(("pc_facef_%s" % d, None))
    if d != "up":
        if look.get("eye_t", "curious") != "curious":
            layers.append(("pc_eyet_%s_%s" % (look["eye_t"], d), None))
        if look.get("beard", "none") != "none":
            layers.append(("pc_beard_%s_%s" % (look["beard"], d), hair))
    layers.append(("pc_hair_%s_%s" % (look["hair"], d), hair))
    layers.append(("pc_x_hair_%s_%s" % (look["hair"], d), None))
    if look.get("acc") in ("acc_scarf", "acc_monocle") or (look.get("acc") == "acc_cape" and d == "up"):
        layers.append(("pc_%s_%s" % (look["acc"], d), None))
    if look.get("hat") and look["hat"] != "none":
        hc = look_color(dict(look, hat_c=look.get("hat_c", 4)), "hat_c", CLOTH) if look["hat"] in ("cap", "hood") \
            else None
        layers.append(("pc_hat_%s_%s" % (look["hat"], d), hc))
    return layers


def compass_text(dx, dy):
    """Pusula metni: dx, dy karo cinsinden (y yukarı = kuzey)."""
    dist = int(round(math.hypot(dx, dy)))
    if dist <= 1:
        return "Doğma noktasındasın."
    ang = math.degrees(math.atan2(dy, dx)) % 360
    names = ("doğu", "kuzeydoğu", "kuzey", "kuzeybatı", "batı", "güneybatı", "güney", "güneydoğu")
    return "Doğma noktası: %s yönünde, %d karo." % (names[int((ang + 22.5) // 45) % 8], dist)


class CharacterMixin:
    """Kişilik bonusları, başlangıç eşyası (dünya başına bir kez), Kâşif Pusulası, rastgele görünüm."""

    def trait(self, key, default=1.0):
        return trait_value(getattr(self, "look", None), key, default)

    def use_dur42(self, idx):
        """Silah aşınması; 1.0.0.4.2 Usta kişiliğinde onda biri atlanır."""
        if self.rng.random() < self.trait("wear", 0):
            return False
        return self.inventory.use_durability(idx)

    def give_start_item(self):
        """Seçili başlangıç eşyasını bu dünyada henüz verilmediyse verir. True: verildi."""
        if getattr(self, "start_item_given", False):
            return False
        iid = self.look.get("start_item")
        n = dict(START_ITEMS).get(iid)
        if not n or iid not in ITEMS:
            return False
        self.start_item_given = True
        if not self.inventory.add(iid, n):
            p = self.player
            self.world.spawn_drop([iid, n], p.x, p.y)
        self.msg("Başlangıç eşyası: %s%s" % (ITEMS[iid]["name"], " ×%d" % n if n > 1 else ""), 2.5)
        return True

    def use_compass(self):
        from .config import TILE
        p = self.player
        sx, sy = self.respawn_point()
        self.msg(compass_text((sx - p.x) / TILE, (sy - p.y) / TILE), 3.0)
        return True

    def explore_bonus(self):
        """Kâşif: bulunulan bölgenin çevresindeki bölgeler de haritaya işlenir (yalnız bölge değişince)."""
        extra = int(self.trait("explore", 0))
        if not extra:
            return
        p = self.player
        from .config import TILE
        c = (int(p.x // TILE) >> 4, int(p.y // TILE) >> 4)
        if c == getattr(self, "_explore_last", None):
            return
        self._explore_last = c
        r = 2 + extra                                    # yüklenen bölgeler (2) + bonus
        w = getattr(self, "surface", self.world)
        if w is not self.world:                          # yeraltında yüzey haritası değişmez
            return
        w.explored.update((c[0] + dx, c[1] + dy) for dx in range(-r, r + 1) for dy in range(-r, r + 1))

    def random_look(self, rng=None):
        """Rastgele (açık) görünüm; zırh, kişilik ve başlangıç eşyası korunur."""
        import random
        from .transport import (HAIR_STYLES, SHIRT_STYLES, HATS, ACCS, SKIN_TONES, HAIR_COLORS, EYE_COLORS,
                                CLOTH_COLORS)
        r = rng or random.Random()
        lk = self.look

        def pick(opts):
            ok = [o for o in opts if self.cosmetic_unlocked(o)]
            return r.choice(ok or list(opts))
        from .v1043.look43 import GENDERS, ordered, fit_of     # 1.0.0.4.3: cinsiyet de rastgele, seçenekler ona uyanlardan
        lk["gender"] = r.choice(GENDERS)
        other = "m" if lk["gender"] == "female" else "f"

        def fits(key, opts):
            return tuple(o for o in ordered(key, opts, lk) if fit_of(key, o) != other)
        lk["hair"] = pick(fits("hair", HAIR_STYLES))
        lk["shirt"] = pick(fits("shirt", SHIRT_STYLES))
        lk["hat"] = r.choice(["none", "none", pick(HATS)])
        lk["acc"] = r.choice(["none", pick(ACCS)])
        lk["beard"] = "none" if lk["gender"] == "female" else r.choice(BEARDS)
        lk["eye_t"] = r.choice(EYE_TYPES)
        lk["pants"] = r.choice(fits("pants", PANTS_STYLES))
        for k, opts in (("skin", SKIN_TONES), ("hair_c", HAIR_COLORS), ("eyes", EYE_COLORS),
                        ("shirt_c", CLOTH_COLORS), ("pants_c", CLOTH_COLORS), ("hat_c", CLOTH_COLORS)):
            lk[k] = r.randrange(len(opts))
            lk[k + "_rgb"] = ""                          # v1.0.0.3.8: rastgele görünüm hazır tonlardan
        return lk
