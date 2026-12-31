"""Dünya yuvaları: her dünya kendi kayıt dosyasında tutulur (worlds/<id>.json).
Eski tek dosyalı kayıt (wildforge_save.json) ilk açılışta bir yuvaya taşınır."""

import os
import re
import struct
import time
import zlib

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
                "mods": sorted(k for k in data.get("mods", {}) if k not in (data.get("mods_off") or ()))
                if isinstance(data.get("mods", {}), dict) else [],
                "saved": data.get("saved_at", os.path.getmtime(self.path(wid))),
                "cover": self.cover_path(wid) if os.path.exists(self.cover_path(wid)) else None,
                "options": dict(data.get("options") or {}),
                "ghost": bool(data.get("ghost44")),       # 1.0.0.4.4: Acımasız'da ölünmüş dünya, yalnız hayalet gezer
            })
        out.sort(key=lambda d: -d["saved"])
        return out

    def save(self, wid, data):
        data = dict(data)
        if data.get("ghost44") and self.is_ghost(wid):    # 1.0.0.4.4: hayalet dünyası ölüm anındaki gibi kalır
            return
        data["saved_at"] = time.time()
        try:                                              # v1.0.0.3.5: zaman damgalı yedek (en çok 10 dk'da bir)
            from .backups import make_backup
            make_backup(self, wid)
        except OSError:
            pass
        write_save(self.path(wid), data)

    def load(self, wid):
        return read_save(self.path(wid))

    def is_ghost(self, wid):
        return bool((self.load(wid) or {}).get("ghost44"))

    def seal(self, wid, data):
        """1.0.0.4.4 Acımasız'da ölüm: dünya silinmez, hayalet damgasıyla bir kez yazılır. İki kez yazılır ki bozuk
        dosyada kullanılan önceki kopya (.bak) da yaşayan hâline döndürmesin."""
        data = dict(data)
        data["saved_at"] = time.time()
        write_save(self.path(wid), data)
        write_save(self.path(wid), data)

    # ---------------------------------------------------------- v0.5.1: ad, ayar, kapak resmi
    def cover_path(self, wid):
        return os.path.join(self.dir, wid + ".png")

    def update(self, wid, name=None, options=None, mode=None, now=None, mods=None, mod_store=None):
        """now: oyuncunun değiştirdiği, hemen uygulanan ayarlar (modes.NOW_KEYS)."""
        data = self.load(wid)
        if data is None:
            return False
        if name:
            data["world_name"] = name.strip()[:40]
        if mode:
            from .modes import MODES, mode_change_policy
            if mode in MODES and mode_change_policy(data.get("mode", "infinite"), mode)[0] == "inplace":
                data["mode"] = mode                       # kopya gerektiren ya da yasak değişim burada yapılmaz
        if options is not None:
            from .modes import NOW_KEYS, apply_now
            o = dict(data.get("options") or {})
            from .v1043.calendar43 import convert, relength
            day = int(data.get("day", 1))
            convert(o, day)
            old_len = o.get("season_len", "15")
            now = {k: v for k, v in (now or {}).items() if k in NOW_KEYS} \
                if options.get("cheats_on") in ("on", True) else {}
            o.update(options)
            relength(o, day, old_len)                     # mevsim uzunluğu değişse de bugünkü mevsim sürer
            data["options"] = o
            if now:
                apply_now(data, now)
        if mods is not None:                              # 1.0.0.4.3: bu dünyada açık modlar
            from .v1043.modfile43 import apply_world
            apply_world(data, mods, mod_store)
        write_save(self.path(wid), data)
        return True

    def copy_world(self, wid, mode, name=None):
        """v1.0.0: dünyanın başka bir modda kopyası (eski dünya kayıtlı kalır). Yeni kimlik ya da None."""
        import shutil
        from .modes import MODES
        data = self.load(wid)
        if data is None or mode not in MODES or data.get("ghost44"):
            return None
        old = data.get("mode", "infinite")
        nm = (name or "").strip() or "%s (%s)" % (data.get("world_name") or wid, MODES[mode]["name"])
        data = dict(data)
        data["world_name"] = nm[:40]
        data["mode"] = mode
        o = dict(data.get("options") or {})
        if old == "apocalypse" or o.get("gen_apocalypse"):
            o["gen_apocalypse"] = True                    # kıyamet dünyası üretimi kopyada korunur
        o["copied_from"] = wid
        data["options"] = o
        nid = self.new_id(nm)
        self.save(nid, data)
        if os.path.exists(self.cover_path(wid)):
            shutil.copyfile(self.cover_path(wid), self.cover_path(nid))
        return nid

    # ---------------------------------------------------------- v0.6.0 Acımasız koşu arşivi
    def runs_path(self):
        return os.path.join(self.base, "brutal_runs.json")

    def archive_run(self, rec):
        import json
        runs = self.runs()
        runs.insert(0, rec)
        try:
            with open(self.runs_path(), "w") as f:
                json.dump(runs[:30], f, ensure_ascii=False)
        except OSError:
            pass

    def runs(self):
        import json
        try:
            with open(self.runs_path()) as f:
                r = json.load(f)
            return r if isinstance(r, list) else []
        except (OSError, ValueError):
            return []

    def write_cover(self, wid, w, h, rgb_rows):
        """rgb_rows: h satır, her satır w*3 bayt. Saf Python PNG (bağımlılık yok)."""
        raw = b"".join(b"\x00" + bytes(r) for r in rgb_rows)

        def chunk(t, d):
            c = struct.pack(">I", len(d)) + t + d
            return c + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
        png = b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)) + \
            chunk(b"IDAT", zlib.compress(raw, 6)) + chunk(b"IEND", b"")
        tmp = self.cover_path(wid) + ".tmp"
        with open(tmp, "wb") as f:
            f.write(png)
        os.replace(tmp, self.cover_path(wid))

    def delete(self, wid):
        for p in (self.path(wid), self.path(wid) + ".bak", self.path(wid) + ".tmp", self.cover_path(wid)):
            if os.path.exists(p):
                os.remove(p)
        from .backups import delete_all                   # v1.0.0.3.5: dünyanın yedekleri de silinir
        delete_all(self, wid)
