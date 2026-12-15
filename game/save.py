"""Güvenli kayıt: önce geçici dosyaya yazılır, fsync edilir, sonra atomik olarak
asıl dosyanın yerine konur. Önceki kayıt .bak olarak saklanır."""

import json
import os

from .config import SAVE_VERSION


def write_save(path, data):
    data = dict(data)
    data["save_version"] = SAVE_VERSION
    tmp = path + ".tmp"
    folder = os.path.dirname(path)
    if folder:
        os.makedirs(folder, exist_ok=True)
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    if os.path.exists(path):
        os.replace(path, path + ".bak")
    os.replace(tmp, path)


def _read(path):
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or "player" not in data or "seed" not in data:
        raise ValueError("Geçersiz kayıt")
    return migrate(data)


def read_save(path):
    """Ana kayıt bozuksa yedeği dener. Hiçbiri yoksa None döner."""
    for p in (path, path + ".bak"):
        if os.path.exists(p):
            try:
                return _read(p)
            except (ValueError, OSError, KeyError):
                continue
    return None


def migrate(data):
    """Eski kayıt sürümlerini adım adım güncel formata taşır."""
    v = int(data.get("save_version", 1))
    if v > SAVE_VERSION:
        raise ValueError("Bu kayıt daha yeni bir oyun sürümüne ait")
    if v < 2:
        # v0.0.1 -> v0.0.2: yerdeki eşyalar ve yenilenme kuyruğu eklendi.
        # Araç dayanıklılığı Inventory.load_list içinde tam değerle doldurulur.
        w = data.setdefault("world", {})
        w.setdefault("drops", [])
        w.setdefault("regrow", [])
        data["_rebuild_regrow"] = True
        data["save_version"] = 2
    if int(data.get("save_version", 1)) < 3:
        # v0.0.2 -> v0.0.3: üretim kuyruğu eklendi
        data.setdefault("craft_queue", [])
        data["save_version"] = 3
    if int(data.get("save_version", 1)) < 4:
        # v0.0.3 -> v0.0.4: yatak/doğma noktası; yapılarda "rot" alanı varsayılan 0
        data.setdefault("spawn_bed", None)
        for o in data.get("world", {}).get("placed", []):
            if o.get("kind") in ("wood_wall", "wood_door"):
                o.setdefault("rot", 0)
        data["save_version"] = 4
    if int(data.get("save_version", 1)) < 5:
        # v0.0.4 -> v0.0.5: sağlık durumu (enerji, beslenme, sıcaklık, hastalık/yaralar)
        data.setdefault("health", {})
        data["save_version"] = 5
    if int(data.get("save_version", 1)) < 6:
        # v0.0.5 -> v0.1.0: eski dünyalar gen_version 1 (sonlu 160×160) olarak aynen korunur
        data.setdefault("worldgen_version", 1)
        data.setdefault("world_info", {"id": "legacy-%d" % int(data.get("seed", 0)), "created": "v0.0.x"})
        data["save_version"] = 6
    if int(data.get("save_version", 1)) < 7:
        # v0.3.x -> v0.4.0: köyler, NPC'ler, görevler, evcil hayvanlar ve ekosistem verisi (boş başlar).
        # Eski kayıtların keşfedilmiş chunk'ları rev ≤ 6 olarak kalır; köyler yalnızca yeni bölgelerde kurulur.
        data.setdefault("villages", {"states": {}, "quests": {"active": [], "done": 0}})
        data.setdefault("pets", [])
        data.setdefault("eco", {"hunted": [], "rare": []})
        data["save_version"] = 7
    if int(data.get("save_version", 1)) < 8:
        # v0.4.x -> v0.5.0: mevsim, istatistik/başarım, karakter görünümü verisi (varsayılanla başlar).
        # Mevsim gün sayısından hesaplanır; eski chunk'lar rev ≤ 7 kalır, kazı alanları yalnızca yeni bölgelerde.
        data.setdefault("v050", {})
        data["save_version"] = 8
    return data


def save_exists(path):
    return os.path.exists(path) or os.path.exists(path + ".bak")
