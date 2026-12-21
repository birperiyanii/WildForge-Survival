"""v1.0.0.3.5 basit vinç (PDF §4.3 yeraltı ulaşım araçları: "basit vinçler", "dikey geçiş sistemleri").

Mevcut ulaşım: maden arabası + raylar (underground_play.start_ride / _update_ride), asansör (use_elevator, katman
seçmeli, iniş noktasına kendi asansörünü kurar), doğal çukurlar ve tırmanma ipleri (cave_hole / cave_up). Bunlar
yeniden yazılmaz. Vinç, bunların arasındaki boşluğu doldurur:

  * Katman vinci: yalnızca BİR ÜST ya da BİR ALT katmana (keşfedilmiş olmalı) oyuncuyu ve sepetindeki yükü indirir /
    çıkarır. Asansörden ucuzdur, ama tek katman gider ve yük taşır. Varışta karşı tarafa bir vinç kurulur (asansörle
    aynı mantık), sepet içeriği oraya aktarılır.
  * Yükseklik vinci (yüzeyde ya da mağarada): önündeki uçurum / dağ / kaya duvarı gibi geçilemeyen 1-2 karoluk engelin
    öbür yanına (en çok 3 karo) oyuncuyu ya da yükü aktarır.

Elektrik, motor ya da otomasyon yoktur: el çıkrığıyla çalışır, kullanıldıkça halatı aşınır ve iple onarılır. Düşme
hasarı yoktur; varış noktası kapalıysa işlem başlamaz (haksız ölüm yok). Bütün mantık saftır; eşya/tarif kaydı ve
dünya nesnesi kaydı içe aktarmada yapılır (register)."""

from .biomes import CLIFF, MOUNTAIN, PEAK, CAVE_WALL, ANCIENT_WALL, RUBBLE, LAVA, WATER, DEEP

CRANE = "crane"
LAYER_LIFT_TIME = 3.5          # bir katman iniş/çıkış süresi (sn)
HEIGHT_LIFT_TIME = 2.0         # engel üstünden aktarma süresi (sn)
BOOM_REACH = 3                 # yükseklik vincinin kol uzunluğu (karo)
BASKET_SLOTS = 6               # sepette taşınabilen istif sayısı
MAX_WEAR = 40                  # bu kadar kullanımdan sonra halat kopmaz ama vinç durur: onarım gerekir
REPAIR_ROPES = 2               # onarım için ip
REPAIR_AMOUNT = 20             # bir onarımın giderdiği aşınma
MAX_DEPTH = 5
HIGH = (CLIFF, MOUNTAIN, PEAK, CAVE_WALL, ANCIENT_WALL, RUBBLE)     # vincin üstünden aşılabilen engeller
NO_LAND = (LAVA, WATER, DEEP)  # vinç asla buraya indirmez

ITEM = {"name": "Basit Vinç", "cat": "placeable", "stack": 2, "place": CRANE, "sub": "transport", "value": 30,
        "desc": "El çıkrıklı vinç. Bir üst ya da alt katmana yükle birlikte iner/çıkar; yüzeyde uçurumların öbür "
                "yanına aktarır. Halatı aşınınca iple onarılır."}
RECIPE = {"id": "crane", "out": CRANE, "n": 1, "needs": {"wood": 12, "rope": 4, "iron_ingot": 2, "stone": 6},
          "station": "workbench", "time": 4.0}


def register():
    """Vinç eşyasını, tarifini ve dünya nesnesini kaydeder (bir kez)."""
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    from . import world as W
    if CRANE not in ITEMS:
        ITEMS[CRANE] = dict(ITEM)
    if "crane" not in RECIPE_BY_ID:
        r = dict(RECIPE, needs=dict(RECIPE["needs"]))
        RECIPES.append(r)
        RECIPE_BY_ID[r["id"]] = r
    W.OBJ_SPECS.setdefault(CRANE, {"hp": 18, "block": True})
    W.STRUCTURES.add(CRANE)


# ================================================================== durum
def ensure_data(obj):
    """Vinç nesnesinin veri alanını hazırlar (eski kayıtlar için varsayılanlar)."""
    d = obj.setdefault("data", {})
    d.setdefault("wear", 0)
    d.setdefault("basket", [])
    return d


def wear_frac(obj):
    return min(1.0, ensure_data(obj)["wear"] / float(MAX_WEAR))


def usable(obj):
    return ensure_data(obj)["wear"] < MAX_WEAR


def repair(obj, ropes_available):
    """İple onarım. Dönüş: (harcanan ip, mesaj)."""
    d = ensure_data(obj)
    if d["wear"] <= 0:
        return 0, "Vincin halatı sağlam."
    if ropes_available < REPAIR_ROPES:
        return 0, "Onarım için %d ip gerekli." % REPAIR_ROPES
    d["wear"] = max(0, d["wear"] - REPAIR_AMOUNT)
    return REPAIR_ROPES, "Vinç halatı onarıldı (aşınma %%%d)." % int(wear_frac(obj) * 100)


# ================================================================== sepet
def basket_count(obj):
    return sum(n for _, n in ensure_data(obj)["basket"])


def basket_add(obj, item, n, stack_of=lambda i: 50):
    """Sepete eşya koyar; mevcut istifleri doldurur, yer kalmazsa yeni istif açar. Dönüş: konulan miktar."""
    d = ensure_data(obj)
    put = 0
    mx = max(1, int(stack_of(item)))
    for row in d["basket"]:
        if row[0] == item and row[1] < mx and n > 0:
            k = min(n, mx - row[1])
            row[1] += k
            n -= k
            put += k
    while n > 0 and len(d["basket"]) < BASKET_SLOTS:
        k = min(n, mx)
        d["basket"].append([item, k])
        n -= k
        put += k
    return put


def basket_take_all(obj):
    """Sepeti boşaltır. Dönüş: {eşya: miktar}."""
    d = ensure_data(obj)
    out = {}
    for item, n in d["basket"]:
        out[item] = out.get(item, 0) + n
    d["basket"] = []
    return out


def transfer_basket(src, dst, stack_of=lambda i: 50):
    """Sepeti varış vincine aktarır; sığmayan kısım kaynakta kalır (eşya kaybolmaz). Dönüş: aktarılan toplam."""
    moved = 0
    rest = []
    for item, n in ensure_data(src)["basket"]:
        k = basket_add(dst, item, n, stack_of)
        moved += k
        if k < n:
            rest.append([item, n - k])
    ensure_data(src)["basket"] = rest
    return moved


# ================================================================== hedefler
def layer_targets(depth, floors):
    """Katman vincinin gidebileceği katmanlar: bir üst ve bir alt (yalnızca keşfedilmiş olanlar)."""
    out = []
    for d in (depth - 1, depth + 1):
        if 0 <= d <= MAX_DEPTH and d in floors:
            out.append(d)
    return out


def can_lift_layer(obj, depth, target, floors):
    """(uygun mu, Türkçe açıklama)."""
    if not usable(obj):
        return False, "Vincin halatı çok aşınmış; %d iple onar." % REPAIR_ROPES
    if abs(target - depth) != 1:
        return False, "Vinç yalnızca bir üst ya da bir alt katmana gider. Daha uzağa asansör kullan."
    if target not in layer_targets(depth, floors):
        return False, "Bu katmana henüz inmedin: önce bir mağara yoluyla keşfet."
    return True, ""


def height_target(tx, ty, facing, tile_at, blocked):
    """Yükseklik vincinin aktarabileceği iniş karosu ya da None.
    facing: (dx, dy) birim yön · tile_at(x, y) · blocked(x, y): karo/nesne engeli var mı.
    Kural: önündeki karo(lar) aşılabilir bir yüksek engel olmalı; en yakın açık ve güvenli karo hedeftir."""
    dx, dy = int(round(facing[0])), int(round(facing[1]))
    if (dx, dy) == (0, 0) or (dx and dy):
        return None
    crossed = 0
    for k in range(1, BOOM_REACH + 1):
        x, y = tx + dx * k, ty + dy * k
        t = tile_at(x, y)
        if t in NO_LAND:
            return None                                   # lav ya da suyun üstünden aktarma yok
        if t in HIGH or blocked(x, y):
            if t not in HIGH:
                return None                               # bir yapı ya da nesne engelliyor: aşma yok
            crossed += 1
            continue
        if crossed == 0:
            return None                                   # önünde engel yoksa vince gerek yok
        return (x, y)
    return None


# ================================================================== işlem
def start_op(obj, kind, target, now=0.0):
    """Vinç işlemini başlatır (aşınma burada işlenir). kind: 'layer' (target: katman) / 'height' (target: karo)."""
    d = ensure_data(obj)
    d["wear"] += 1
    dur = LAYER_LIFT_TIME if kind == "layer" else HEIGHT_LIFT_TIME
    return {"crane": obj.get("id"), "kind": kind, "target": target, "t": 0.0, "dur": dur, "start": now}


def tick_op(op, dt):
    """İşlemi ilerletir. Dönüş: True = tamamlandı (çağıran oyuncuyu taşır, sepeti aktarır)."""
    op["t"] = min(op["dur"], op["t"] + max(0.0, dt))
    return op["t"] >= op["dur"]


def op_progress(op):
    return op["t"] / op["dur"] if op["dur"] > 0 else 1.0


def op_message(op):
    if op["kind"] == "layer":
        return "Vinç çıkrığı dönüyor... (%%%d)" % int(op_progress(op) * 100)
    return "Vinç seni engelin üstünden aktarıyor... (%%%d)" % int(op_progress(op) * 100)


# ================================================================== kalıcı ağ (bağlantılar ve süren işlem)
class CraneNetwork:
    """Katmanlar arası vinç çiftleri: (katman, tx, ty) -> karşı uçtaki (katman, tx, ty). Vinç nesnelerinin kendi
    verisi (aşınma, sepet) dünya nesnesinde saklanır; burada yalnızca eşleşmeler ve yarıda kalan işlem tutulur.
    Yarıda kalan bir işlem yüklemede güvenle tamamlanmış sayılır (oyuncu varış noktasında başlar)."""

    def __init__(self, data=None):
        data = data or {}
        self.links = {}
        for row in data.get("links", []):
            try:
                a = (int(row[0]), int(row[1]), int(row[2]))
                b = (int(row[3]), int(row[4]), int(row[5]))
            except (TypeError, ValueError, IndexError):
                continue
            self.links[a] = b
            self.links[b] = a
        op = data.get("op")
        self.op = dict(op) if isinstance(op, dict) and op.get("kind") in ("layer", "height") else None
        self.lifts = int(data.get("lifts", 0))

    def link(self, a, b):
        a, b = tuple(int(v) for v in a), tuple(int(v) for v in b)
        self.links[a] = b
        self.links[b] = a

    def unlink(self, a):
        a = tuple(int(v) for v in a)
        b = self.links.pop(a, None)
        if b is not None:
            self.links.pop(b, None)
        return b

    def partner(self, a):
        return self.links.get(tuple(int(v) for v in a))

    def finish(self):
        """İşlem bittiğinde çağrılır; istatistik için sayaç artar."""
        self.op = None
        self.lifts += 1

    def dump(self):
        rows, seen = [], set()
        for a, b in sorted(self.links.items()):
            if a in seen:
                continue
            seen.add(a)
            seen.add(b)
            rows.append(list(a) + list(b))
        return {"links": rows, "op": self.op, "lifts": self.lifts}

    @classmethod
    def load(cls, data):
        return cls(data)


register()
