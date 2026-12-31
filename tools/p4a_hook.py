"""python-for-android kancası (1.0.0.4.4): değiştirilebilir uygulama simgeleri. Manifest hazırlandıktan sonra, Gradle'dan önce
oyunun etkinliğini WilderaActivity yapar, her simge için bir activity-alias ekler ve simge dosyalarını res/ altına koyar.
Çizimler android/simge/ altında (tools/make_v1044_icon.py)."""
import json
import os
import re
import shutil

KOK = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ILK = "org.kivy.android.PythonActivity"
ASIL = "org.wildera.WilderaActivity"


def simgeler():
    with open(os.path.join(KOK, "android", "simge", "simgeler.json"), encoding="utf-8") as f:
        return [d["id"] for d in json.load(f)]


def manifest(s, ids):
    assert ASIL not in s, "manifest zaten islenmis"
    m = re.search(r'<activity android:name="%s".*?</activity>' % re.escape(ILK), s, re.S)
    assert m, "oyunun etkinligi bulunamadi"
    a = m.group(0).replace('android:name="%s"' % ILK, 'android:name="%s"' % ASIL, 1)
    a, n = re.subn(r"<intent-filter>\s*<action android:name=\"android.intent.action.MAIN\" />\s*"
                   r"<category android:name=\"android.intent.category.LAUNCHER\" />\s*</intent-filter>", "", a)
    assert n == 1, "baslatici suzgeci bulunamadi"
    for i, k in enumerate(ids):
        a += """
        <activity-alias android:name="%s" android:targetActivity="%s" android:enabled="%s" android:exported="true"
                  android:label="@string/app_name" android:icon="@mipmap/simge_%s">
            <intent-filter>
                <action android:name="android.intent.action.MAIN" />
                <category android:name="android.intent.category.LAUNCHER" />
            </intent-filter>
        </activity-alias>""" % (ILK if i == 0 else "org.wildera.Simge_" + k, ASIL, "false" if i else "true", k)
    a += """
        <receiver android:name="org.wildera.SimgeKoruma" android:exported="false">
            <intent-filter><action android:name="android.intent.action.MY_PACKAGE_REPLACED" /></intent-filter>
        </receiver>"""
    s = s[:m.start()] + a + s[m.end():]
    return s.replace('android:icon="@mipmap/icon"', 'android:icon="@mipmap/simge_%s"' % ids[0])


def kaynaklar(res, ids):
    for d in ("mipmap-xxhdpi", "drawable-nodpi", "mipmap-anydpi-v26"):
        os.makedirs(os.path.join(res, d), exist_ok=True)
    for k in ids:
        kay = os.path.join(KOK, "android", "simge", k)
        shutil.copy(kay + "_eski.png", os.path.join(res, "mipmap-xxhdpi", "simge_%s.png" % k))
        shutil.copy(kay + "_zemin.png", os.path.join(res, "drawable-nodpi", "simge_%s_zemin.png" % k))
        shutil.copy(kay + "_tek.png", os.path.join(res, "drawable-nodpi", "simge_%s_tek.png" % k))
        with open(os.path.join(res, "mipmap-anydpi-v26", "simge_%s.xml" % k), "w", encoding="utf-8") as f:
            f.write("""<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@drawable/simge_%s_zemin"/>
    <foreground android:drawable="@android:color/transparent"/>
    <monochrome android:drawable="@drawable/simge_%s_tek"/>
</adaptive-icon>
""" % (k, k))


def uygula(kok):
    """kok: içinde src/main/AndroidManifest.xml olan derleme klasörü."""
    ids = simgeler()
    y = os.path.join(kok, "src", "main", "AndroidManifest.xml")
    with open(y, encoding="utf-8") as f:
        s = f.read()
    with open(y, "w", encoding="utf-8") as f:
        f.write(manifest(s, ids))
    kaynaklar(os.path.join(kok, "src", "main", "res"), ids)
    print("Wildera: %d uygulama simgesi eklendi" % len(ids))


def after_apk_build(toolchain):
    uygula(os.getcwd() if os.path.exists("src/main/AndroidManifest.xml") else toolchain._dist.dist_dir)
