#!/bin/bash
# Android emülatöründe açılış ve temel akış testi. Çıktılar: smoke/*.png, smoke/logcat.txt, smoke/RESULT.txt
set -x
PKG=org.wildforge.wildforgesurvival
OUT=smoke
mkdir -p $OUT
APK=$(ls apk/*.apk | head -1)
adb install -r "$APK" > $OUT/install.txt 2>&1
cat $OUT/install.txt
adb logcat -c
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1
shot() { adb exec-out screencap -p > "$OUT/$1.png"; }
alive() { adb shell pidof $PKG > /dev/null; }
sleep 25; shot 01_acilis_25sn
sleep 35; shot 02_acilis_60sn
OK=1
alive || OK=0
# Ana menüde "Giriş" düğmesi ekranın ortasında; dokun ve yeni dünya ekranına geç
W=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); SW=${W%x*}; SH=${W#*x}
if [ "$SW" -lt "$SH" ]; then t=$SW; SW=$SH; SH=$t; fi
adb shell input tap $((SW/2)) $((SH*56/100)); sleep 4; shot 03_giris
adb shell input tap $((SW*70/100)) $((SH*91/100)); sleep 40; shot 04_oyun
alive || OK=0
adb shell input keyevent 4; sleep 3; shot 05_geri
adb shell am force-stop $PKG; sleep 2
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1; sleep 40; shot 06_yeniden_acilis
alive || OK=0
adb logcat -d > $OUT/logcat.txt
grep -iE "python|kivy|Traceback|Error" $OUT/logcat.txt | grep -v "^.*ResourceType" | tail -150 > $OUT/python_log.txt
if grep -q "Traceback" $OUT/logcat.txt; then OK=0; fi
if [ $OK = 1 ]; then echo "PASS emülatörde açıldı ve çalışıyor (gerçek cihaz testi değildir)" > $OUT/RESULT.txt
else echo "FAIL uygulama kapandı ya da Python hatası var; python_log.txt'ye bak" > $OUT/RESULT.txt; fi
cat $OUT/RESULT.txt
exit 0
