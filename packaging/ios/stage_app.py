"""iOS (kivy-ios) için uygulama klasörünü hazırlar: yalnızca oyunun çalışırken ihtiyaç duyduğu dosyalar.

    python packaging/ios/stage_app.py HEDEF_KLASÖR

Kopyalananlar: main.py (iOS giriş noktası, packaging/ios/main_ios.py), wildforge_main.py (oyunun asıl main.py'si),
game/, ui/, assets/ (assets/source hariç; buildozer.spec ile aynı kural). __pycache__ ve .pyc dosyaları alınmaz.
kivy-ios Xcode projesi her derlemede bu klasörü YourApp/ içine eşitler (rsync), sonra .py'leri .pyc'ye çevirir.
"""
import os
import shutil
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SKIP_DIRS = {"__pycache__", ".git"}
SKIP_ASSETS = {"source"}


def _ignore(folder, names):
    out = {n for n in names if n in SKIP_DIRS or n.endswith((".pyc", ".pyo")) or n.startswith(".")}
    if os.path.abspath(folder) == os.path.join(ROOT, "assets"):
        out |= {n for n in names if n in SKIP_ASSETS}
    return out


def stage(dest):
    dest = os.path.abspath(dest)
    if os.path.isdir(dest):
        shutil.rmtree(dest)
    os.makedirs(dest)
    shutil.copy2(os.path.join(ROOT, "packaging", "ios", "main_ios.py"), os.path.join(dest, "main.py"))
    shutil.copy2(os.path.join(ROOT, "main.py"), os.path.join(dest, "wildforge_main.py"))
    for name in ("game", "ui", "assets"):
        shutil.copytree(os.path.join(ROOT, name), os.path.join(dest, name), ignore=_ignore)
    return dest


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    d = stage(sys.argv[1])
    n = sum(len(f) for _, _, f in os.walk(d))
    print("iOS uygulama klasörü hazır: %s (%d dosya)" % (d, n))
