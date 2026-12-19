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

from .items import ITEMS
from .recipes import STATIONS

API_VERSION = 1
MAX_MODS = 24
MAX_RECIPES_PER_MOD = 64
MAX_CATALOG_BYTES = 512 * 1024
MAX_MANIFEST_BYTES = 96 * 1024
_IDENT = re.compile(r"^[a-z0-9][a-z0-9._-]{1,47}$")
_VERSION = re.compile(r"^\d{1,4}(?:\.\d{1,4}){0,3}(?:[-+][a-zA-Z0-9.-]{1,24})?$")
_LOCAL_RECIPE = re.compile(r"^[a-z0-9][a-z0-9._-]{0,47}$")
_FORBIDDEN = {"code", "script", "entrypoint", "hooks", "files", "assets", "module", "python"}


class ModError(ValueError):
    """A source, package, or saved mod is invalid or incompatible."""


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
        raise ModError("Kod veya dosya içeren mod paketleri desteklenmiyor")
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
        output = raw_recipe.get("out")
        if not isinstance(output, str) or output not in ITEMS:
            raise ModError("Tarif yalnızca oyundaki mevcut eşyaları üretebilir")
        needs = raw_recipe.get("needs")
        if not isinstance(needs, dict) or not needs or len(needs) > 16:
            raise ModError("Tarif malzemeleri geçersiz")
        safe_needs = {}
        for item_id, count in needs.items():
            if item_id not in ITEMS or not isinstance(count, int) or isinstance(count, bool) or not 1 <= count <= 99:
                raise ModError("Tarif malzemesi geçersiz")
            safe_needs[item_id] = count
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
    return {"id": mod_id, "name": name, "version": version, "game_api": API_VERSION,
            "description": description, "recipes": normalized}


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
    return [dict(recipe, id="%s:%s" % (mod_id, recipe["id"]), needs=dict(recipe["needs"]), mod=mod_id)
            for mod_id in sorted(safe) for recipe in safe[mod_id]["recipes"]]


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
        if mod["id"] in seen:
            raise ModError("Katalogda yinelenen mod kimliği")
        seen.add(mod["id"])
        result.append(mod)
    return result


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
