# Aracı Sunucu (Relay) Kurulumu — İnternet Üzerinden Çok Oyunculu

Farklı ağlardaki iki cihaz (ev modemi NAT'ı, mobil veri CGNAT'ı) çoğu zaman birbirine doğrudan bağlanamaz.
Oyun bu yüzden internet bağlantısında küçük bir **aracı sunucu** kullanır: Host bir oda koduyla kaydolur,
misafir aynı kodla katılır, sunucu iki bağlantının baytlarını birbirine aktarır. Oyun verisi sunucuda
yorumlanmaz; kimlik, kural ve eşya denetimi Host'ta yapılır.

**Hazır, herkese açık bir sunucu yoktur.** Sunucu olmadan internet üzerinden her koşulda bağlantı kurulamaz.

## Gereksinimler
- Herkese açık IP'si olan bir makine (örnek: aylık 3–6 USD'lik en küçük VPS; 1 vCPU, 512 MB RAM yeter).
- Python 3.8+, açık bir TCP portu (varsayılan 47812).
- Trafik: oturum başına yaklaşık 5–25 KB/s (konum, canlılar, dünya farkları). 100 eşzamanlı oda ≈ 1–2 MB/s.

## Çalıştırma
```
python3 tools/relay_server.py --port 47812
```
Kalıcı çalıştırma için (systemd örneği):
```
[Unit]
Description=WildForge relay
After=network.target
[Service]
ExecStart=/usr/bin/python3 /opt/wildforge/tools/relay_server.py --port 47812
Restart=always
[Install]
WantedBy=multi-user.target
```
Güvenlik duvarında yalnızca 47812/TCP açılmalıdır.

## Oyunda kullanım
Çok Oyunculu > Ayarlar > Aracı sunucu adresi: `sunucu-adresi:47812`. Host "İnternet üzerinden" ile oda açar ve
oda kodunu paylaşır; misafir aynı kodla katılır.

## Sınırlar
- Her eşleşme 1 Host + 1 misafir bağlantısıdır; 1.0.0.4.0'ten beri Host aynı kodu yeniden kaydeder, böylece 5 misafir
  sırayla girebilir. Sunucunun kendisi değişmedi.
- Eşleşme bekleme süresi 10 dakika; en fazla 500 açık oda.
- Sunucu şifreleme yapmaz (TLS yok). Oda kodu tahmin edilmesi zor rastgele bir koddur; Host her katılımı onaylar.
- Gerçek cihazlarla farklı operatörler üzerinden test edilmedi (bkz. TEST_REPORT.md).
