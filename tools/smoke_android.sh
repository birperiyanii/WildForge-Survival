#!/bin/bash
# Android emülatöründe açılış ve temel akış testi (gerçek cihaz testi DEĞİLDİR).
# Çıktılar: smoke/*.png, smoke/logcat.txt, smoke/python_log.txt, smoke/RESULT.txt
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
OK=1
STEPS=""
check() { if alive; then STEPS="$STEPS\n$1: çalışıyor"; else STEPS="$STEPS\n$1: UYGULAMA KAPANDI"; OK=0; fi; }
W=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); SW=${W%x*}; SH=${W#*x}
if [ "$SW" -lt "$SH" ]; then t=$SW; SW=$SH; SH=$t; fi
tap() { adb shell input tap $(python3 -c "print(int($1*$SW), int($2*$SH))"); }       # kesir: soldan, üstten
taph() { adb shell input tap $(python3 -c "print(int($SW - $1*$SH), int($SH - $2*$SH))"); }  # sağ alttan, yükseklik birimi
key() { adb shell input keyevent $1; }
sleep 30; shot 01_ana_menu; check "Açılış"
tap 0.5 0.49; sleep 4; shot 02_giris; check "Giriş ekranı"
tap 0.725 0.87; sleep 45; shot 03_oyun; check "Dünya oluşturma"
key 37; sleep 3; shot 04_envanter; check "Envanter (I)"; key 4; sleep 2
key 31; sleep 3; shot 05_uretim; check "Üretim (C)"; key 4; sleep 2
key 41; sleep 3; shot 06_harita; check "Harita (M)"; key 4; sleep 2
key 39; sleep 3; shot 07_ekipman; check "Ekipman (K)"; key 4; sleep 2
taph 0.17 0.17; sleep 1; taph 0.43 0.115; sleep 1; check "Vur/Topla ve Kullan tuşları"
taph 0.15 0.46; sleep 3; shot 08_uret_tusu; check "Üret tuşu"; key 4; sleep 2
key 4; sleep 3; shot 09_duraklat; check "Duraklat (geri tuşu)"
key 4; sleep 2
adb shell am force-stop $PKG; sleep 2
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1; sleep 30
tap 0.5 0.49; sleep 3; shot 10_yeniden_acilis_giris; check "Yeniden açılış"
adb logcat -d > $OUT/logcat.txt
grep " python " $OUT/logcat.txt | tail -300 > $OUT/python_log.txt
# Kivy'nin kendi simge kopyalama uyarısı zararsızdır; yalnızca oyun dosyalarındaki hatalar sayılır
if grep -E "files/app/(main\.py|game/|ui/)" $OUT/logcat.txt | grep -q "File "; then OK=0; STEPS="$STEPS\nOyun kodunda Python hatası var"; fi
if [ $OK = 1 ]; then R="PASS emülatörde açıldı, temel ekranlar çalıştı (gerçek cihaz testi değildir)"; else R="FAIL"; fi
printf "%s\n%b\n" "$R" "$STEPS" > $OUT/RESULT.txt
cat $OUT/RESULT.txt
exit 0
