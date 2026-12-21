"""WildForge Survival - masaüstü paket giriş noktası (v1.0.0.3.5, Windows / macOS / Linux).

PyInstaller bu dosyayı paketin ana betiği olarak kullanır (packaging/wildforge.spec). Oyun kodu değiştirilmez:
yalnızca paketlenmiş uygulamanın doğru klasörde, doğru pencere boyutuyla ve kapalı konsolla güvenle açılması
sağlanır. Kaynak ağaçtan da çalışır:  python packaging/desktop_entry.py

Ortam değişkenleri (isteğe bağlı):
  WF_W / WF_H               ilk pencere boyutu (varsayılan 1280x720)
  WF_SMOKE_SECONDS=N        açılış testi: N saniye sonra durum günlüğe yazılır ve uygulama kapanır
  WF_SMOKE_LOG=yol          açılış testi günlüğü (varsayılan: kullanıcı veri klasöründe wf_smoke.txt)
  WF_SMOKE_SHOT=yol.png     açılış testi ekran görüntüsü
  WF_SMOKE_PLAY=1           açılış testinde ayrıca yeni bir dünya oluşturulur; beklenen ekran "game" olur
"""

import os
import sys


def bundle_dir():
    """Oyun dosyalarının (main.py, game/, ui/, assets/) bulunduğu klasör."""
    if getattr(sys, "frozen", False):
        return getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(sys.executable)))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _quiet_streams():
    """Konsolsuz (pencereli) pakette sys.stdout / sys.stderr None olur; Kivy günlüğü ve print() çökmesin."""
    if sys.stdout is None or sys.stderr is None:
        os.environ.setdefault("KIVY_NO_CONSOLELOG", "1")
        sink = open(os.devnull, "w", encoding="utf-8")
        if sys.stdout is None:
            sys.stdout = sink
        if sys.stderr is None:
            sys.stderr = sink


def _ssl_certs():
    """Paketlenmiş Python'da (özellikle macOS) sistem sertifikaları bulunamayabilir: Mod indirme (HTTPS) için
    certifi paketi varsa onun sertifika listesi kullanılır."""
    if os.environ.get("SSL_CERT_FILE"):
        return
    try:
        import certifi
        path = certifi.where()
        if os.path.exists(path):
            os.environ["SSL_CERT_FILE"] = path
    except Exception:
        pass


def _gl_backend(base):
    """Windows paketinde varsayılan çizim arka ucu ANGLE (Direct3D üzerinden OpenGL ES): eski / sanal / uzak
    masaüstü ekran sürücülerinde Kivy'nin 'OpenGL 2.0 gerekli' hatasıyla kapanmasını önler. Kullanıcı
    KIVY_GL_BACKEND=glew ile eski davranışa dönebilir."""
    if sys.platform != "win32" or os.environ.get("KIVY_GL_BACKEND"):
        return
    if getattr(sys, "frozen", False) and os.path.exists(os.path.join(base, "libEGL.dll")):
        os.environ["KIVY_GL_BACKEND"] = "angle_sdl2"


def prepare():
    base = bundle_dir()
    if base not in sys.path:
        sys.path.insert(0, base)
    # main.py'deki göreli yollar (ör. App.icon = "assets/branding/icon.png") paket klasörüne göre çözülsün
    os.chdir(base)
    os.environ.setdefault("KIVY_NO_ARGS", "1")       # macOS'un -psn_* gibi argümanları Kivy'yi bozmasın
    _gl_backend(base)
    _quiet_streams()
    _ssl_certs()
    if sys.platform.startswith("linux"):
        # Kivy user_data_dir üst klasörü tek düzey os.mkdir ile açar: ~/.config yoksa açılışta çöker
        try:
            os.makedirs(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), exist_ok=True)
        except OSError:
            pass
    from kivy.config import Config
    Config.set("graphics", "width", os.environ.get("WF_W", "1280"))
    Config.set("graphics", "height", os.environ.get("WF_H", "720"))
    Config.set("graphics", "minimum_width", "960")
    Config.set("graphics", "minimum_height", "540")
    # Masaüstünde Esc = Kivy'nin varsayılanı uygulamayı kapatır. Oyun Esc'i duraklat / pencere kapat için
    # kullanır; ana menüde yanlışlıkla çıkış olmasın (pencere kapat düğmesi yine çıkar).
    Config.set("kivy", "exit_on_escape", "0")
    return base


def _smoke(app, seconds):
    """Açılış testi: ana menüye ulaşıldı mı? Sonucu günlüğe yazar, isteğe bağlı ekran görüntüsü alır, kapatır."""
    from kivy.clock import Clock
    from kivy.core.window import Window
    play = os.environ.get("WF_SMOKE_PLAY") == "1"
    want = "game" if play else "menu"
    menu_seen = []

    def start_world(dt):
        menu_seen.append(getattr(getattr(app, "sm", None), "current", None))
        from game.modes import MODE_ORDER
        app.create_world("Paket Testi", 12345, MODE_ORDER[0])

    if play:
        Clock.schedule_once(start_world, max(3.0, seconds / 3.0))

    def finish(dt):
        try:
            from game import config as C
            ver = C.VERSION
        except Exception as e:                     # pragma: no cover - yalnızca bozuk pakette
            ver = "?(%s)" % e
        sm = getattr(app, "sm", None)
        current = sm.current if sm is not None else None
        lines = ["WF_SMOKE frozen=%s platform=%s" % (bool(getattr(sys, "frozen", False)), sys.platform),
                 "WF_SMOKE version=%s" % ver,
                 "WF_SMOKE screen=%s" % current,
                 "WF_SMOKE first_screen=%s" % (menu_seen[0] if menu_seen else current),
                 "WF_SMOKE window=%dx%d" % tuple(Window.size),
                 "WF_SMOKE sounds=%d" % len(getattr(app, "sounds", {}) or {}),
                 "WF_SMOKE user_data_dir=%s" % app.user_data_dir,
                 "WF_SMOKE %s" % ("%s_OK" % want.upper() if current == want else "%s_FAIL" % want.upper())]
        if play:
            g = getattr(getattr(app, "game_screen", None), "game", None)
            lines.insert(-1, "WF_SMOKE world=%s" % (getattr(g, "world_name", None) if g is not None else None))
        shot = os.environ.get("WF_SMOKE_SHOT")
        if shot:
            try:
                d = os.path.dirname(os.path.abspath(shot))
                os.makedirs(d, exist_ok=True)
                saved = Window.screenshot(name=shot)
                # Kivy dosya adına sayı ekler (ad0001.png): istenen ada taşı
                if saved and os.path.abspath(saved) != os.path.abspath(shot) and os.path.exists(saved):
                    os.replace(saved, shot)
                lines.append("WF_SMOKE shot=%s" % shot)
            except Exception as e:
                lines.append("WF_SMOKE shot_error=%s" % e)
        log = os.environ.get("WF_SMOKE_LOG") or os.path.join(app.user_data_dir, "wf_smoke.txt")
        try:
            with open(log, "w", encoding="utf-8") as f:
                f.write("\n".join(lines) + "\n")
        except OSError:
            pass
        for ln in lines:
            print(ln)
        app.stop()

    Clock.schedule_once(finish, seconds)


def main():
    prepare()
    from main import WildForgeApp
    app = WildForgeApp()
    seconds = os.environ.get("WF_SMOKE_SECONDS")
    if seconds:
        _smoke(app, float(seconds))
    app.run()


if __name__ == "__main__":
    main()
