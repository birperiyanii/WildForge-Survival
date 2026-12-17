"""v1.1.1 Öğretici mod (kullanıcı kararı 2026-12-17: adım adım görevler).
Ayarlar > Genel > Öğretici mod açıkken ekranın üstünde sıradaki görev, kısa ipucu ve ilerleme görünür; ilgili
en yakın nesnenin üstünde zıplayan bir ok belirir. Tamamlanan adımlar profilde (ayarlar) saklanır; "Öğreticiyi
baştan başlat" sıfırlar. Yaratıcı ve Barışçıl dışı bütün modlarda çalışır (Barışçıl'da da çalışır)."""
from .config import TILE


def _count(g, *items):
    return sum(g.inventory.count(i) for i in items)


def _near_obj(g, kind, r=10):
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            o = g.world.obj_at(x, y)
            if o is not None and o["kind"] == kind:
                return True
    return False


STEPS = (
    {"id": "wood", "text": "Odun topla", "hint": "Bir ağaca yaklaş ve Vur / Topla'ya bas.", "goal": 3,
     "prog": lambda g: _count(g, "wood"), "targets": ("tree", "log", "stump")},
    {"id": "stone", "text": "Taş topla", "hint": "Yerdeki çakıl taşlarını topla ya da kayaya vur.", "goal": 3,
     "prog": lambda g: _count(g, "stone"), "targets": ("pebble", "rock")},
    {"id": "fiber", "text": "Bitki lifi topla", "hint": "Uzun otlardan ve çalılardan lif çıkar.", "goal": 3,
     "prog": lambda g: _count(g, "fiber"), "targets": ("tall_grass", "bush")},
    {"id": "workbench", "text": "Çalışma tezgâhı kur", "hint": "Çanta > Üretim'den tezgâhı yap, sonra İnşa Et ile "
                                                             "yerleştir.", "goal": 1,
     "prog": lambda g: 1 if _near_obj(g, "workbench") else 0, "targets": ()},
    {"id": "axe", "text": "Balta yap", "hint": "Tezgâhın yanında Üretim'i aç: Balta.", "goal": 1,
     "prog": lambda g: _count(g, "axe"), "targets": ("workbench",)},
    {"id": "campfire", "text": "Kamp ateşi yak", "hint": "Kamp ateşini yerleştir; geceleri ısıtır ve aydınlatır.",
     "goal": 1, "prog": lambda g: 1 if _near_obj(g, "campfire") else 0, "targets": ()},
    {"id": "food", "text": "Yiyecek bul", "hint": "Meyve topla ya da bir hayvan avlayıp etini ateşte pişir.",
     "goal": 3, "prog": lambda g: _count(g, "berry", "cooked_meat", "cooked_fish", "raw_meat"),
     "targets": ("bush",)},
    {"id": "shelter", "text": "Barınak kur", "hint": "Duvarlar ve bir kapıyla etrafını çevir; çatı ekle.",
     "goal": 1, "prog": lambda g: 1 if g.shelter.get("sheltered") else 0, "targets": ()},
    {"id": "bed", "text": "Yatak yap", "hint": "Yatak doğma noktan olur; geceyi uyuyarak geçirebilirsin.", "goal": 1,
     "prog": lambda g: 1 if _near_obj(g, "bed") else 0, "targets": ()},
)


def current(done):
    for s in STEPS:
        if s["id"] not in done:
            return s
    return None


def target_point(g, step, r=14):
    """Adımın hedef türündeki en yakın nesnenin dünya konumu (ok için) ya da None."""
    kinds = step.get("targets") or ()
    if not kinds:
        return None
    p = g.player
    tx, ty = int(p.x // TILE), int(p.y // TILE)
    best, bd = None, None
    for y in range(ty - r, ty + r + 1):
        for x in range(tx - r, tx + r + 1):
            o = g.world.obj_at(x, y)
            if o is not None and o["kind"] in kinds:
                d = (x - tx) ** 2 + (y - ty) ** 2
                if bd is None or d < bd:
                    best, bd = ((x + 0.5) * TILE, (y + 0.5) * TILE), d
    return best
