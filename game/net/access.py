"""1.0.0.4 dünyaya giriş biçimi (kullanıcı: "Çok oyunculuda şifreli veya davetli açılabilen dünyalar").

open: bugünkü gibi (Host sorar ya da kendiliğinden kabul eder). password: sahibin koyduğu şifreyi bilen girer.
Şifre hiçbir yerde düz yazı durmaz: dünyada tuz + PBKDF2 anahtarı saklanır, ağdan yalnızca tek kullanımlık
soruya (nonce) verilen HMAC kanıtı geçer. Kayıt: dünyanın "mp_access" alanı; misafire gönderilmez."""

import hashlib
import hmac
import secrets

ROUNDS = 20000
TRIES = 5
PRIVATE = ("guests", "mp_access")          # misafire giden dünya kopyasından çıkarılan alanlar


def key(text, salt_):
    return hashlib.pbkdf2_hmac("sha256", str(text).strip().encode("utf-8"), str(salt_).encode("ascii", "ignore"),
                               ROUNDS).hex()


def proof(key_, nonce):
    return hmac.new(key_.encode("ascii"), str(nonce).encode("ascii", "ignore"), hashlib.sha256).hexdigest()


def _data(g):
    d = getattr(g, "mp_access", None)
    return d if isinstance(d, dict) else {}


def mode(g):
    d = _data(g)
    return "password" if d.get("mode") == "password" and d.get("key") else "open"


def salt(g):
    return _data(g).get("salt", "")


def set_password(g, text):
    text = str(text).strip()
    if not text:
        return set_open(g)
    s = secrets.token_hex(8)
    g.mp_access = {"mode": "password", "salt": s, "key": key(text, s)}


def set_open(g):
    g.mp_access = {}


def check(g, nonce, got):
    return hmac.compare_digest(proof(_data(g).get("key", ""), nonce).encode("ascii"), str(got).encode("utf-8", "replace"))
