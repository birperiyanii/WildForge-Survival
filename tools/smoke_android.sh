#!/bin/bash
# Android emülatöründe açılış ve temel akış testi (gerçek cihaz testi DEĞİLDİR).
# Çıktılar: smoke/*.png, smoke/logcat.txt, smoke/python_log.txt, smoke/RESULT.txt
set -x
PKG=org.wildera.wilderasurvival      # 1.0.0.3.9: yeni paket kimliği (Wildera Survival)
OUT=smoke
mkdir -p $OUT
APK=$(ls apk/*.apk | head -1)
adb install -r "$APK" > $OUT/install.txt 2>&1
cat $OUT/install.txt
adb logcat -c
adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1
shot() { adb exec-out screencap -p > "$OUT/$1.png"; }
front() { adb shell dumpsys activity activities | grep -E "mResumedActivity|topResumedActivity" | grep -q $PKG; }
OK=1
STEPS=""
check() { if front; then STEPS="$STEPS\n$1: uygulama önde, çalışıyor"; else STEPS="$STEPS\n$1: UYGULAMA ÖNDE DEĞİL / KAPANDI"; OK=0; fi; }
W=$(adb shell wm size | grep -o '[0-9]*x[0-9]*' | tail -1); SW=${W%x*}; SH=${W#*x}
if [ "$SW" -lt "$SH" ]; then t=$SW; SW=$SH; SH=$t; fi
# oyun, yoğunluğu ekran yüksekliği ~430 dp olacak biçimde ayarlar (main.normalize_density)
DP=$(python3 -c "print($SH/430.0)")
tap() { adb shell input tap $(python3 -c "print(int($1*$SW), int($2*$SH))"); }          # kesir: soldan, üstten
taph() { adb shell input tap $(python3 -c "print(int($SW - $1*$SH), int($SH - $2*$SH))"); }  # sağ alttan, yükseklik birimi
key() { adb shell input keyevent $1; }
# ilk açılışta dosyalar çıkarılır: ana döngü başlayana kadar bekle (en fazla 150 sn), sonra menünün çizilmesi için 6 sn
waitloop() { for i in $(seq 1 75); do adb logcat -d | grep -q "Start application main loop" && break; sleep 2; done; sleep 6; }
waitloop; shot 01_ana_menu; check "Açılış (ana menü)"
tap 0.5 0.49; sleep 4; shot 02_giris; check "Giriş ekranı"
# 'Dünyayı Oluştur': panelin altı (0.025H) + iç boşluk 18dp + satır yarısı 27dp
Y=$(python3 -c "print(1 - (0.025*$SH + 45*$DP)/$SH)")
# v1.0.0.3.8: ilk dünyada "Öğretici gösterilsin mi?" sorusu çıkar; geri tuşu "Hayır" sayılır ve dünya oluşturulur
# soru penceresi ekranın 0.6x0.68'i, ortada; "Hayır" sağ alttaki düğme (alt kenardan 14dp + 26dp yukarıda)
YN=$(python3 -c "print(0.84 - 40*$DP/$SH)")
tap 0.725 $Y; sleep 8; shot 02a_karakter
# 1.0.0.4.2: 1 kişilik ve 1 başlangıç eşyası seçilmeden "Kaydet ve Oyna" açılmaz (ilk kart > Seç)
tap 0.1375 0.862; sleep 4; tap 0.2 0.233; sleep 2; shot 02c_kisilik; tap 0.795 0.816; sleep 3
tap 0.32 0.862; sleep 4; tap 0.2175 0.233; sleep 2; shot 02d_baslangic_esyasi; tap 0.795 0.816; sleep 3
tap 0.844 0.096; sleep 8; shot 02b_ogretici_sorusu; tap 0.65 $YN; sleep 45; shot 03_oyun; check "Dünya oluşturma ve oyun ekranı"
key 37; sleep 3; shot 04_envanter; check "Envanter (I tuşu)"; key 111; sleep 2
key 31; sleep 3; shot 05_uretim; check "Üretim (C tuşu)"; key 111; sleep 2
key 41; sleep 3; shot 06_harita; check "Harita (M tuşu)"; key 111; sleep 2
key 39; sleep 3; shot 07_ekipman; check "Ekipman yuvaları çantada (K tuşu)"; key 111; sleep 2
# 16:9 emülatörde alt sıra tam genişlikte, eylem tuşları onun üstünde (ui/hud2.default_layout)
taph 0.17 0.33; sleep 1; taph 0.43 0.275; sleep 1; check "Vur/Topla ve Kullan tuşları"
taph 0.164 0.836; sleep 3; shot 08_mini_harita; check "Mini haritaya dokunma (harita açılır)"; key 111; sleep 2
key 111; sleep 2; shot 09_geri_tusu; check "Geri tuşu oyunda (Duraklat açılır, oyundan atmaz)"
key 111; sleep 3; shot 10_duraklat_kapandi; check "Geri tuşu Duraklat'ı kapatır"
adb shell am force-stop $PKG; sleep 2
adb logcat -d > $OUT/logcat_all.txt; adb logcat -c; adb shell monkey -p $PKG -c android.intent.category.LAUNCHER 1; waitloop
tap 0.5 0.49; sleep 3; tap 0.62 0.08; sleep 3; shot 11_yeniden_acilis_kayitli; check "Yeniden açılış ve kayıtlı dünyalar"
adb logcat -d >> $OUT/logcat_all.txt; cp $OUT/logcat_all.txt $OUT/logcat.txt
# v0.4.1: tek adb dokunuşu oyuna kaç kez ulaştı? (Android'de dokunmatik + fare benzetimi kopyası)
TN=$(grep -c "WFTOUCH #" $OUT/logcat.txt); TD=$(grep -c "WFTOUCH ikinci" $OUT/logcat.txt)
grep "WFTOUCH" $OUT/logcat.txt | head -60 > $OUT/touches.txt
STEPS="$STEPS\nDokunuş günlüğü: $TN dokunuş işlendi, $TD kopya dokunuş yok sayıldı (ayrıntı: touches.txt)"
grep " python " $OUT/logcat.txt | tail -300 > $OUT/python_log.txt
# Kivy'nin kendi simge kopyalama uyarısı zararsızdır; yalnızca oyun dosyalarındaki hatalar sayılır
if grep -E "files/app/(main\.py|game/|ui/)" $OUT/logcat.txt | grep -q "File "; then OK=0; STEPS="$STEPS\nOyun kodunda Python hatası var"; fi
if [ $OK = 1 ]; then R="PASS emülatörde açıldı, temel ekranlar çalıştı (gerçek cihaz testi değildir; ekran görüntülerine bakılmalı)"; else R="FAIL"; fi
printf "%s\n%b\n" "$R" "$STEPS" > $OUT/RESULT.txt
cat $OUT/RESULT.txt
exit 0
