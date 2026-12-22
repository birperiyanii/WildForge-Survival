[app]
title = WildForge Survival
package.name = wildforgesurvival
package.domain = org.wildforge
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,wav,bin,ttf,otf,txt
source.exclude_dirs = tests,bin,.buildozer,tools,.github,shots,assets/source
version = 1.0.0.3.5
requirements = python3,kivy==2.3.0
orientation = landscape
presplash.filename = %(source.dir)s/assets/branding/presplash.png
icon.filename = %(source.dir)s/assets/branding/icon.png
android.presplash_color = #1E3420
android.permissions = INTERNET, ACCESS_NETWORK_STATE, ACCESS_WIFI_STATE, CHANGE_WIFI_MULTICAST_STATE, BLUETOOTH, BLUETOOTH_ADMIN, BLUETOOTH_CONNECT, BLUETOOTH_SCAN, BLUETOOTH_ADVERTISE, ACCESS_FINE_LOCATION, ACCESS_COARSE_LOCATION
fullscreen = 1
android.api = 34
android.build_tools_version = 34.0.0
android.numeric_version = 10000306
android.minapi = 24
android.ndk = 25b
p4a.branch = v2024.01.21
android.archs = arm64-v8a, x86_64
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
