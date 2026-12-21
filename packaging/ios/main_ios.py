"""WildForge Survival - iOS giriş noktası (v1.0.0.3.5).

kivy-ios, uygulama klasöründeki main.py'yi çalıştırır. packaging/ios/stage_app.py bu dosyayı paket klasörüne
main.py olarak, oyunun asıl main.py'sini wildforge_main.py olarak kopyalar. Oyun kodu değişmez; burada yalnızca
iOS'a özgü hazırlık yapılır:
- HTTPS (Mod indirme) için certifi sertifika listesi (iOS'taki Python'da sistem sertifikaları yoktur),
- asıl modül 'main' adıyla da kayıtlı olur (ileride 'import main' yapan kod için).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
os.chdir(HERE)

if not os.environ.get("SSL_CERT_FILE"):
    try:
        import certifi
        if os.path.exists(certifi.where()):
            os.environ["SSL_CERT_FILE"] = certifi.where()
    except Exception:
        pass

import wildforge_main  # noqa: E402

sys.modules.setdefault("main", wildforge_main)

if __name__ == "__main__":
    wildforge_main.WildForgeApp().run()
