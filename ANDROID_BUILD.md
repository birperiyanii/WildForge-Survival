# Android APK Derleme

APK, GitHub Actions'taki `build-apk.yml` iş akışıyla Buildozer kullanılarak derlenir (Ubuntu, Python 3, Kivy 2.3.0,
Android SDK/NDK Buildozer'ın indirdiği sürümler). Sürüm numarası `game/config.py` içindeki `VERSION`'dan alınır.

- Uygulama adı: WildForge Survival · Paket: `org.wildforge.wildforgesurvival` · Yön: yatay (landscape)
- İzinler: INTERNET, ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE, CHANGE_WIFI_MULTICAST_STATE, BLUETOOTH,
  BLUETOOTH_ADMIN, BLUETOOTH_CONNECT, BLUETOOTH_SCAN
- Çıktılar: `apk-<sürüm>` dalı (APK), `smoke-<sürüm>` dalı (emülatör açılış testi ekran görüntüleri ve günlükler),
  `v<sürüm>` Release.

Yerelde derleme: `pip install buildozer cython && buildozer android debug` (Linux, ~10 GB disk, ilk derleme 30–60 dk).
`assets/source` klasörü APK'ya alınmaz (yalnız kaynak çizimler).
