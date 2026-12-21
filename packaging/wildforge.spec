# -*- mode: python ; coding: utf-8 -*-
"""WildForge Survival v1.0.0.3.5 - PyInstaller paket tanımı (tek klasör / one-folder).

Windows : dist/WildForgeSurvival/WildForgeSurvival.exe   (+ _internal/)
macOS   : dist/WildForgeSurvival.app                       (Contents/MacOS/WildForgeSurvival)
Linux   : dist/WildForgeSurvival/WildForgeSurvival         (yerel doğrulama içindir; dağıtım hedefi değil)

Kullanım (depo kökünde, sanal ortamda):
    pip install -r requirements-desktop.txt pyinstaller certifi
    python tools/make_appearance.py          # üretilen doku paketleri ve arayüz temaları (APK ile aynı)
    pyinstaller --noconfirm --clean packaging/wildforge.spec

Ortam: WF_PYI_CONSOLE=1 -> Windows/macOS'ta da konsollu derleme (hata ayıklama).
"""
import os
import sys

ROOT = os.path.abspath(os.path.join(SPECPATH, ".."))          # noqa: F821  (SPECPATH PyInstaller'dan gelir)
APP_NAME = "WildForgeSurvival"
DISPLAY_NAME = "WildForge Survival"
BUNDLE_ID = "org.wildforge.wildforgesurvival"                  # Android paket kimliğiyle aynı (buildozer.spec)


sys.path.insert(0, os.path.join(ROOT, "packaging"))
from wf_version import read_version, apple_short_version   # noqa: E402  (packaging/wf_version.py)

VERSION = read_version(ROOT)

# ---------------------------------------------------------------- veri dosyaları
# assets/ olduğu gibi (üretilmiş paketler ve temalar dahil), assets/source hariç (buildozer.spec ile aynı kural).
datas = []
assets = os.path.join(ROOT, "assets")
for name in sorted(os.listdir(assets)):
    full = os.path.join(assets, name)
    if name == "source" or name.startswith("."):
        continue
    if os.path.isdir(full):
        datas.append((full, os.path.join("assets", name)))
    else:
        datas.append((full, "assets"))

# ---------------------------------------------------------------- modüller
def package_modules(pkg):
    """Paketteki bütün modüller - dosya sisteminden listelenir. (collect_submodules modülleri içe aktarır;
    ui/ modülleri Kivy penceresini açtığı için ekransız derleme makinesinde çöker.)"""
    out = []
    base = os.path.join(ROOT, pkg)
    for folder, dirs, files in os.walk(base):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__" and not d.startswith("."))
        rel = os.path.relpath(folder, ROOT).replace(os.sep, ".")
        for fn in sorted(files):
            if fn.endswith(".py"):
                out.append(rel if fn == "__init__.py" else rel + "." + fn[:-3])
    return out


hiddenimports = package_modules("game") + package_modules("ui")
try:
    import certifi  # noqa: F401  (HTTPS mod indirme için sertifika listesi; desktop_entry.py kullanır)
    hiddenimports.append("certifi")
except ImportError:
    pass

# Android'e özgü modüller masaüstünde yok; kod bunları try/except içinde çağırır. Geliştirme araçlarının
# ağır kütüphaneleri (numpy, OpenCV) oyunda kullanılmaz.
excludes = ["jnius", "pyjnius", "android", "plyer", "numpy", "cv2", "tkinter", "_tkinter",
            "tests", "tools", "kivy.lib.gstplayer", "gi", "pytest", "docutils"]

a = Analysis(                                                   # noqa: F821
    [os.path.join(ROOT, "packaging", "desktop_entry.py")],
    pathex=[ROOT],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=excludes,
    noarchive=False,
    optimize=0,
)
pyz = PYZ(a.pure)                                               # noqa: F821

console = os.environ.get("WF_PYI_CONSOLE") == "1" or sys.platform not in ("win32", "darwin")
icon = os.path.join(ROOT, "assets", "branding", "icon.png")     # PyInstaller, Pillow ile .ico / .icns'e çevirir

exe = EXE(                                                      # noqa: F821
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name=APP_NAME,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=console,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=os.environ.get("WF_MACOS_SIGN_IDENTITY") or None,
    entitlements_file=(os.path.join(ROOT, "packaging", "macos", "entitlements.plist")
                       if os.environ.get("WF_MACOS_SIGN_IDENTITY") else None),
    icon=icon if sys.platform in ("win32", "darwin") else None,
)

extra = []
if sys.platform == "win32":
    # Kivy'nin Windows bağımlılıkları (SDL2, GLEW, ANGLE DLL'leri) - Kivy belgelerindeki yöntem
    try:
        from kivy_deps import sdl2, glew
        dep_bins = list(sdl2.dep_bins) + list(glew.dep_bins)
        try:
            from kivy_deps import angle
            dep_bins += list(angle.dep_bins)
        except ImportError:
            pass
        extra = [Tree(p) for p in dep_bins if os.path.isdir(p)]  # noqa: F821
    except ImportError:
        pass

coll = COLLECT(                                                 # noqa: F821
    exe,
    a.binaries,
    a.datas,
    *extra,
    strip=False,
    upx=False,
    upx_exclude=[],
    name=APP_NAME,
)

if sys.platform == "darwin":
    app = BUNDLE(                                               # noqa: F821
        coll,
        name=APP_NAME + ".app",
        icon=icon,
        bundle_identifier=BUNDLE_ID,
        version=apple_short_version(VERSION),
        info_plist={
            "CFBundleDisplayName": DISPLAY_NAME,
            "CFBundleName": DISPLAY_NAME,
            "CFBundleShortVersionString": apple_short_version(VERSION),
            "CFBundleVersion": os.environ.get("WF_BUILD_NUMBER", "1"),
            "WFFullVersion": VERSION,
            "LSMinimumSystemVersion": "11.0",
            "NSHighResolutionCapable": True,
            "LSApplicationCategoryType": "public.app-category.adventure-games",
            # macOS 15+: aynı ağdaki oyunları bulmak (UDP yayın) ve LAN Host olmak için yerel ağ izni
            "NSLocalNetworkUsageDescription":
                "WildForge Survival, aynı ağdaki oyuncularla çok oyunculu oynamak için yerel ağı kullanır.",
        },
    )
