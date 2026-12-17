"""v1.1.1 Ağ şifrelemesi (Beta) — yalnız Python standart kütüphanesi (Android'de ek paket gerekmez).

Her bağlantı açılınca iki taraf geçici Diffie-Hellman anahtarı değiş tokuş eder (RFC 3526 grup 14, 2048 bit).
Ortak sırdan her yön için ayrı şifreleme ve doğrulama anahtarları türetilir (BLAKE2b). Her çerçeve:
  4 bayt uzunluk + şifreli veri (BLAKE2b anahtar akışı, sayaç kipinde) + 16 bayt doğrulama etiketi.
Sıra numarası örtük (her yönde 0'dan artar): tekrar gönderilen, sırası bozulan ya da değiştirilen çerçeve
reddedilir ve bağlantı kapanır.

Neyi korur: aynı ağdaki birinin trafiği dinlemesini ve paketleri değiştirmesini.
Neyi korumaz: kimlik doğrulama yok — bağlantı anında araya giren etkin bir saldırgan (MITM) fark edilmez.
Bu yüzden ayarlarda "Beta" olarak geçer; denetlenmiş bir kütüphanenin (TLS) yerini tutmaz."""
import hashlib
import hmac
import os
import struct

MAGIC = b"WFX1"
P = int(
    "FFFFFFFFFFFFFFFFC90FDAA22168C234C4C6628B80DC1CD129024E088A67CC74020BBEA63B139B22514A08798E3404DD"
    "EF9519B3CD3A431B302B0A6DF25F14374FE1356D6D51C245E485B576625E7EC6F44C42E9A637ED6B0BFF5CB6F406B7ED"
    "EE386BFB5A899FA5AE9F24117C4B1FE649286651ECE45B3DC2007CB8A163BF0598DA48361C55D39A69163FA8FD24CF5F"
    "83655D23DCA3AD961C62F356208552BB9ED529077096966D670C354E4ABC9804F1746C08CA18217C32905E462E36CE3B"
    "E39E772C180E86039B2783A2EC07A28FB5C55DF06F4C52C9DE2BCBF6955817183995497CEA956AE515D2261898FA0510"
    "15728E5A8AACAA68FFFFFFFFFFFFFFFF", 16)
G = 2
PUB_LEN = 256
TAG = 16
LEN = struct.Struct(">I")
MAX_CT = 5 * 1024 * 1024


class CryptoError(Exception):
    pass


def keypair():
    x = int.from_bytes(os.urandom(32), "big") | 1
    return x, pow(G, x, P).to_bytes(PUB_LEN, "big")


def hello_bytes(pub):
    return MAGIC + pub


def derive(x, my_pub, peer_pub):
    y = int.from_bytes(peer_pub, "big")
    if not 1 < y < P - 1:
        raise CryptoError("geçersiz açık anahtar")
    s = pow(y, x, P).to_bytes(PUB_LEN, "big")

    def k(label, a, b):
        return hashlib.blake2b(s + a + b, digest_size=32, person=label).digest()
    return (Cipher(k(b"wf-enc", my_pub, peer_pub), k(b"wf-mac", my_pub, peer_pub)),
            Cipher(k(b"wf-enc", peer_pub, my_pub), k(b"wf-mac", peer_pub, my_pub)))


class Cipher:
    """Tek yönlü: gönderen için seal(), alan için open_(). Sayaç her çerçevede bir artar."""

    def __init__(self, enc_key, mac_key):
        self.ek = enc_key
        self.mk = mac_key
        self.seq = 0

    def _stream(self, n):
        out = bytearray()
        nonce = struct.pack(">Q", self.seq)
        i = 0
        while len(out) < n:
            out += hashlib.blake2b(nonce + struct.pack(">I", i), key=self.ek, digest_size=64).digest()
            i += 1
        return bytes(out[:n])

    def _xor(self, data):
        ks = self._stream(len(data))
        return (int.from_bytes(data, "big") ^ int.from_bytes(ks, "big")).to_bytes(len(data), "big")

    def _tag(self, ct):
        return hashlib.blake2b(struct.pack(">Q", self.seq) + ct, key=self.mk, digest_size=TAG).digest()

    def seal(self, data):
        ct = self._xor(data) if data else b""
        frame = LEN.pack(len(ct) + TAG) + ct + self._tag(ct)
        self.seq += 1
        return frame

    def open_(self, body):
        ct, tag = body[:-TAG], body[-TAG:]
        if not hmac.compare_digest(tag, self._tag(ct)):
            raise CryptoError("doğrulama etiketi tutmuyor")
        pt = self._xor(ct) if ct else b""
        self.seq += 1
        return pt


class SecureReader:
    """Şifreli akıştan çerçeveleri ayıklar, açılmış baytları döner."""

    def __init__(self, cipher):
        self.c = cipher
        self.buf = bytearray()

    def feed(self, data):
        self.buf += data
        out = []
        while len(self.buf) >= LEN.size:
            (n,) = LEN.unpack_from(self.buf)
            if n < TAG or n > MAX_CT:
                raise CryptoError("geçersiz şifreli çerçeve boyu")
            if len(self.buf) < LEN.size + n:
                break
            body = bytes(self.buf[LEN.size:LEN.size + n])
            del self.buf[:LEN.size + n]
            out.append(self.c.open_(body))
        return b"".join(out)
