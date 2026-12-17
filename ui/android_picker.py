"""v1.1.1 Android sistem dosya seçici (Storage Access Framework) ile .zip seçme.
Android 11+ uygulamaların İndirilenler klasörünü doğrudan okumasına izin vermez; bu yüzden dosya sistem seçicisiyle
seçilir ve ContentResolver üzerinden okunup oyunun kendi klasörüne kopyalanır (ek izin gerekmez).
Yalnız Android'de çalışır (pyjnius, python-for-android ile gelir). Gerçek cihazda henüz denenmedi."""
import os

REQ = 4711


def available():
    try:
        import jnius  # noqa: F401
        from android import activity  # noqa: F401
        return True
    except Exception:
        return False


def pick_zip(dest_dir, on_done):
    """Seçiciyi açar. on_done(yol ya da None, hata metni ya da None) ana iş parçacığında çağrılmaz; çağıran
    Clock.schedule_once ile arayüze döner."""
    from jnius import autoclass
    from android import activity
    Intent = autoclass("android.content.Intent")
    PythonActivity = autoclass("org.kivy.android.PythonActivity")
    act = PythonActivity.mActivity
    intent = Intent(Intent.ACTION_OPEN_DOCUMENT)
    intent.addCategory(Intent.CATEGORY_OPENABLE)
    intent.setType("*/*")
    String = autoclass("java.lang.String")
    mimes = [String("application/zip"), String("application/x-zip-compressed"), String("application/octet-stream")]
    try:
        intent.putExtra(Intent.EXTRA_MIME_TYPES, mimes)
    except Exception:
        pass

    def result(request, code, data):
        if request != REQ:
            return
        activity.unbind(on_activity_result=result)
        if code != -1 or data is None:
            on_done(None, None)
            return
        try:
            uri = data.getData()
            os.makedirs(dest_dir, exist_ok=True)
            out = os.path.join(dest_dir, "secilen_mod.zip")
            stream = act.getContentResolver().openInputStream(uri)
            total = 0
            with open(out, "wb") as f:
                buf = bytearray(65536)
                while True:
                    n = stream.read(buf)
                    if n is None or n < 0:
                        break
                    f.write(bytes(buf[:n]))
                    total += n
                    if total > 32 * 1024 * 1024:
                        raise ValueError("Dosya çok büyük")
            stream.close()
            on_done(out, None)
        except Exception as e:
            on_done(None, str(e))
    activity.bind(on_activity_result=result)
    act.startActivityForResult(intent, REQ)
