"""v1.0.0.3.5 (v1.0.1 PDF §5 Kayıt yönetimi, §11 Veri bütünlüğü): dünya yedekleri ve geri yükleme.

Her dünya kaydında (WorldStore.save) en çok BACKUP_EVERY saniyede bir zaman damgalı bir yedek alınır:
worlds/backups/<dünya>/<yyyymmdd-hhmmss>.json. En yeni KEEP yedek tutulur, eskiler silinir. Geri yükleme önce
mevcut kaydın da bir yedeğini alır, böylece geri yükleme de geri alınabilir. Bozuk yedekler listede gösterilmez."""

import os
import shutil
import time

from .save import read_save, write_save

KEEP = 5
BACKUP_EVERY = 600.0      # sn


def backup_dir(store, wid):
    return os.path.join(store.dir, "backups", wid)


def list_backups(store, wid):
    """[{name, path, time, day}] en yeni önce. Okunamayan yedekler atlanır."""
    d = backup_dir(store, wid)
    if not os.path.isdir(d):
        return []
    out = []
    for fn in sorted(os.listdir(d), reverse=True):
        if not fn.endswith(".json"):
            continue
        p = os.path.join(d, fn)
        data = read_save(p)
        if not data:
            continue
        out.append({"name": fn[:-5], "path": p, "time": os.path.getmtime(p), "day": data.get("day", 1),
                    "mode": data.get("mode", "infinite")})
    return out


def _prune(store, wid):
    d = backup_dir(store, wid)
    files = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    for f in files[:-KEEP]:
        try:
            os.remove(os.path.join(d, f))
        except OSError:
            pass


def make_backup(store, wid, force=False, now=None):
    """Mevcut kaydın yedeğini alır. Döner: yedek adı ya da None (gerek yok / kayıt yok)."""
    src = store.path(wid)
    if not os.path.exists(src):
        return None
    now = time.time() if now is None else now
    d = backup_dir(store, wid)
    os.makedirs(d, exist_ok=True)
    existing = sorted(f for f in os.listdir(d) if f.endswith(".json"))
    if existing and not force:
        last = os.path.getmtime(os.path.join(d, existing[-1]))
        if now - last < BACKUP_EVERY:
            return None
    name = time.strftime("%Y%m%d-%H%M%S", time.localtime(now))
    n, base = 2, name
    while os.path.exists(os.path.join(d, name + ".json")):
        name = "%s-%d" % (base, n)
        n += 1
    shutil.copyfile(src, os.path.join(d, name + ".json"))
    _prune(store, wid)
    return name


def restore(store, wid, name):
    """Seçilen yedeği dünyanın kaydı yapar (önce mevcut kaydı yedekler). Döner: (başarılı mı, Türkçe mesaj)."""
    p = os.path.join(backup_dir(store, wid), name + ".json")
    data = read_save(p)
    if not data:
        return False, "Bu yedek okunamadı ya da bozuk."
    if store.is_ghost(wid):                              # 1.0.0.4.4 Acımasız: ölümden geri dönülmez
        return False, "Bu dünyada öldün, yalnız hayalet olarak gezebilirsin."
    make_backup(store, wid, force=True)
    write_save(store.path(wid), data)
    return True, "Yedek geri yüklendi (gün %d). Önceki hâli de yedeklendi." % int(data.get("day", 1))


def delete_all(store, wid):
    d = backup_dir(store, wid)
    if os.path.isdir(d):
        shutil.rmtree(d, ignore_errors=True)
