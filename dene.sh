#!/bin/bash
# Yeni doku sıkıştırmasıyla APK açılıyor mu, paketler ne kadar sürede açılıyor (yalnız deneme dalı)
PKG=org.wildera.wilderasurvival; mkdir -p sonuc
A=$(ls apk/*.apk | head -1); ls -la apk > sonuc/boy.txt; unzip -l "$A" | tail -1 >> sonuc/boy.txt
adb install -r "$A" > sonuc/install.txt 2>&1
adb logcat -c; date +%s > sonuc/t0
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1
for i in $(seq 1 100); do adb logcat -d | grep -q "PAKETBITTI" && break; sleep 3; done
date +%s > sonuc/t1; sleep 5; adb exec-out screencap -p > sonuc/menu.png
adb logcat -d > sonuc/logcat.txt; grep -h "PAKETSURE\|PAKETBITTI" sonuc/logcat.txt > sonuc/SONUC.txt
adb shell am force-stop $PKG; sleep 2; adb logcat -c; adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1; sleep 45
adb exec-out screencap -p > sonuc/menu2.png; adb logcat -d > sonuc/logcat2.txt; cat sonuc/SONUC.txt sonuc/boy.txt
