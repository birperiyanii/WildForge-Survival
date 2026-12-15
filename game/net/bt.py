"""v0.5.1 Bluetooth (Classic, RFCOMM) taşıma katmanı — yalnızca Android.

Telefonlar önce Android ayarlarından eşleştirilir. Host bir RFCOMM dinleyicisi açar; misafir eşleşmiş cihazlar
listesinden Host'u seçer. Bağlantı, TCP ile aynı Conn sınıfıyla (aynı protokol) sarılır: oyunun geri kalanı
farkı bilmez. Masaüstünde (pyjnius yok) available() False döner ve arayüz bunu açıkça söyler.

DİKKAT: Bu katman gerçek iki telefonda denenmedi (geliştirme ortamında Bluetooth donanımı yok)."""

import threading

APP_UUID = "6e3f2a10-5b1c-4e6a-9c1e-77f0f1a5d0b5"      # WildForge'a özgü hizmet kimliği
SERVICE_NAME = "WildForgeSurvival"


def _jni():
    from jnius import autoclass  # noqa: WPS433 (yalnızca Android'de vardır)
    return autoclass


def available():
    try:
        autoclass = _jni()
        a = autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        return a is not None
    except Exception:
        return False


def request_permissions(cb=None):
    """Android 12+ çalışma anı izinleri (BLUETOOTH_CONNECT). Eski sürümlerde manifest izni yeter."""
    try:
        from android.permissions import request_permissions as rp, Permission
        perms = [getattr(Permission, n) for n in ("BLUETOOTH_CONNECT", "BLUETOOTH_SCAN") if hasattr(Permission, n)]
        if perms:
            rp(perms, (lambda p, g: cb and cb(all(g))) if cb else None)
            return
    except Exception:
        pass
    if cb:
        cb(True)


def adapter_state():
    """(açık mı, açıklama)"""
    try:
        a = _jni()("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        if a is None:
            return False, "Bu cihazda Bluetooth yok."
        if not a.isEnabled():
            return False, "Bluetooth kapalı: telefonun ayarlarından aç."
        return True, "Bluetooth açık."
    except Exception as e:
        return False, "Bluetooth yalnızca Android sürümünde çalışır (%s)." % type(e).__name__


def bonded_devices():
    """Eşleşmiş cihazlar: [(ad, adres)]."""
    out = []
    try:
        a = _jni()("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        for d in a.getBondedDevices().toArray():
            out.append((d.getName() or d.getAddress(), d.getAddress()))
    except Exception:
        pass
    return out


class BTSock:
    """BluetoothSocket'i soket benzeri arayüzle sarar (Conn bunu kullanır)."""

    def __init__(self, jsock):
        self.j = jsock
        self.ins = jsock.getInputStream()
        self.outs = jsock.getOutputStream()

    def setsockopt(self, *a):
        pass

    def settimeout(self, t):
        pass

    def recv(self, n):
        first = self.ins.read()                 # bekler (veri gelene ya da bağlantı kapanana kadar)
        if first < 0:
            return b""
        out = bytearray([first & 0xFF])
        k = min(n - 1, self.ins.available())
        for _ in range(k):
            b = self.ins.read()
            if b < 0:
                break
            out.append(b & 0xFF)
        return bytes(out)

    def sendall(self, data):
        try:
            self.outs.write(bytearray(data))
            self.outs.flush()
        except Exception as e:
            raise OSError(str(e))

    def shutdown(self, how):
        pass

    def close(self):
        try:
            self.j.close()
        except Exception:
            pass


class BTServer:
    """Host: tek misafir için RFCOMM dinler; bağlanınca on_conn(Conn) çağrılır."""

    def __init__(self, on_conn, on_status):
        self.on_conn = on_conn
        self.on_status = on_status
        self.closed = False
        self.ss = None
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self):
        from .transport import Conn
        try:
            autoclass = _jni()
            UUID = autoclass("java.util.UUID")
            a = autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
            self.ss = a.listenUsingRfcommWithServiceRecord(SERVICE_NAME, UUID.fromString(APP_UUID))
            self.on_status("Bluetooth açık: arkadaşın eşleşmiş cihazlardan seni seçsin.")
            js = self.ss.accept()
            if self.closed:
                js.close()
                return
            self.on_status("Bluetooth ile bağlandı: %s" % js.getRemoteDevice().getName())
            self.on_conn(Conn(BTSock(js), "bluetooth"))
        except Exception as e:
            if not self.closed:
                self.on_status("Bluetooth hatası: %s" % e)

    def close(self):
        self.closed = True
        try:
            if self.ss is not None:
                self.ss.close()
        except Exception:
            pass


def connect_bt(address):
    """Misafir: eşleşmiş cihaza RFCOMM ile bağlanır (bekletir; arka plan iş parçacığında çağrılmalı)."""
    from .transport import Conn
    try:
        autoclass = _jni()
        UUID = autoclass("java.util.UUID")
        a = autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        a.cancelDiscovery()
        dev = a.getRemoteDevice(address)
        js = dev.createRfcommSocketToServiceRecord(UUID.fromString(APP_UUID))
        js.connect()
        return Conn(BTSock(js), "bluetooth")
    except Exception as e:
        raise OSError("Bluetooth bağlantısı kurulamadı: %s" % e)
