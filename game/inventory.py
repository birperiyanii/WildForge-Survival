"""Yuva tabanlı envanter. Oyuncu ve sandık aynı sınıfı kullanır.

Yuva biçimi: [item_id, miktar] veya dayanıklı eşyalarda [item_id, 1, dayanıklılık] ya da
v0.3.0 ekipmanlarında [item_id, 1, dayanıklılık, meta] (meta: nadirlik, seviye, nitelikler)."""

from .items import stack_size, ITEMS, max_durability


class Inventory:
    def __init__(self, size):
        self.size = size
        self.slots = [None] * size
        self.version = 0
        self.last_broken = None

    def _changed(self):
        self.version += 1

    # --- sorgular ---
    def count(self, item_id):
        grp = _group(item_id)
        if grp:                                   # v0.5.0: "herhangi bir balık/meyve" grup malzemeleri
            n = sum(s[1] for s in self.slots if s and s[0] in grp)
        else:
            n = sum(s[1] for s in self.slots if s and s[0] == item_id)
        kit = self.__dict__.get("kit")
        return n + kit.count(item_id) if kit is not None else n    # v1.0.0.3.8: Alet ve İhtiyaç yuvaları da sayılır

    def has_all(self, needs):
        return all(self.count(i) >= n for i, n in needs.items())

    def free_slots(self):
        return sum(1 for s in self.slots if s is None)

    def space_for(self, item_id):
        st = stack_size(item_id)
        space = 0
        for s in self.slots:
            if s is None:
                space += st
            elif s[0] == item_id:
                space += st - s[1]
        return space

    def can_add_all(self, items):
        """items: {item_id: n}. Hepsi aynı anda sığar mı?"""
        free = self.free_slots()
        for item_id, n in items.items():
            st = stack_size(item_id)
            partial = sum(st - s[1] for s in self.slots if s and s[0] == item_id)
            rest = max(0, n - partial)
            free -= -(-rest // st)
            if free < 0:
                return False
        return True

    # --- değişiklikler ---
    def add(self, item_id, n, dur=None, meta=None):
        """Ekler, sığmayan miktarı döndürür."""
        if item_id not in ITEMS or n <= 0:
            return n
        maxd = max_durability(item_id)
        st = stack_size(item_id)
        if maxd is None:
            for s in self.slots:
                if n <= 0:
                    break
                if s and s[0] == item_id and s[1] < st and len(s) < 4:
                    take = min(st - s[1], n)
                    s[1] += take
                    n -= take
        for i, s in enumerate(self.slots):
            if n <= 0:
                break
            if s is None:
                take = min(st, n)
                if maxd is None:
                    self.slots[i] = [item_id, take] if not meta or st > 1 else [item_id, 1, dur or 0, dict(meta)]   # boyalı araç, tasma
                else:
                    md = meta.get("md", maxd) if meta else maxd
                    self.slots[i] = [item_id, 1, md if dur is None else dur] + ([dict(meta)] if meta else [])
                n -= take
        self._changed()
        return n

    def add_slot(self, slot):
        """Bir yuva içeriğini (dayanıklılığı koruyarak) ekler. Sığmayan miktarı döndürür."""
        if len(slot) > 3 and isinstance(slot[3], dict):
            return self.add(slot[0], slot[1], dur=slot[2], meta=slot[3])
        if len(slot) > 2:
            return self.add(slot[0], slot[1], dur=slot[2])
        return self.add(slot[0], slot[1])

    def remove(self, item_id, n):
        if self.count(item_id) < n:
            return False
        kit = self.__dict__.get("kit")
        if kit is not None:                       # v1.0.0.3.8: önce çanta, eksik kalan Alet ve İhtiyaç yuvalarından
            own = self.count(item_id) - kit.count(item_id)
            if own < n:
                kit.remove(item_id, n - own)
                n = own
                if n <= 0:
                    self._changed()
                    return True
        grp = _group(item_id) or (item_id,)
        order = [i for i in range(self.size - 1, -1, -1) if self.slots[i] and self.slots[i][0] == item_id] + \
            [i for i in range(self.size - 1, -1, -1) if self.slots[i] and self.slots[i][0] != item_id]
        for i in order:   # hızlı erişimi korumak için sondan; grupta önce tam eşleşen (ör. sıradan Odun) harcanır
            s = self.slots[i]
            if n <= 0:
                break
            if s and s[0] in grp:
                take = min(s[1], n)
                s[1] -= take
                n -= take
                if s[1] <= 0:
                    self.slots[i] = None
        self._changed()
        return True

    def remove_from_slot(self, idx, n=1):
        """Yuvadan çıkarır; çıkan içeriği yuva biçiminde döndürür."""
        s = self.slots[idx]
        if not s:
            return None
        take = min(n, s[1])
        out = [s[0], take] + s[2:]
        s[1] -= take
        if s[1] <= 0:
            self.slots[idx] = None
        self._changed()
        return out

    def swap(self, a, b):
        if a == b:
            return
        sa, sb = self.slots[a], self.slots[b]
        if sa and sb and sa[0] == sb[0] and stack_size(sa[0]) > 1:
            st = stack_size(sa[0])
            move = min(st - sb[1], sa[1])
            sb[1] += move
            sa[1] -= move
            if sa[1] <= 0:
                self.slots[a] = None
            if move == 0:  # hedef doluysa yer değiştir
                self.slots[a], self.slots[b] = sb, sa
        else:
            self.slots[a], self.slots[b] = sb, sa
        self._changed()

    def transfer_slot_to(self, idx, other):
        s = self.slots[idx]
        if not s:
            return 0
        left = other.add_slot(s)
        moved = s[1] - left
        if left <= 0:
            self.slots[idx] = None
        else:
            s[1] = left
        self._changed()
        return moved

    def split(self, idx):
        """Yığının yarısını boş bir yuvaya ayırır. Başarılıysa yeni yuva indeksini döndürür."""
        s = self.slots[idx]
        if not s or s[1] < 2:
            return None
        for j, t in enumerate(self.slots):
            if t is None:
                half = s[1] // 2
                s[1] -= half
                self.slots[j] = [s[0], half]
                self._changed()
                return j
        return None

    def sort(self, start=0):
        """start'tan sonraki yuvaları kategori ve ada göre sıralar, aynı eşyaları birleştirir."""
        from .items import CATEGORY_ORDER
        items = [s for s in self.slots[start:] if s]
        merged = []
        for s in items:
            if len(s) < 3:
                for m in merged:
                    if m[0] == s[0] and len(m) < 3 and m[1] < stack_size(s[0]):
                        take = min(stack_size(s[0]) - m[1], s[1])
                        m[1] += take
                        s = [s[0], s[1] - take]
                        if s[1] <= 0:
                            break
                if s[1] <= 0:
                    continue
            merged.append(list(s))
        merged.sort(key=lambda s: (CATEGORY_ORDER.index(ITEMS[s[0]]["cat"]), ITEMS[s[0]]["name"], -s[1]))
        self.slots[start:] = merged + [None] * (self.size - start - len(merged))
        self._changed()

    def use_durability(self, idx, amount=1):
        """Dayanıklılık düşürür. Araç 0'a inerse True döner."""
        s = self.slots[idx]
        if not s or len(s) < 3:
            return False
        s[2] = max(0, s[2] - amount)
        broke = s[2] == 0
        if broke:                       # v1.0.0.3.4: kırılan alet kalıcı olarak silinir
            self.last_broken = s[0]
            self.slots[idx] = None
        self._changed()
        return broke

    # --- kayıt ---
    def to_list(self):
        return [[x if not isinstance(x, dict) else dict(x) for x in s] if s else None for s in self.slots]

    def load_list(self, data):
        self.slots = [None] * self.size
        for i, s in enumerate(data[: self.size]):
            if not s or s[0] not in ITEMS or int(s[1]) <= 0:
                continue
            maxd = max_durability(s[0])
            if maxd is None:
                self.slots[i] = [s[0], min(int(s[1]), stack_size(s[0]))]
            else:
                dur = int(s[2]) if len(s) > 2 else maxd   # v1 kayıtları: tam dayanıklılık
                meta = dict(s[3]) if len(s) > 3 and isinstance(s[3], dict) else None
                cap = int(meta.get("md", maxd)) if meta else maxd
                self.slots[i] = [s[0], 1, max(0, min(dur, cap))] + ([meta] if meta else [])
        self._changed()


def _group(item_id):
    from .items import ITEMS
    return ITEMS.get(item_id, {}).get("group")
