#!/bin/bash
# 1.0.0.4.4 uygulama simgesi değiştirme denemesi (küçük deneme uygulaması; oyunun gerçek WilderaActivity + SimgeKoruma + kanca kodu)
P=org.wildera.simgedeneme; O=sonuc; mkdir -p $O; R=$O/SONUC.txt; : > $R; FAIL=0
adb root > /dev/null 2>&1; sleep 3; adb wait-for-device
sayi() { adb shell cmd package query-activities --brief -a android.intent.action.MAIN -c android.intent.category.LAUNCHER | grep "$P/" | tr -d ' \r'; }
bak() { L=$(sayi); N=$(echo "$L" | grep -c "$P/"); if [ "$N" = 1 ] && [ "$L" = "$P/$2" ]; then echo "TAMAM  $1: $L" >> $R; else echo "HATA   $1: beklenen $2, bulunan ($N) $L" >> $R; FAIL=1; fi; }
canli() { if [ "$(adb shell pidof $P | tr -d '\r')" = "$2" ] && [ -n "$2" ]; then echo "       $1: uygulama kapanmadı" >> $R; else echo "       $1: UYGULAMA KAPANDI" >> $R; fi; }
ekran() { adb shell input keyevent 3; sleep 2; adb shell input swipe 540 1700 540 300 250; sleep 3; adb exec-out screencap -p > $O/$1.png; adb shell input keyevent 3; sleep 1; }
ac() { adb shell monkey -p $P -c android.intent.category.LAUNCHER 1 > /dev/null 2>&1; sleep 3; adb shell dumpsys activity activities | grep -E "mResumedActivity|topResumedActivity" | grep -q "$P/" && echo "       $1: simgeden açıldı" >> $R || { echo "HATA   $1: SİMGEDEN AÇILMADI" >> $R; FAIL=1; }; }
degis() { adb shell am start -n $P/org.wildera.WilderaActivity --es simge $1 > /dev/null; sleep 2; PID=$(adb shell pidof $P | tr -d '\r'); sleep 14; }
echo "Android API $(adb shell getprop ro.build.version.sdk | tr -d '\r')" >> $R
adb install -r apk/eski1.apk; sleep 4
bak "Eski sürüm" org.kivy.android.PythonActivity
# ana ekrana kısayol: başlatıcının kendi veritabanına bakılır
ac "Eski sürüm"; ekran 1-eski
adb install -r apk/yeni2.apk; sleep 5
bak "Eski sürümden güncelleme" org.kivy.android.PythonActivity; ac "Güncelleme sonrası"; ekran 2-guncelleme
degis kamp; bak "Gece kampı seçildi" org.wildera.Simge_kamp; canli "Değişim" "$PID"; ac "Gece kampı"; ekran 3-kamp
degis agac; bak "Dev ağaç seçildi" org.wildera.Simge_agac; canli "Değişim" "$PID"; ac "Dev ağaç"
adb install -r apk/yeni3.apk; sleep 5
bak "Seçiliyken yeni güncelleme" org.wildera.Simge_agac; ac "Güncelleme"; ekran 4-guncelleme-agac
adb reboot; adb wait-for-device; for i in $(seq 1 60); do [ "$(adb shell getprop sys.boot_completed | tr -d '\r')" = 1 ] && break; sleep 2; done; sleep 12
bak "Telefon yeniden başladı" org.wildera.Simge_agac
degis harf; bak "Varsayılana dönüş" org.kivy.android.PythonActivity; canli "Değişim" "$PID"; ac "W harfi"
degis yokboyle; bak "Olmayan simge istendi" org.kivy.android.PythonActivity
adb root > /dev/null 2>&1; sleep 2; adb wait-for-device
adb shell pm disable $P/org.kivy.android.PythonActivity > /dev/null; echo "       bozuk durum: açık simge sayısı $(sayi | grep -c "$P/")" >> $R
adb install -r apk/yeni4.apk; sleep 6
bak "Hiç simge kalmamışken güncelleme (koruma)" org.kivy.android.PythonActivity
adb uninstall $P > /dev/null; adb install apk/yeni4.apk; sleep 4; bak "Sıfırdan kurulum" org.kivy.android.PythonActivity; ekran 5-sifirdan
adb logcat -d -s simge wildera AndroidRuntime > $O/logcat.txt
[ $FAIL = 0 ] && echo "PASS" >> $R || echo "FAIL" >> $R
cat $R
