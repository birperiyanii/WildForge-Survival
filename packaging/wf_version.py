"""WildForge Survival sürüm bilgisi - paketleme araçları için (oyun koduna dokunmaz, Kivy içe aktarmaz).

    python packaging/wf_version.py            -> 1.0.0.3.5        (game/config.py VERSION)
    python packaging/wf_version.py --apple    -> 1.0.35           (Apple CFBundleShortVersionString biçimi)
"""
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read_version(root=ROOT):
    with open(os.path.join(root, "game", "config.py"), encoding="utf-8") as f:
        m = re.search(r'^VERSION\s*=\s*"([^"]+)"', f.read(), re.M)
    return m.group(1) if m else "0.0.0"


def apple_short_version(ver):
    """Apple en çok 3 sayılı sürüm ister: 1.0.0.3.5 -> 1.0.35 (ilk iki parça + kalan parçaların birleşimi).
    Bu projenin sürüm dizisinde (1.0.0.3.4 -> 1.0.0.3.5 -> 1.0.1 ...) sıralama korunur."""
    parts = [p for p in ver.split(".") if p.isdigit()]
    if not parts:
        return "0.0.0"
    if len(parts) <= 3:
        return ".".join(parts)
    return "%s.%s.%d" % (parts[0], parts[1], int("".join(parts[2:])))


if __name__ == "__main__":
    v = read_version()
    print(apple_short_version(v) if "--apple" in sys.argv[1:] else v)
