"""1.0.0.4.3 mod dosyası: yapay zekânın ya da oyuncunun yazdığı tek JSON dosyasını okur, düzeltir ve denetler.

Mod yalnız veri taşır (eşya, tarif, canlı, köylü, kural değeri); kod çalıştırmaz. Son sözü her zaman
game/mods.py validate_manifest söyler. Burası dosyayı kolaylaştırır: eşyaların Türkçe adı yazılabilir, eksik
kimlikler doldurulur, sınırı aşan sayılar sınıra çekilir ve hata oyuncunun anlayacağı bir cümleyle anlatılır."""

import difflib
import json
import re

from .. import mods as MD
from ..items import ITEMS

MAX_FILE = MD.MAX_PACKAGE_BYTES
_LOW = str.maketrans("İIÇĞÖŞÜ", "iıçğöşü")
_ASCII = str.maketrans("çğıöşüâîû", "cgiosuaiu")


def low(s):
    return " ".join(str(s).translate(_LOW).lower().split())


def slug(s, n=40):
    return re.sub(r"[^a-z0-9]+", "_", low(s).translate(_ASCII)).strip("_")[:n] or "x"


# ------------------------------------------------------------------ adları kimliğe çevirme
_IDX = {}


def _index():
    if _IDX.get("n") != len(ITEMS):
        from ..biomes import BIOMES
        from ..entities import SPECS
        from ..npcs import PROFS
        from ..recipes import STATIONS
        items = {}
        for k, v in ITEMS.items():
            if ":" not in k:
                items.setdefault(low(v["name"]), k)
        _IDX.update(n=len(ITEMS), item=items, biome={low(v["name"]): k for k, v in reversed(list(BIOMES.items()))},
                    animal={low(v["name"]): k for k, v in reversed(list(SPECS.items())) if ":" not in k},
                    prof={low(v["name"]): k for k, v in PROFS.items()},
                    station={low(v["name"]): k for k, v in STATIONS.items() if k})
        for q, k in ALIAS.items():                          # 1.0.0.4.4: herkesin yazdığı kısa adlar
            if k in ITEMS:
                items.setdefault(q, k)
        _IDX["ids"] = {"item": {k for k in ITEMS if ":" not in k}, "biome": set(BIOMES),
                       "animal": {k for k in SPECS if ":" not in k}, "prof": set(PROFS),
                       "station": {k for k in STATIONS if k}}
    return _IDX


ALIAS = {"odun": "wood", "ahşap": "wood", "tahta": "wood", "lif": "fiber", "ip": "rope", "demir": "iron_ingot", "bakır": "copper_ingot",
         "altın": "gold_ingot", "gümüş": "silver_ingot", "çiğ et": "raw_meat", "et": "raw_meat", "pişmiş et": "cooked_meat",
         "su": "boiled_water", "sikke": "coin", "para": "coin", "altın sikke": "coin", "meyve": "berry", "yün": "wool", "kum": "sand",
         "bandaj": "bandage", "ametist": "amethyst", "post": "hide", "çivi": "iron_nails", "cam": "glass"}
WHAT = {"item": "eşya", "biome": "biyom", "animal": "canlı", "prof": "meslek", "station": "istasyon"}


def find(kind, value, local=None):
    """Kimlik ya da Türkçe ad -> kimlik. local: bu moddaki {küçük ad: kimlik}."""
    ix = _index()
    if not isinstance(value, str) or not value.strip():
        raise MD.ModError("Bir %s adı boş bırakılmış" % WHAT[kind])
    v = value.strip()
    q = low(v)
    if local and (q in local or v in local.values()):
        return local.get(q, v)
    if v in ix["ids"][kind]:
        return v
    if q in ix[kind]:
        return ix[kind][q]
    if q.replace(" ", "_") in ix["ids"][kind]:
        return q.replace(" ", "_")
    near = difflib.get_close_matches(q, list(ix[kind]) + list(local or ()), 1, 0.6)
    names = {"item": ITEMS}
    tip = ""
    if near:
        k = (local or {}).get(near[0]) or ix[kind][near[0]]
        tip = ". Bunu mu demek istedin: %s?" % (ITEMS[k]["name"] if kind == "item" and k in names["item"] else
                                                near[0].title())
    raise MD.ModError("Oyunda \"%s\" adlı bir %s yok%s" % (v[:40], WHAT[kind], tip))


def _clamp(v, lo, hi, d, whole=False):
    try:
        v = float(str(v).replace(",", ".").replace("x", "").strip())
    except ValueError:
        v = d
    v = max(lo, min(hi, v))
    return int(round(v)) if whole else round(v, 3)


def _list(v, what):
    if v is None:
        return []
    if isinstance(v, dict):                                 # {"kimlik": {...}} de yazılabilir
        v = [dict(x, id=x.get("id", k)) for k, x in v.items() if isinstance(x, dict)]
    if not isinstance(v, list) or any(not isinstance(x, dict) for x in v):
        raise MD.ModError("%s bir liste olmalı" % what)
    return v


def _hex(v):
    v = str(v).strip().lstrip("#")
    if len(v) == 3:
        v = "".join(c * 2 for c in v)
    return "#" + v.lower() if re.fullmatch(r"[0-9a-fA-F]{6}", v) else None


def _art(src, out):
    if src.get("look"):
        out["look"] = find("item", src["look"])
    if src.get("color") and _hex(src["color"]):
        out["color"] = _hex(src["color"])
    px, pal = src.get("pixels"), src.get("palette")
    if isinstance(px, str):
        px = px.split("\n")
    if isinstance(px, list) and px and isinstance(pal, dict):
        rows = [str(r) for r in px]
        w = max(len(r) for r in rows)
        lx = max(0, (MD.ART - w) // 2)                      # küçük çizim ortalanır, büyüğü kırpılır
        ty = max(0, (MD.ART - len(rows)) // 2)
        rows = ["." * MD.ART] * ty + [("." * lx + r + "." * MD.ART)[:MD.ART] for r in rows]
        rows = (rows + ["." * MD.ART] * MD.ART)[:MD.ART]
        colors = {k: _hex(c) for k, c in pal.items() if isinstance(k, str) and len(k) == 1 and _hex(c)}
        colors = dict(list(colors.items())[:24])
        if colors and any(ch in colors for r in rows for ch in r):
            out["pixels"], out["palette"] = rows, colors


def _rule_index():
    out = {}
    for k, (name, opts) in MD.rule_options().items():
        vals = {}
        for v, n in opts:
            vals[low(n)] = v
            vals[low(v)] = v
        out[low(name)] = out[k] = (k, name, vals)
    return out


def tidy(raw):
    """Serbest yazılmış mod nesnesini validate_manifest'in istediği biçime getirir."""
    if not isinstance(raw, dict):
        raise MD.ModError("Dosyanın içinde bir mod yok")
    name = str(raw.get("name") or "Yeni Mod").strip()[:80]
    mid = str(raw.get("id") or "")
    if not MD._IDENT.fullmatch(mid):
        mid = slug(mid or name)
        mid = mid if len(mid) > 1 else mid + "_mod"
    out = {k: v for k, v in raw.items() if str(k).lower() in MD._FORBIDDEN}      # denetim bunları reddeder
    ver = str(raw.get("version") or "1.0.0")
    out.update(id=mid, name=name, version=ver if MD._VERSION.fullmatch(ver) else "1.0.0", game_api=1,
               kind=raw.get("kind") if raw.get("kind") in MD.MOD_KINDS else "content",
               description=str(raw.get("description") or "").strip()[:400])
    for k, _f, limit in MD.INFO_TEXT:
        v = raw.get(k)
        v = "\n".join(str(x) for x in v) if isinstance(v, list) else str(v or "")
        if v.strip():
            out[k] = v.strip()[:limit]
    if raw.get("game_api", 1) != 1:
        raise MD.ModError("Mod bu oyunun mod sürümüyle uyumlu değil")
    for k in ("assets", "textures"):
        if raw.get(k):
            out[k] = raw[k]
    # eşyalar
    items, local = [], {}
    src_items = _list(raw.get("items"), "Eşyalar")
    for it in src_items:
        nm = str(it.get("name") or it.get("id") or "").strip()[:64]
        if not nm:
            raise MD.ModError("Adı yazılmamış bir eşya var")
        iid = it.get("id") if isinstance(it.get("id"), str) and MD._LOCAL_RECIPE.fullmatch(it["id"]) else slug(nm)
        while iid in local.values():
            iid += "_2"
        local[low(nm)] = iid
        base = find("item", it["base"]) if it.get("base") else None
        cat = {"kaynak": "resource", "malzeme": "material", "yiyecek": "food", "yemek": "food",
               "içecek": "food"}.get(low(it.get("cat") or ""), it.get("cat"))
        if cat not in ("resource", "material", "food", "other"):
            cat = "other" if base else "food" if any(it.get(k) for k in ("food", "water", "nutr")) else "material"
        d = {"id": iid, "name": nm, "cat": cat, "stack": _clamp(it.get("stack", 20), 1, 99, 20, True),
             "value": _clamp(it.get("value", 5), 0, 9999, 5, True),
             "desc": str(it.get("desc") or nm).strip()[:180]}
        if it.get("icon"):
            d["icon"] = it["icon"]
        if cat == "food":
            for k in ("food", "water", "nutr", "harm"):
                d[k] = _clamp(it.get(k, 0), -100, 100, 0, True)
        if base:
            if ITEMS[base].get("cat") not in MD.BASE_CATS:
                raise MD.ModError("%s, %s gibi yapılamaz: base bir silah, alet, zırh ya da takı olmalı"
                                  % (nm, ITEMS[base]["name"]))
            d["base"] = base
            m = dict(it.get("mult") or {})
            m.update({k: it[k] for k in MD.BASE_STATS if k in it})
            d["mult"] = {k: _clamp(m[k], 0.25, 5, 1.0) for k in MD.BASE_STATS if k in m}
        _art(it, d)
        items.append(d)
    out["items"] = items
    # tarifler (eşyanın içine de yazılabilir)
    recs = [dict(r) for r in _list(raw.get("recipes"), "Tarifler")]
    recs += [dict(it["recipe"], out=nm) for it in src_items if isinstance(it.get("recipe"), dict)
             for nm in (it.get("name") or it.get("id"),)]
    ids, recipes = set(), []
    for r in recs:
        o = find("item", r.get("out"), local)
        needs = r.get("needs") or {}
        if isinstance(needs, list):
            needs = {n.get("item") or n.get("id") or n.get("name"): n.get("n", n.get("count", 1))
                     for n in needs if isinstance(n, dict)}
        if not isinstance(needs, dict) or not needs:
            raise MD.ModError("%s tarifinin malzemesi yazılmamış" % (r.get("out") or "Bir"))
        nn = {}
        for k, c in needs.items():
            i = find("item", k, local)
            nn[i] = min(99, nn.get(i, 0) + _clamp(c, 1, 99, 1, True))
        st = r.get("station")
        st = None if st in (None, "", "null") or low(st) in ("el ile", "elde", "yok", "none") else find("station", st)
        rid = r.get("id") if isinstance(r.get("id"), str) and MD._LOCAL_RECIPE.fullmatch(r["id"]) else slug(o)
        while rid in ids:
            rid += "_2"
        ids.add(rid)
        recipes.append({"id": rid, "out": o, "n": _clamp(r.get("n", 1), 1, 99, 1, True), "needs": nn, "station": st,
                        "time": _clamp(r.get("time", 2), 0.1, 120, 2.0)})
        if r.get("hidden") is True:
            recipes[-1]["hidden"] = True
    out["recipes"] = recipes
    # canlılar
    cr, cids = [], set()
    for c in _list(raw.get("creatures"), "Canlılar"):
        nm = str(c.get("name") or c.get("id") or "").strip()[:48]
        if not nm:
            raise MD.ModError("Adı yazılmamış bir canlı var")
        cid = c.get("id") if isinstance(c.get("id"), str) and MD._LOCAL_RECIPE.fullmatch(c["id"]) else slug(nm)
        while cid in cids:
            cid += "_2"
        cids.add(cid)
        b = c.get("biomes") or []
        b = [b] if isinstance(b, str) else b
        if not b:
            raise MD.ModError("%s için en az bir biyom yazılmalı" % nm)
        d = {"id": cid, "name": nm, "base": find("animal", c.get("base")), "boss": c.get("boss") is True,
             "biomes": list(dict.fromkeys(find("biome", x) for x in b)),
             "weight": _clamp(c.get("weight", 1), 0.05, 5, 1.0), "hp": _clamp(c.get("hp", 1), 0.25, 10, 1.0),
             "speed": _clamp(c.get("speed", 1), 0.25, 3, 1.0), "damage": _clamp(c.get("damage", 1), 0, 10, 1.0)}
        if c.get("size"):
            d["size"] = _clamp(c["size"], 0.5, 2.5, 1.0)
        if isinstance(c.get("drops"), dict):
            d["drops"] = {find("item", k, local): _clamp(n, 1, 20, 1, True) for k, n in list(c["drops"].items())[:6]}
        if c.get("color") and _hex(c["color"]):
            d["color"] = _hex(c["color"])
        if c.get("sprite"):
            d["sprite"] = c["sprite"]
        cr.append(d)
    if cr:
        out["creatures"] = cr
    np_ = [{"name": str(n.get("name") or "").strip()[:32], "prof": find("prof", n.get("prof")),
            "line": str(n.get("line") or "").strip()[:160]} for n in _list(raw.get("npcs"), "Köylüler")]
    if np_:
        out["npcs"] = np_
    b = raw.get("behavior")
    if isinstance(b, dict) and b:
        out["behavior"] = {k: (b[k] is True if k == "passive" else _clamp(b[k], 0.25, 3, 1.0))
                           for k in (*MD.BEHAVIOR_KEYS, "passive") if k in b}
    if isinstance(raw.get("rules"), dict) and raw["rules"]:
        ix, rules = _rule_index(), {}
        for k, v in raw["rules"].items():
            hit = ix.get(str(k)) or ix.get(low(k))
            if hit is None:
                near = difflib.get_close_matches(low(k), [x for x in ix if " " in x or not x.isascii()] or list(ix), 1, .6)
                raise MD.ModError("Oyunda \"%s\" adlı bir kural yok%s" % (
                    str(k)[:40], ". Bunu mu demek istedin: %s?" % ix[near[0]][1] if near else ""))
            key, nm, vals = hit
            val = {True: "açık", False: "kapalı"}.get(v, v) if isinstance(v, bool) else v
            if low(val) not in vals:
                raise MD.ModError("%s için \"%s\" seçeneği yok" % (nm, str(val)[:30]))
            rules[key] = vals[low(val)]
        out["rules"] = rules
    if raw.get("windows"):                                # 1.0.0.4.4 basit pencereler
        from ..v1044.modwin44 import tidy as _tw
        out["windows"] = _tw(raw["windows"], mid, local, cr, np_, recipes)
        for w in out["windows"]:                          # pencere açan eşya yenmez
            for d in items:
                if w["open"].get("item") == "%s:%s" % (mid, d["id"]) and d["cat"] == "food" and not any(
                        d.get(k) for k in ("food", "water", "nutr")):
                    d["cat"] = "other"
    if not any(out.get(k) for k in ("items", "recipes", "creatures", "npcs", "behavior", "rules", "textures", "windows")):
        raise MD.ModError("Modun içi boş: eşya, tarif, canlı ya da kural yazılmamış")
    return out


# ------------------------------------------------------------------ okuma
def parse_text(text):
    """Yapay zekânın cevabından modu çıkarır: ``` işaretleri ve etrafındaki yazılar atlanır."""
    t = str(text or "").lstrip("\ufeff").strip()
    if not t:
        raise MD.ModError("Panoda yazı yok. Önce yapay zekânın verdiği mod yazısını kopyala")
    if t.startswith("WILDERA MOD PROMPTU"):
        raise MD.ModError("Bu, promptun kendisi. Yapay zekâya yapıştır, sonra onun cevabını kopyala")
    dec = json.JSONDecoder()
    best, err = None, None
    for t2 in (t, t.translate({0x201c: '"', 0x201d: '"', 0xa0: " "})):
        for m in re.finditer(r"\{", t2):
            try:
                obj, _end = dec.raw_decode(t2, m.start())
            except ValueError as exc:
                err = err or exc
                fixed = re.sub(r",(\s*[}\]])", r"\1", t2[m.start():])      # sondaki fazla virgül
                try:
                    obj, _end = dec.raw_decode(fixed)
                except ValueError:
                    continue
            if isinstance(obj, dict) and any(k in obj for k in ("items", "recipes", "creatures", "npcs", "rules",
                                                                "behavior", "textures", "mods", "windows")):
                best = obj
                break
        if best is not None:
            break
    if best is None:
        if "{" not in t:
            raise MD.ModError("Bu yazıda mod yok. Yapay zekânın cevabını baştan sona kopyala")
        line = getattr(err, "lineno", 0)
        raise MD.ModError("Mod yazısı yarım kalmış ya da bozuk (satır %d). Yapay zekâdan baştan yazmasını iste" % line)
    return best


def load(data):
    """Dosya içeriği (bytes ya da yazı) -> ("package", bytes) ya da ("manifest", denetlenmiş mod)."""
    if isinstance(data, (bytes, bytearray)):
        if len(data) > MAX_FILE:
            raise MD.ModError("Mod dosyası 8 MB sınırını aşıyor")
        if bytes(data[:2]) == b"PK":
            return "package", bytes(data)
        try:
            data = bytes(data).decode("utf-8-sig")
        except UnicodeDecodeError:
            raise MD.ModError("Bu bir mod dosyası değil. Uzantısı .json ya da .wfmod olmalı")
    raw = parse_text(data)
    if raw.get("assets") or raw.get("textures"):
        raise MD.ModError("PNG görselli modlar .wfmod paketi olarak yüklenir")
    return "manifest", MD.validate_manifest(tidy(raw))


def install(store, data):
    """Dosyayı ya da yapıştırılan yazıyı kurar; kurulan modu döndürür."""
    kind, m = load(data)
    return store.install_package(m) if kind == "package" else store.install(m)


def describe(m):
    """Mod satırı: "2 eşya · 3 tarif · 1 canlı"."""
    parts = [(len(m.get("items", ())), "eşya"), (len(m.get("recipes", ())), "tarif"),
             (len(m.get("creatures", ())), "canlı"), (len(m.get("npcs", ())), "köylü"),
             (len(m.get("windows", ())), "pencere"),
             (len(m.get("rules", ())) + bool(m.get("behavior")), "kural"), (len(m.get("textures", ())), "görsel")]
    return " · ".join("%d %s" % p for p in parts if p[0]) or "Boş"


# ------------------------------------------------------------------ dünya ayarlarına uygulama
def toggle(values, manifest, on, keys=None):
    """Modu bir dünyanın ayarlarında açar/kapatır. Açılınca kuralları ayarlara yazılır, kapanınca eskisi geri gelir.
    values["mods_on"]: açık modlar; values["mods_prev"]: {mod: {ayar: eski değer}}. keys: değiştirilebilen ayarlar."""
    from ..modes import CUSTOM_DEFAULTS
    ids = [x for x in values.get("mods_on") or [] if x != manifest["id"]]
    prev = dict(values.get("mods_prev") or {})
    rules = {k: v for k, v in (manifest.get("rules") or {}).items() if keys is None or k in keys}
    if on:
        ids.append(manifest["id"])
        if rules:
            prev[manifest["id"]] = {k: values.get(k, CUSTOM_DEFAULTS.get(k)) for k in rules}
            values.update(rules)
    else:
        for k, old in (prev.pop(manifest["id"], None) or {}).items():
            if values.get(k) == rules.get(k):               # oyuncu sonradan değiştirdiyse onunki kalır
                values[k] = old
    values["mods_on"], values["mods_prev"] = ids, prev
    return on


def take(options):
    """Yeni dünya: ayarlardan açık mod listesini ayırır -> (temiz ayarlar, kimlikler)."""
    o = dict(options or {})
    return o, list(o.pop("mods_on", None) or [])


def apply_world(data, ids, store):
    """Kayıtlı dünyada açık modlar: yeni açılan eklenir, kapatılan durur ama tarifi ve canlısı gelmez."""
    mods = dict(data.get("mods") or {})
    off = set(data.get("mods_off") or ())
    have = store.manifests_for(ids) if store is not None else {}
    was = {k for k in mods if k not in off}
    for i in ids:
        if i in have and i not in was:                      # açılırken yüklü olan sürüm alınır
            mods[i] = have[i]
    data["mods"] = mods
    data["mods_off"] = sorted(k for k in mods if k not in ids)
    return data


# ------------------------------------------------------------------ yapay zekâ promptu
MATERIALS = ("wood", "stone", "fiber", "coal", "iron_ingot", "copper_ingot", "silver_ingot", "gold_ingot", "diamond",
             "emerald", "ruby", "sapphire", "amethyst", "starstone", "obsidian", "leather", "hide", "cloth", "rope",
             "feather", "wool", "bone", "fang", "claw", "antler", "gear", "glass", "clay", "sand", "ice", "ash", "flower",
             "wheat", "flour", "berry", "apple", "raw_meat", "cooked_meat", "bread", "egg", "milk", "honey", "torch",
             "iron_sword", "iron_axe", "iron_pickaxe", "iron_hammer", "iron_helmet", "iron_chest", "iron_boots",
             "diamond_sword")

EXAMPLE = {
    "name": "Ateş Meyvesi Modu",
    "description": "Volkanda yaşayan ateş kurdu ve ondan yapılan kılıç.",
    "items": [
        {"name": "Ateş Meyvesi", "cat": "food", "food": 20, "water": 5, "desc": "Sıcacık bir meyve.",
         "palette": {"k": "#7a1c10", "r": "#e8482a", "s": "#ffc04a", "y": "#4e9a3a"},
         "pixels": ["................", ".......yy.......", "......yyyy......", "....kkkyykk.....", "...krrrrrrrk....",
                    "..krssrrrrrrk...", "..krssrrrrrrk...", "..krrrrrrrrrk...", "..krrrrrrrrrk...", "..krrrrrrrrrk...",
                    "...krrrrrrrk....", "....krrrrrk.....", ".....kkkkk......", "................", "................",
                    "................"]},
        {"name": "Alev Kılıcı", "base": "Demir Kılıç", "damage": 1.5, "durability": 2, "color": "#ff6a2a",
         "desc": "Ateş kurdunun dişinden."}],
    "recipes": [
        {"out": "Alev Kılıcı", "n": 1, "needs": {"Demir Külçe": 3, "Diş": 2}, "station": "Silah Tezgâhı", "time": 4}],
    "creatures": [
        {"name": "Ateş Kurdu", "base": "Kurt", "biomes": ["Volkanik Bölge", "Kül Diyarı"], "hp": 2, "damage": 1.5,
         "speed": 1.1, "color": "#ff6a2a", "drops": {"Diş": 2, "Ateş Meyvesi": 1}, "boss": False}],
    "npcs": [{"name": "Korhan", "prof": "Demirci", "line": "Ateşten korkma, onu kullan."}],
    "rules": {"Geceler": "Uzun"},
}


# 1.0.0.4.4: pencereli örnek mod (Örnek modları kur bunu da kurar; prompt da bunu gösterir)
EXAMPLE_WINDOW = {
    "id": "wf_ay_gezgini", "name": "Ay Gezgini", "version": "1.0.0", "author": "Wildera",
    "description": "Ay tavşanlarından düşen ay parçalarını Ay Defteri'nde takas et.",
    "about": "Ormanda soluk mavi ay tavşanları gezer. Düşürdükleri ay parçalarını Ay Defteri'nde takas eder, "
             "gizli Ay Kılıcı tarifini öğrenirsin.",
    "howto": "1. Çalışma Masası'nda Ay Defteri'ni yap.\n2. Yeşil Orman'da ay tavşanlarını bul.\n"
             "3. Defteri eline alıp Kullan'a bas, parçaları takas et.\n4. Tarifi öğrenince kılıcı Silah Tezgâhı'nda üret.",
    "items": [
        {"name": "Ay Parçası", "cat": "material", "stack": 50, "value": 12, "desc": "Gece hafifçe parlar.",
         "palette": {"k": "#1c2a52", "m": "#5a7ad0", "a": "#a8c4ff", "b": "#f0f6ff"},
         "pixels": ["................", "................", ".......kk.......", "......kbak......", ".....kbaamk.....",
                    "....kbaaammk....", "...kbaaaammmk...", "...kaabaammmk...", "...kaaaaammmk...", "....kaaaammk....",
                    ".....kaaammk....", "......kammk.....", ".......kkk......", "................", "................",
                    "................"]},
        {"name": "Ay Defteri", "cat": "other", "stack": 1, "desc": "Kullanınca açılır, takasları ve tarifi gösterir.",
         "palette": {"k": "#1a1630", "p": "#4a3a8a", "q": "#6a58b8", "w": "#f0e8d0", "y": "#ffd86a"},
         "pixels": ["................", "................", "...kkkkkkkkkk...", "..kpqqqqqqqqpk..", "..kpqqqqyyqqpk..",
                    "..kpqqqyyqqqpk..", "..kpqqqyqqqqpk..", "..kpqqqyyqqqpk..", "..kpqqqqyyqqpk..", "..kpqqqqqqqqpk..",
                    "..kppppppppppk..", "..kwwwwwwwwwwk..", "...kkkkkkkkkk...", "................", "................",
                    "................"]},
        {"name": "Ay Kılıcı", "base": "Demir Kılıç", "damage": 1.4, "durability": 1.5, "color": "#a8c4ff",
         "desc": "Ay parçalarıyla dövülmüş kılıç."}],
    "recipes": [
        {"out": "Ay Defteri", "n": 1, "needs": {"Deri": 2, "Odun": 4, "Kömür": 1}, "station": "Çalışma Masası", "time": 3},
        {"out": "Ay Kılıcı", "n": 1, "needs": {"Ay Parçası": 8, "Demir Külçe": 3}, "station": "Silah Tezgâhı", "time": 5}],
    "creatures": [
        {"name": "Ay Tavşanı", "base": "Tavşan", "biomes": ["Yeşil Orman", "Çayır"], "hp": 1.2, "speed": 1.1, "weight": 1.5,
         "color": "#a8c4ff", "drops": {"Ay Parçası": 2}}],
    "npcs": [{"name": "Selin", "prof": "Simyacı", "line": "Ay parçası getirirsen konuşuruz."}],
    "windows": [
        {"name": "Ay Defteri", "open": "Ay Defteri", "icon": "Ay Defteri", "pages": [
            {"name": "Giriş", "image": "Ay Tavşanı",
             "text": "Ay tavşanları Yeşil Orman'da ve çayırlarda gezer. Her birinden ay parçası düşer.\nTopladıklarını burada kullan.",
             "buttons": [{"text": "Takaslar", "page": "Takaslar"}, {"text": "Gizli tarif", "page": "Gizli tarif"},
                         {"text": "Kapat", "close": True}]},
            {"name": "Takaslar", "list": [
                {"text": "Yolculuk azığı", "image": "Pişmiş Et", "take": {"Ay Parçası": 2}, "give": {"Pişmiş Et": 4}},
                {"text": "Parlak külçe", "image": "Altın Külçe", "take": {"Ay Parçası": 6}, "give": {"Altın Külçe": 1}},
                {"text": "Günlük hediye", "image": "Sikke", "give": {"Sikke": 10}, "button": "Al", "limit": "günde bir"}]},
            {"name": "Gizli tarif", "image": "Ay Kılıcı",
             "text": "Ay Kılıcı, Demir Kılıç'tan daha güçlüdür. Tarifini öğrenmek için ay parçası ver.",
             "list": [{"text": "Ay Kılıcı tarifi", "take": {"Ay Parçası": 5}, "learn": "Ay Kılıcı", "button": "Öğren"}]}]},
        {"name": "Simyacının takası", "open": "Simyacı", "text": "Kömürün varsa ay parçasıyla değişirim.",
         "list": [{"text": "Günlük takas", "image": "Ay Parçası", "take": {"Kömür": 10}, "give": {"Ay Parçası": 1},
                   "limit": "günde bir"}]}],
}


def _dump(o):
    """Örneği telefonda okunur, kısa satırlarla yazar."""
    out = ["{"]
    keys = list(o)
    for i, k in enumerate(keys):
        end = "," if i < len(keys) - 1 else ""
        v = o[k]
        if isinstance(v, list):
            out.append(' "%s": [' % k)
            out += ["  %s%s" % (json.dumps(x, ensure_ascii=False), "," if j < len(v) - 1 else "") for j, x in enumerate(v)]
            out.append(" ]" + end)
        else:
            out.append(' "%s": %s%s' % (k, json.dumps(v, ensure_ascii=False), end))
    return "\n".join(out + ["}"])


def prompt():
    """Kopyalanan temel prompt: yapay zekâya dosyanın biçimini anlatır, sonuna oyuncu isteğini yazar."""
    from ..biomes import BIOMES
    from ..entities import SPECS
    from ..npcs import PROFS
    from ..recipes import STATIONS
    names = lambda xs: ", ".join(dict.fromkeys(xs))         # noqa: E731
    rules = "\n".join("- %s: %s" % (n, " / ".join(x[1] for x in opts)) for n, opts in MD.rule_options().values())
    return """WILDERA MOD PROMPTU
Sen Wildera Survival adlı 2D hayatta kalma oyunu için mod yazıyorsun. Mod, tek bir JSON yazısıdır; kod yazılmaz.
Cevabında yalnız JSON ver: açıklama yazma, yarım bırakma. Bütün adları Türkçe yaz.

NELER EKLENEBİLİR (istenmeyen bölümü yazma)
1) items: yeni eşya. name, desc, cat (material, food ya da other), stack (1-99), value (sikke değeri).
   Yiyecekte food, water, nutr: -100 ile 100 arası.
   Silah, alet, zırh ya da takı yapmak için base alanına oyundaki benzerini yaz (ör. "Demir Kılıç");
   damage, defense, durability, power, speed alanları onun kaç katı olacağıdır (0.25-5).
2) Her eşyaya kendi görselini çiz: pixels 16 satır, her satır tam 16 harf; nokta boşluktur, öteki harflerin rengi
   palette içindedir (#rrggbb). Koyu renk bir dış çizgi, açık renk bir parlama kullan.
   Çizmek zorsa pixels yerine look (oyundaki benzer eşyanın adı) ve color yaz.
3) recipes: out (ürün), n (kaç tane), needs (malzeme: adet), station (istasyon ya da null = elde), time (saniye).
4) creatures: name, base (oyundaki bir canlı; onun gibi davranır), biomes, hp, speed, damage (kaç katı), size
   (0.5-2.5), color, drops (öldürünce verdikleri), boss (true ya da false).
5) npcs: köylü. name, prof, line (söylediği söz).
6) rules: oyun kuralı. Aşağıdaki adı ve seçeneklerinden birini yaz.

SINIRLAR: en çok 64 eşya, 64 tarif, 16 canlı. Malzeme ve ürün ya oyundaki ya da bu moddaki bir eşyanın adı olmalı.

İSTASYONLAR: %s
BİYOMLAR: %s
YER ALTI BİYOMLARI: %s
CANLILAR: %s
MESLEKLER: %s
ÇOK KULLANILAN EŞYALAR (oyundaki başka eşyaların Türkçe adını da yazabilirsin): %s
KURALLAR:
%s

ÖRNEK
%s

BENİM İSTEDİĞİM MOD:
""" % (names(v["name"] for k, v in STATIONS.items() if k),
       names(v["name"] for v in BIOMES.values() if not v.get("underground")),
       names(v["name"] for k, v in BIOMES.items() if v.get("underground") and not re.fullmatch(r"cave_\d", k)),
       names(v["name"] for k, v in SPECS.items() if ":" not in k),
       names(v["name"] for v in PROFS.values()),
       names(ITEMS[k]["name"] for k in MATERIALS if k in ITEMS), rules, _dump(EXAMPLE))
