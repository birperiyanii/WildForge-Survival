#!/bin/bash
# Wildera Survival sunucusunu Ubuntu / Debian bir sunucuya kurar ve sürekli açık tutar.
# Kullanım (root):  bash sunucu-kur.sh "Dünyanın adı" "şifre" [sürüm] ["yönetici şifresi"]
# Aynı komut yeni bir sürümle yeniden çalıştırılırsa program güncellenir, dünya yerinde kalır.
set -e
AD="${1:-Wildera Sunucusu}"
SIFRE="${2:-}"
SURUM="${3:-1.0.0.4.2.0}"
YONETICI="${4:-}"
PORT=47810
ADRES="${WILDERA_ADRES:-https://github.com/birperiyanii/wildforge-survival/releases/download/v$SURUM/wildera-sunucu-$SURUM.zip}"
KOK=/opt/wildera
VERI=/var/lib/wildera

command -v python3 >/dev/null 2>&1 || { apt-get update -qq && apt-get install -y -qq python3; }
command -v curl >/dev/null 2>&1 || { apt-get update -qq && apt-get install -y -qq curl; }

TMP="$(mktemp -d)"
curl -fsSL --retry 5 -o "$TMP/sunucu.zip" "$ADRES"
python3 -I -m zipfile -e "$TMP/sunucu.zip" "$TMP/ac"
mkdir -p "$KOK" "$VERI"
if [ -d "$KOK/game" ]; then mv "$KOK/game" "$TMP/eski-game"; fi
cp -R "$TMP/ac/wildera-sunucu-$SURUM/." "$KOK/"

id wildera >/dev/null 2>&1 || useradd --system --home "$VERI" --shell /usr/sbin/nologin wildera
if [ ! -f "$VERI/sunucu-ayar.json" ]; then
  AD="$AD" SIFRE="$SIFRE" YONETICI="$YONETICI" PORT="$PORT" python3 -I - "$VERI/sunucu-ayar.json" <<'PY'
import json, os, sys
json.dump({"ad": os.environ["AD"][:40], "mod": "normal", "tohum": "", "sifre": os.environ["SIFRE"][:60],
           "yonetici": os.environ["YONETICI"][:60],
           "port": int(os.environ["PORT"])}, open(sys.argv[1], "w", encoding="utf-8"), ensure_ascii=False, indent=2)
PY
fi
chown -R wildera "$VERI"
chmod 600 "$VERI/sunucu-ayar.json"

cat > /etc/systemd/system/wildera.service <<UNIT
[Unit]
Description=Wildera Survival sunucusu
After=network-online.target
Wants=network-online.target

[Service]
User=wildera
ExecStart=/usr/bin/env python3 $KOK/wildera_server.py --sorma --klasor $VERI
Restart=always
RestartSec=5
KillSignal=SIGTERM
TimeoutStopSec=30

[Install]
WantedBy=multi-user.target
UNIT

# Sunucunun kendi güvenlik duvarı (Oracle'ın Ubuntu'sunda kapalı gelir)
if command -v iptables >/dev/null 2>&1; then
  iptables -C INPUT -p tcp --dport $PORT -j ACCEPT 2>/dev/null || iptables -I INPUT 1 -p tcp --dport $PORT -j ACCEPT
  command -v netfilter-persistent >/dev/null 2>&1 && netfilter-persistent save || true
fi
systemctl daemon-reload
systemctl enable wildera
systemctl restart wildera
rm -rf "$TMP"
echo "Wildera Survival $SURUM sunucusu kuruldu. Port: $PORT"
