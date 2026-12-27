# Ücretsiz sunucu rehberi (1.0.0.4.2.0)

Wildera Survival dünyasını en fazla 6 kişi için sürekli açık tutmanın üç yolu var. Oyunda hepsi
**Çok Oyunculu > Ücretsiz Sunucu Kur** altında.

| Yol | Dünya nerede | Ne zaman açık |
|---|---|---|
| Bu Telefon | Senin telefonunda | Oyun açık kaldığı sürece |
| Bilgisayar | Evdeki bilgisayarda | Bilgisayar ve program açık kaldığı sürece |
| Online Sunucu | İnternetteki ücretsiz bulut sunucusunda | Her zaman; kimsenin cihazı açık durmaz |

Üçünde de dünya açık, şifreli ya da davetli olabilir. Davetli dünyaya bir kişilik, tek kullanımlık kodla girilir.

Bilgisayar ve online sunucudaki dünyanın sahibi yoktur. İçeride kimse yokken zaman durur, açlık ve gece ilerlemez.

## Yönetici şifresi

Sahipsiz dünyayı yönetici şifresini bilen yönetir. Oyunda soldaki çok oyunculu göstergesine dokun, şifreyi yaz ve
**Yönetici Girişi**'ne bas. Açılan **Sunucu Yönetimi** penceresinde oyuncu çıkarma ve geri alma, izinler, dünyaya giriş
biçimi, davet kodları, uyku ve oynanış ayarları var. Çıkarılan oyuncu, sen geri alana kadar giriş şifresini bilse de
giremez. Bu şifreyi giriş şifresinden farklı seç ve yalnız güvendiğin kişiyle paylaş.

## Bilgisayarda

1. Sürüm sayfasından `wildera-sunucu-1.0.0.4.2.0.zip` dosyasını indir ve bir klasöre çıkar.
2. Windows: [python.org](https://www.python.org/downloads/) adresinden Python 3 kur, sonra `Baslat-Windows.bat`
   dosyasına çift tıkla. Linux ve macOS: `./baslat.sh`.
3. Dünyanın adını, modunu, giriş biçimini ve yönetici şifresini yaz. Pencerede adres ve port görünür.
4. Aynı evdekiler oyunda **Wi-Fi'de Dünya Ara** ile girer. Dışarıdan girilecekse modemde TCP 47810 portunu bu
   bilgisayara yönlendir.

Pencereye yazılabilen komutlar: `oyuncular`, `davet` (yeni davet kodu), `mesaj <metin>`, `kaydet`, `kapat`. Dünya `dunya` klasöründe durur.

## Online sunucu (Oracle Cloud Always Free)

Hesabı sen açarsın ve şartlarını sen kabul edersin. Kimlik doğrulaması için kredi kartı ya da banka kartı istenir;
sanal ve ön ödemeli kartlar kabul edilmez. Oracle'a göre Always Free sınırları içinde ücret alınmaz
([sık sorulanlar](https://www.oracle.com/cloud/free/faq/)). 18 yaşından küçüksen hesabı bir büyüğün açsın.

1. [oracle.com/cloud/free](https://www.oracle.com/cloud/free/) adresinde **Start for free** ile hesabını aç.
2. Oyunda **Online Sunucu** sekmesinde dünyanın adını, giriş ve yönetici şifresini yazıp **Kurulum Metnini Kopyala**'ya bas.
   Metin şuna benzer:

   ```bash
   #!/bin/bash
   curl -fsSL https://github.com/birperiyanii/wildforge-survival/releases/download/v1.0.0.4.2.0/sunucu-kur.sh | bash -s -- 'Bizim Dünya' 'sifremiz' 1.0.0.4.2.0 'yonetici-sifrem'
   ```

3. Oracle'da **Create a VM instance**:
   - **Image:** Canonical Ubuntu 22.04 ya da daha yenisi.
   - **Shape:** üstünde **Always Free-eligible** yazan bir seçenek. Ampere A1 (1 OCPU, 6 GB) daha rahat çalışır;
     yer yoksa E2.1.Micro da olur.
   - **Networking:** Create new virtual cloud network, yeni public subnet ve **Assign a public IPv4 address**.
   - **SSH keys:** anahtarı indirip sakla.
   - **Advanced options > Management > Initialization script:** kopyaladığın metni yapıştır. Yalnız dosya istiyorsa
     metni `kur.sh` adıyla kaydedip o dosyayı seç.
   - **Create**.
4. Kapıyı aç: **Networking > Virtual Cloud Networks >** kendi ağın **>** subnet **> Default Security List >
   Add Ingress Rules**. Source CIDR `0.0.0.0/0`, IP Protocol `TCP`, Destination Port Range `47810`.
5. Birkaç dakika sonra **Compute > Instances** sayfasındaki **Public IP address** değerini oyunda **IP ile Katıl**'a
   yaz (port 47810). Aynı adresi ve şifreyi arkadaşlarına ver.

Adımlar Oracle'ın kendi belgelerinden derlendi:
[sunucu oluşturma](https://docs.oracle.com/iaas/Content/Compute/Tasks/launchinginstance.htm),
[Ubuntu örneği ve ağ kuralı](https://docs.oracle.com/en-us/iaas/Content/developer/apache-on-ubuntu/01oci-ubuntu-apache-summary.htm),
[ücretsiz sınırlar](https://docs.oracle.com/en-us/iaas/Content/FreeTier/resourceref.htm).
Oracle ekranların yerini ve adını değiştirebilir.

### Kurulum metni çalışmadıysa

Bilgisayarında terminal aç: `ssh -i indirdigin-anahtar.key ubuntu@SUNUCU_IP`, sonra `sudo bash` yaz ve metnin `curl`
ile başlayan satırını yapıştır.

### Güncelleme

Oyunun ve sunucunun sürümü aynı olmalı. Yeni sürüm çıkınca oyundan yeni kurulum metnini kopyalayıp aynı yolla
(`ssh`, `sudo bash`) çalıştır. Dünya silinmez, eski şifreler de aynı kalır.

### Yedek

Oracle uzun süre boş duran ücretsiz sunucuları geri alabilir ve 30 gün kullanılmayan hesabı askıya alabilir. O yüzden
arada bir dünyanın kopyasını al:

```bash
ssh -i indirdigin-anahtar.key ubuntu@SUNUCU_IP "sudo cat /var/lib/wildera/dunya/dunya.json" > dunya-yedek.json
```

### Neden Google Cloud değil

Google'ın ücretsiz sunucusu ayda yalnız 1 GB internet çıkışı verir
([ücretsiz sınırlar](https://docs.cloud.google.com/free)). Ölçümümüze göre oyuncu başına saniyede yaklaşık 15-21 KB
gider; bu kota bir oyuncuya ayda yaklaşık 15 saat yeter, 6 kişiye yetmez.
