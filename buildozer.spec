[app]
title = WildForge Survival
package.name = wildforgesurvival
package.domain = org.wildforge
source.dir = .
source.include_exts = py,png,jpg,kv,atlas,json,wav,bin,ttf,otf,txt
source.exclude_dirs = tests,bin,.buildozer,tools,.github,shots
version = 0.3.0
requirements = python3,kivy==2.3.0
orientation = landscape
fullscreen = 1
android.api = 34
android.minapi = 24
android.ndk = 25b
p4a.branch = v2024.01.21
android.archs = arm64-v8a, x86_64
android.allow_backup = True
android.accept_sdk_license = True

[buildozer]
log_level = 2
warn_on_root = 1
