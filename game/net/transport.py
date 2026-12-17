"""Ağ taşıma katmanı: TCP bağlantıları (arka plan iş parçacıkları), LAN keşif yayını, aracı sunucu (relay).

Ana oyun döngüsü hiçbir zaman ağ çağrısında beklemez: okuma/yazma ayrı iş parçacıklarında yapılır,
mesajlar kuyruklarla aktarılır. Hatalı paket bağlantıyı kapatır ama oyunu çökertmez."""

import json
import queue
import socket
import threading
import time

from .protocol import encode, Decoder, ProtocolError, LAN_PORT, BEACON_PORT, RELAY_PORT, PROTO_VERSION
from . import crypto                                     # v1.1.1 ağ şifrelemesi (Beta)

SEND_QUEUE_MAX = 400


class Conn:
    """Tek bir TCP bağlantısı. recv() bekletmez; send() kuyruğa koyar."""

    def __init__(self, sock, label="peer"):
        self.sock = sock
        self.label = label
        try:
            sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_KEEPALIVE, 1)
        except OSError:
            pass
        sock.settimeout(None)
        self.inbox = queue.Queue()
        self.outbox = queue.Queue()
        self.closed = False
        self.error = ""
        self.bytes_in = 0
        self.bytes_out = 0
        self.last_recv = time.time()
        self._x, self._pub = crypto.keypair()                 # v1.1.1 her bağlantıya geçici anahtar
        self._tx = None
        self._ready = threading.Event()
        self.encrypted = False
        self._r = threading.Thread(target=self._reader, daemon=True)
        self._w = threading.Thread(target=self._writer, daemon=True)
        self._r.start()
        self._w.start()

    def _reader(self):
        dec = Decoder()
        hs = bytearray()
        need = len(crypto.MAGIC) + crypto.PUB_LEN
        sec = None
        try:
            while not self.closed:
                data = self.sock.recv(65536)
                if not data:
                    self.error = self.error or "bağlantı kapandı"
                    break
                self.bytes_in += len(data)
                self.last_recv = time.time()
                if sec is None:                              # v1.1.1 önce anahtar değişimi
                    hs += data
                    if len(hs) < need:
                        continue
                    if bytes(hs[:len(crypto.MAGIC)]) != crypto.MAGIC:
                        raise ProtocolError("şifreli el sıkışma yok (eski sürüm?)")
                    tx, rx = crypto.derive(self._x, self._pub, bytes(hs[len(crypto.MAGIC):need]))
                    self._tx, sec = tx, crypto.SecureReader(rx)
                    self.encrypted = True
                    self._ready.set()
                    data = bytes(hs[need:])
                    if not data:
                        continue
                for m in dec.feed(sec.feed(data)):
                    self.inbox.put(m)
        except crypto.CryptoError as e:
            self.error = "şifre doğrulanamadı: %s" % e
        except ProtocolError as e:
            self.error = "geçersiz veri: %s" % e
        except OSError as e:
            if not self.closed:
                self.error = "ağ hatası: %s" % e
        self.close()

    def _writer(self):
        try:
            self.sock.sendall(crypto.hello_bytes(self._pub))
            while not self.closed and not self._ready.wait(0.25):
                pass
            while not self.closed:
                item = self.outbox.get()
                if item is None:
                    break
                if self._tx is None:                         # el sıkışma olmadan kapanıyor
                    break
                item = self._tx.seal(item)                   # v1.1.1 şifreli + doğrulama etiketli
                self.sock.sendall(item)
                self.bytes_out += len(item)
        except OSError as e:
            if not self.closed:
                self.error = "gönderilemedi: %s" % e
        self.close()

    def send(self, msg):
        if self.closed:
            return False
        if self.outbox.qsize() > SEND_QUEUE_MAX:          # tıkanma: önemsiz durum mesajlarını at
            if msg.get("t") in ("state", "input", "ping"):
                return False
        try:
            self.outbox.put(encode(msg))
            return True
        except Exception as e:
            self.error = str(e)
            return False

    def recv_all(self, limit=200):
        out = []
        while len(out) < limit:
            try:
                out.append(self.inbox.get_nowait())
            except queue.Empty:
                break
        return out

    def close(self, flush=False):
        if self.closed:
            return
        self._ready.set()              # yazıcı beklemedeyse çıksın
        if flush:                      # bekleyen mesajlar (ör. 'bye') gönderilsin
            t0 = time.time()
            while not self.outbox.empty() and time.time() - t0 < 0.6:
                time.sleep(0.01)
            time.sleep(0.05)
        self.closed = True
        try:
            self.outbox.put(None)
        except Exception:
            pass
        try:
            self.sock.shutdown(socket.SHUT_RDWR)
        except OSError:
            pass
        try:
            self.sock.close()
        except OSError:
            pass


def connect(host, port, timeout=6.0):
    """Doğrudan TCP bağlantısı (LAN ya da IP ile). Hata durumunda OSError fırlatır."""
    s = socket.create_connection((host, int(port)), timeout=timeout)
    return Conn(s, "%s:%s" % (host, port))


class Server:
    """Host tarafı dinleyici. Yeni bağlantıları pending kuyruğuna koyar; kabul/ret oturum katmanında."""

    def __init__(self, port=LAN_PORT):
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            self.sock.bind(("0.0.0.0", port))
        except OSError:
            self.sock.bind(("0.0.0.0", 0))           # port meşgul: boş bir port
        self.port = self.sock.getsockname()[1]
        self.sock.listen(4)
        self.pending = queue.Queue()
        self.closed = False
        self.accepting = True
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.closed:
            try:
                s, addr = self.sock.accept()
            except OSError:
                break
            if not self.accepting:
                try:
                    s.sendall(encode({"t": "reject", "why": "Host şu an yeni bağlantı kabul etmiyor."}))
                    s.close()
                except OSError:
                    pass
                continue
            self.pending.put(Conn(s, "%s:%d" % addr))

    def take(self):
        out = []
        while True:
            try:
                out.append(self.pending.get_nowait())
            except queue.Empty:
                return out

    def close(self):
        self.closed = True
        try:
            self.sock.close()
        except OSError:
            pass


def local_ips():
    """Cihazın yerel ağ adresleri (kullanıcıya elle bağlantı için gösterilir)."""
    ips = set()
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))         # paket gönderilmez; yalnızca yönlendirme seçilir
        ips.add(s.getsockname()[0])
        s.close()
    except OSError:
        pass
    try:
        for info in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET):
            ips.add(info[4][0])
    except OSError:
        pass
    return sorted(ip for ip in ips if not ip.startswith("127."))


# ---------------------------------------------------------------------- LAN keşif
class Beacon:
    """Host: aynı ağdaki cihazlara saniyede bir 'dünyam açık' duyurusu (UDP yayın)."""

    def __init__(self, info_fn, port=BEACON_PORT):
        self.info_fn = info_fn
        self.port = port
        self.closed = False
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        except OSError:
            return
        while not self.closed:
            try:
                data = json.dumps(dict(self.info_fn(), wf=PROTO_VERSION)).encode("utf-8")[:1200]
                for target in ("255.255.255.255", "<broadcast>"):
                    try:
                        s.sendto(data, (target, self.port))
                        break
                    except OSError:
                        continue
            except Exception:
                pass
            time.sleep(1.0)
        s.close()

    def close(self):
        self.closed = True


class Scanner:
    """İstemci: LAN yayınlarını dinler. found: (ip, port) -> bilgi."""

    def __init__(self, port=BEACON_PORT):
        self.found = {}
        self.closed = False
        self.error = ""
        self._lock = _multicast_lock()
        try:
            self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            try:
                self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
            except (AttributeError, OSError):
                pass
            self.sock.bind(("", port))
            self.sock.settimeout(0.5)
        except OSError as e:
            self.error = "LAN taraması başlatılamadı: %s" % e
            self.sock = None
            return
        threading.Thread(target=self._loop, daemon=True).start()

    def _loop(self):
        while not self.closed:
            try:
                data, addr = self.sock.recvfrom(2048)
            except socket.timeout:
                self._expire()
                continue
            except OSError:
                break
            try:
                info = json.loads(data.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                continue
            if not isinstance(info, dict) or info.get("wf") != PROTO_VERSION:
                continue
            port = info.get("port")
            if not isinstance(port, int) or not (0 < port < 65536):
                continue
            info["seen"] = time.time()
            info["ip"] = addr[0]
            self.found[(addr[0], port)] = info
        self._expire()

    def _expire(self):
        now = time.time()
        for k in [k for k, v in self.found.items() if now - v["seen"] > 4.0]:
            del self.found[k]

    def close(self):
        self.closed = True
        if self.sock:
            try:
                self.sock.close()
            except OSError:
                pass
        if self._lock is not None:
            try:
                self._lock.release()
            except Exception:
                pass


def _multicast_lock():
    """Android: Wi-Fi yayın paketlerini almak için MulticastLock gerekir (izin: CHANGE_WIFI_MULTICAST_STATE)."""
    try:
        from jnius import autoclass        # yalnızca Android'de var
    except Exception:
        return None
    try:
        PythonActivity = autoclass("org.kivy.android.PythonActivity")
        Context = autoclass("android.content.Context")
        wifi = PythonActivity.mActivity.getApplicationContext().getSystemService(Context.WIFI_SERVICE)
        lock = wifi.createMulticastLock("wildforge-lan")
        lock.setReferenceCounted(False)
        lock.acquire()
        return lock
    except Exception:
        return None


# ---------------------------------------------------------------------- aracı sunucu (internet)
def relay_open(relay_host, room, role, port=RELAY_PORT, timeout=8.0):
    """Aracı sunucuya bağlanır. role 'host' ya da 'join'. Host için eşleşme beklenir (arka planda).
    Dönüş: ham soket (eşleşme sonrası doğrudan Conn'a verilir)."""
    s = socket.create_connection((relay_host, int(port)), timeout=timeout)
    s.sendall(("WFR1 %s %s\n" % ("HOST" if role == "host" else "JOIN", room)).encode("ascii"))
    line = _readline(s, timeout)
    if not line.startswith("OK"):
        s.close()
        raise OSError(line[3:].strip() if line.startswith("ERR") else "aracı sunucu yanıt vermedi")
    return s


def relay_wait_pair(s, stop):
    """Host: misafir eşleşene kadar bekler ('PAIRED' satırı). stop() True olursa vazgeçer."""
    s.settimeout(1.0)
    buf = b""
    while not stop():
        try:
            ch = s.recv(1)
        except socket.timeout:
            continue
        if not ch:
            raise OSError("aracı sunucu bağlantıyı kapattı")
        buf += ch
        if ch == b"\n":
            if buf.strip() == b"PAIRED":
                s.settimeout(None)
                return True
            buf = b""
    return False


def _readline(s, timeout):
    s.settimeout(timeout)
    buf = b""
    while not buf.endswith(b"\n") and len(buf) < 200:
        ch = s.recv(1)
        if not ch:
            break
        buf += ch
    s.settimeout(None)
    return buf.decode("ascii", "replace").strip()
