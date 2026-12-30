"""1.0.0.4.3 yuva işlemleri: sürükle-bırak ile taşıma, yığın bölme, aynıları birleştirme ve kesenin içi (saf Python).

Bütün pencereler aynı kuralları kullanır: boş yuvaya taşı, aynı eşyayla birleştir, farklı eşyayla yer değiştir."""

import copy

from ..inventory import kind_of, like
from ..items import ITEMS, stack_size
from ..net.sync43 import command


def plain(s):
    return kind_of(s) is not None


def move(a, i, b, j, n=None):
    """a'nın i yuvasından b'nin j yuvasına n (yoksa hepsi) eşya. Bir şey değiştiyse True."""
    if a is b and i == j:
        return False
    s, t = a.slots[i], b.slots[j]
    if not s:
        return False
    n = s[1] if n is None else max(1, min(int(n), s[1]))
    if t is None:
        if n >= s[1]:
            b.slots[j], a.slots[i] = s, None
        else:
            b.slots[j] = [s[0], n] + copy.deepcopy(s[2:])
            s[1] -= n
    elif like(s, t) and t[1] < stack_size(s[0]):
        k = min(stack_size(s[0]) - t[1], n)
        t[1] += k
        s[1] -= k
        if s[1] <= 0:
            a.slots[i] = None
    elif n >= s[1]:
        a.slots[i], b.slots[j] = t, s
    else:
        return False
    a._changed()
    if b is not a:
        b._changed()
    return True


def part(inv, i, n, first=0):
    """Yığından n tanesini aynı bölümde boş bir yuvaya ayırır; yeni yuvayı döndürür."""
    s = inv.slots[i]
    if not s or not plain(s) or s[1] < 2:
        return None
    n = max(1, min(int(n), s[1] - 1))
    order = [j for j in range(first, inv.size)] + list(range(0, first))
    for j in order:
        if inv.slots[j] is None:
            inv.slots[j] = [s[0], n] + copy.deepcopy(s[2:])
            s[1] -= n
            inv._changed()
            return j
    return None


def gather(inv, i):
    """Aynı eşyanın öteki yığınlarını bu yuvada toplar. Eklenen miktarı döndürür."""
    s = inv.slots[i]
    if not s or not plain(s):
        return 0
    st, got = stack_size(s[0]), 0
    for j in range(inv.size - 1, -1, -1):
        t = inv.slots[j]
        if j == i or not t or not like(s, t) or s[1] >= st:
            continue
        k = min(st - s[1], t[1])
        s[1] += k
        t[1] -= k
        got += k
        if t[1] <= 0:
            inv.slots[j] = None
    if got:
        inv._changed()
    return got


# ====================================================================== kese
def is_bag(it):
    return bool(ITEMS.get(it, {}).get("bag_slots"))


def no_bag(it):
    """Keseye konmayanlar: başka kese ve içi eşya dolu gezebilen Heybe Sandığı."""
    return is_bag(it) or it == "saddle_chest"


def spill(g, s):
    """Yok olan eşyanın içindekiler envantere döner, sığmayan yere düşer."""
    st = [q for q in ((s[3] or {}).get("storage") or []) if q] if len(s) > 3 and isinstance(s[3], dict) else []
    left = []
    for q in st:
        j = next((i for i, t in enumerate(g.inventory.slots) if t is None), None)
        if j is None:
            left.append(q)
        else:
            g.inventory.slots[j] = q
    if left:
        g.drop_items(left, g.player.x, g.player.y)
    if st:
        g.inventory._changed()


def pocket(s):
    """Gizli Cep büyülü eşya mı (içi meta "storage" listesinde)."""
    return bool(s and len(s) > 3 and isinstance(s[3], dict) and "secret_pocket" in (s[3].get("ench") or {}))


def bag_slot(g, ref):
    """ref -1: kuşanılmış kese; -2: giyilen pantolonun Gizli Cebi; 0 ve üstü: envanterin o yuvasındaki kese."""
    if ref == -2:
        s = g.equipment.get("legs")
        return s if pocket(s) else None
    s = g.equipment.get("bag") if ref < 0 else (g.inventory.slots[ref] if ref < g.inventory.size else None)
    return s if s and is_bag(s[0]) else None


def bag_inv(g, ref):
    """Kesenin içi. Dönen Inventory'nin yuva listesi eşyanın kendi kaydıdır (değişiklik hemen kesede)."""
    from ..inventory import Inventory
    s = bag_slot(g, ref)
    if s is None:
        return None
    if ref == -2:
        from .enchant import value
        n = int(value("secret_pocket", s[3]["ench"]["secret_pocket"]))
    else:
        n = int(ITEMS[s[0]]["bag_slots"])
    while len(s) < 3:
        s.append(int(ITEMS[s[0]].get("durability") or 1))
    if len(s) < 4 or not isinstance(s[3], dict):
        s[3:] = [{}]
    st = s[3].get("storage")
    st = (list(st) if isinstance(st, list) else []) + [None] * n
    b = Inventory(n)
    b.slots = s[3]["storage"] = st[:n]
    return b


@command("bag43")
def _bag43(g, ref, op, sa, i, sb=0, j=0, n=None):
    """op: move (sa/sb 0 envanter, 1 kese), give (öbür tarafın ilk uygun yerine), part, gather."""
    ref, i, j = int(ref), int(i), int(j)
    bag = bag_inv(g, ref)
    if bag is None:
        return False
    box = (g.inventory, bag)
    a, b = box[1 if sa else 0], box[1 if sb else 0]
    if not 0 <= i < a.size or not a.slots[i] or (op == "move" and not 0 <= j < b.size):
        return False
    if a is g.inventory and i == ref:                          # kesenin kendisi kıpırdamaz
        return False
    if op == "part":
        return part(a, i, n or 1) is not None
    if op == "gather":
        return gather(a, i) > 0
    if op == "give":
        b = box[0 if sa else 1]
        if b is bag and no_bag(a.slots[i][0]):
            g.msg("Buraya %s konmaz." % ("kese" if is_bag(a.slots[i][0]) else "Heybe Sandığı"), 1.8)
            return False
        ok = a.transfer_slot_to(i, b) > 0
        if not ok:
            g.msg("Yer kalmadı." if b is bag else "Envanter dolu.", 1.5)
        return ok
    if b is g.inventory and j == ref:
        return False
    for q, dst in ((a.slots[i], b), (b.slots[j], a)):
        if dst is bag and q and no_bag(q[0]):
            g.msg("Buraya %s konmaz." % ("kese" if is_bag(q[0]) else "Heybe Sandığı"), 1.8)
            return False
    return move(a, i, b, j, n)
