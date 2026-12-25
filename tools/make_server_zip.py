"""1.0.0.4 sunucu paketini üretir: wildera-sunucu-<sürüm>.zip (game/ + wildera_server.py + başlatıcılar + BENI-OKU).

    python3 tools/make_server_zip.py [çıktı klasörü]"""

import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
from game import config as C  # noqa: E402

READ = """Wildera Survival %(v)s sunucu programı
========================================

Bu program ekran açmaz: dünyayı çalıştırır, 6 kişiye kadar herkes istediği zaman girer.
Oyuncuların telefonundaki oyun da %(v)s olmalı.

Windows
  1. python.org'dan Python kur (kurulumda "Add Python to PATH" kutusunu işaretle).
  2. Baslat-Windows.bat dosyasına çift tıkla. İlk açılışta dünyanın adını, modunu, giriş ve yönetici şifresini sorar.
  3. Windows güvenlik duvarı sorarsa izin ver.

Linux / macOS
  ./baslat.sh

Oyunda: Çok Oyunculu > IP ile Katıl. Pencerede yazan adresi ve portu (47810) gir.
Aynı evdeyseniz Wi-Fi'de Dünya Ara da bulur. Farklı evler için modemde TCP 47810 portunu bu bilgisayara yönlendir
ya da oyundaki "Ücretsiz Online Sunucu" rehberini izle.

Yönetici: oyunda sol üstteki çok oyunculu göstergesine dokun ve yönetici şifresini yaz. Oyuncu çıkarma, izinler,
giriş biçimi, davet kodları ve oynanış ayarları açılır. Şifreyi değiştirmek için sunucu-ayar.json'daki "yonetici"
satırını değiştirip programı yeniden başlat.

Çalışırken yazılabilenler: oyuncular, davet, mesaj <yazı>, kaydet, kapat
Ayarlar: sunucu-ayar.json   Dünya: dunya/dunya.json (yedek almak için bu klasörü kopyala)
Dünyada kimse yokken zaman durur; dünya her dakika ve kapanışta kaydedilir.
"""
BAT = "@echo off\r\nchcp 65001 >nul\r\ncd /d \"%~dp0\"\r\nwhere py >nul 2>nul && (py -3 wildera_server.py) || (python wildera_server.py)\r\npause\r\n"
SH = "#!/bin/sh\ncd \"$(dirname \"$0\")\" && exec python3 wildera_server.py \"$@\"\n"


def build(out):
    os.makedirs(out, exist_ok=True)
    name = "wildera-sunucu-%s" % C.VERSION
    path = os.path.join(out, name + ".zip")
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        def put(arc, text=None, src=None, mode=0o644):
            i = zipfile.ZipInfo(name + "/" + arc, (2026, 1, 1, 0, 0, 0))
            i.compress_type = zipfile.ZIP_DEFLATED
            i.external_attr = (0o100000 | mode) << 16
            z.writestr(i, text.encode("utf-8") if text is not None else open(src, "rb").read())
        put("wildera_server.py", src=os.path.join(ROOT, "wildera_server.py"), mode=0o755)
        put("BENI-OKU.txt", READ % {"v": C.VERSION})
        put("Baslat-Windows.bat", BAT)
        put("baslat.sh", SH, mode=0o755)
        for d, dirs, files in os.walk(os.path.join(ROOT, "game")):
            dirs[:] = sorted(x for x in dirs if x != "__pycache__")
            for f in sorted(files):
                if not f.endswith(".pyc"):
                    p = os.path.join(d, f)
                    put(os.path.relpath(p, ROOT).replace(os.sep, "/"), src=p)
    return path


if __name__ == "__main__":
    p = build(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "bin"))
    print(p, os.path.getsize(p) // 1024, "KB")
