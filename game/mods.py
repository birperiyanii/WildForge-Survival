"""Safe, data-only community mods.

Mods may add crafting recipes for built-in items. They never execute Python,
ship files, or mutate the global item/recipe registries. Each world stores the
validated manifests it uses, so enabling or updating a mod cannot change an
existing world or an unmodded save.
"""

import json
import os
import re
import urllib.parse
import urllib.request
import hashlib
import zipfile
import io

from .items import ITEMS
from .recipes import STATIONS

API_VERSION = 1
MAX_MODS = 24
MAX_RECIPES_PER_MOD = 64
MAX_CATALOG_BYTES = 512 * 1024
MAX_MANIFEST_BYTES = 96 * 1024
MAX_PACKAGE_BYTES = 8 * 1024 * 1024
MAX_ASSETS = 64
MAX_ASSET_BYTES = 512 * 1024
MAX_ITEMS_PER_MOD = 64
_IDENT = re.compile(r"^[a-z0-9][a-z0-9._-]{1,47}$")
_VERSION = re.compile(r"^\d{1,4}(?:\.\d{1,4}){0,3}(?:[-+][a-zA-Z0-9.-]{1,24})?$")
_LOCAL_RECIPE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")
_FORBIDDEN = {"code", "script", "entrypoint", "hooks", "module", "python", "executable"}


class ModError(ValueError):
    """A source, package, or saved mod is invalid or incompatible."""


def example_mods():
    """Three small, code-free mods for trying install/toggle behavior in game."""
    return [
        {
            "id": "wf_forager_trial", "name": "Toplayıcı Paketi", "version": "1.0.0",
            "game_api": API_VERSION, "description": "Yeni bir orman meyvesi ve basit tarifi.",
            "items": [{"id": "sun_berry", "name": "Güneş Meyvesi", "cat": "food",
                       "stack": 20, "food": 14, "water": 5, "nutr": 8,
                       "desc": "Toplayıcı deneme modunun meyvesi."}],
            "recipes": [{"id": "sun_berry_mix", "out": "sun_berry", "n": 1,
                         "needs": {"berry": 2, "fiber": 1}, "station": None, "time": 1.0}],
        },
        {
            "id": "wf_flint_trial", "name": "Çakmaktaşı Paketi", "version": "1.0.0",
            "game_api": API_VERSION, "description": "Yeni bir kaynak ve meşale tarifi.",
            "items": [{"id": "flint", "name": "Çakmaktaşı", "cat": "material",
                       "stack": 30, "material": True,
                       "desc": "Çakmaktaşı deneme modunun üretim malzemesi."}],
            "recipes": [
                {"id": "stone_to_flint", "out": "flint", "n": 1,
                 "needs": {"stone": 3, "wood": 1}, "station": None, "time": 1.0},
                {"id": "flint_torch", "out": "torch", "n": 2,
                 "needs": {"flint": 1, "fiber": 2, "wood": 1}, "station": None, "time": 1.0},
            ],
        },
        {
            "id": "wf_trail_food_trial", "name": "Yol Azığı Paketi", "version": "1.0.0",
            "game_api": API_VERSION, "description": "Çalışma tezgâhında hazırlanan yeni yiyecek.",
            "items": [{"id": "trail_ration", "name": "Yol Azığı", "cat": "food",
                       "stack": 10, "food": 22, "water": 2, "nutr": 12,
                       "desc": "Yol Azığı deneme modunun yiyeceği."}],
            "recipes": [{"id": "trail_ration", "out": "trail_ration", "n": 1,
                         "needs": {"berry": 2, "mushroom": 1, "fiber": 1},
                         "station": "workbench", "time": 2.0}],
        },
        _window_example(),
    ]


def _window_example():
    """1.0.0.4.4: eşya, canlı, köylü ve pencereyi birlikte gösteren örnek."""
    from .v1043.modfile43 import tidy, EXAMPLE_WINDOW
    return validate_manifest(tidy(EXAMPLE_WINDOW))


def _text(value, field, limit, required=False):
    if not isinstance(value, str):
        if required:
            raise ModError("%s metin olmalı" % field)
        return ""
    value = value.strip()
    if required and not value:
        raise ModError("%s boş olamaz" % field)
    if len(value) > limit:
        raise ModError("%s en fazla %d karakter olabilir" % (field, limit))
    return value


def validate_manifest(raw, expected_id=None):
    """Validate and normalize a JSON-only mod manifest."""
    if not isinstance(raw, dict):
        raise ModError("Mod tanımı JSON nesnesi olmalı")
    if any(str(k).lower() in _FORBIDDEN for k in raw):
        raise ModError("Çalıştırılabilir kod içeren modlar güvenlik nedeniyle desteklenmiyor")
    mod_id = _text(raw.get("id"), "Mod kimliği", 48, True)
    if not _IDENT.fullmatch(mod_id) or (expected_id and mod_id != expected_id):
        raise ModError("Mod kimliği geçersiz veya katalogla uyuşmuyor")
    name = _text(raw.get("name"), "Mod adı", 80, True)
    version = _text(raw.get("version"), "Mod sürümü", 40, True)
    if not _VERSION.fullmatch(version):
        raise ModError("Mod sürümü biçimi geçersiz")
    api = raw.get("game_api", API_VERSION)
    if not isinstance(api, int) or isinstance(api, bool) or api != API_VERSION:
        raise ModError("Mod bu oyunun mod API sürümüyle uyumlu değil")
    description = _text(raw.get("description", ""), "Açıklama", 400)
    raw_items = raw.get("items", [])
    if not isinstance(raw_items, list) or len(raw_items) > MAX_ITEMS_PER_MOD:
        raise ModError("Eşya listesi geçersiz veya çok uzun")
    raw_assets = raw.get("assets", [])
    if not isinstance(raw_assets, list) or len(raw_assets) > MAX_ASSETS:
        raise ModError("Mod görsel listesi geçersiz veya çok uzun")
    declared_asset_paths = {a.get("path") for a in raw_assets
                            if isinstance(a, dict) and isinstance(a.get("path"), str)}
    safe_items, item_ids = [], set()
    for item in raw_items:
        if not isinstance(item, dict):
            raise ModError("Mod eşyası geçersiz")
        local_id = item.get("id")
        if not isinstance(local_id, str) or not _LOCAL_RECIPE.fullmatch(local_id) or local_id in item_ids:
            raise ModError("Mod eşya kimliği geçersiz veya yineleniyor")
        item_ids.add(local_id)
        category = item.get("cat", "resource")
        base = item.get("base") or None
        if base is not None and (base not in ITEMS or ITEMS[base].get("cat") not in BASE_CATS):
            raise ModError("Eşyanın örnek alındığı ekipman oyunda yok")
        if category not in ("resource", "material", "food", "other"):
            raise ModError("Bu mod API'si yalnızca kaynak, malzeme, yiyecek ve diğer türlerini destekler")
        stack = item.get("stack", 20)
        value = item.get("value", 1)
        if not isinstance(stack, int) or isinstance(stack, bool) or not 1 <= stack <= 99:
            raise ModError("Eşya yığın miktarı 1–99 arasında olmalı")
        if not isinstance(value, int) or isinstance(value, bool) or not 0 <= value <= 9999:
            raise ModError("Eşya değeri geçersiz")
        definition = {"id": local_id, "name": _text(item.get("name"), "Eşya adı", 64, True),
                      "cat": category, "stack": stack, "value": value,
                      "desc": _text(item.get("desc", "Mod eşyası"), "Eşya açıklaması", 180),
                      "material": bool(item.get("material", category in ("resource", "material"))),
                      "icon": _text(item.get("icon", ""), "Eşya simgesi", 120)}
        if category == "food":
            for stat in ("food", "water", "nutr", "harm"):
                amount = item.get(stat, 0)
                if not isinstance(amount, int) or isinstance(amount, bool) or not -100 <= amount <= 100:
                    raise ModError("Yiyecek etkileri -100 ile 100 arasında tam sayı olmalı")
                definition[stat] = amount
        if base:
            definition["base"] = base
            definition["mult"] = {k: _num((item.get("mult") or {}).get(k, 1.0), 0.25, 5, "Ekipman çarpanı")
                                  for k in BASE_STATS if k in (item.get("mult") or {})}
        definition.update(_look(item))
        safe_items.append(definition)
        icon = safe_items[-1]["icon"]
        if icon and icon not in declared_asset_paths:
            raise ModError("Eşya simgesi mod varlık listesinde bulunmalı")
    def resolve_drop(value):
        if value in ITEMS:
            return value
        if isinstance(value, str):
            local = value[len(mod_id) + 1:] if value.startswith(mod_id + ":") else value
            if local in item_ids:
                return "%s:%s" % (mod_id, local)
        return None
    recipes = raw.get("recipes", [])
    if not isinstance(recipes, list) or len(recipes) > MAX_RECIPES_PER_MOD:
        raise ModError("Tarif listesi geçersiz veya çok uzun")
    normalized = []
    seen = set()
    for raw_recipe in recipes:
        if not isinstance(raw_recipe, dict) or any(str(k).lower() in _FORBIDDEN for k in raw_recipe):
            raise ModError("Mod tarifi geçersiz")
        local_id = raw_recipe.get("id")
        if not isinstance(local_id, str) or not _LOCAL_RECIPE.fullmatch(local_id):
            raise ModError("Tarif kimliği geçersiz")
        if local_id in seen:
            raise ModError("Mod içinde yinelenen tarif kimliği")
        seen.add(local_id)
        def resolve_item(value):
            if not isinstance(value, str):
                return None
            if value in ITEMS:
                return value
            if value in item_ids:
                return "%s:%s" % (mod_id, value)
            prefix = mod_id + ":"
            if value.startswith(prefix) and value[len(prefix):] in item_ids:
                return value
            return None
        output = resolve_item(raw_recipe.get("out"))
        if output is None:
            raise ModError("Tarif çıktısı bu modda veya oyunda tanımlı olmalı")
        needs = raw_recipe.get("needs")
        if not isinstance(needs, dict) or not needs or len(needs) > 16:
            raise ModError("Tarif malzemeleri geçersiz")
        safe_needs = {}
        for item_id, count in needs.items():
            resolved = resolve_item(item_id)
            if resolved is None or not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 99:
                raise ModError("Tarif malzemesi geçersiz")
            safe_needs[resolved] = count
        station = raw_recipe.get("station")
        if (station is not None and not isinstance(station, str)) or station not in STATIONS:
            raise ModError("Tarif istasyonu bilinmiyor")
        count = raw_recipe.get("n", 1)
        duration = raw_recipe.get("time", 1.0)
        if not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 99:
            raise ModError("Tarif ürün miktarı geçersiz")
        if not isinstance(duration, (int, float)) or isinstance(duration, bool) or not 0.1 <= duration <= 120:
            raise ModError("Tarif süresi 0,1–120 saniye olmalı")
        normalized.append({"id": local_id, "out": output, "n": count, "needs": safe_needs,
                           "station": station, "time": float(duration)})
        if raw_recipe.get("hidden") is True:               # 1.0.0.4.4: bir mod penceresinde öğrenilene kadar görünmez
            normalized[-1]["hidden"] = True
    assets = raw_assets
    safe_assets, seen_assets = [], set()
    for asset in assets:
        if not isinstance(asset, dict):
            raise ModError("Mod görsel tanımı geçersiz")
        path = _text(asset.get("path"), "Görsel yolu", 120, True).replace("\\", "/")
        parts = path.split("/")
        if path.startswith("/") or any(p in ("", ".", "..") for p in parts) or not path.lower().endswith(".png"):
            raise ModError("Mod görseli güvenli bir PNG yolu olmalı")
        if path in seen_assets:
            raise ModError("Mod görsel yolu yineleniyor")
        seen_assets.add(path)
        digest = asset.get("sha256")
        if not isinstance(digest, str) or not re.fullmatch(r"[0-9a-f]{64}", digest):
            raise ModError("Mod görseli SHA-256 değeri geçersiz")
        safe_assets.append({"path": path, "sha256": digest})
    extra = _validate_kind(raw, {a["path"] for a in safe_assets}, resolve_drop)
    out = {"id": mod_id, "name": name, "version": version, "game_api": API_VERSION,
           "description": description, "items": safe_items, "recipes": normalized, "assets": safe_assets}
    for key, field, limit in INFO_TEXT:                    # 1.0.0.4.4: mod ayrıntı sayfasının yazıları
        value = _text(raw.get(key, ""), field, limit)
        if value:
            out[key] = value
    out.update(extra)
    if raw.get("windows"):
        if out["kind"] in PASSIVE_KINDS:
            raise ModError("Görünüş paketine pencere eklenemez")
        from .v1044.modwin44 import check
        out["windows"] = check(raw["windows"], mod_id, resolve_drop, {r["id"] for r in normalized},
                               {"%s:%s" % (mod_id, c["id"]) for c in out.get("creatures", ())},
                               {n["name"] for n in out.get("npcs", ())})
        for w in out["windows"]:
            it = next((i for i in safe_items if "%s:%s" % (mod_id, i["id"]) == w["open"].get("item")), None)
            if it is not None and (it["cat"] == "food" or it.get("base")):
                raise ModError("%s yenir ya da kuşanılır, pencere açamaz. Pencereyi başka bir eşya açsın" % it["name"])
    return out


INFO_TEXT = (("about", "Uzun açıklama", 2000), ("howto", "Nasıl oynanır", 1200), ("author", "Yapan", 48),
             ("warning", "Uyarı", 400))


# v1.0.0.3.4 mod türleri: yeni canlı / NPC / boss, doku paketi, arayüz paketi, davranış paketi, kaynak paketi.
MOD_KINDS = {"content": "Kaynak paketi", "resource": "Kaynak paketi", "texture": "Doku paketi",
             "ui": "Arayüz paketi", "creature": "Yeni canlı", "npc": "Yeni NPC", "boss": "Yeni boss",
             "behavior": "Davranış paketi"}
# 1.0.0.4.3: eşya bir ekipmanı örnek alabilir; kendi 16x16 çizimi ya da oyundaki bir simgenin başka rengi olabilir.
BASE_CATS = ("weapon", "tool", "armor", "accessory")
BASE_STATS = ("damage", "defense", "durability", "power", "speed")
PASSIVE_KINDS = ("texture", "ui")                 # görünüş paketleri dünyaya değil bütün oyuna uygulanır
_HEX = re.compile(r"^#[0-9a-fA-F]{6}$")
ART = 16


def _look(row):
    """{"look": oyundaki eşya, "color": "#rrggbb", "pixels": 16 satır, "palette": {harf: renk}} denetimi."""
    out = {}
    if row.get("look"):
        if row["look"] not in ITEMS:
            raise ModError("Simgesi örnek alınan eşya oyunda yok")
        out["look"] = row["look"]
    if row.get("color"):
        if not isinstance(row["color"], str) or not _HEX.fullmatch(row["color"]):
            raise ModError("Renk #rrggbb biçiminde olmalı")
        out["color"] = row["color"].lower()
    if row.get("pixels"):
        px, pal = row["pixels"], row.get("palette")
        if not isinstance(px, list) or len(px) != ART or any(not isinstance(q, str) or len(q) != ART for q in px):
            raise ModError("Çizim 16 satır ve her satır 16 harf olmalı")
        if not isinstance(pal, dict) or not 1 <= len(pal) <= 24 or any(
                not isinstance(k, str) or len(k) != 1 or not isinstance(v, str) or not _HEX.fullmatch(v)
                for k, v in pal.items()):
            raise ModError("Çizimin renk listesi geçersiz")
        out["pixels"], out["palette"] = list(px), {k: v.lower() for k, v in pal.items()}
    return out


_SPRITE = re.compile(r"^[a-z0-9_@]{1,48}$")
BEHAVIOR_KEYS = {"aggro": (0.25, 3.0), "spawn": (0.25, 3.0), "flee": (0.25, 3.0)}


def _num(value, lo, hi, field):
    if not isinstance(value, (int, float)) or isinstance(value, bool) or not lo <= value <= hi:
        raise ModError("%s %s–%s arasında olmalı" % (field, lo, hi))
    return float(value)


def _creatures(rows, asset_paths, boss_pack, drop):
    from .entities import SPECS
    from .biomes import BIOMES
    if not isinstance(rows, list) or len(rows) > 16:
        raise ModError("Canlı listesi geçersiz")
    safe, seen = [], set()
    for c in rows:
        if not isinstance(c, dict):
            raise ModError("Canlı tanımı geçersiz")
        cid = c.get("id")
        if not isinstance(cid, str) or not _LOCAL_RECIPE.fullmatch(cid) or cid in seen:
            raise ModError("Canlı kimliği geçersiz veya yineleniyor")
        seen.add(cid)
        base = c.get("base")
        boss = boss_pack or c.get("boss") is True
        if base not in SPECS or SPECS[base].get("ai") == "ambient" and boss:
            raise ModError("Canlının temel türü oyunda yok")
        biomes = c.get("biomes", [])
        if not isinstance(biomes, list) or not biomes or any(b not in BIOMES for b in biomes):
            raise ModError("Canlının biyomları geçersiz")
        row = {"id": cid, "name": _text(c.get("name"), "Canlı adı", 48, True), "base": base,
               "biomes": list(biomes), "weight": _num(c.get("weight", 1.0), 0.05, 5, "Çıkma sıklığı"),
               "hp": _num(c.get("hp", 1.0), 0.25, 10, "Can çarpanı"),
               "speed": _num(c.get("speed", 1.0), 0.25, 3, "Hız çarpanı"),
               "damage": _num(c.get("damage", 1.0), 0, 10, "Hasar çarpanı")}
        if c.get("boss") is True:
            row["boss"] = True
        if c.get("size") is not None:
            row["size"] = _num(c["size"], 0.5, 2.5, "Boy çarpanı")
        if c.get("drops"):
            d = {}
            if not isinstance(c["drops"], dict) or len(c["drops"]) > 6:
                raise ModError("Canlı ganimeti geçersiz")
            for k, n in c["drops"].items():
                it = drop(k)
                if it is None or not isinstance(n, int) or isinstance(n, bool) or not 1 <= n <= 20:
                    raise ModError("Canlı ganimeti geçersiz")
                d[it] = n
            row["drops"] = d
        row.update({k: v for k, v in _look(c).items() if k == "color"})
        spr = c.get("sprite")
        if spr is not None:
            if spr not in asset_paths:
                raise ModError("Canlı görseli mod varlık listesinde bulunmalı")
            row["sprite"] = spr
        safe.append(row)
    return safe


def _npcs(rows):
    from .npcs import PROFS
    if not isinstance(rows, list) or len(rows) > 32:
        raise ModError("NPC listesi geçersiz")
    safe = []
    for n in rows:
        if not isinstance(n, dict) or n.get("prof") not in PROFS:
            raise ModError("NPC mesleği oyunda yok")
        safe.append({"name": _text(n.get("name"), "NPC adı", 32, True), "prof": n["prof"],
                     "line": _text(n.get("line", ""), "NPC sözü", 160)})
    return safe


def _behavior(b):
    if not isinstance(b, dict) or any(k not in BEHAVIOR_KEYS and k != "passive" for k in b):
        raise ModError("Davranış ayarları geçersiz")
    safe = {}
    for k, (lo, hi) in BEHAVIOR_KEYS.items():
        if k in b:
            safe[k] = _num(b[k], lo, hi, k)
    if "passive" in b:
        if not isinstance(b["passive"], bool):
            raise ModError("passive doğru/yanlış olmalı")
        safe["passive"] = b["passive"]
    return safe


def rule_options():
    """{ayar: (ad, seçenekler)}: modun değiştirebildiği oynanış ayarları (hileler ve dünya üretimi dışında hepsi)."""
    from . import modes as M
    ok = {k for cid, _n, keys in M.CATEGORIES if cid not in ("cheats", "survival") for k in keys} - {"mp_sleep"}
    return {k: (n, o) for k, n, o, _d in M.ALL_OPTIONS if k in ok}


def _rules(raw):
    opts = rule_options()
    if not isinstance(raw, dict) or len(raw) > len(opts):
        raise ModError("Kural listesi geçersiz")
    for k, v in raw.items():
        if k not in opts or v not in [o[0] for o in opts[k][1]]:
            raise ModError("Kural bilinmiyor ya da değeri geçersiz: %s" % str(k)[:40])
    return dict(raw)


def _validate_kind(raw, asset_paths, drop=lambda v: v if v in ITEMS else None):
    """Türe özel alanları denetler. Kod çalıştıran alan kabul edilmez; yalnızca veri.
    1.0.0.4.3: kaynak paketi (content) canlı, NPC, davranış ve kural değerlerini de birlikte taşıyabilir."""
    kind = raw.get("kind", "content")
    if kind not in MOD_KINDS:
        raise ModError("Mod türü bilinmiyor")
    out = {"kind": kind}
    mix = kind in ("content", "resource")
    if kind in PASSIVE_KINDS:
        tex = raw.get("textures", [])
        if not isinstance(tex, list) or not tex or len(tex) > MAX_ASSETS:
            raise ModError("Doku listesi geçersiz")
        safe = []
        for t in tex:
            if not isinstance(t, dict):
                raise ModError("Doku tanımı geçersiz")
            name = t.get("sprite")
            if not isinstance(name, str) or not _SPRITE.fullmatch(name):
                raise ModError("Doku adı geçersiz")
            if (kind == "ui") != name.startswith("ui_"):
                raise ModError("Arayüz paketi yalnızca ui_ dokularını, doku paketi yalnızca oyun içi dokuları değiştirir")
            if t.get("path") not in asset_paths:
                raise ModError("Doku dosyası mod varlık listesinde bulunmalı")
            safe.append({"sprite": name, "path": t["path"]})
        out["textures"] = safe
    if kind in ("creature", "boss") or mix and raw.get("creatures"):
        out["creatures"] = _creatures(raw.get("creatures", []), asset_paths, kind == "boss", drop)
        if not out["creatures"]:
            raise ModError("Canlı listesi geçersiz")
    if kind == "npc" or mix and raw.get("npcs"):
        out["npcs"] = _npcs(raw.get("npcs", []))
        if not out["npcs"]:
            raise ModError("NPC listesi geçersiz")
    if kind == "behavior" or mix and raw.get("behavior"):
        out["behavior"] = _behavior(raw.get("behavior", {}))
        if not out["behavior"]:
            raise ModError("Davranış ayarları geçersiz")
    if kind not in PASSIVE_KINDS and raw.get("rules"):
        out["rules"] = _rules(raw["rules"])
    return out


def is_look_pack(manifest):
    return manifest.get("kind") in PASSIVE_KINDS


def item_data(mod_id, definition):
    """Mod eşyasının oyundaki kaydı; örnek aldığı ekipman varsa onun özellikleri çarpanlarla değişir."""
    skip = ("id", "base", "mult", "look", "color", "pixels", "palette", "icon")
    data = {k: v for k, v in definition.items() if k not in skip}
    if definition.get("icon"):
        data["icon"] = definition["icon"]
    if not definition.get("base"):
        return data
    import copy
    d = copy.deepcopy(ITEMS[definition["base"]])
    m = definition.get("mult") or {}
    for stat in ("damage", "defense", "power"):
        if stat in m and isinstance(d.get(stat), (int, float)):
            d[stat] = round(d[stat] * m[stat], 2)
    if "durability" in m and d.get("durability"):
        d["durability"] = max(1, int(d["durability"] * m["durability"]))
    if "speed" in m and d.get("cd"):
        d["cd"] = round(max(0.12, d["cd"] / m["speed"]), 3)
    if d.get("cat") in ("armor", "accessory"):          # 1.0.0.4.4: giyilende speed yürüme hızı, takıda power bütün etkiler
        pr = dict(d.get("props") or {})
        if d["cat"] == "accessory" and "power" in m:
            pr = {k: round(v * m["power"], 3) if isinstance(v, (int, float)) and not isinstance(v, bool) else v for k, v in pr.items()}
        if "speed" in m:
            pr["move"] = round(max(-0.5, min(0.5, (1 + pr.get("move", 0)) * m["speed"] - 1)), 3)
        d["props"] = pr
    d.update(name=data["name"], desc=data["desc"], value=max(d.get("value", 1), data["value"]))
    d.pop("set_key", None)                              # hazır setlerin parçası sayılmaz
    d["mod"] = mod_id
    return d


def validate_world_mods(raw):
    """Validate manifests embedded in a world save; missing/invalid mods fail closed."""
    if raw is None:
        return {}
    if not isinstance(raw, dict) or len(raw) > MAX_MODS:
        raise ModError("Dünyadaki mod listesi geçersiz")
    result = {}
    for key, manifest in raw.items():
        if not isinstance(key, str):
            raise ModError("Dünyadaki mod kimliği geçersiz")
        try:
            if len(json.dumps(manifest, ensure_ascii=False).encode("utf-8")) > MAX_MANIFEST_BYTES:
                raise ModError("Dünyadaki mod tanımı çok büyük")
        except (TypeError, ValueError):
            raise ModError("Dünyadaki mod tanımı geçersiz")
        result[key] = validate_manifest(manifest, expected_id=key)
    return result


def recipes_for_world(mods):
    """Return a world-local recipe extension without touching shared registries."""
    safe = validate_world_mods(mods)
    out = []
    for mod_id in sorted(safe):
        for recipe in safe[mod_id]["recipes"]:
            rid = "%s:%s" % (mod_id, recipe["id"])
            output = recipe["out"]
            if ":" not in output and any(i["id"] == output for i in safe[mod_id]["items"]):
                output = "%s:%s" % (mod_id, output)
            needs = {}
            for item_id, count in recipe["needs"].items():
                if ":" not in item_id and any(i["id"] == item_id for i in safe[mod_id]["items"]):
                    item_id = "%s:%s" % (mod_id, item_id)
                needs[item_id] = count
            out.append(dict(recipe, id=rid, out=output, needs=needs, mod=mod_id))
    return out


def validate_catalog(raw):
    schema = raw.get("schema") if isinstance(raw, dict) else None
    if not isinstance(raw, dict) or not isinstance(schema, int) or isinstance(schema, bool) or schema != 1:
        raise ModError("Kaynak kataloğu şeması desteklenmiyor")
    entries = raw.get("mods")
    if not isinstance(entries, list) or len(entries) > 200:
        raise ModError("Katalog mod listesi geçersiz")
    result, seen = [], set()
    for entry in entries:
        mod = validate_manifest(entry)
        package_url = entry.get("package_url")
        if package_url:
            parsed = urllib.parse.urlparse(_text(package_url, "Mod paketi adresi", 500, True))
            if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
                raise ModError("Mod paketi HTTPS adresi olmalı")
            mod["package_url"] = package_url
        if mod["id"] in seen:
            raise ModError("Katalogda yinelenen mod kimliği")
        seen.add(mod["id"])
        result.append(mod)
    return result


def fetch_package(url):
    """Download a .wfmod archive over HTTPS within the package size limit."""
    url = _text(url, "Mod paketi adresi", 500, True)
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ModError("Mod paketi HTTPS adresi olmalı")
    request = urllib.request.Request(url, headers={"User-Agent": "WildForge-ModManager/1"})
    opener = urllib.request.build_opener(_HTTPSRedirect())
    try:
        with opener.open(request, timeout=15) as response:
            if urllib.parse.urlparse(response.geturl()).scheme != "https":
                raise ModError("Paket HTTPS dışına yönlendirildi")
            data = response.read(MAX_PACKAGE_BYTES + 1)
    except ModError:
        raise
    except Exception as exc:
        raise ModError("Paket indirilemedi: %s" % str(exc)[:140])
    if len(data) > MAX_PACKAGE_BYTES:
        raise ModError("Mod paketi 8 MB sınırını aşıyor")
    return data


class _HTTPSRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if urllib.parse.urlparse(newurl).scheme != "https":
            raise ModError("Kaynak HTTPS dışına yönlendiremez")
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_catalog(url):
    """Fetch a small HTTPS JSON catalog. No code or archive downloads are allowed."""
    url = _text(url, "Kaynak adresi", 500, True)
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
        raise ModError("Mod kaynağı HTTPS adresi olmalı")
    request = urllib.request.Request(url, headers={"User-Agent": "WildForge-ModManager/1"})
    opener = urllib.request.build_opener(_HTTPSRedirect())
    try:
        with opener.open(request, timeout=8) as response:
            if urllib.parse.urlparse(response.geturl()).scheme != "https":
                raise ModError("Kaynak HTTPS dışına yönlendirildi")
            raw = response.read(MAX_CATALOG_BYTES + 1)
    except ModError:
        raise
    except Exception as exc:
        raise ModError("Kaynak açılamadı: %s" % str(exc)[:160])
    if len(raw) > MAX_CATALOG_BYTES:
        raise ModError("Kaynak kataloğu 512 KB sınırını aşıyor")
    try:
        data = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError):
        raise ModError("Kaynak geçerli UTF-8 JSON değil")
    return validate_catalog(data)


class ModStore:
    """Local install/enabled state under the app's private user data directory."""

    def __init__(self, user_data_dir):
        self.root = os.path.join(user_data_dir, "mods")
        self.installed_dir = os.path.join(self.root, "installed")
        self.sources_path = os.path.join(self.root, "sources.json")
        self.enabled_path = os.path.join(self.root, "enabled.json")
        os.makedirs(self.installed_dir, exist_ok=True)

    @staticmethod
    def _read_json(path, default):
        try:
            with open(path, encoding="utf-8") as stream:
                return json.load(stream)
        except (OSError, ValueError):
            return default

    @staticmethod
    def _write_json(path, value):
        folder = os.path.dirname(path)
        os.makedirs(folder, exist_ok=True)
        tmp = path + ".tmp"
        with open(tmp, "w", encoding="utf-8") as stream:
            json.dump(value, stream, ensure_ascii=False, separators=(",", ":"))
            stream.flush()
            os.fsync(stream.fileno())
        os.replace(tmp, path)

    def sources(self):
        raw = self._read_json(self.sources_path, [])
        if not isinstance(raw, list):
            return []
        return [s for s in raw if isinstance(s, dict) and isinstance(s.get("url"), str)]

    def add_source(self, url, name=None):
        url = _text(url, "Kaynak adresi", 500, True)
        parsed = urllib.parse.urlparse(url)
        if parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password:
            raise ModError("Mod kaynağı HTTPS adresi olmalı")
        sources = self.sources()
        if any(s["url"] == url for s in sources):
            return False
        sources.append({"name": _text(name or parsed.hostname, "Kaynak adı", 80, True), "url": url})
        self._write_json(self.sources_path, sources[:32])
        return True

    def remove_source(self, url):
        sources = self.sources()
        kept = [s for s in sources if s["url"] != url]
        if len(kept) == len(sources):
            return False
        self._write_json(self.sources_path, kept)
        return True

    def install(self, raw_manifest):
        manifest = validate_manifest(raw_manifest)
        path = os.path.join(self.installed_dir, manifest["id"], "manifest.json")
        encoded = json.dumps(manifest, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        if len(encoded) > MAX_MANIFEST_BYTES:
            raise ModError("Mod tanımı çok büyük")
        self._write_json(path, manifest)
        return manifest

    def install_package(self, package):
        """Install a bounded .wfmod zip containing manifest.json and verified PNG assets only."""
        raw = package.read(MAX_PACKAGE_BYTES + 1) if hasattr(package, "read") else bytes(package)
        if len(raw) > MAX_PACKAGE_BYTES:
            raise ModError("Mod paketi 8 MB sınırını aşıyor")
        try:
            archive = zipfile.ZipFile(io.BytesIO(raw))
        except (zipfile.BadZipFile, OSError):
            raise ModError("Mod paketi geçerli bir ZIP arşivi değil")
        with archive:
            files = archive.infolist()
            if len(files) > MAX_ASSETS + 1:
                raise ModError("Mod paketi çok fazla dosya içeriyor")
            names = {f.filename for f in files}
            if "manifest.json" not in names:
                raise ModError("Pakette manifest.json bulunamadı")
            try:
                manifest = validate_manifest(json.loads(archive.read("manifest.json").decode("utf-8")))
            except (UnicodeDecodeError, ValueError, KeyError):
                raise ModError("Mod manifest dosyası okunamadı")
            expected = {"manifest.json"} | {"assets/" + a["path"] for a in manifest["assets"]}
            if names != expected:
                raise ModError("Paket dosyaları manifest ile uyuşmuyor")
            assets = {}
            for asset in manifest["assets"]:
                name = "assets/" + asset["path"]
                info = archive.getinfo(name)
                if info.file_size > MAX_ASSET_BYTES or info.is_dir():
                    raise ModError("Mod görseli 512 KB sınırını aşıyor")
                data = archive.read(name)
                if hashlib.sha256(data).hexdigest() != asset["sha256"]:
                    raise ModError("Mod görselinin özeti eşleşmiyor")
                assets[asset["path"]] = data
        installed = self.install(manifest)
        root = os.path.join(self.installed_dir, installed["id"], "assets")
        for rel, data in assets.items():
            target = os.path.join(root, *rel.split("/"))
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with open(target, "wb") as stream:
                stream.write(data)
        return installed

    def installed(self):
        found = []
        try:
            names = os.listdir(self.installed_dir)
        except OSError:
            return found
        for mod_id in names:
            if not _IDENT.fullmatch(mod_id):
                continue
            path = os.path.join(self.installed_dir, mod_id, "manifest.json")
            raw = self._read_json(path, None)
            try:
                found.append(validate_manifest(raw, mod_id))
            except ModError:
                continue
        return sorted(found, key=lambda m: (m["name"].lower(), m["id"]))

    def enabled_ids(self):
        raw = self._read_json(self.enabled_path, [])
        if not isinstance(raw, list):
            return set()
        installed = {m["id"] for m in self.installed()}
        return {x for x in raw if isinstance(x, str) and x in installed}

    def set_enabled(self, mod_id, enabled):
        if mod_id not in {m["id"] for m in self.installed()}:
            raise ModError("Önce geçerli bir mod yüklenmeli")
        ids = self.enabled_ids()
        (ids.add if enabled else ids.discard)(mod_id)
        self._write_json(self.enabled_path, sorted(ids))

    def enabled_manifests(self):
        enabled = self.enabled_ids()
        return {m["id"]: m for m in self.installed() if m["id"] in enabled}

    def world_mods(self):
        """1.0.0.4.3: dünya başına açılıp kapanan modlar (görünüş paketleri dışındakiler)."""
        return [m for m in self.installed() if not is_look_pack(m)]

    def manifests_for(self, ids):
        ids = set(ids or ())
        return {m["id"]: m for m in self.world_mods() if m["id"] in ids}

    def texture_overrides(self):
        """Açık doku ve arayüz paketlerinin (doku adı, PNG yolu) listesi; Sprites yüklerken uygular."""
        result = []
        on = self.enabled_ids()
        for manifest in self.installed():
            mod_id = manifest["id"]
            for t in manifest.get("textures", ()) if mod_id in on else ():
                path = os.path.join(self.installed_dir, mod_id, "assets", *t["path"].split("/"))
                if os.path.isfile(path):
                    result.append((t["sprite"], path))
            for c in manifest.get("creatures", ()):      # canlı modunun kendi görseli (iki kare aynı)
                if c.get("sprite"):
                    path = os.path.join(self.installed_dir, mod_id, "assets", *c["sprite"].split("/"))
                    if os.path.isfile(path):
                        name = ("%s_%s" % (mod_id, c["id"])).replace(".", "_").replace("-", "_")
                        result += [(name + "_0", path), (name + "_1", path)]
        return result

    def item_icons(self):
        result = []
        for manifest in self.installed():
            mod_id = manifest["id"]
            for item in manifest.get("items", ()):
                icon = item.get("icon")
                path = os.path.join(self.installed_dir, mod_id, "assets", *icon.split("/")) if icon else ""
                if path and os.path.isfile(path):
                    result.append(("%s:%s" % (mod_id, item["id"]), path))
        return result

    def remove(self, mod_id):
        if not _IDENT.fullmatch(mod_id):
            return False
        path = os.path.join(self.installed_dir, mod_id)
        if not os.path.isdir(path):
            return False
        import shutil
        shutil.rmtree(path)
        ids = self.enabled_ids()
        ids.discard(mod_id)
        self._write_json(self.enabled_path, sorted(ids))
        return True
