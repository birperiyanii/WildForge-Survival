"""1.0.0.4 dünyaya giriş biçimi (kullanıcı: "Çok oyunculuda şifreli veya davetli açılabilen dünyalar").

open: bugünkü gibi (Host sorar ya da kendiliğinden kabul eder). password: sahibin koyduğu şifreyi bilen girer.
Şifre hiçbir yerde düz yazı durmaz: dünyada tuz + PBKDF2 anahtarı saklanır, ağdan yalnızca tek kullanımlık
soruya (nonce) verilen HMAC kanıtı geçer. invite: her kod bir kişiliktir; kullanılınca silinir, giren oyuncu üye olur
ve sonra kodsuz döner (cihaz belirteciyle). Oyuncuyu çıkarmak üyeliğini de siler. Kayıt: dünyanın "mp_access" alanı; misafire gönderilmez."""

import hashlib
import hmac
import secrets

ROUNDS = 20000
TRIES = 5
ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"       # karışan harf ve rakam yok (I, L, O, 0, 1)
MAX_CODES = 10
PRIVATE = ("guests", "mp_access")          # misafire giden dünya kopyasından çıkarılan alanlar


def key(text, salt_):
    return hashlib.pbkdf2_hmac("sha256", str(text).strip().encode("utf-8"), str(salt_).encode("ascii", "ignore"),
                               ROUNDS).hex()


def proof(key_, nonce):
    return hmac.new(key_.encode("ascii"), str(nonce).encode("ascii", "ignore"), hashlib.sha256).hexdigest()


def _data(g):
    d = getattr(g, "mp_access", None)
    return d if isinstance(d, dict) else {}


def _keep(g):
    """Giriş biçimi değişince de kalan alanlar: çıkarılanlar, sunucunun izinleri ve ilk ayarı."""
    return {k: v for k, v in _data(g).items() if k in ("out", "perms", "cfg")}


def _put(g, key_, v):
    if not isinstance(getattr(g, "mp_access", None), dict):
        g.mp_access = {}
    g.mp_access[key_] = v


def mode(g):
    d = _data(g)
    if d.get("mode") == "invite":
        return "invite"
    return "password" if d.get("mode") == "password" and d.get("key") else "open"


def salt(g):
    return _data(g).get("salt", "")


def make(text):
    """Şifreden saklanacak özet."""
    s = secrets.token_hex(8)
    return {"salt": s, "key": key(text, s)}


def set_password(g, text):
    text = str(text).strip()
    if not text:
        return set_open(g)
    set_digest(g, make(text))


def set_digest(g, d):
    g.mp_access = dict(_keep(g), mode="password", salt=str(d["salt"])[:64], key=str(d["key"])[:128])


def set_open(g):
    g.mp_access = _keep(g)


def _same(key_, nonce, got):
    return hmac.compare_digest(proof(key_, nonce).encode("ascii"), str(got).encode("utf-8", "replace"))


def check(g, nonce, got):
    """Kanıt doğru mu? Davetli dünyada eşleşen kodu, ötekilerde True döndürür."""
    d = _data(g)
    if mode(g) == "invite":
        for c in d.get("codes", ()):
            if _same(c["key"], nonce, got):
                return c["code"]
        return False
    return bool(d.get("key")) and _same(d["key"], nonce, got)


# ---------------------------------------------------------------------- davetli dünya
def norm(code):
    """Yazılan kod: küçük harf, boşluk ve tire fark etmez."""
    up = str(code).replace("ı", "i").replace("İ", "I").upper()
    return "".join(ch for ch in up if ch in ALPHABET)


def set_invite(g, members=None):
    """Davetli yap; içerideki oyuncular üye sayılır."""
    if mode(g) != "invite":
        g.mp_access = dict(_keep(g), mode="invite", salt=secrets.token_hex(8), codes=[], members=dict(members or {}))


def codes(g):
    return [c["code"] for c in _data(g).get("codes", ())]


def new_code(g):
    """Bir kişilik yeni davet kodu (ABCD-EFGH); çok fazla kullanılmamış kod varsa None."""
    if mode(g) != "invite" or len(codes(g)) >= MAX_CODES:
        return None
    raw = "".join(secrets.choice(ALPHABET) for _ in range(8))
    code = raw[:4] + "-" + raw[4:]
    d = _data(g)
    d["codes"].append({"code": code, "key": key(raw, d["salt"])})
    return code


def drop_code(g, code):
    d = _data(g)
    if "codes" in d:
        d["codes"] = [c for c in d["codes"] if c["code"] != code]


def is_member(g, name, token=None):
    """Daha önce davetle girmiş mi? token verilirse aynı cihaz olmalı."""
    t = _data(g).get("members", {}).get(name)
    return t is not None and (token is None or hmac.compare_digest(t.encode("utf-8", "replace"),
                                                                   str(token).encode("utf-8", "replace")))


def add_member(g, name, token):
    if mode(g) == "invite":
        _data(g)["members"][name] = str(token)


def drop_member(g, name):
    _data(g).get("members", {}).pop(name, None)


# ---------------------------------------------------------------------- çıkarılanlar
def out(g):
    """Çıkarılan oyuncular: ad -> cihaz belirteci."""
    return _data(g).get("out", {})


def block(g, name, token):
    _put(g, "out", dict(out(g), **{name: str(token)}))


def unblock(g, name):
    if name in out(g):
        _put(g, "out", {k: v for k, v in out(g).items() if k != name})


def blocked(g, token):
    return str(token) in out(g).values()
