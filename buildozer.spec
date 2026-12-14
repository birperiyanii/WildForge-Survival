[app]
title = WildForge Survival
package.name = wildforgesurvival
package.domain = org.wildforge
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,wav
source.exclude_dirs = tests,bin,.buildozer,tools,.github
version = 0.1.0
requirements = python3,kivy==2.3.0
orientation = landscape
fullscreen = 1
android.api = 34
android.minapi = 24
android.build_tools_version = 34.0.0
android.ndk = 25b
android.archs = arm64-v8a, armeabi-v7a
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
