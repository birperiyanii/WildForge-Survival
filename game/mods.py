"""v1.1.1 Mod sistemi (kullanıcı kararı 2026-12-17: yalnız VERİ ve GÖRSEL modları, kod çalıştırmaz).

Bir mod bir klasördür (ya da .zip): kökte mod.json + isteğe bağlı PNG görseller. Mod türleri:
  creature   yeni canlı (var olan bir canlıdan türetilir: davranış, can, hız, hasar, ganimet, biyom)
  npc        yeni köy tüccarı (var olan bir NPC rolünden türetilir: ad, sattıkları)
  boss       var olan bir boss'un güçlendirilmiş/zayıflatılmış sürümü (can, hasar, ad)
  texturepack  oyun içi görsellerin yerine geçen PNG'ler (aynı dosya adlarıyla)
  behavior   var olan canlıların davranış değerleri (hız, saldırganlık, can ...)
  resource   yeni eşya / kaynak ve tarifleri (ikonlu)
  ui         arayüz görsellerinin (ui_*.png) yerine geçen PNG'ler
Güvenlik: yalnız .json ve .png okunur; .zip çıkarılırken mutlak yol, '..', bağlantı ve izin verilmeyen uzantı
reddedilir; boyutlar sınırlıdır; sayısal değerler makul aralığa kırpılır. Hiçbir moddan kod yüklenmez.

Veri modları (creature, npc, boss, behavior, resource) oyun açılırken uygulanır; açma/kapama bir sonraki
açılışta geçerli olur. Doku ve arayüz modları hemen uygulanır. Çok oyunculuda iki cihazın etkin veri modları
aynı olmalıdır (bağlanırken denetlenir)."""
import json
import os
import re
import shutil
import zipfile

TYPES = {"creature": "Yeni canlı", "npc": "Yeni NPC", "boss": "Boss", "texturepack": "Doku paketi",
         "behavior": "Davranış paketi", "resource": "Kaynak paketi", "ui": "Arayüz paketi"}
DATA_TYPES = {"creature", "npc", "boss", "behavior", "resource"}
ID_RE = re.compile(r"^[a-z0-9_]{3,32}$")
ALLOWED_EXT = {".json", ".png", ".txt"}
MAX_FILE = 2 * 1024 * 1024
MAX_TOTAL = 24 * 1024 * 1024
MAX_FILES = 400
MAX_PNG_SIDE = 512

LIMITS = {"hp": (1, 5000), "damage": (0, 200), "speed": (5, 400), "run": (5, 600), "radius": (4, 40),
          "aggro_r": (0, 800), "night_aggro_r": (0, 1200), "flee_r": (0, 800), "night": (0.1, 10.0),
          "hide": (0.0, 1.0), "price": (1, 100000), "stack": (1, 999), "heal": (0, 200), "food": (0, 100),
          "water": (0, 100), "hp_mult": (0.1, 10.0), "dmg_mult": (0.1, 10.0), "weight": (0.0, 50.0)}
BEHAVIOR_KEYS = ("hp", "speed", "run", "aggro_r", "night_aggro_r", "flee_r", "damage", "night", "hide")

_root = None             # kullanıcı mod klasörü (uygulama verisi/mods)
_applied = []            # bu oturumda uygulanan veri modları
_errors = {}             # mod id -> uyarılar


def set_root(path):
    global _root
    _root = path
    os.makedirs(path, exist_ok=True)


def root():
    return _root


def bundled_root():
    return os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "mods")


def _clamp(key, v):
    lo, hi = LIMITS.get(key, (None, None))
    if lo is None or not isinstance(v, (int, float)) or isinstance(v, bool):
        return v
    return max(lo, min(hi, v))


# ------------------------------------------------------------------ keşif ve doğrulama
def read_manifest(folder):
    """(manifest, hata) — mod.json okunur ve doğrulanır."""
    p = os.path.join(folder, "mod.json")
    try:
        if os.path.getsize(p) > 256 * 1024:
            return None, "mod.json çok büyük"
        with open(p, encoding="utf-8") as f:
            m = json.load(f)
    except (OSError, ValueError) as e:
        return None, "mod.json okunamadı: %s" % e
    return validate(m, folder)


def validate(m, folder=None):
    if not isinstance(m, dict):
        return None, "mod.json bir nesne olmalı"
    mid = m.get("id")
    if not isinstance(mid, str) or not ID_RE.match(mid):
        return None, "Geçersiz mod kimliği (3-32 küçük harf, rakam, _)"
    if m.get("type") not in TYPES:
        return None, "Bilinmeyen mod türü: %s" % m.get("type")
    for k in ("name", "author", "version", "description"):
        if k in m and not isinstance(m[k], str):
            return None, "%s metin olmalı" % k
        if isinstance(m.get(k), str) and len(m[k]) > 300:
            return None, "%s çok uzun" % k
    if not isinstance(m.get("content", {}), dict):
        return None, "content bir nesne olmalı"
    if folder:
        total, n = 0, 0
        for r, ds, fs in os.walk(folder):
            for f in fs:
                ext = os.path.splitext(f)[1].lower()
                fp = os.path.join(r, f)
                if os.path.islink(fp):
                    return None, "Bağlantı dosyasına izin yok: %s" % f
                if ext not in ALLOWED_EXT:
                    return None, "İzin verilmeyen dosya türü: %s (yalnız .json, .png, .txt)" % f
                sz = os.path.getsize(fp)
                if sz > MAX_FILE:
                    return None, "Dosya çok büyük: %s" % f
                total += sz
                n += 1
        if total > MAX_TOTAL or n > MAX_FILES:
            return None, "Mod çok büyük"
    m = dict(m)
    m.setdefault("name", m["id"])
    m.setdefault("version", "1.0")
    m.setdefault("author", "")
    m.setdefault("description", "")
    m.setdefault("content", {})
    return m, None


def discover():
    """[(manifest, klasör, kaynak)] — kaynak: 'user' (kullanıcı) ya da 'bundled' (oyunla gelen örnekler)."""
    out, seen = [], set()
    for base, src in ((_root, "user"), (bundled_root(), "bundled")):
        if not base or not os.path.isdir(base):
            continue
        for d in sorted(os.listdir(base)):
            folder = os.path.join(base, d)
            if not os.path.isdir(folder) or not os.path.exists(os.path.join(folder, "mod.json")):
                continue
            m, err = read_manifest(folder)
            if err:
                _errors[d] = [err]
                out.append(({"id": d, "name": d, "type": "?", "error": err}, folder, src))
                continue
            if m["id"] in seen:
                continue
            seen.add(m["id"])
            out.append((m, folder, src))
    return out


def find(mid):
    for m, folder, src in discover():
        if m.get("id") == mid and not m.get("error"):
            return m, folder, src
    return None


# ------------------------------------------------------------------ zip içe aktarma
def import_zip(path):
    """Güvenli çıkarma. Döndürür: (mod id, hata)."""
    if not _root:
        return None, "Mod klasörü hazır değil"
    try:
        zf = zipfile.ZipFile(path)
    except (OSError, zipfile.BadZipFile) as e:
        return None, "Zip açılamadı: %s" % e
    with zf:
        infos = zf.infolist()
        if len(infos) > MAX_FILES:
            return None, "Zip'te çok fazla dosya var"
        if sum(i.file_size for i in infos) > MAX_TOTAL:
            return None, "Zip çok büyük"
        names = [i.filename for i in infos if not i.is_dir()]
        manifest = [n for n in names if n.split("/")[-1] == "mod.json"]
        if not manifest:
            return None, "Zip'te mod.json yok"
        prefix = min(manifest, key=len)[:-len("mod.json")]            # mod.json'ın bulunduğu klasör
        try:
            m = json.loads(zf.read(prefix + "mod.json").decode("utf-8"))
        except (ValueError, KeyError, UnicodeDecodeError) as e:
            return None, "mod.json okunamadı: %s" % e
        m, err = validate(m)
        if err:
            return None, err
        dest = os.path.join(_root, m["id"])
        tmp = dest + ".tmp"
        if os.path.exists(tmp):
            shutil.rmtree(tmp)
        os.makedirs(tmp)
        try:
            for i in infos:
                n = i.filename
                if i.is_dir() or not n.startswith(prefix):
                    continue
                rel = n[len(prefix):]
                if not rel or rel.startswith("/") or "\\" in rel or ".." in rel.split("/") or ":" in rel:
                    raise ValueError("Güvensiz dosya yolu: %s" % n)
                if (i.external_attr >> 16) & 0o170000 == 0o120000:
                    raise ValueError("Bağlantı dosyasına izin yok: %s" % n)
                if os.path.splitext(rel)[1].lower() not in ALLOWED_EXT:
                    raise ValueError("İzin verilmeyen dosya türü: %s" % rel)
                if i.file_size > MAX_FILE:
                    raise ValueError("Dosya çok büyük: %s" % rel)
                out = os.path.join(tmp, *rel.split("/"))
                os.makedirs(os.path.dirname(out), exist_ok=True)
                with zf.open(i) as src, open(out, "wb") as dst:
                    shutil.copyfileobj(src, dst, 65536)
            m2, err = read_manifest(tmp)
            if err:
                raise ValueError(err)
            err = check_images(tmp)
            if err:
                raise ValueError(err)
        except (ValueError, OSError, zipfile.BadZipFile) as e:
            shutil.rmtree(tmp, ignore_errors=True)
            return None, str(e)
        if os.path.exists(dest):
            shutil.rmtree(dest)
        os.replace(tmp, dest)
        return m["id"], None


def check_images(folder):
    try:
        from PIL import Image
    except ImportError:                       # Android'de Pillow olmayabilir: Kivy yükleyicisi denetler
        return None
    for r, ds, fs in os.walk(folder):
        for f in fs:
            if f.lower().endswith(".png"):
                try:
                    with Image.open(os.path.join(r, f)) as im:
                        w, h = im.size
                except Exception:
                    return "Bozuk görsel: %s" % f
                if w > MAX_PNG_SIDE or h > MAX_PNG_SIDE:
                    return "Görsel çok büyük (en çok %d piksel): %s" % (MAX_PNG_SIDE, f)
    return None


def delete(mid):
    if not _root:
        return False
    p = os.path.join(_root, mid)
    if os.path.isdir(p) and os.path.abspath(p).startswith(os.path.abspath(_root)):
        shutil.rmtree(p)
        return True
    return False


# ------------------------------------------------------------------ uygulama
def image_dirs(enabled, kinds):
    """Etkin modların görsel klasörleri (sıralı). kinds: tür kümesi."""
    out = []
    for mid in enabled:
        f = find(mid)
        if f and f[0]["type"] in kinds:
            d = os.path.join(f[1], "images")
            out.append(d if os.path.isdir(d) else f[1])
    return out


def data_signature(enabled):
    """Çok oyunculu denetimi için etkin veri modlarının imzası."""
    ids = []
    for mid in sorted(enabled):
        f = find(mid)
        if f and f[0]["type"] in DATA_TYPES:
            ids.append("%s@%s" % (mid, f[0].get("version", "")))
    return ",".join(ids)


def apply_data(enabled):
    """Veri modlarını oyun verisine ekler (açılışta bir kez). Döndürür: uygulanan mod id listesi."""
    global _applied
    if _applied:
        return list(_applied)
    done = []
    for mid in enabled:
        f = find(mid)
        if not f or f[0]["type"] not in DATA_TYPES:
            continue
        m = f[0]
        try:
            n = {"creature": _apply_creatures, "behavior": _apply_behavior, "boss": _apply_boss,
                 "resource": _apply_resource, "npc": _apply_npc}[m["type"]](m)
            if n:
                done.append(mid)
        except Exception as e:                 # kötü bir mod oyunu düşürmesin
            _errors.setdefault(mid, []).append("Uygulanamadı: %s" % e)
    _applied = done
    return list(done)


def errors(mid=None):
    return _errors.get(mid, []) if mid else dict(_errors)


def _apply_creatures(m):
    from .entities import SPECS
    from .biomes import BIOMES
    from .items import ITEMS
    n = 0
    for c in m["content"].get("creatures", []):
        cid, base = c.get("id"), c.get("base")
        if not isinstance(cid, str) or not ID_RE.match(cid) or cid in SPECS or base not in SPECS:
            _errors.setdefault(m["id"], []).append("Canlı atlandı: %r" % cid)
            continue
        spec = json.loads(json.dumps(SPECS[base]))
        spec["name"] = str(c.get("name", cid))[:40]
        for k in BEHAVIOR_KEYS + ("radius",):
            if k in c:
                spec[k] = _clamp(k, c[k])
        if "ai" in c and c["ai"] in ("prey", "predator", "neutral", "flyer"):
            spec["ai"] = c["ai"]
        if isinstance(c.get("drops"), dict):
            spec["drops"] = {k: int(_clamp("stack", v)) for k, v in c["drops"].items() if k in ITEMS}
        spec["mod"] = m["id"]
        spec["sprite_base"] = base               # görseli yoksa temel canlının görseli (renk tonuyla)
        if isinstance(c.get("tint"), list) and len(c["tint"]) == 3:
            spec["tint"] = [max(0.0, min(1.5, float(x))) for x in c["tint"]]
        SPECS[cid] = spec
        for b in c.get("biomes", []):
            if b in BIOMES:
                BIOMES[b].setdefault("fauna", []).append((cid, float(_clamp("weight", c.get("weight", 1.0)))))
        n += 1
    return n


def _apply_behavior(m):
    from .entities import SPECS
    n = 0
    for cid, vals in m["content"].get("creatures", {}).items():
        if cid not in SPECS or not isinstance(vals, dict):
            continue
        for k, v in vals.items():
            if k in BEHAVIOR_KEYS and isinstance(v, (int, float)) and not isinstance(v, bool):
                SPECS[cid][k] = _clamp(k, v)
        n += 1
    return n


def _apply_boss(m):
    from . import bosses
    n = 0
    for bid, vals in m["content"].get("bosses", {}).items():
        b = bosses.BOSSES.get(bid)
        if b is None or not isinstance(vals, dict):
            continue
        if "name" in vals:
            b["name"] = str(vals["name"])[:40]
        if "hp_mult" in vals and "hp" in b:
            b["hp"] = int(b["hp"] * _clamp("hp_mult", float(vals["hp_mult"])))
        if "dmg_mult" in vals:
            b["mod_dmg"] = _clamp("dmg_mult", float(vals["dmg_mult"]))     # bosses.Boss dmg_m ile çarpılır
        n += 1
    return n


def _apply_resource(m):
    from .items import ITEMS
    from .recipes import RECIPES, RECIPE_BY_ID
    n = 0
    for it in m["content"].get("items", []):
        iid = it.get("id")
        if not isinstance(iid, str) or not ID_RE.match(iid) or iid in ITEMS:
            _errors.setdefault(m["id"], []).append("Eşya atlandı: %r" % iid)
            continue
        cat = it.get("cat", "resource")
        data = {"name": str(it.get("name", iid))[:40], "cat": cat if cat in ("resource", "food", "material",
                                                                            "other") else "resource",
                "stack": int(_clamp("stack", it.get("stack", 50))), "desc": str(it.get("desc", ""))[:200],
                "price": int(_clamp("price", it.get("price", 5))), "mod": m["id"]}
        if data["cat"] == "food":
            for k in ("food", "water", "heal"):
                if k in it:
                    data[k] = _clamp(k, it[k])
        ITEMS[iid] = data
        r = it.get("recipe")
        if isinstance(r, dict) and isinstance(r.get("needs"), dict):
            needs = {k: int(_clamp("stack", v)) for k, v in r["needs"].items() if k in ITEMS}
            st = r.get("station") if r.get("station") in ITEMS else None
            if needs:
                rec = {"id": "mod_" + iid, "out": iid, "n": int(_clamp("stack", r.get("n", 1))), "needs": needs,
                       "station": st, "time": float(max(0.5, min(60.0, r.get("time", 3.0)))), "mod": m["id"]}
                RECIPES.append(rec)
                RECIPE_BY_ID[rec["id"]] = rec
        n += 1
    return n


def _apply_npc(m):
    """Yeni köy NPC'si: var olan bir mesleğin kopyası, kendi adı ve satış listesiyle. Seçilen köy tarzlarında
    (yoksa hepsinde) yeni ve büyüyen köylerde 3. sıradaki NPC olarak görünür; görseli temel mesleğinki."""
    from . import npcs, villages
    from .items import ITEMS
    n = 0
    for c in m["content"].get("npcs", []):
        rid, base = c.get("id"), c.get("base", "merchant")
        if not isinstance(rid, str) or not ID_RE.match(rid) or rid in npcs.PROFS or base not in npcs.PROFS:
            _errors.setdefault(m["id"], []).append("NPC atlandı: %r" % rid)
            continue
        spec = json.loads(json.dumps(npcs.PROFS[base]))
        spec["name"] = str(c.get("name", rid))[:40]
        if isinstance(c.get("sells"), list):
            spec["sells"] = [(i, 4, 1) for i in c["sells"] if isinstance(i, str) and i in ITEMS][:30] or spec["sells"]
        spec["sells"] = [tuple(x) for x in spec["sells"]]
        spec["mod"] = m["id"]
        spec["sprite_base"] = base
        npcs.PROFS[rid] = spec
        want = c.get("villages") or list(villages.STYLES)
        for st in want:
            sty = villages.STYLES.get(st)
            if sty is not None and rid not in sty["profs"]:
                sty["profs"].insert(min(2, len(sty["profs"])), rid)
        n += 1
    return n


# ------------------------------------------------------------------ oyun içi mod oluşturucu
def create_creature_mod(base, name, hp_mult=1.0, speed_mult=1.0, dmg_mult=1.0, tint=(1, 1, 1), biomes=()):
    """Mod oluşturucu: var olan canlıdan yeni bir canlı modu yazar. Döndürür: (mod id, hata)."""
    from .entities import SPECS
    if base not in SPECS or not _root:
        return None, "Temel canlı bulunamadı"
    slug = re.sub(r"[^a-z0-9_]", "", name.lower().replace(" ", "_")
                  .translate(str.maketrans("çğıöşü", "cgiosu")))[:20] or "canli"
    mid = "my_" + slug
    k = 1
    while os.path.exists(os.path.join(_root, mid)):
        k += 1
        mid = "my_%s_%d" % (slug, k)
    s = SPECS[base]
    c = {"id": mid, "base": base, "name": name[:40], "tint": [round(float(x), 2) for x in tint],
         "hp": int(s.get("hp", 10) * hp_mult), "speed": round(s.get("speed", 50) * speed_mult, 1),
         "run": round(s.get("run", s.get("speed", 50)) * speed_mult, 1), "biomes": list(biomes), "weight": 1.0}
    if "damage" in s:
        c["damage"] = round(s["damage"] * dmg_mult, 1)
    man = {"id": mid, "name": name[:40], "type": "creature", "version": "1.0", "author": "Oyuncu",
           "description": "Oyun içi mod oluşturucuyla yapıldı (%s tabanlı)." % s.get("name", base),
           "content": {"creatures": [c]}}
    man, err = validate(man)
    if err:
        return None, err
    os.makedirs(os.path.join(_root, mid))
    with open(os.path.join(_root, mid, "mod.json"), "w", encoding="utf-8") as f:
        json.dump(man, f, ensure_ascii=False, indent=1)
    return mid, None
