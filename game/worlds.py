"""Dünya yuvaları: her dünya kendi kayıt dosyasında tutulur (worlds/<id>.json).
Eski tek dosyalı kayıt (wildforge_save.json) ilk açılışta bir yuvaya taşınır."""

import os
import re
import time

from .save import write_save, read_save, save_exists


class WorldStore:
    def __init__(self, base_dir):
        self.base = base_dir
        self.dir = os.path.join(base_dir, "worlds")
        os.makedirs(self.dir, exist_ok=True)
        self._migrate_legacy()

    def path(self, wid):
        return os.path.join(self.dir, wid + ".json")

    def _migrate_legacy(self):
        old = os.path.join(self.base, "wildforge_save.json")
        if save_exists(old) and not save_exists(self.path("eski-dunya")):
            data = read_save(old)
            if data:
                data.setdefault("world_name", "Eski Dünyam")
                write_save(self.path("eski-dunya"), data)
                for p in (old, old + ".bak"):
                    if os.path.exists(p):
                        os.replace(p, p + ".tasindi")

    def new_id(self, name):
        slug = re.sub(r"[^a-z0-9]+", "-", name.lower().translate(str.maketrans("çğıöşü", "cgiosu"))).strip("-")
        slug = (slug or "dunya")[:24]
        wid, n = slug, 2
        while save_exists(self.path(wid)):
            wid = "%s-%d" % (slug, n)
            n += 1
        return wid

    def list(self):
        """Dünya özetleri, son oynanan önce."""
        out = []
        for fn in os.listdir(self.dir):
            if not fn.endswith(".json"):
                continue
            wid = fn[:-5]
            data = read_save(self.path(wid))
            if not data:
                continue
            out.append({
                "id": wid,
                "name": data.get("world_name") or wid,
                "mode": data.get("mode", "infinite"),
                "day": data.get("day", 1),
                "seed": data.get("seed"),
                "version": data.get("game_version", "?"),
                "saved": data.get("saved_at", os.path.getmtime(self.path(wid))),
            })
        out.sort(key=lambda d: -d["saved"])
        return out

    def save(self, wid, data):
        data = dict(data)
        data["saved_at"] = time.time()
        write_save(self.path(wid), data)

    def load(self, wid):
        return read_save(self.path(wid))

    def delete(self, wid):
        for p in (self.path(wid), self.path(wid) + ".bak", self.path(wid) + ".tmp"):
            if os.path.exists(p):
                os.remove(p)
