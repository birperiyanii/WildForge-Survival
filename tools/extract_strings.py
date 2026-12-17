"""v1.1.1 çeviri anahtarlarını toplar: assets/lang/keys.json (Türkçe kaynak metinler).
Kaynaklar: T()/Tf() çağrıları; düğme, başlık, ayar satırı ve duraklatma menüsü kurucularına verilen metinler;
ayrıca menü/ayar tabloları (sekme adları, ses kanalları, kumanda ve klavye eylemleri, HUD adları, alt yazılar,
öğretici adımları, Beta duyuruları, mod türleri). Kimlik gibi görünen dizgeler (ör. ikon adları) alınmaz."""
import ast
import json
import os
import re

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUNCS = {"T", "Tf", "IconButton", "PButton", "text_label", "title", "setting_row", "MenuButton", "note", "header",
         "_lbl", "_toggle", "_choice", "_slider", "_grid_choice", "subtabs"}
TABLES = {"ui/settings_tabs.py": ("TABS", "BETA_NEXT"), "ui/audio.py": ("CHANNELS", "CAPTION"),
          "ui/gamepad.py": ("PAD_ACTIONS",), "ui/inputmap.py": ("ACTIONS",), "ui/hud2.py": ("EDIT_NAMES",),
          "game/tutorial.py": ("STEPS",), "game/mods.py": ("TYPES",), "ui/modpanel.py": ("TINTS",)}
FILES = ["main.py", "ui/settings_tabs.py", "ui/modpanel.py", "ui/frontend.py", "ui/pause.py", "ui/theme.py",
         "ui/panels.py", "ui/hud.py", "ui/hud2.py", "ui/spellui.py", "ui/combatui.py", "ui/panels6.py", "ui/guestnpc.py"]
ID_RE = re.compile(r"^[a-z0-9_]+$")
EXTRA = ["Giriş", "Çok Oyunculu", "Oyun Hakkında", "Market", "Sürüm", "Yeni Dünya", "Kayıtlı Dünyalar",
         "Oyun Duraklatıldı", "Sağlıklı", "Derin uyku", "Çanta", "Harita", "Duraklat", "Tuş yerleşimi",
         "Kumanda bağlı", "Kumanda algılanmadı. Bluetooth/USB kumandayı bağlayıp bir düğmeye bas.",
         "düğmeye bas...", "Joystick", "Yön tuşları", "Etkin", "Sil", "Emin misin? Tekrar dokun", "Yüklendi",
         "Yüklenemedi", "Dosya okunamadı", "Dosya seçici açılamadı", "Seyirciden Çık", "Hayalet Ol",
         "Yüklü modlar", "Zip'ten yükle", "Mod oluştur", "Can", "Hız", "Hasar", "Klasik", "Gerçekçi", "Retro",
         "Çizgi Film", "Kıyamet", "Pastel", "Minimalist", "Vahşi", "8 Bit", "Gündüz (açık)", "Gece (koyu)"]


def textlike(s):
    if not isinstance(s, str) or len(s) < 2 or len(s) > 300:
        return False
    if ID_RE.match(s) or s.startswith(("ui_", "%", "[")) or s.endswith((".png", ".json")):
        return False
    return any(c.isalpha() for c in s)


def strings_in(node):
    out = []
    for n in ast.walk(node):
        if isinstance(n, ast.Constant) and isinstance(n.value, str) and textlike(n.value):
            out.append(n.value)
    return out


def main():
    keys = []
    for f in FILES:
        p = os.path.join(ROOT, f)
        tree = ast.parse(open(p, encoding="utf-8").read())
        for n in ast.walk(tree):
            if isinstance(n, ast.Call):
                fn = n.func.id if isinstance(n.func, ast.Name) else (n.func.attr if isinstance(n.func, ast.Attribute)
                                                                    else None)
                if fn in FUNCS:
                    for a in list(n.args) + [k.value for k in n.keywords if k.arg in ("text", "label")]:
                        if isinstance(a, ast.Constant):
                            if textlike(a.value):
                                keys.append(a.value)
                        elif isinstance(a, (ast.Tuple, ast.List, ast.IfExp, ast.BoolOp)):
                            keys += strings_in(a)
    for f, names in TABLES.items():
        tree = ast.parse(open(os.path.join(ROOT, f), encoding="utf-8").read())
        for n in tree.body:
            if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in names for t in n.targets):
                for s in strings_in(n.value):
                    keys.append(s)
    keys += EXTRA
    seen, out = set(), []
    for k in keys:
        if k not in seen and "{" not in k:
            seen.add(k)
            out.append(k)
    os.makedirs(os.path.join(ROOT, "assets", "lang"), exist_ok=True)
    with open(os.path.join(ROOT, "assets", "lang", "keys.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, ensure_ascii=False, indent=0)
    print(len(out), "anahtar")


if __name__ == "__main__":
    main()
