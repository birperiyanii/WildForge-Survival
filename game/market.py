"""v0.5.1 sikke marketi: oyunun kendi sikkesiyle (köy ticareti ve görevlerden kazanılır) eşya ve görünüm alınır.
Gerçek para yoktur. Hem oyun içinde (Duraklat > Market) hem ana menüden (bir kayıtlı dünya seçilerek) açılır;
ana menüde alışveriş kayıt dosyasındaki envantere doğrudan yazılır."""

from .items import ITEMS
from .inventory import Inventory

# (eşya, adet, fiyat, kategori)
CATALOG = [
    ("axe", 1, 18, "Aletler"), ("pickaxe", 1, 20, "Aletler"), ("fishing_rod", 1, 15, "Aletler"),
    ("hoe", 1, 15, "Aletler"), ("watering_can", 1, 15, "Aletler"), ("shovel", 1, 15, "Aletler"),
    ("brush", 1, 18, "Aletler"),
    ("bread", 3, 18, "Yiyecek"), ("cooked_meat", 3, 18, "Yiyecek"), ("vegetable_soup", 2, 20, "Yiyecek"),
    ("health_potion", 1, 40, "Yiyecek"),
    ("seed_wheat", 5, 8, "Tohum"), ("seed_carrot", 5, 8, "Tohum"), ("seed_tomato", 5, 8, "Tohum"),
    ("seed_strawberry", 5, 10, "Tohum"), ("seed_pumpkin", 3, 10, "Tohum"), ("compost", 5, 12, "Tohum"),
    ("wood", 20, 15, "Malzeme"), ("stone", 20, 15, "Malzeme"), ("rope", 3, 10, "Malzeme"),
    ("cloth", 2, 14, "Malzeme"), ("torch", 5, 12, "Malzeme"), ("iron_ingot", 2, 28, "Malzeme"),
    ("camp_kit", 1, 50, "Keşif"), ("raft", 1, 35, "Keşif"), ("saddle", 1, 70, "Keşif"),
    ("pet_treat", 5, 25, "Keşif"), ("worm_bait", 10, 8, "Keşif"),
]
# görünüm kilitleri (Karakter paneli)
COSMETICS = [("hat_straw", "Hasır Şapka", 30), ("acc_scarf", "Atkı", 40), ("hat_sailor", "Denizci Şapkası", 60),
             ("hat_fisher", "Balıkçı Şapkası", 60), ("acc_cape", "Pelerin", 90), ("noble", "Soylu Giysi", 120)]
CATS = ("Tümü", "Aletler", "Yiyecek", "Tohum", "Malzeme", "Keşif", "Görünüm")


def catalog():
    return [c for c in CATALOG if c[0] in ITEMS]


class Wallet:
    """Bir envanter (ve görünüm kümesi) üzerinde alışveriş. Oyunda Game'in kendi nesneleri, ana menüde
    kayıttan kurulan geçici nesneler kullanılır."""

    def __init__(self, inventory, cosmetics):
        self.inv = inventory
        self.cosmetics = cosmetics

    def coins(self):
        return self.inv.count("coin")

    def buy(self, item, n, price):
        if self.coins() < price:
            return "Yeterli sikke yok (%d gerekli)." % price
        if self.inv.space_for(item) < n:
            return "Çantada yer yok."
        self.inv.remove("coin", price)
        left = self.inv.add(item, n)
        return "%s x%d alındı." % (ITEMS[item]["name"], n - left)

    def buy_cosmetic(self, key, name, price):
        if key in self.cosmetics:
            return "%s zaten açık." % name
        if self.coins() < price:
            return "Yeterli sikke yok (%d gerekli)." % price
        self.inv.remove("coin", price)
        self.cosmetics.add(key)
        return "%s görünümü açıldı (Duraklat > Karakter)." % name


def wallet_from_save(data, inv_size):
    inv = Inventory(inv_size)
    inv.load_list(data.get("inventory", []))
    prog = (data.get("v050") or {}).get("progress") or {}
    return Wallet(inv, set(prog.get("cosmetics") or []))


def write_wallet(data, w):
    data["inventory"] = w.inv.to_list()
    v = data.setdefault("v050", {})
    p = v.setdefault("progress", {})
    p["cosmetics"] = sorted(w.cosmetics)
