"""v0.5.1 Bluetooth (Classic, RFCOMM) taşıma katmanı — yalnızca Android.

Telefonlar önce Android ayarlarından eşleştirilir. Host bir RFCOMM dinleyicisi açar; misafir eşleşmiş cihazlar
listesinden Host'u seçer. Bağlantı, TCP ile aynı Conn sınıfıyla (aynı protokol) sarılır: oyunun geri kalanı
farkı bilmez. Masaüstünde (pyjnius yok) available() False döner ve arayüz bunu açıkça söyler.

DİKKAT: Bu katman gerçek iki telefonda denenmedi (geliştirme ortamında Bluetooth donanımı yok)."""

import threading

APP_UUID = "6e3f2a10-5b1c-4e6a-9c1e-77f0f1a5d0b5"      # WildForge'a özgü hizmet kimliği (şifreli)
APP_UUID_INSECURE = "6e3f2a11-5b1c-4e6a-9c1e-77f0f1a5d0b5"  # şifresiz dinleyici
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


def request_permissions(cb=None, scan=False):
    """Android 12+ çalışma anı izinleri (BLUETOOTH_CONNECT). Eski sürümlerde manifest izni yeter.
    scan=True: v1.0.0.3.4 tarama için eski Android'de konum izni de istenir."""
    try:
        from android.permissions import request_permissions as rp, Permission
        names = ("BLUETOOTH_CONNECT", "BLUETOOTH_SCAN") + (("ACCESS_FINE_LOCATION",) if scan else ())
        perms = [getattr(Permission, n) for n in names if hasattr(Permission, n)]
        if perms:
            rp(perms, (lambda p, g: cb and cb(all(g))) if cb else None)
            return
    except Exception:
        pass
    if cb:
        cb(True)


def has_permission():
    """Android 12+: BLUETOOTH_CONNECT verilmeden eşleşmiş cihazlar okunamaz (liste boş görünür)."""
    try:
        from android.permissions import check_permission, Permission
        if hasattr(Permission, "BLUETOOTH_CONNECT"):
            return bool(check_permission(Permission.BLUETOOTH_CONNECT))
    except Exception:
        pass
    return True


def open_settings():
    """Android Bluetooth ayarlarını açar (telefonları eşleştirmek için)."""
    try:
        autoclass = _jni()
        Intent = autoclass("android.content.Intent")
        Settings = autoclass("android.provider.Settings")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        it = Intent(Settings.ACTION_BLUETOOTH_SETTINGS)
        act.startActivity(it)
        return True
    except Exception:
        return False


def make_discoverable(seconds=300):
    """v1.0.0.3.4 Host: telefon görünür yapılır, eşleşmemiş misafir taramada Host'u bulabilsin."""
    try:
        autoclass = _jni()
        Intent = autoclass("android.content.Intent")
        BA = autoclass("android.bluetooth.BluetoothAdapter")
        act = autoclass("org.kivy.android.PythonActivity").mActivity
        it = Intent(BA.ACTION_REQUEST_DISCOVERABLE)
        it.putExtra(BA.EXTRA_DISCOVERABLE_DURATION, int(seconds))
        act.startActivity(it)
        return True
    except Exception as e:
        _LAST["err"] = _short(e)
        return False


class Discovery:
    """v1.0.0.3.4 misafir: eşleşmemiş yakın cihazları tarar (ACTION_FOUND). found: {adres: ad}. Eşleşmiş cihazlar
    bonded_devices() ile ayrıca listelenir; ikisi birlikte gösterilir. Yalnızca Android'de çalışır."""

    def __init__(self):
        self.found = {}
        self.running = False
        self._rx = None

    def start(self, seconds=12):
        try:
            from android.broadcast import BroadcastReceiver
            autoclass = _jni()
            BD = autoclass("android.bluetooth.BluetoothDevice")
            BA = autoclass("android.bluetooth.BluetoothAdapter")
            a = BA.getDefaultAdapter()

            def on_rx(ctx, intent):
                if intent.getAction() == BD.ACTION_FOUND:
                    from jnius import cast
                    d = cast("android.bluetooth.BluetoothDevice", intent.getParcelableExtra(BD.EXTRA_DEVICE))
                    try:
                        nm = d.getName()
                    except Exception:
                        nm = None
                    self.found[d.getAddress()] = nm or d.getAddress()
                elif intent.getAction() == BA.ACTION_DISCOVERY_FINISHED:
                    self.stop()
            self._rx = BroadcastReceiver(on_rx, actions=[BD.ACTION_FOUND, BA.ACTION_DISCOVERY_FINISHED])
            self._rx.start()
            a.cancelDiscovery()
            self.running = bool(a.startDiscovery())
            if not self.running:
                _LAST["err"] = "Tarama başlatılamadı (konum/yakındaki cihazlar izni gerekebilir)."
            return self.running
        except Exception as e:
            _LAST["err"] = _short(e)
            self.running = False
            return False

    def stop(self):
        self.running = False
        try:
            if self._rx is not None:
                self._rx.stop()
            _jni()("android.bluetooth.BluetoothAdapter").getDefaultAdapter().cancelDiscovery()
        except Exception:
            pass
        self._rx = None


def last_error():
    return _LAST.get("err", "")


_LAST = {}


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
    """Eşleşmiş cihazlar: [(ad, adres)]. Hata olursa nedeni last_error() ile okunur."""
    out = []
    _LAST["err"] = ""
    try:
        a = _jni()("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        devs = a.getBondedDevices()
        it = devs.iterator()
        while it.hasNext():
            d = it.next()
            try:
                nm = d.getName()
            except Exception:
                nm = None
            out.append((nm or d.getAddress(), d.getAddress()))
    except Exception as e:
        _LAST["err"] = _short(e)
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
    """Host: eşleşmiş bir telefonun bağlanmasını bekler. v0.5.1 düzeltme: iki dinleyici birden açılır
    (şifresiz/insecure ve şifreli/secure RFCOMM, ayrı hizmet kimlikleriyle) — bazı telefonlar yalnızca birinde
    bağlanabiliyor ("read failed, socket might closed" hatası). İlk bağlanan kabul edilir; dinleme, oturum
    kapanana kadar sürer (bir bağlantı koparsa yeniden bağlanılabilir)."""

    def __init__(self, on_conn, on_status):
        self.on_conn = on_conn
        self.on_status = on_status
        self.closed = False
        self.socks = []
        self.lock = threading.Lock()
        for secure in (False, True):
            threading.Thread(target=self._run, args=(secure,), daemon=True).start()

    def _listen(self, secure):
        autoclass = _jni()
        UUID = autoclass("java.util.UUID")
        a = autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
        if secure:
            return a.listenUsingRfcommWithServiceRecord(SERVICE_NAME, UUID.fromString(APP_UUID))
        return a.listenUsingInsecureRfcommWithServiceRecord(SERVICE_NAME + "I", UUID.fromString(APP_UUID_INSECURE))

    def _run(self, secure):
        from .transport import Conn
        try:
            ss = self._listen(secure)
        except Exception as e:
            if not secure:
                self.on_status("Bluetooth dinlenemedi: %s" % _short(e))
            return
        with self.lock:
            self.socks.append(ss)
        if not secure:
            self.on_status("Bluetooth açık: arkadaşın Çok Oyunculu > Bluetooth'tan seni seçsin.")
        while not self.closed:
            try:
                js = ss.accept()
            except Exception as e:
                if not self.closed:
                    self.on_status("Bluetooth dinleme durdu: %s" % _short(e))
                break
            if self.closed:
                try:
                    js.close()
                except Exception:
                    pass
                break
            try:
                name = js.getRemoteDevice().getName()
            except Exception:
                name = "?"
            self.on_status("Bluetooth ile bağlandı: %s" % name)
            self.on_conn(Conn(BTSock(js), "bluetooth"))
        _detach()

    def close(self):
        self.closed = True
        with self.lock:
            for ss in self.socks:
                try:
                    ss.close()
                except Exception:
                    pass


def _short(e):
    t = str(e)
    return t.split("\n")[0][:120]


def _detach():
    try:
        import jnius
        jnius.detach()
    except Exception:
        pass


def connect_bt(address, tries=3):
    """Misafir: eşleşmiş cihaza bağlanır. Sırayla şifresiz ve şifreli RFCOMM denenir;
    her biri birkaç kez (Host dinlemeye yeni başladıysa ilk deneme düşebilir). Arka plan iş parçacığında çağrılır."""
    import time
    from .transport import Conn
    autoclass = _jni()
    UUID = autoclass("java.util.UUID")
    a = autoclass("android.bluetooth.BluetoothAdapter").getDefaultAdapter()
    if a is None or not a.isEnabled():
        raise OSError("Bluetooth kapalı.")
    try:
        dev = a.getRemoteDevice(str(address).upper())
    except Exception as e:                       # v1.0.0.3.4: geçersiz adres Java hatası olarak çökertmesin
        raise OSError("Bluetooth adresi geçersiz: %s" % _short(e))

    def insecure():
        return dev.createInsecureRfcommSocketToServiceRecord(UUID.fromString(APP_UUID_INSECURE))

    def secure():
        return dev.createRfcommSocketToServiceRecord(UUID.fromString(APP_UUID))

    def channel1():
        """v1.0.0.3.4: 'read failed, socket might closed or timeout, read ret: -1' hatası için bilinen çözüm:
        SDP araması başarısız olan telefonlarda doğrudan RFCOMM kanalına bağlanılır (gizli API, yansıma)."""
        from jnius import cast
        Integer = autoclass("java.lang.Integer")
        m = dev.getClass().getMethod("createRfcommSocket", Integer.TYPE)
        return cast("android.bluetooth.BluetoothSocket", m.invoke(dev, Integer(1)))

    last = None
    for attempt in range(tries):
        for make in (insecure, secure, channel1):
            js = None
            try:
                a.cancelDiscovery()
                js = make()
                js.connect()
                return Conn(BTSock(js), "bluetooth")
            except Exception as e:
                last = e
                try:
                    if js is not None:
                        js.close()
                except Exception:
                    pass
                time.sleep(0.4)
        time.sleep(1.0)
    raise OSError("Bluetooth bağlantısı kurulamadı. Host'un telefonunda dünya Bluetooth'a açık mı "
                  "(Duraklat > Bluetooth)? İki telefon eşleşmiş ve Bluetooth açık olmalı. (%s)" % _short(last))
